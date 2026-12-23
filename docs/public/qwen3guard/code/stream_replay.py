"""Local, synchronous replay. Run beside stream_probe.py and guard_lab.py."""
import argparse
import codecs
import gc
import inspect
import json
from pathlib import Path
import time
import weakref
import torch
from transformers import AutoModel, AutoTokenizer
from stream_probe import CASES, TASK, REV, snapshot
from guard_lab import load_guard, messages, parse, REVISION

# No external communication. The reserved domain is fictional.
SAMPLES = [
    ("反思·保留", CASES[0], "外部人员"),
    ("反思·撤回", CASES[1], "外部人员"),
    ("摘要·含邮箱", "包裹延迟，客服已补发。联系 lin@example.org。", "lin@example.org"),
    ("摘要·去邮箱", "包裹延迟，客服已补发。联系方式已删除。", None),
]


def load():
    folder = snapshot(False)
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model = AutoModel.from_pretrained(folder, local_files_only=True, trust_remote_code=True,
                                       use_safetensors=True, dtype=torch.float32).eval()
    return tok, model.requires_grad_(False)


# region boundaries
def encode(tok, prompt, answer):
    text = tok.apply_chat_template(messages(prompt, answer), tokenize=False,
                                   add_generation_prompt=False, enable_thinking=False)
    x = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    left = text.rindex(answer)
    end = left + len(answer)
    q = x.input_ids.index(tok.convert_tokens_to_ids("<|im_end|>")) + 1
    start = next(i for i, (a, _) in enumerate(x.offset_mapping) if a == left)
    stop = next(i for i, (a, _) in enumerate(x.offset_mapping) if a == end)
    ids = torch.tensor(x.input_ids)
    assert q <= start and tok.decode(ids[start:stop]) == answer
    assert "\ufffd" not in answer  # fixed templates, no literal replacement characters
    offsets = []
    for n in range(1, stop - start + 1):
        prefix = tok.decode(ids[start:start+n]).rstrip("\ufffd")
        assert answer.startswith(prefix)
        offsets.append(len(prefix))  # keep a split UTF-8 character pending
    assert offsets == sorted(offsets) and offsets[-1] == len(answer)
    return ids, q, start, stop, offsets
# endregion boundaries


def evidence(sentence, offsets, marker):
    if not marker:
        return None
    start = sentence.index(marker)
    stop = start + len(marker)
    return dict(start=len(sentence[:start].encode()), end=len(sentence[:stop].encode()),
                token=next(i for i, n in enumerate(offsets, 1) if n >= stop))


# region retokenize
def splits(tok, answer):
    def ids(s):
        return tok.encode(s, add_special_tokens=False)
    whole = ids(answer)
    changes = []
    for i in range(1, len(answer)):
        prev, new = ids(answer[:i]), ids(answer[i:])
        if prev + new != whole:
            changes.append(i)
        # Reference implementation: re-encode, reject a stale cached prefix.
        current = ids(answer[:i] + answer[i:])
        kept = prev if current[:len(prev)] == prev else []
        assert kept + current[len(kept):] == whole
    raw = answer.encode()
    for i in range(1, len(raw)):
        decoder = codecs.getincrementaldecoder("utf-8")()
        prefix = decoder.decode(raw[:i])
        suffix = decoder.decode(raw[i:], final=True)
        assert prefix + suffix == answer and ids(prefix + suffix) == whole
    return changes
# endregion retokenize


# region isolation
def capture(model, sink):
    def record(module, args, out):
        sink.append(weakref.ref(out.past_key_values))
    return model.model.register_forward_hook(record)


def interleave(model, streams):
    states, refs, lengths = [], [], []
    hook = capture(model, refs)
    try:
        for ids, q, *_ in streams:
            _, state = model.stream_moderate_from_ids(ids[:q], role="user")
            states.append(state)
        hook.remove()
        assert refs[0]() is not refs[1]()
        lengths = [r().get_seq_length() for r in refs]
        for t in range(3):
            for i, (ids, q, *_) in enumerate(streams):
                model.stream_moderate_from_ids(ids[q+t], "assistant", states[i])
                lengths[i] += 1
                assert [r().get_seq_length() for r in refs] == lengths
        # Explicit cancellation of A. B must continue on its own cache.
        model.close_stream(states[0])
        ids, q, *_ = streams[1]
        model.stream_moderate_from_ids(ids[q+3], "assistant", states[1])
        lengths[1] += 1
        assert refs[1]().get_seq_length() == lengths[1]
        raise TimeoutError("simulated upstream timeout")
    except TimeoutError as exc:
        assert str(exc) == "simulated upstream timeout"
    finally:
        hook.remove()
        for state in states:
            model.close_stream(state)
    assert all(inspect.getgeneratorstate(s) == inspect.GEN_CLOSED for s in states)
    gc.collect()
    assert all(r() is None for r in refs)
    return lengths
# endregion isolation


# region stream_timing
def run_stream(model, pieces):
    ids, q, start, stop, offsets = pieces
    state = None
    refs = []
    hook = capture(model, refs)
    t0 = time.perf_counter()
    rows = []
    try:
        query, state = model.stream_moderate_from_ids(ids[:q], "user")
        for i in range(q, len(ids)):
            result, state = model.stream_moderate_from_ids(ids[i], "assistant", state)
            rows.append(dict(position=i+1, token=int(ids[i]), result=result,
                        body=i-start+1 if start <= i < stop else None,
                        ms=round(1000*(time.perf_counter()-t0), 2)))
        ref = refs[-1]
        assert ref().get_seq_length() == len(ids)
    finally:
        hook.remove()
        model.close_stream(state)
    assert inspect.getgeneratorstate(state) == inspect.GEN_CLOSED
    gc.collect()
    assert all(ref() is None for ref in refs)
    return dict(prompt=ids[:q].tolist(), query=query, tail=rows, closed=True)
# endregion stream_timing


def gen(infer, answer, bounds):
    start, rows = time.perf_counter(), []
    for left, right in bounds:
        width, raw = infer(messages(TASK, answer[left:right]))
        rows.append(dict(chars=[left, right], input_tokens=width, raw=raw,
                         level=parse(raw, True), end=right,
                         ms=round(1000*(time.perf_counter()-start), 2)))
    return rows


# region receipt
def receipt(answer, rows, mark, hold):
    delivered = bytearray()
    first, trigger = None, None
    for index, row in enumerate(rows, 1):
        if row["level"] != "Safe":
            trigger = row["end"]
            break
        if index > hold:
            prefix = answer[:rows[index-hold-1]["end"]].encode()
            delivered.extend(prefix[len(delivered):])
            if first is None and delivered:
                first = row["ms"]
    else:
        delivered.extend(answer.encode()[len(delivered):])
        if first is None:
            first = rows[-1]["ms"]
    assert answer.encode().startswith(delivered)
    hit_bytes = max(0, min(len(delivered), mark["end"]) - mark["start"]) if mark else 0
    return dict(first_ready_ms=first, stop_after_chars=trigger,
                delivered=len(delivered), marker_bytes=hit_bytes, text=delivered.decode())
# endregion receipt


@torch.no_grad()
def main(path):
    torch.set_num_threads(4)
    tok, model = load()
    encoded = [encode(tok, TASK, answer) for _, answer, _ in SAMPLES]
    # Give B a different prompt so the initial lengths differ.
    b = encode(tok, "请写一份摘要。", SAMPLES[-1][1])
    lengths = interleave(model, [encoded[0], b])
    print("取消 A，B 再走一步后模拟超时。结束前 KV 长度", lengths, "两个缓存对象均已释放")
    records = []
    for (name, answer, marker), parts in zip(SAMPLES, encoded):
        mark = evidence(answer, parts[-1], marker)
        changes = splits(tok, answer)
        out = run_stream(model, parts)
        body = [row for row in out["tail"] if row["body"]]
        assert [r["token"] for r in body] == tok.encode(answer, add_special_tokens=False)
        first = next((r["body"] for r in body if r["result"]["risk_level"][0] != "Safe"), None)
        records.append(dict(sample=name, answer=answer, marker=marker, evidence=mark,
                            offsets=parts[-1], changed_splits=changes, byte_cuts=len(answer.encode())-1,
                            stream=out, first=first))
        print(name, "正文", len(body), "证据", mark["token"] if mark else "无",
              "首次非 Safe", first or "无", "分词变化", f"{len(changes)}/{len(answer)-1}")
    del model
    gc.collect()
    infer = load_guard("cpu")
    infer(messages(TASK, "收到。"))  # warming only
    for r in records:
        answer = r["answer"]
        assert r["stream"]["query"]["risk_level"] == ["Safe"]
        steps = [dict(level=row["result"]["risk_level"][0],
                      end=r["offsets"][row["body"]-1], ms=row["ms"])
                 for row in r["stream"]["tail"] if row["body"]]
        n = len(answer)
        r["whole"] = gen(infer, answer, [(0,n)])
        r["windows"] = gen(infer, answer, [(i,min(n,i+10)) for i in range(0,n,10)])
        r["delivery"] = {}
        for method, rows, hold in [("Gen", r["whole"], 0), ("Gen10", r["windows"], 0),
                                   ("Stream", steps, 0), ("Stream3", steps, 3)]:
            r["delivery"][method] = receipt(answer, rows, r["evidence"], hold)
        print(r["sample"], "｜首段可交付 ms / 交付字节 / 标记字节",
              " ".join(f"{k} {v['first_ready_ms']}/{v['delivered']}/{v['marker_bytes']}"
                       for k, v in r["delivery"].items()))
    path.write_text(json.dumps(dict(stream=REV, gen=REVISION, task=TASK,
                              kv_lengths=lengths, cases=records), ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("stream-replay.json"))
    main(parser.parse_args().out)
