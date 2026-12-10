# %% [markdown]
# # 去噪与鲁棒表征
# 改变训练扰动，再分别检查重构与冻结探针。
# 运行：python denoising-representations.py
# 正文：https://lewislau86.github.io/representation-learning/denoising-representations

# %% [markdown]
# ## 入门手算：两种真值下的平均恢复
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(possible_truth):
    truth = torch.tensor(possible_truth,dtype=torch.float64)
    mean = truth.mean()
    return dict(truth=truth.tolist(), mean=mean.item(),
                mse_predict_first=(truth-truth[0]).square().mean().item(),
                mse_predict_mean=(truth-mean).square().mean().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改成 (0.,3.)，均值不变但无法恢复的不确定性增大。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_possible_truth = (1.,2.)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_possible_truth)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改成 (0.,3.)，均值不变但无法恢复的不确定性增大。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import json
import os
from pathlib import Path
import sys

import numpy as np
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
# region data
# 干净信号、观测噪声与训练扰动分开生成；去噪的目标是干净输入。
def make_data(n, seed):
    g = torch.Generator().manual_seed(seed)
    state = torch.randn(n, 2, generator=g)
    clean = state.repeat(1, 2) / 2**.5
    return clean, state[:, 0] > 0

train, train_y = make_data(1024, 610)
validation, _ = make_data(256, 611)
test, test_y = make_data(512, 612)
g = torch.Generator().manual_seed(620)
steps, batch_size = 400, 128
batches = torch.randint(len(train), (steps, batch_size), generator=g)
noise_plan = torch.randn(steps, batch_size, 4, generator=g)
eval_g = torch.Generator().manual_seed(621)
# Identical held-out corruptions for all methods and all initializations.
gaussian = test + .5 * torch.randn(test.shape, generator=eval_g)
# A shared perturbation follows the true signal plane; it cannot be removed by projection.
shift = .5 * torch.randn(len(test), 2, generator=eval_g)
aligned = test + shift.repeat(1, 2) / 2**.5
# endregion data


# %%
# region visual_helpers
# PCA 只拟合训练特征；图使用固定种子11、相同顺序的留出样本，不据图挑选模型。
def visual_projection(train_values, test_values, labels, title, limit=240):
    selected = torch.linspace(0,len(test_values)-1,min(limit,len(test_values))).long()
    train_values, test_values = train_values.float(), test_values[selected].float()
    center = train_values.mean(0)
    _, _, v = torch.linalg.svd(train_values-center,full_matrices=False)
    axes = v[:2].T
    signs = torch.sign(axes[axes.abs().argmax(0),torch.arange(2)])
    points = ((test_values-center) @ (axes*signs)).tolist()
    return dict(kind='scatter',title=title,points=points,labels=labels[selected].long().tolist(),
                xlabel='PC 1 (train fitted)',ylabel='PC 2 (train fitted)')
# endregion visual_helpers

# %%
# region train
# 同一批次和预生成噪声用于各组，防止随机数消耗改变对照条件。
rows = {name: [] for name in ("clean", "noise0.5", "noise1.0")}
for name, sigma in (("clean", 0.), ("noise0.5", .5), ("noise1.0", 1.)):
    for seed in SEEDS:
        torch.manual_seed(seed)
        encoder = nn.Linear(4, 4, bias=False)
        decoder = nn.Linear(4, 4, bias=False)
        optimizer = torch.optim.Adam([*encoder.parameters(), *decoder.parameters()], lr=.02)
        history = []
        for step, indices in enumerate(batches):
            clean = train[indices]
            corrupted = clean + sigma * noise_plan[step]
            loss = F.mse_loss(decoder(encoder(corrupted)), clean)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            if (step + 1) % 100 == 0:
                with torch.no_grad():
                    history.append({"step": step + 1, "clean_validation_mse":
                        F.mse_loss(decoder(encoder(validation)), validation).item()})
        encoder.eval(); decoder.eval()
        with torch.no_grad():
            weights = {k: v.clone() for k, v in encoder.state_dict().items()}
            metrics = {f"{kind}_mse": F.mse_loss(decoder(encoder(x)), test).item()
                       for kind, x in (("clean", test), ("gaussian", gaussian), ("aligned", aligned))}
            metrics.update({f"{kind}_probe": probe(encoder(train), train_y, encoder(x), test_y)
                            for kind, x in (("clean", test), ("gaussian", gaussian), ("aligned", aligned))})
        assert all(torch.equal(v, weights[k]) for k,v in encoder.state_dict().items())
        if name == 'noise0.5' and seed == 11:
            with torch.no_grad():
                visual_train = encoder(train).detach().clone()
                visual_test = encoder(gaussian).detach().clone()
                visual_restored = decoder(encoder(gaussian)).detach().clone()
        rows[name].append({"seed": seed, **metrics, "history": history})
# endregion train

# %%
for name, records in rows.items():
    print(f"{name}: gaussian MSE {summary([r['gaussian_mse'] for r in records])}; aligned MSE {summary([r['aligned_mse'] for r in records])}; gaussian probe {summary([r['gaussian_probe'] for r in records])}")
print("Protocol: fixed splits 1024/256/512; 400 updates; batch128; Adam0.02; 3 initialization seeds; final checkpoint")
result = {"rows": rows, "protocol": {"data_seeds": [610,611,612], "batch_seed":620,
    "eval_seed":621, "steps":steps, "batch_size":batch_size, "parameters":32}, "panels": [
    {"title":"Held-out denoising: mean / range", "ylabel":"Elementwise MSE", "labels":list(rows),
     "groups":[[r['gaussian_mse'] for r in records] for records in rows.values()]},
    {"title":"Same corruption, different question", "ylabel":"Frozen probe accuracy", "labels":list(rows),
     "groups":[[r['gaussian_probe'] for r in records] for records in rows.values()]}]}
result['reader_walkthrough'] = reader_example

result['views'] = [
    dict(title='Before: noisy vs clean target, coordinate0',xlabel='held-out row (first 80)',ylabel='coordinate value',traces=[
        dict(name='clean target',x=list(range(80)),y=test[:80,0].tolist()),dict(name='noisy input',x=list(range(80)),y=gaussian[:80,0].tolist())]),
    dict(title='After: restored vs same clean target, seed11',xlabel='held-out row (first 80)',ylabel='coordinate value',traces=[
        dict(name='clean target',x=list(range(80)),y=test[:80,0].tolist()),dict(name='restored',x=list(range(80)),y=visual_restored[:80,0].tolist())]),
    visual_projection(train,gaussian,test_y,'Before: noisy observation PCA'),
    visual_projection(visual_train,visual_test,test_y,'After: denoising-encoder PCA')]

# %%
# region evidence
# 保存同一运行的数值证据，正文输出、notebook 与配图由构建器逐项核对。
assert all(torch.isfinite(torch.tensor(v)).all() for p in result["panels"]
           for v in p.get("groups", []) + [t["y"] for t in p.get("traces", [])])
output_dir = os.environ.get("REPRESENTATION_OUTPUT_DIR")
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / "denoising-representations.json").write_text(json.dumps(result, indent=2) + "\n")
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

# %% [markdown]
# ## 表征前后对照
# 使用实际留出样本；二维投影坐标分别拟合，不能跨图直接比较距离。
# 单次示例固定为初始化11，模型效果以三种子指标为准。

# %%
SLUG='denoising-representations'
# %%
# region plotting
# 命令行运行只保存数值；在 notebook 内增加交互图，不改变训练随机数和输出记录。
if 'ipykernel' in sys.modules:
    for key, suffix in (('views', 'before-after'),):
        panels = result[key]
        columns = min(2, len(panels))
        rows_count = (len(panels) + columns - 1) // columns
        fig = make_subplots(rows=rows_count, cols=columns,
                            subplot_titles=[p['title'] for p in panels])
        for j, p in enumerate(panels):
            r, c = j // columns + 1, j % columns + 1
            if p.get('kind') == 'heatmap':
                subplot = fig.get_subplot(r,c)
                xd,yd = subplot.xaxis.domain,subplot.yaxis.domain
                fig.add_trace(go.Heatmap(z=p['z'], x=p.get('x'), y=p.get('y'),
                    colorscale='Viridis', showscale=True, zmin=p.get('vmin'), zmax=p.get('vmax'),
                    colorbar=dict(x=xd[1]+.01,y=(yd[0]+yd[1])/2,len=yd[1]-yd[0],
                                  thickness=10,tickfont=dict(size=9))), row=r, col=c)
                if p.get('image'): fig.update_yaxes(autorange='reversed', row=r, col=c)
            elif p.get('kind') == 'scatter':
                xy, labels = np.array(p['points']), np.array(p['labels'])
                for edge in p.get('edges', []):
                    v = xy[edge]
                    fig.add_trace(go.Scatter(x=v[:,0], y=v[:,1], mode='lines',
                        line=dict(color='#cbd5e1', width=1), showlegend=False), row=r,col=c)
                for label in sorted(set(labels.tolist())):
                    pts = xy[labels == label]
                    fig.add_trace(go.Scatter(x=pts[:,0], y=pts[:,1], mode='markers',
                        marker=dict(size=6, color=['#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd','#8c564b','#e377c2','#7f7f7f','#bcbd22','#17becf'][int(label)%10]), name=f'class {label}',
                        showlegend=j == next(k for k,q in enumerate(panels) if q.get('kind') == 'scatter')), row=r,col=c)
            elif 'groups' in p:
                means = [float(np.mean(v)) for v in p['groups']]
                fig.add_trace(go.Bar(x=p['labels'], y=means, showlegend=False,
                    error_y=dict(type='data', symmetric=False,
                        array=[max(v)-m for v,m in zip(p['groups'],means)],
                        arrayminus=[m-min(v) for v,m in zip(p['groups'],means)])), row=r,col=c)
            else:
                for t in p['traces']:
                    fig.add_trace(go.Scatter(x=t['x'], y=t['y'], name=t['name'],
                        mode='lines', showlegend=True), row=r,col=c)
            fig.update_xaxes(title_text=p.get('xlabel',''), row=r,col=c)
            fig.update_yaxes(title_text=p.get('ylabel',''), row=r,col=c)
        # 预览生成器据此对应静态图，避免多张交互图都指向同一张指标图。
        fig.update_layout(template='plotly_white', height=360*rows_count, width=1100,
                          meta=dict(artifact=SLUG + '-' + suffix + '.svg'))
        fig.show(renderer='plotly_mimetype')
# endregion plotting
