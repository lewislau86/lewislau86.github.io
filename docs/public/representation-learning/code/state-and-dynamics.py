# %% [markdown]
# # 状态与动态表征：表示变化的系统
# 在部分可观测振荡器中用历史预测未来；显式保留强线性历史基线与动力学改变的结果。
# 运行：python state-and-dynamics.py；先安装 requirements-modalities.txt。
# 正文：https://lewislau86.github.io/representation-learning/state-and-dynamics

# %% [markdown]
# ## 入门手算：相同观测的两种未来
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(theta):
    import math
    state=torch.tensor([[0.,1.],[0.,-1.]],dtype=torch.float64)
    matrix=.99*torch.tensor([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]],dtype=state.dtype)
    trajectory=[state[:,0].tolist()]
    for _ in range(4):
        state=state@matrix.T
        trajectory.append(state[:,0].tolist())
    return dict(observed_positions=trajectory[0],future_positions=trajectory[1:])
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：增大 theta，比较两条轨迹分开的程度；当前位置都为 0。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_theta = 0.18
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_theta)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 增大 theta，比较两条轨迹分开的程度；当前位置都为 0。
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
WINDOW=8
HORIZON=4

def trajectories(n,seed,angle=.18):
    g=torch.Generator().manual_seed(seed)
    state=torch.randn(n,2,generator=g)
    rotation=.99*torch.tensor([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]],dtype=torch.float32)
    states=[]
    for _ in range(72):
        states.append(state.clone())
        state=state @ rotation.T + .015*torch.randn(n,2,generator=g)
    truth=torch.stack(states,1)
    observed=truth[:,:,0]+.04*torch.randn(n,72,generator=g)
    return observed,truth


def windows(data):
    observed,truth=data
    inputs=[];targets=[];velocity=[]
    for t in range(WINDOW-1,72-HORIZON):
        inputs.append(observed[:,t-WINDOW+1:t+1])
        targets.append(truth[:,t+1:t+HORIZON+1,0])
        velocity.append(truth[:,t,1:2])
    # 先按轨迹分组切分，再抽窗；不会把同一轨迹重叠窗口放到测试集。
    return tuple(torch.cat(v,0) for v in (inputs,targets,velocity))

train_raw=trajectories(48,2700)
val_raw=trajectories(12,2701)
test_raw=trajectories(16,2702)
shift_raw=trajectories(16,2703,angle=.42)
sets=[windows(d) for d in (train_raw,val_raw,test_raw,shift_raw)]
inputs=standardize(*[d[0] for d in sets])
y=sets[0][1]
# endregion data

# %%
# region model
def encoder():
    return nn.Sequential(nn.Linear(WINDOW,24),nn.Tanh(),nn.Linear(24,3))
# endregion model

# %%
# region experiment
rows={k:[] for k in ('current_only','history_linear','learned_3')}
batches=plan(len(y),300,2704)
for seed in SEEDS:
    torch.manual_seed(seed)
    net=encoder();head=nn.Linear(3,HORIZON)
    optimizer=torch.optim.Adam(list(net.parameters())+list(head.parameters()),lr=.003)
    scale=y.std().clamp_min(.01)
    for idx in batches:
        loss=F.mse_loss(head(net(inputs[0][idx])),y[idx]/scale)
        optimizer.zero_grad();loss.backward();optimizer.step()
    with torch.no_grad(): learned=[net(a) for a in inputs]
    for name,features in (('current_only',[a[:,-1:] for a in inputs]),('history_linear',inputs),('learned_3',learned)):
        predictions=[ridge_predict(features[0],y,a,False) for a in features[1:]]
        recovered=ridge_predict(features[0],sets[0][2],features[2],False)
        rows[name].append(dict(seed=seed,validation_mse=F.mse_loss(predictions[0],sets[1][1]).item(),
            test_mse=F.mse_loss(predictions[1],sets[2][1]).item(),shift_mse=F.mse_loss(predictions[2],sets[3][1]).item(),
            hidden_state_mse=F.mse_loss(recovered,sets[2][2]).item()))
        if seed==11 and name=='learned_3':
            example=learned
            state_prediction=recovered
            future_prediction=predictions[1]
for name,rs in rows.items():
    print(f"{name}: test future MSE {summary([r['test_mse'] for r in rs])}; shifted dynamics MSE {summary([r['shift_mse'] for r in rs])}; hidden-state probe MSE {summary([r['hidden_state_mse'] for r in rs])}")
print(f'Trajectory split 48/12/16 +16 shift; windows={list(map(lambda d:len(d[0]),sets))}; input8 ->future4; train angle0.18, shift0.42')
print('Protocol: 300 updates, batch64, Adam0.003, 3 initializations; train-only normalization; simulator state used for diagnostic probe, never encoder input')
# endregion experiment
# 相图取首条测试轨迹的连续观测；不是按标签筛选的最好案例。
obs,truth=test_raw
coordinate=torch.arange(len(obs[0])).tolist()
# windows 按时刻优先、轨迹其次拼接，因此首轨迹需要每16行取一次。
views=[dict(title='Before: observed position; hidden state shown for diagnosis',xlabel='simulation step',ylabel='state / observation',traces=[dict(name='observed q',x=coordinate,y=obs[0].tolist()),dict(name='hidden v (not input)',x=coordinate,y=truth[0,:,1].tolist())]),
       dict(title='After history encoding: hidden-state diagnostic, seed11',xlabel='decision step',ylabel='hidden v',traces=[dict(name='true v',x=list(range(7,68)),y=sets[2][2][::16,0].tolist()),dict(name='frozen state probe',x=list(range(7,68)),y=state_prediction[::16,0].tolist())]),
       scatter_view(inputs[0],inputs[2],(sets[2][2][:,0]>0).long(),'Before: history PCA, color = hidden-state sign'),
       scatter_view(example[0],example[2],(sets[2][2][:,0]>0).long(),'After: learned-state PCA, same windows')]
# 同一当前位置、相反隐藏状态的两条真实递推结果，来自本章入门核对。
reader_paths = [reader_example['observed_positions']] + reader_example['future_positions']
views.append(dict(title='Warmup: same current q, different future q',
    xlabel='simulation step', ylabel='observed position q',
    traces=[dict(name=f'initial hidden v={v}', x=list(range(len(reader_paths))),
                 y=[pair[j] for pair in reader_paths]) for j,v in enumerate((1,-1))]))
result=dict(rows=rows,views=views,
    panels=[dict(title='Independent test trajectories; future4 target',ylabel='Future position MSE',labels=list(rows),groups=[[r['test_mse'] for r in rs] for rs in rows.values()]),
            dict(title='Frozen training model; changed rotation angle',ylabel='Shift future MSE',labels=list(rows),groups=[[r['shift_mse'] for r in rs] for rs in rows.values()])])
result['reader_walkthrough'] = reader_example
SLUG='state-and-dynamics'
SCOPE='Partially observed synthetic damped rotation; fixed history and horizon; not a learned physical world model or policy/control evaluation'
PROTOCOL=dict(data_seeds=[2700,2701,2702,2703],batch_seed=2704,steps=300,trajectory_split=[48,12,16,16],window=WINDOW,horizon=HORIZON)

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
