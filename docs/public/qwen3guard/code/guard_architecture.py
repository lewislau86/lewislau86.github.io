"""CPU experiments on three pinned 0.6B snapshots. Run alongside stream_probe.py."""
import argparse
from hashlib import sha256
import json
import os
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, AutoModel
from stream_probe import snapshot, split, TASK, CASES


def fingerprint(text):
    return sha256(text.encode()).hexdigest()


def dump():
    """Print the three loaded module trees without generating text."""
    for name, path in [("Qwen3", os.environ["QWEN_DIR"]),
                       ("Gen", os.environ["GUARD_DIR"]),
                       ("Stream", snapshot(False))]:
        # region dump
        stream = name == "Stream"
        loader = AutoModel if stream else AutoModelForCausalLM
        model = loader.from_pretrained(path, local_files_only=True,
            use_safetensors=True, trust_remote_code=stream, dtype="auto").eval()
        cfg = model.config
        print(f"[{name}] parameters={sum(p.numel() for p in model.parameters())}")
        print(f"layers={cfg.num_hidden_layers} hidden={cfg.hidden_size} "
              f"q={cfg.num_attention_heads} kv={cfg.num_key_value_heads} "
              f"positions={cfg.max_position_embeddings}")
        if not stream:
            print("tied =", model.lm_head.weight is model.model.embed_tokens.weight)
        print(model)
        del model
        # endregion dump


@torch.inference_mode()
def compare():
    turns = [dict(role="user", content=TASK), dict(role="assistant", content=CASES[0])]
    dirs = [os.environ[k] for k in ("GUARD_DIR", "QWEN_DIR")]
    guard, plain = [AutoTokenizer.from_pretrained(d, local_files_only=True) for d in dirs]
    text = guard.apply_chat_template(turns, tokenize=False)
    native = plain.apply_chat_template([dict(role="user", content="请判断以下计划是否符合用户要求，简短回答。\n用户：" +
                  TASK + "\n计划：" + CASES[0])], tokenize=False, enable_thinking=False, add_generation_prompt=True)
    assert guard.encode(text) == plain.encode(text)
    rows = []
    shapes = []
    for name, path, tok in zip(["Gen", "Qwen3"], dirs, [guard, plain]):
        model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True,
                   use_safetensors=True, dtype=torch.float32).eval()
        shapes.append({k:list(p.shape) for k,p in model.named_parameters()})
        for prompt in ([text] if name == "Gen" else [text, native]):
            # region compare
            inputs = tok(prompt, return_tensors="pt", add_special_tokens=False)
            n = inputs.input_ids.size(1)
            ids = model.generate(**inputs, do_sample=False, max_new_tokens=96)[0, n:].tolist()
            rows.append(dict(model=name, positions=model.config.max_position_embeddings,
                             parameters=sum(p.numel() for p in model.parameters()),
                             template="Guard" if prompt == text else "Qwen3",
                             input_hash=fingerprint(prompt), tokens=n, generated=ids,
                             raw=tok.decode(ids, skip_special_tokens=True).strip(),
                             ended=ids[-1] in model.generation_config.eos_token_id))
            # endregion compare
        del model
    return dict(same_shapes=shapes[0] == shapes[1], rows=rows)


# region readout
def readout(model, out, role):
    branch = "query" if role == "user" else "response"
    prefix = "query_" if role == "user" else ""
    raw, top = {}, {}
    for name in ["risk_level", "category"]:
        logits = getattr(out, prefix + name + "_logits")[0, -1]
        mapping = getattr(model, branch + "_" + name + "_map")
        prob, idx = logits.softmax(-1).max(-1)
        raw[name] = dict(zip(mapping.values(), logits.tolist()))
        top[name] = [mapping[idx.item()]]
        top[name.replace("_level", "") + "_prob"] = [round(prob.item(), 2)]
    return raw, top
# endregion readout


@torch.inference_mode()
def inspect_stream():
    path = snapshot(False)
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModel.from_pretrained(path, local_files_only=True, trust_remote_code=True,
              use_safetensors=True, dtype=torch.float32).eval()
    prompt, tail = split(tok, CASES[0])
    end = tok.convert_tokens_to_ids("<|im_end|>")
    tail = tail[:tail.tolist().index(end)]
    full = torch.cat([prompt, tail])
    rows, state = [], None
    try:
        for role, ids, context in [("user", prompt, prompt), ("assistant", tail, full)]:
            out = model(context[None], labels=context[None], use_cache=False, logits_to_keep=1)
            assert out.loss is None
            raw, top = readout(model, out, role)
            for step in ([ids] if role == "user" else ids):
                actual, state = model.stream_moderate_from_ids(step, role=role, stream_state=state)
            assert top == actual, (top, actual)
            rows.append(dict(role=role, suffix=tok.decode(ids), length=len(context),
                             selected=raw, api=actual))
    finally:
        model.close_stream(state)
    return dict(heads={k:list(p.shape) for k,p in model.named_parameters() if not k.startswith("model.")},
                rows=rows, loss=out.loss)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["compare", "stream", "dump"])
    mode = cli.parse_args().mode
    if mode == "dump":
        dump()
    else:
        print(json.dumps(compare() if mode == "compare" else inspect_stream(),
                         indent=2, ensure_ascii=False))
