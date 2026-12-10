# %% [markdown]
# # 自编码器与重构表征
# 三维输入中，高方差干扰和低方差信号竞争瓶颈容量。
# 运行：python autoencoders.py
# 正文：https://lewislau86.github.io/representation-learning/autoencoders

# %% [markdown]
# ## 入门手算：固定瓶颈保留了什么
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(values):
    x = torch.tensor(values)
    code = x.mean()
    reconstruction = code.expand_as(x)
    return dict(input=x.tolist(), code=code.item(), reconstruction=reconstruction.tolist(),
                mse=(reconstruction-x).square().mean().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：交换两数，编码仍为 3；判断顺序所需的信息已丢失。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_values = (2.,4.)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_values)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 交换两数，编码仍为 3；判断顺序所需的信息已丢失。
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
import plotly.graph_objects as go
from plotly.subplots import make_subplots

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

# region data
# 固定训练、验证和测试数据，比较瓶颈维数时复用同一批次。
def make_data(n, seed):
    generator = torch.Generator().manual_seed(seed)
    latent = torch.randn(n, 3, generator=generator)
    x = latent * torch.tensor([4., 0.5, 0.1])
    y = (latent[:, 1] > 0).double()
    return x, y


x_train, y_train = make_data(1024, 300)
x_val, y_val = make_data(512, 301)
x_test, y_test = make_data(1024, 302)
# 只中心化，不做逐维标准化：保留输入尺度对重构目标的影响
center = x_train.mean(0)
x_train, x_val, x_test = (x - center for x in (x_train, x_val, x_test))
batch_plan = torch.randint(1024, (800, 128),
                           generator=torch.Generator().manual_seed(400))
# endregion data

# %%
# region model
# 编码器把输入压到 latent_dim，解码器尝试恢复输入；读出另行训练。
class Autoencoder(nn.Module):
    def __init__(self, latent_dim):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(3, 16), nn.ReLU(), nn.Linear(16, latent_dim))
        self.decoder = nn.Sequential(nn.Linear(latent_dim, 16), nn.ReLU(), nn.Linear(16, 3))

    def forward(self, x):
        return self.decoder(self.encoder(x))
# endregion model

# %%
# region train
# 重构优化只看训练输入；验证曲线和测试读出分开记录。
def train(latent_dim, seed):
    torch.manual_seed(seed)
    model = Autoencoder(latent_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    history = []
    for step, indices in enumerate(batch_plan, 1):
        reconstruction = model(x_train[indices])
        loss = nn.functional.mse_loss(reconstruction, x_train[indices])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % 100 == 0:
            with torch.no_grad():
                history.append({"step": step,
                                "train_mse": nn.functional.mse_loss(model(x_train), x_train).item(),
                                "validation_mse": nn.functional.mse_loss(model(x_val), x_val).item()})
    model.eval()
    return model, history
# endregion train

# %% [markdown]
# ## 1. 先完成无标签训练，再冻结编码器拟合线性探针
# 训练使用原始尺度的逐元素 MSE。标签只用于训练后的探针。
# k=1 和 k=2 用相同宽度、步数与 batch，但参数量随瓶颈维度变化。

# %%
# region probe
# 编码器冻结后，探针只在训练表征上拟合，避免测试标签参与训练。
def probe_accuracy(train_z, train_y, test_z, test_y):
    train_z, test_z = train_z.double(), test_z.double()
    mean, std = train_z.mean(0), train_z.std(0, unbiased=False).clamp_min(1e-8)
    a = torch.cat(((train_z - mean) / std, torch.ones(len(train_z), 1)), dim=1)
    b = torch.cat(((test_z - mean) / std, torch.ones(len(test_z), 1)), dim=1)
    penalty = torch.eye(a.shape[1], dtype=a.dtype) * 1e-3
    penalty[-1, -1] = 0
    weight = torch.linalg.solve(a.T @ a + penalty, a.T @ (2 * train_y - 1))
    return ((b @ weight > 0) == test_y.bool()).double().mean().item()
# endregion probe

# %%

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

rows = {}
for k in (1, 2):
    records = []
    for seed in (11, 22, 33):
        model, history = train(k, seed)
        with torch.no_grad():
            before = {name: p.detach().clone() for name, p in model.encoder.named_parameters()}
            # 推断时禁用梯度，编码器不参加探针拟合
            train_z, test_z = model.encoder(x_train), model.encoder(x_test)
            accuracy = probe_accuracy(train_z, y_train, test_z, y_test)
            per_coordinate = (model(x_test) - x_test).square().mean(0)
            row = {"seed": seed, "test_mse": per_coordinate.mean().item(),
                   "test_accuracy": accuracy, "per_coordinate_mse": per_coordinate.tolist(),
                   "parameters": sum(p.numel() for p in model.parameters()), "history": history}
            for name, p in model.encoder.named_parameters():
                torch.testing.assert_close(p, before[name], rtol=0, atol=0)
            assert torch.isfinite(per_coordinate).all()
        if k == 2 and seed == 11:
            example_train, example_test = train_z.detach().clone(), test_z.detach().clone()
            reconstruction = model(x_test).detach().clone()
        records.append(row)
    rows[f"ae{k}"] = records

# PCA 用同一份中心化训练集拟合，同样接受独立测试和同一种线性探针
_, _, vh = torch.linalg.svd(x_train.double(), full_matrices=False)
pca = {}
for k in (1, 2):
    train_z, test_z = x_train.double() @ vh[:k].T, x_test.double() @ vh[:k].T
    pca[f"pca{k}"] = {"test_mse": (test_z @ vh[:k] - x_test).square().mean().item(),
                       "test_accuracy": probe_accuracy(train_z, y_train, test_z, y_test)}
for kind, records in rows.items():
    mse = [r["test_mse"] for r in records]
    acc = [r["test_accuracy"] * 100 for r in records]
    print(f"{kind} test MSE: {sum(mse)/3:.6f} [{min(mse):.6f}, {max(mse):.6f}]; "
          f"probe accuracy: {sum(acc)/3:.2f}% [{min(acc):.2f}, {max(acc):.2f}]; "
          f"parameters={records[0]['parameters']}")
for kind, row in pca.items():
    print(f"{kind} test MSE: {row['test_mse']:.6f}; probe accuracy: {100*row['test_accuracy']:.2f}%")
print("Protocol: fixed data; 3 initialization seeds; 800 updates; batch=128; labels only for probes.")
print("Frozen encoder unchanged by probe fitting: verified")
results = {"rows": rows, "pca": pca,
           "protocol": {"initialization_seeds": [11, 22, 33], "data_seeds": [300, 301, 302],
                        "updates": 800, "batch_size": 128, "learning_rate": 0.01,
                        "input_scales": [4., 0.5, 0.1], "train_mean": center.tolist()}}
results['reader_walkthrough'] = reader_example

results['views'] = [
    visual_projection(x_train,x_test,y_test,'Before: raw coordinates; held-out samples'),
    visual_projection(example_train,example_test,y_test,'After: AE bottleneck k=2, seed11'),
    dict(title='Before/after: input coordinate 1',xlabel='held-out row (first 80)',ylabel='coordinate value',traces=[
        dict(name='original',x=list(range(80)),y=x_test[:80,1].tolist()),
        dict(name='reconstructed',x=list(range(80)),y=reconstruction[:80,1].tolist())]),
    dict(title='Before/after: small task coordinate 2',xlabel='held-out row (first 80)',ylabel='coordinate value',traces=[
        dict(name='original',x=list(range(80)),y=x_test[:80,2].tolist()),
        dict(name='reconstructed',x=list(range(80)),y=reconstruction[:80,2].tolist())])]
result = results

# %%
figure = go.Figure()
for kind, records in rows.items():
    for row in records:
        figure.add_trace(go.Scatter(x=[h["step"] for h in row["history"]],
                                   y=[h["validation_mse"] for h in row["history"]],
                                   mode="lines", name=f"{kind}, seed={row['seed']}"))
figure.update_layout(title="Validation reconstruction MSE", template="plotly_white",
                     xaxis_title="updates", yaxis_title="elementwise MSE")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "autoencoders.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 若把每维输入都除以训练集标准差，重构目标会如何变化？
# 参考答案：相当于改变原始坐标的误差权重；小幅度信号不再因单位较小而被轻视。
# 练习先在训练/验证阶段声明新方案，保持测试隔离，分别报告逐维重构和探针准确率。

# %% [markdown]
# ## 表征前后对照
# 使用实际留出样本；二维投影坐标分别拟合，不能跨图直接比较距离。
# 单次示例固定为初始化11，模型效果以三种子指标为准。

# %%
SLUG='autoencoders'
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
