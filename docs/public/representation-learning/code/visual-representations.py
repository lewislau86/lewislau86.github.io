# %% [markdown]
# # 视觉表征：从像素到语义
# 使用公开 digits 8×8 图像，从零训练小 CNN；比较像素与冻结编码器，而非下载预训练视觉模型。
# 运行：python visual-representations.py；先安装 requirements-modalities.txt。
# 正文：https://lewislau86.github.io/representation-learning/visual-representations

# %% [markdown]
# ## 入门手算：一个卷积格子的加权和
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(kernel_sign):
    patch=torch.tensor([[1.,2.],[3.,4.]])
    kernel=kernel_sign*torch.tensor([[1.,0.],[0.,-1.]])
    result=torch.nn.functional.conv2d(patch[None,None],kernel[None,None])
    return dict(patch=patch.tolist(),kernel=kernel.tolist(),single_output=result.item(),flattened_width=12*4*4)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 kernel_sign 改为 -1，卷积输出由 -3 变为 3。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_kernel_sign = 1.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_kernel_sign)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 kernel_sign 改为 -1，卷积输出由 -3 变为 3。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import copy
import hashlib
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


def summary(values):
    return f"{np.mean(values):.6f} [{min(values):.6f}, {max(values):.6f}]"


def standardize(train, *others):
    # 仅由训练样本拟合统计量，测试集绝不参与归一化。
    mean, scale = train.mean(0), train.std(0).clamp_min(.01)
    return [(x - mean) / scale for x in (train, *others)]


def plan(n, steps, seed):
    # 批次随机源独立于模型初始化；各分支按相同样本顺序训练。
    return torch.randint(n, (steps, 64), generator=torch.Generator().manual_seed(seed))
# %% [markdown]
# ### 工具函数：`ridge_predict`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def ridge_predict(train, target, test, classification=True):
    """冻结特征的同一岭读出；超参数固定，不用测试指标挑选。"""
    x, xt = standardize(train, test)
    x = torch.cat([x, torch.ones(len(x), 1)], 1)
    xt = torch.cat([xt, torch.ones(len(xt), 1)], 1)
    y = F.one_hot(target, int(target.max()) + 1).float() if classification else target
    penalty = .1 * torch.eye(x.shape[1])
    penalty[-1, -1] = 0
    weights = torch.linalg.solve(x.T @ x + penalty, x.T @ y)
    prediction = xt @ weights
    return prediction.argmax(1) if classification else prediction
# %% [markdown]
# ### 工具函数：`accuracy`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def accuracy(prediction, target):
    return (prediction == target).float().mean().item()
# %% [markdown]
# ### 工具函数：`project_train`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def project_train(train, test):
    """PCA 的轴只在训练特征上拟合；不把二维图当作高维距离的完整证据。"""
    mean = train.mean(0)
    _, _, v = torch.linalg.svd(train - mean, full_matrices=False)
    # 固定每根轴的符号，便于复核同一环境下的 JSON 和图片。
    axes = v[:2].T
    signs = torch.sign(axes[axes.abs().argmax(0), torch.arange(2)])
    return ((test - mean) @ (axes * signs)).tolist()
# %% [markdown]
# ### 工具函数：`scatter_view`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def scatter_view(train, test, labels, title, limit=240):
    # 均匀取完整留出集，避免按类别排列的前240条只展示部分标签。
    selected = torch.linspace(0,len(test)-1,min(limit,len(test))).long()
    return dict(kind='scatter', title=title, points=project_train(train, test[selected]),
                labels=labels[selected].tolist(), xlabel='PC 1 (train fitted)', ylabel='PC 2 (train fitted)')
# %% [markdown]
# ### 工具函数：`train_classifier`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def train_classifier(encoder, x, y, batches, seed, classes):
    # 编码器和头一起用训练标签拟合；随后冻结编码器，重新拟合统一的岭读出。
    torch.manual_seed(seed)
    net = encoder()
    with torch.no_grad(): width = net(x[:1]).shape[1]
    head = nn.Linear(width, classes)
    optimizer = torch.optim.Adam(list(net.parameters()) + list(head.parameters()), lr=.003)
    for idx in batches:
        loss = F.cross_entropy(head(net(x[idx])), y[idx])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return net.eval(), head.eval()

# %% [markdown]
# ## 数据与留出边界
# 每类固定打乱，100 张训练、30 张验证，其余测试；同一图片只进入一个集合。
# 此随机图片留出没有书写者 ID，不能被解释为跨书写者或真实照片泛化。

# %%
# region data
from sklearn.datasets import load_digits

data = load_digits()
images = torch.tensor(data.images, dtype=torch.float32)[:,None] / 16
labels = torch.tensor(data.target, dtype=torch.long)
g = torch.Generator().manual_seed(2200)
split = [[], [], []]
for k in range(10):
    ids = torch.where(labels == k)[0]
    ids = ids[torch.randperm(len(ids), generator=g)]
    for bucket, selected in zip(split, (ids[:100], ids[100:130], ids[130:])):
        bucket.extend(selected.tolist())
train_ids, val_ids, test_ids = [torch.tensor(v) for v in split]
assert not (set(split[0]) & set(split[2])) and len(set(sum(split, []))) == len(images)
x, xv, xt = [images[v] for v in (train_ids, val_ids, test_ids)]
y, yv, yt = [labels[v] for v in (train_ids, val_ids, test_ids)]
digest = hashlib.sha256(data.images.tobytes() + data.target.tobytes()).hexdigest()
# endregion data

# %%
# region model
class SmallVisionEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.local = nn.Sequential(nn.Conv2d(1,8,3,padding=1), nn.ReLU(), nn.MaxPool2d(2),
                                   nn.Conv2d(8,12,3,padding=1), nn.ReLU())
        self.readout = nn.Sequential(nn.Flatten(), nn.Linear(12*4*4,16), nn.ReLU())

    def forward(self, image):
        # [B,1,8,8] -> [B,12,4,4] 局部图 -> [B,16] 整图向量。
        return self.readout(self.local(image))
# endregion model

# %%
# region experiment
batches = plan(len(x), 350, 2201)
rows = {k: [] for k in ('mean_pixel','flat_pixels','learned_16')}
for seed in SEEDS:
    net, head = train_classifier(SmallVisionEncoder, x, y, batches, seed, 10)
    with torch.no_grad(): z, zv, zt = [net(a) for a in (x,xv,xt)]
    features = dict(mean_pixel=(x.mean((2,3)),xv.mean((2,3)),xt.mean((2,3))),
                    flat_pixels=(x.flatten(1),xv.flatten(1),xt.flatten(1)), learned_16=(z,zv,zt))
    for kind, (a,b,c) in features.items():
        # 检索库只放训练图片，查询只放测试图片；排除检索自己。
        an, cn = standardize(a,c)
        nearest = torch.cdist(cn,an).argmin(1)
        rows[kind].append(dict(seed=seed, test_accuracy=accuracy(ridge_predict(a,y,c),yt),
            validation_accuracy=accuracy(ridge_predict(a,y,b),yv), retrieval_top1=accuracy(y[nearest],yt)))
    if seed == 11:
        exemplar = dict(train=z, test=zt, local=net.local(xt[:1]).detach().mean(1)[0],
                        channels=net.local(xt[:1]).detach()[0,:2])
parameters = sum(p.numel() for p in net.parameters()) + sum(p.numel() for p in head.parameters())
print(f'Digits split: train={len(x)}, validation={len(xv)}, test={len(xt)}; CNN+head parameters={parameters}')
for name, rs in rows.items():
    print(f"{name}: test probe {summary([r['test_accuracy'] for r in rs])}; retrieval top1 {summary([r['retrieval_top1'] for r in rs])}")
print('Protocol: 350 updates, batch64, Adam0.003, 3 initializations; supervised encoder; raw baselines deterministic')
# endregion experiment
views = [dict(kind='heatmap', title=f'Before: first held-out image, label {int(yt[0])}', z=xt[0,0].tolist(), image=True, xlabel='pixel x',ylabel='pixel y'),
         dict(kind='heatmap', title='After: mean CNN activation, same image', z=exemplar['local'].tolist(), image=True,xlabel='local x',ylabel='local y'),
         scatter_view(x.flatten(1),xt.flatten(1),yt,'Before: pixel PCA; held-out images'),
         scatter_view(exemplar['train'],exemplar['test'],yt,'After: frozen CNN PCA; same images')]
# 相同图片、相同模型的两个真实通道，共享色阶以比较响应强度。
for channel in range(2):
    views.append(dict(kind='heatmap', title=f'Channel {channel}: same held-out image',
        z=exemplar['channels'][channel].tolist(), image=True, xlabel='local x', ylabel='local y',
        vmin=float(exemplar['channels'].min()), vmax=float(exemplar['channels'].max())))
for letter, view in zip('ABCDEF', views):
    view['title'] = f"{letter}. {view['title']}"
result = dict(rows=rows,views=views,data_sha256=digest,split=split,parameters=parameters,
              panels=[dict(title='Frozen ridge readout; held-out image split',ylabel='Test accuracy',labels=list(rows),groups=[[r['test_accuracy'] for r in rs] for rs in rows.values()]),
                      dict(title='Training-image gallery; held-out queries',ylabel='Top-1 label match',labels=list(rows),groups=[[r['retrieval_top1'] for r in rs] for rs in rows.values()])])
result['reader_walkthrough'] = reader_example
SLUG='visual-representations'
SCOPE='Public 8x8 digits; supervised small CNN from scratch, not pretrained features or natural-image/patch benchmark'
PROTOCOL=dict(data_seed=2200,batch_seed=2201,steps=350,batch_size=64,split='100/30/remainder per class; image-level, no writer IDs')

# %%
# region evidence
# stdout、静态图、notebook 交互图均使用这份结果；记录完整三种子而非只画最好的一次。
result['scope'] = SCOPE
result['seeds'] = list(SEEDS)
result['protocol'] = PROTOCOL
for panel in result['panels']:
    assert all(np.isfinite(v).all() for v in panel.get('groups', []))
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / (SLUG + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# ## 读图练习
# 先看原始数据中哪些变化被保留，再看特征空间和留出指标。二维 PCA 只展示部分方差；
# 不同表征的轴分别拟合，坐标与距离不可直接跨图比较。图中单次示例固定为种子 11，
# 定量对照报告三个初始化的均值及最小到最大范围；误差线不是置信区间。

# %%
# region plotting
# 命令行运行只保存数值；在 notebook 内增加交互图，不改变训练随机数和输出记录。
if 'ipykernel' in sys.modules:
    for key, suffix in (('views', 'before-after'), ('panels', 'experiment')):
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
