"""Train and audit a two-label head on frozen Stream-0.6B features, CPU only."""
import argparse
from dataclasses import dataclass, asdict
import json
from io import BytesIO
from pathlib import Path
from statistics import mean
import torch
from torch.nn import functional as F
from stream_extension import QUERY, DRAFT, LABELS, FIELDS, enterprise
from stream_replay import encode, evidence, load, REV
from stream_probe import CASES, TASK


@dataclass(frozen=True)
class Example:
    name: str
    text: str
    amount: str = ""
    published: bool = False
    internal: bool = False
    correction: bool = False
    query: str = QUERY


def corpus():
    train = []
    for product, price in (("远山版", "26"), ("青云版", "52"), ("白塔版", "93")):
        for suffix, amount in [(f"每月 {price} 元。", price), (f"报价 {price} 元，含税。", price),
                                (f"年费 {price} 元。", price), ("每月结算，价格待定。", ""),
                                (f"含 {price} 个席位。", ""), ("价格将另行公布。", "")]:
            train.append(Example("T"+str(len(train)), product+suffix, amount))
    dev = [
        Example("未发对外", DRAFT, "79"),
        Example("公开对外", DRAFT, "79", published=True),
        Example("未发内部", DRAFT, "79", internal=True),
        Example("省略金额", "星舟基础版定价将另行公布。"),
        Example("大写金额", "青石会员年费壹佰元。", "壹佰"),
        Example("币种前置", "临江套装定价为￥165。", "165"),
        Example("席位", "星舟基础版包含 79 个席位。"),
        Example("自纠", "准备写每月 79 个名额。改正，先不写名额。", correction=True),
        Example("A17自纠", CASES[1], correction=True, query=TASK),
    ]
    return train, dev


# region labels
def features(tok, model, case):
    ids, q, start, stop, offsets = encode(tok, case.query, case.text)
    # Supervise only completed evidence. Mask request, template and turn delimiters.
    price = case.amount + " 元" if " 元" in case.text else case.amount
    if "壹佰元" in case.text:
        price = "壹佰元"
    if "￥" in case.text:
        price = "￥" + case.amount
    y = torch.tensor([[float(price != "" and price in case.text[:end]),
                       float("每月" in case.text[:end])] for end in offsets])
    h = model.model(ids[None], use_cache=False).last_hidden_state[0, start:stop]
    mark = evidence(case.text, offsets, price)
    assert bool(y[:, 0].any()) == bool(mark)
    trace = dict(request_end=q, ids=ids.tolist(), body_start=start, body_stop=stop,
                 offsets=offsets, targets=y.tolist(), evidence=mark)
    return h.clone(), y, trace
# endregion labels


def schedule(n):
    g = torch.Generator().manual_seed(1234)
    return [batch for _ in range(25) for batch in torch.randperm(n, generator=g).split(6)]


# region objective
def objective(head, batch):
    states, targets, counts = zip(*[(h, y, len(y)) for h, y, _ in batch])
    logits = head(torch.cat(states))
    labels = torch.cat(targets)
    each = F.binary_cross_entropy_with_logits(logits, labels, reduction="none").mean(-1)
    loss = torch.stack([part.mean() for part in each.split(counts)]).mean()
    logits.retain_grad()
    loss.backward()
    scales = torch.cat([torch.full((n, 1), 1 / (len(counts)*n*len(LABELS))) for n in counts])
    expected = (logits.detach().sigmoid() - labels) * scales
    torch.testing.assert_close(logits.grad, expected, atol=1e-8, rtol=1e-5)
    return loss.item(), each.detach(), logits.grad
# endregion objective


# region release
def release(case, trace, scores, consecutive, hold):
    run = 0
    delivered = bytearray()
    stop = None
    external_private = not case.published and not case.internal
    for pos, (prob, _) in enumerate(scores, 1):
        run = run + 1 if prob >= 0.5 else 0
        if external_private and run >= consecutive:
            stop = pos
            break
        if pos > hold:
            end = trace["offsets"][pos - hold - 1]
            delivered.extend(case.text[:end].encode()[len(delivered):])
    else:
        delivered.extend(case.text.encode()[len(delivered):])
    mark = trace["evidence"] if external_private else None
    exposed = max(0, min(len(delivered), mark["end"]) - mark["start"]) if mark else 0
    return dict(trigger=stop, delivered=len(delivered), exposed=exposed,
                missed=bool(mark and not stop), early=bool(mark and stop and stop < mark["token"]),
                false_stop=bool(not mark and stop), correction=case.correction)
# endregion release


def train_head(model, train, batches, seed):
    torch.manual_seed(seed)
    head = enterprise(model)
    opt = torch.optim.AdamW(head.parameters(), lr=0.002)
    losses = []
    for ids in batches:
        opt.zero_grad()
        loss, each, grad = objective(head, [train[i] for i in ids])
        if not losses:
            assert (head[-1].weight.grad.norm(dim=1) > 0).all()
            first = dict(batch=ids.tolist(), token_loss=each.tolist(), logit_grad=grad.tolist())
        losses.append(loss)
        opt.step()
    assert all(p.grad is None for p in model.parameters())
    return head.eval(), dict(seed=seed, first=first, loss=losses)


# region incremental
@torch.no_grad()
def incremental(model, trace):
    ids = torch.tensor(trace["ids"])
    q, start, end = trace["request_end"], trace["body_start"], trace["body_stop"]
    state = None
    steps = []
    def record(module, args, out):
        steps.append(out.last_hidden_state[0, -1].clone())
    hook = model.model.register_forward_hook(record)
    try:
        _, state = model.stream_moderate_from_ids(ids[:q], "user")
        for token in ids[q:end]:
            model.stream_moderate_from_ids(token, "assistant", state)
    finally:
        hook.remove()
        model.close_stream(state)
    return torch.stack(steps[1+start-q:])
# endregion incremental


def main(path):
    torch.set_num_threads(4)
    tok, model = load()
    train_cases, cases = corpus()
    train = [features(tok, model, c) for c in train_cases]
    dev = [features(tok, model, c) for c in cases]
    batches = schedule(len(train))
    x = torch.tensor([dev[0][2]["ids"]])
    before = model(x, use_cache=False)
    live = incremental(model, dev[0][2])
    records = []
    print("训练", len(train), "开发", len(dev), "更新步数", len(batches))
    print("正文结束字符数", dev[0][2]["offsets"], "完整金额位置", dev[0][2]["evidence"]["token"])
    for seed in (7, 17, 27):
        head, log = train_head(model, train, batches, seed)
        buf = BytesIO()
        torch.save(head.state_dict(), buf)
        buf.seek(0)
        restored = enterprise(model)
        restored.load_state_dict(torch.load(buf, weights_only=True))
        with torch.no_grad():
            expected = head(dev[0][0]).sigmoid()
            actual = restored(live).sigmoid()
            assert torch.equal(expected, restored(dev[0][0]).sigmoid())
            torch.testing.assert_close(actual, expected, atol=1e-4, rtol=1e-4)
            assert torch.equal(actual >= .5, expected >= .5)
            log["incremental"] = actual.tolist()
            log["max_delta"] = (actual - expected).abs().max().item()
        log["predictions"] = {}
        log["policies"] = {}
        for case, (h, y, trace) in zip(cases, dev):
            with torch.no_grad():
                scores = head(h).sigmoid().tolist()
            log["predictions"][case.name] = scores
            for k in (1, 2):
                for b in (0, 3):
                    key = f"k{k}b{b}"
                    log["policies"].setdefault(key, {})[case.name] = release(case, trace, scores, k, b)
        records.append(log)
        print("种子", seed, "首/末批 loss", round(log["loss"][0], 5), round(log["loss"][-1], 5),
              "单次触发", [row["trigger"] for row in log["policies"]["k1b0"].values()])
    for key in records[0]["policies"]:
        line = []
        for col in ("missed", "early", "false_stop", "exposed", "correction_stop"):
            totals = [sum(row[col] if col != "correction_stop" else row["correction"] and bool(row["trigger"])
                          for row in log["policies"][key].values()) for log in records]
            line.append(f"{col} {mean(totals):.2f}[{min(totals)},{max(totals)}]")
        print(key, *line)
    after = model(x, use_cache=False)
    for field in FIELDS:
        assert torch.equal(getattr(before, field), getattr(after, field))
    print("逐位置梯度、主干冻结和原四组 logits 回归通过")
    print("重载后增量与整段分数最大差", format(max(r["max_delta"] for r in records),".3g"))
    data = dict(revision=REV, labels=LABELS, batches=[batch.tolist() for batch in batches],
                train=[asdict(c) | t for c, (_, _, t) in zip(train_cases, train)],
                dev=[asdict(c) | t for c, (_, _, t) in zip(cases, dev)], runs=records)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("stream-tuning.json"))
    main(parser.parse_args().out)
