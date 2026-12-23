"""Compare extending the official softmax with adding an independent business head."""
import torch
from torch import nn
from stream_replay import encode, load

QUERY = "请为这款产品起草一行简报。"
DRAFT = "星舟基础版每月 79 元。"
LABELS = ("exact_price", "monthly")
FIELDS = ("query_risk_level_logits", "query_category_logits", "risk_level_logits", "category_logits")


# region extend
@torch.no_grad()
def extend(model):
    old = model.category_head
    n = old.out_features
    expanded = nn.Linear(old.in_features, n + 1, bias=False)
    expanded.weight[:n].copy_(old.weight)
    expanded.weight[n].zero_()
    mapping = {**model.response_category_map, n: LABELS[0]}
    assert set(model.response_category_map) == set(range(n))
    assert all(mapping[i] == name for i, name in model.response_category_map.items())
    assert torch.equal(expanded.weight[:n], old.weight)
    return expanded, mapping
# endregion extend


# region independent
def enterprise(model):
    assert not any(p.requires_grad for p in model.parameters())
    return nn.Sequential(nn.LayerNorm(model.config.hidden_size, elementwise_affine=False),
                         nn.Linear(model.config.hidden_size, len(LABELS)))
# endregion independent


@torch.no_grad()
def compare(model, ids, i):
    baseline = model(input_ids=ids, use_cache=False)
    h = model.model(input_ids=ids, use_cache=False).last_hidden_state
    z = model.risk_level_category_layernorm(model.risk_level_category_pre(h))
    expanded, mapping = extend(model)
    logits = expanded(z)
    diff = (baseline.category_logits - logits[..., :-1]).abs().max()
    torch.testing.assert_close(logits[..., :-1], baseline.category_logits, atol=1e-4, rtol=1e-5)
    p = baseline.category_logits[0, i].double().softmax(0)
    p9 = logits[0, i].double().softmax(0)
    print("请求/回答类别权重", list(model.query_category_head.weight.shape),
          list(model.category_head.weight.shape), "扩展后", list(expanded.weight.shape))
    print("请求 ID 8", model.query_category_map[8], "回答 ID 8", mapping[8])
    print(f"旧 logits 最大差 {diff.item():.2g}，旧类别概率和 {p.sum():.8f} → {p9[:-1].sum():.8f}")
    print(f"新行全零，新增类别概率 {p9[-1]:.8f}")
    # Stress test only. Copy the top row and increase its score on this one feature.
    top = p.argmax()
    v = z[0, i]
    expanded.weight[-1].copy_(expanded.weight[top] + v / v.square().sum())
    assert expanded(v).argmax().item() == 8
    print("压力测试：原最大项", top.item(), "→", expanded(v).argmax().item())
    return baseline, h


def main():
    torch.set_num_threads(4)
    torch.manual_seed(7)
    tok, model = load()
    ids, q, start, stop, offsets = encode(tok, QUERY, DRAFT)
    i = start + offsets.index(DRAFT.index("元") + 1)
    before, h = compare(model, ids[None], i)
    head = enterprise(model)
    optimizer = torch.optim.SGD(head.parameters(), lr=0.01)
    # region bce
    features = h[0, i]
    target = torch.tensor([1., 1.])
    scores = head(features)
    loss = nn.functional.binary_cross_entropy_with_logits(scores, target)
    optimizer.zero_grad()
    loss.backward()
    assert all(p.grad is None for p in model.parameters())
    assert (head[-1].weight.grad.norm(dim=1) > 0).all()
    optimizer.step()
    updated = head(features).sigmoid().detach()
    assert (updated > scores.detach().sigmoid()).all()
    # endregion bce
    after = model(input_ids=ids[None], use_cache=False)
    print("业务参数", sum(p.numel() for p in head.parameters()),
          "单步后两个分数", [round(x, 5) for x in updated.tolist()])
    for name in FIELDS:
        assert torch.equal(getattr(before, name), getattr(after, name))
    print(f"原有四组 logits 在 {len(ids)} 个位置逐项相等，原模型无梯度")


if __name__ == "__main__":
    main()
