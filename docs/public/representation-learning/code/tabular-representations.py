# %% [markdown]
# # 表格表征：从字段到特征空间
# 合成数值、类别、缺失与交互；用相同岭读出检验人工输入和监督学习后的向量。
# 运行：python tabular-representations.py；先安装 requirements-modalities.txt。
# 正文：https://lewislau86.github.io/representation-learning/tabular-representations

# %% [markdown]
# ## 入门手算：one-hot 乘权重等于查表
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(category):
    weights=torch.tensor([[1.,2.],[3.,4.],[5.,6.]])
    one_hot=torch.nn.functional.one_hot(torch.tensor(category),3).float()
    mapped=one_hot@weights
    assert torch.equal(mapped,weights[category])
    return dict(one_hot=one_hot.tolist(),vector=mapped.tolist(),input_widths=dict(ordinal=5,one_hot=9,learned=12))
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改为 category=2，结果应为 [5,6]。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_category = 1
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_category)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改为 category=2，结果应为 [5,6]。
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

# %%
# region data
def make_rows(n, seed, unseen=False):
    g = torch.Generator().manual_seed(seed)
    latent = torch.randn(n,2,generator=g)
    category = torch.randint(4,(n,),generator=g)
    if unseen: category[torch.rand(n,generator=g)<.15] = 4
    coefficients = torch.tensor([-1.2,-.4,.4,1.2,0.])
    score = 1.3*latent[:,0]*latent[:,1] + coefficients[category] + .25*torch.randn(n,generator=g)
    target = (score>0).long()
    numeric = latent * torch.tensor([1000.,.1]) + torch.tensor([5000.,0.])
    missing = torch.rand(n,2,generator=g)<.15
    numeric[missing] = float('nan')
    return numeric, category, missing.float(), target

train, validation, test = [make_rows(n,s,u) for n,s,u in ((800,2300,False),(200,2301,False),(400,2302,True))]
# 缺失填充值、数值尺度和类别词表都由训练范围决定；未知类别进入明确的最后一桶。
fill = torch.nanmean(train[0],dim=0)
assert torch.isfinite(fill).all()
raw_numeric = [torch.where(torch.isnan(d[0]),fill,d[0]) for d in (train,validation,test)]
numeric = standardize(*raw_numeric)
ordinal, onehot = [], []
for d, num in zip((train,validation,test),numeric):
    ordinal.append(torch.cat([num,d[2],d[1][:,None].float()/3],1))
    onehot.append(torch.cat([num,d[2],F.one_hot(d[1],5).float()],1))
y,yv,yt = [d[3] for d in (train,validation,test)]
assert torch.all(onehot[0][:,-1] == 0)  # 训练没有未知类别样本，不能宣称学会它的语义。
# endregion data

# %%
# region model
def encoder():
    # one-hot 乘第一层矩阵等价于类别查表；未知桶没有训练监督，不能凭 ID 获得语义。
    return nn.Sequential(nn.Linear(9,24),nn.ReLU(),nn.Linear(24,12),nn.ReLU())
# endregion model

# %%
# region experiment
rows = {k: [] for k in ('ordinal','one_hot','learned_12')}
batches = plan(800,300,2303)
for seed in SEEDS:
    net, head = train_classifier(encoder,onehot[0],y,batches,seed,2)
    with torch.no_grad(): learned = [net(a) for a in onehot]
    for kind, sets in (('ordinal',ordinal),('one_hot',onehot),('learned_12',learned)):
        prediction = ridge_predict(sets[0],y,sets[2])
        known = test[1]<4
        rows[kind].append(dict(seed=seed,test_accuracy=accuracy(prediction,yt),
            validation_accuracy=accuracy(ridge_predict(sets[0],y,sets[1]),yv),
            known_accuracy=accuracy(prediction[known],yt[known]),
            unknown_accuracy=accuracy(prediction[~known],yt[~known])))
    if seed == 11: example = learned
for name, rs in rows.items():
    print(f"{name}: test accuracy {summary([r['test_accuracy'] for r in rs])}; unknown bucket {summary([r['unknown_accuracy'] for r in rs])}")
print(f'Test known/unknown={int(known.sum())}/{int((~known).sum())}; missing entries={int(test[2].sum())}; train-only imputation={fill.tolist()}')
print('Protocol: independent synthetic rows 800/200/400; 300 updates, batch64, Adam0.003; 3 initializations; MLP adds nonlinear capacity')
# endregion experiment
bins = torch.linspace(-3,3,25)
hist = []
for k in range(2):
    counts = torch.histogram(numeric[2][:,k],bins=bins).hist
    hist.append(dict(name=f'numeric {k}',x=((bins[:-1]+bins[1:])/2).tolist(),y=counts.tolist()))
views=[dict(title='Before: imputed numeric values, different units',xlabel='test row (first 80)',ylabel='original units',traces=[dict(name=f'field {i}',x=list(range(80)),y=raw_numeric[2][:80,i].tolist()) for i in range(2)]),
       dict(title='After: train-standardized numeric distribution',xlabel='standard deviations',ylabel='test count',traces=hist),
       scatter_view(onehot[0],onehot[2],yt,'Before encoder: field features, held-out rows'),
       scatter_view(example[0],example[2],yt,'After encoder: learned features, same rows')]
result=dict(rows=rows,views=views,unknown_test_count=int((~known).sum()),fill=fill.tolist(),
    panels=[dict(title='Same ridge head; nonlinear encoder uses train labels',ylabel='Test accuracy',labels=list(rows),groups=[[r['test_accuracy'] for r in rs] for rs in rows.values()]),
            dict(title='Unknown category is a separate diagnostic',ylabel='Unknown-category accuracy',labels=list(rows),groups=[[r['unknown_accuracy'] for r in rs] for rs in rows.values()])])
result['reader_walkthrough'] = reader_example
SLUG='tabular-representations'
SCOPE='Independent synthetic rows with planted interaction and missingness; not an industrial tabular benchmark or comparison with boosted trees'
PROTOCOL=dict(data_seeds=[2300,2301,2302],batch_seed=2303,steps=300,batch_size=64,split=[800,200,400],train_only_imputation=True)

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
