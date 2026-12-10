# %% [markdown]
# # 掩码建模与上下文学习
# 重复观测组成的序列：随机遮挡与连续遮挡暴露不同的信息。
# 运行：python masked-modeling.py
# 正文：https://lewislau86.github.io/representation-learning/masked-modeling

# %% [markdown]
# ## 入门手算：只在隐藏位置计分
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(visible_prediction):
    truth = torch.tensor([2.,4.,6.,8.])
    hidden = torch.tensor([False,True,False,True])  # True=隐藏，与某些 API 的有效位约定不同。
    observed = truth.masked_fill(hidden,0.)
    prediction = torch.tensor([visible_prediction,3.,visible_prediction,10.])
    loss = (prediction[hidden]-truth[hidden]).square().mean()
    assert loss.item()==2.5
    return dict(input=observed.tolist(), hidden_mask=hidden.tolist(), masked_mse=loss.item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 visible_prediction 改为 -100，损失仍为 2.5。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_visible_prediction = 100.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_visible_prediction)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 visible_prediction 改为 -100，损失仍为 2.5。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import json
import os
from pathlib import Path
import sys

import torch
from torch import nn
import torch.nn.functional as F
import plotly.graph_objects as go
from plotly.subplots import make_subplots

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS = (11, 22, 33)

# %%
# region probe
# 冻结特征后拟合读出：训练集负责拟合，测试集只计分。
@torch.no_grad()
def probe(train_z, train_y, test_z, test_y):
    # Fit all preprocessing and the fixed-ridge readout on training labels only.
    mean = train_z.mean(0)
    scale = train_z.std(0).clamp_min(1e-4)
    def design(z):
        z = ((z - mean) / scale).double()
        return torch.cat((z, torch.ones(len(z), 1, dtype=z.dtype)), 1)
    a, b = design(train_z), design(test_z)
    penalty = torch.eye(a.shape[1], dtype=a.dtype) * 1e-3
    penalty[-1, -1] = 0
    w = torch.linalg.solve(a.T @ a + penalty, a.T @ (2 * train_y.double() - 1))
    return ((b @ w > 0) == test_y.bool()).double().mean().item()
# endregion probe


def summary(values):
    return f"{sum(values)/len(values):.6f} [{min(values):.6f}, {max(values):.6f}]"

# %%
# region masks
# hidden=True 表示需要隐藏并计入重构损失的位置；值和可见性一起送入模型。
def make_data(n, seed):
    g = torch.Generator().manual_seed(seed)
    latent = torch.randn(n, 3, generator=g)
    x = latent.repeat_interleave(4, dim=1) + .05 * torch.randn(n, 12, generator=g)
    return x, latent[:, 0] > 0


def random_mask(scores, count):
    return scores.argsort(-1).argsort(-1) < count


def block_mask(starts, count=6):
    positions = torch.arange(12)
    return (positions >= starts[..., None]) & (positions < starts[..., None] + count)


def model_input(x, hidden):
    return torch.cat((x.masked_fill(hidden, 0), hidden.float()), -1)


def masked_mse(prediction, target, hidden):
    return ((prediction - target).square() * hidden).sum() / hidden.sum()

train, train_y = make_data(1024, 710)
validation, _ = make_data(256, 711)
test, test_y = make_data(512, 712)
steps, batch_size = 500, 128
g = torch.Generator().manual_seed(720)
batches = torch.randint(len(train), (steps, batch_size), generator=g)
scores = torch.rand(steps, batch_size, 12, generator=g)
starts = torch.randint(7, (steps, batch_size), generator=g)
g = torch.Generator().manual_seed(721)
eval_masks = {"random":random_mask(torch.rand(len(test), 12, generator=g), 6),
              "block":block_mask(torch.randint(7, (len(test),), generator=g))}
# Hidden target values must not survive the input transform.
m = eval_masks['random']
assert torch.equal(model_input(test, m), model_input(test + m * 999, m))
assert torch.equal(masked_mse(test + (~m)*100, test, m), torch.tensor(0.))
# endregion masks

# %%
# region train
# 损失只覆盖隐藏位置；另外在统一遮挡条件和完整输入上分别评价。
rows = {}
for name, count in (("random25", 3), ("random50", 6), ("block50", 6), ("random75", 9)):
    rows[name] = []
    masks = block_mask(starts) if name == 'block50' else random_mask(scores, count)
    assert (masks.sum(-1) == count).all()
    for seed in SEEDS:
        torch.manual_seed(seed)
        encoder = nn.Sequential(nn.Linear(24,32), nn.ReLU(), nn.Linear(32,4))
        decoder = nn.Linear(4,12)
        opt = torch.optim.Adam([*encoder.parameters(), *decoder.parameters()], lr=.005)
        for step, idx in enumerate(batches):
            loss = masked_mse(decoder(encoder(model_input(train[idx], masks[step]))), train[idx], masks[step])
            opt.zero_grad(); loss.backward(); opt.step()
        encoder.eval(); decoder.eval()
        with torch.no_grad():
            train_z = encoder(model_input(train, torch.zeros_like(train, dtype=torch.bool)))
            metrics = {f"{kind}_mse":masked_mse(decoder(encoder(model_input(test, mask))), test, mask).item()
                       for kind,mask in eval_masks.items()}
            metrics['full_probe'] = probe(train_z, train_y,
                encoder(model_input(test, torch.zeros_like(test, dtype=torch.bool))), test_y)
            metrics['block_probe'] = probe(train_z, train_y, encoder(model_input(test, eval_masks['block'])), test_y)
        rows[name].append({"seed":seed, **metrics})
# endregion train

# %%
for name, records in rows.items():
    print(f"{name}: random50 masked MSE {summary([r['random_mse'] for r in records])}; block50 masked MSE {summary([r['block_mse'] for r in records])}; full-input probe {summary([r['full_probe'] for r in records])}")
# Validation is retained as an independent split, not used to choose a checkpoint or ratio.
print("Protocol: splits1024/256/512; 500 updates; batch128; Adam0.005; 3 initialization seeds; masked-only loss")
result = {"rows":rows, "protocol":{"data_seeds":[710,711,712],"batch_seed":720,"eval_seed":721,
    "steps":steps,"batch_size":batch_size,"parameters":sum(p.numel() for p in [*encoder.parameters(),*decoder.parameters()])},
    "zero_predictor":{kind:masked_mse(torch.zeros_like(test),test,mask).item() for kind,mask in eval_masks.items()},
    "panels":[{"title":"Common random50 evaluation masks","ylabel":"Masked-only test MSE","labels":list(rows),
               "groups":[[r['random_mse'] for r in rs] for rs in rows.values()]},
              {"title":"Common block50 evaluation masks","ylabel":"Masked-only test MSE","labels":list(rows),
               "groups":[[r['block_mse'] for r in rs] for rs in rows.values()]}]}
result['reader_walkthrough'] = reader_example

# %%
# region evidence
# 保存同一运行的数值证据，正文输出、notebook 与配图由构建器逐项核对。
assert all(torch.isfinite(torch.tensor(v)).all() for p in result["panels"]
           for v in p.get("groups", []) + [t["y"] for t in p.get("traces", [])])
output_dir = os.environ.get("REPRESENTATION_OUTPUT_DIR")
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / "masked-modeling.json").write_text(json.dumps(result, indent=2) + "\n")
# endregion evidence

# %%
if "ipykernel" in sys.modules:
    panels = result["panels"]
    fig = make_subplots(rows=1, cols=len(panels), subplot_titles=[p["title"] for p in panels])
    for i, panel in enumerate(panels, 1):
        if "groups" in panel:
            means = [sum(v)/len(v) for v in panel["groups"]]
            fig.add_trace(go.Bar(x=panel["labels"], y=means,
                error_y=dict(type="data", symmetric=False,
                    array=[max(v)-m for v,m in zip(panel["groups"],means)],
                    arrayminus=[m-min(v) for v,m in zip(panel["groups"],means)]),
                showlegend=False), row=1, col=i)
        else:
            for trace in panel["traces"]:
                fig.add_trace(go.Scatter(x=trace["x"], y=trace["y"], name=trace["name"],
                    mode="lines+markers"), row=1, col=i)
        fig.update_yaxes(title_text=panel["ylabel"], type=panel.get("yscale", "linear"), row=1, col=i)
        fig.update_xaxes(title_text=panel.get("xlabel", ""), row=1, col=i)
    fig.update_layout(template="plotly_white", height=420, width=1000)
    fig.show(renderer="plotly_mimetype")
