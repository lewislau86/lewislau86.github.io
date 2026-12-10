# %% [markdown]
# # 可复现的表征学习实验
# 用实际磁盘检查点比较连续训练、完整恢复与不完整恢复，保存实际数据/配置/参数摘要。
# 运行：python reproducible-experiments.py；安装 requirements.txt。CPU 单线程，无外部数据。
# 正文：https://lewislau86.github.io/representation-learning/reproducible-experiments

# %% [markdown]
# ## 入门手算：保存序列位置与内容指纹
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(config_value):
    import hashlib
    generator=torch.Generator().manual_seed(7)  # 独立源，不消耗完整实验的 RNG。
    first=torch.rand(2,generator=generator)
    saved=generator.get_state()
    expected=torch.rand(1,generator=generator)
    generator.set_state(saved)
    replayed=torch.rand(1,generator=generator)
    assert torch.equal(expected,replayed)
    content=json.dumps(dict(value=config_value),sort_keys=True).encode()
    return dict(first=first.tolist(),next_value=expected.item(),replayed=replayed.item(),
                sha256=hashlib.sha256(content).hexdigest())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 config_value 改为 2，摘要改变，随机状态恢复仍应相等。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_config_value = 1
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_config_value)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 config_value 改为 2，摘要改变，随机状态恢复仍应相等。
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
import tempfile

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
import plotly.graph_objects as go
from plotly.subplots import make_subplots

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS = (11, 22, 33)


def digest(tensors):
    """摘要含 dtype、shape 和连续字节，防止只比较种子而忽略实际输入。"""
    h = hashlib.sha256()
    for t in tensors:
        h.update(str((str(t.dtype), list(t.shape))).encode())
        h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def summary(values):
    return f'{np.mean(values):.6f} [{min(values):.6f}, {max(values):.6f}]'
# %% [markdown]
# ### 工具函数：`bars`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def bars(title, ylabel, names, values):
    return dict(title=title, ylabel=ylabel, labels=names, groups=values)
# %% [markdown]
# ### 工具函数：`line`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def line(title, xlabel, ylabel, traces):
    return dict(title=title, xlabel=xlabel, ylabel=ylabel, traces=traces)
# %% [markdown]
# ### 工具函数：`trace`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def trace(name, y):
    return dict(name=name, x=list(range(len(y))), y=y)
# %% [markdown]
# ### 工具函数：`heat`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def heat(title, z):
    return dict(kind='heatmap', title=title, z=z.tolist(), xlabel='feature', ylabel='feature')

# %%
# region data
CONFIG = dict(train=768, test=256, width=12, steps=160, checkpoint=80, batch=64, lr=.003)
g = torch.Generator().manual_seed(2800)
x = torch.randn(1024, 12, generator=g) * torch.linspace(.3, 4, 12)
y = ((x[:,0] * x[:,1] + .3*x[:,2]) > 0).long()
raw_train, raw_test = x[:768], x[768:]
mean, scale = raw_train.mean(0), raw_train.std(0).clamp_min(.01)
train, test = (raw_train-mean)/scale, (raw_test-mean)/scale
y_train, y_test = y[:768], y[768:]
# 批次独立于初始化；恢复时使用全局步号索引，不能从第零批重新开始。
batches = torch.randint(768, (160,64), generator=torch.Generator().manual_seed(2801))
manifest = dict(config=CONFIG, data=digest([x,y]), batches=digest([batches]),
                preprocessing=digest([mean,scale]), schema='synthetic12-f32-v1')
manifest_id = hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
# endregion data

# %%
# region checkpoint
def model():
    return nn.Sequential(nn.Linear(12,24),nn.Tanh(),nn.Dropout(.2),nn.Linear(24,4),nn.Tanh(),nn.Linear(4,2))


def initialize(seed):
    torch.manual_seed(seed)
    net=model()
    return net,torch.optim.Adam(net.parameters(),lr=CONFIG['lr'])


def advance(net, optimizer, start, end):
    net.train(); losses=[]
    for step in range(start,end):
        idx=batches[step]
        loss=F.cross_entropy(net(train[idx]),y_train[idx])
        optimizer.zero_grad();loss.backward();optimizer.step()
        losses.append(loss.item())
    return losses


def restore(path, seed, complete=True):
    # 仅加载本脚本写出的可信检查点；weights_only 限定为张量和基础结构。
    saved=torch.load(path,weights_only=True)
    if saved['manifest_id'] != manifest_id:
        raise ValueError('data/config/plan mismatch')
    net,opt=initialize(seed)
    net.load_state_dict(saved['model'])
    if complete:
        opt.load_state_dict(saved['optimizer'])
        # 构造模型本身消耗 RNG，必须在构造和加载完成后恢复 Dropout 随机状态。
        torch.set_rng_state(saved['rng'])
    return net,opt,saved['step']
# endregion checkpoint

# %%
# region experiment
rows=[]
for seed in SEEDS:
    full,opt=initialize(seed)
    full_curve=advance(full,opt,0,160)
    half,opt=initialize(seed)
    first=advance(half,opt,0,80)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'checkpoint.pt'
        torch.save(dict(model=half.state_dict(),optimizer=opt.state_dict(),
                        rng=torch.get_rng_state(),step=80,manifest_id=manifest_id),path)
        resumed,rop,start=restore(path,seed)
        resumed_curve=first+advance(resumed,rop,start,160)
        partial,pop,start=restore(path,seed,complete=False)
        partial_curve=first+advance(partial,pop,start,160)
    equal=all(torch.equal(a,b) for a,b in zip(full.parameters(),resumed.parameters()))
    assert equal and full_curve == resumed_curve
    delta=max((a-b).abs().max().item() for a,b in zip(full.parameters(),partial.parameters()))
    assert delta > 0
    metrics=[]
    for net in (full,resumed,partial):
        net.eval()
        with torch.no_grad(): metrics.append((net(test).argmax(1)==y_test).float().mean().item())
    rows.append(dict(seed=seed,full_accuracy=metrics[0],resumed_accuracy=metrics[1],partial_accuracy=metrics[2],
                     full_resume_bitwise_equal=equal,partial_max_parameter_delta=delta,
                     final_model_digest=digest(list(full.parameters()))))
    if seed==11: curves=(full_curve,resumed_curve,partial_curve)
    print(f'seed {seed}: full/resume test accuracy {metrics[0]:.6f}/{metrics[1]:.6f}; bitwise equal={equal}; incomplete parameter delta={delta:.6f}')
# 真实篡改清单后，恢复入口必须拒绝；不能只打印一个模拟的 passed。
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'wrong.pt'
    torch.save(dict(manifest_id='changed-data'),path)
    try: restore(path,11)
    except ValueError: rejected=True
    else: rejected=False
assert rejected
print(f'Manifest {manifest_id}; modified manifest rejected={rejected}')
print('Same CPU/PyTorch only; bitwise replay is not cross-platform or statistical reproducibility')
# endregion experiment
views=[heat('Before: raw training covariance',torch.cov(raw_train.T)),
       heat('After: train-fitted standardization',torch.cov(train.T)),
       line('Seed11: uninterrupted and restored losses overlap','update index','training cross entropy',
            [trace('uninterrupted',curves[0]),trace('restored at update80',curves[1])]),
       line('Seed11: incomplete restore changes the loss trajectory','update index','training cross entropy',
            [trace('uninterrupted',curves[0]),trace('weights-only at update80',curves[2])])]
result=dict(rows=rows,manifest=manifest,manifest_id=manifest_id,modified_manifest_rejected=rejected,views=views,
    panels=[bars('Independent synthetic test: mean and range','Test accuracy',['full','restored','incomplete'],
        [[r[k+'_accuracy'] for r in rows] for k in ('full','resumed','partial')]),
        bars('Dropping optimizer/RNG changes parameters','Max absolute parameter delta',['complete','incomplete'],
             [[0. for r in rows],[r['partial_max_parameter_delta'] for r in rows]])])
result['reader_walkthrough'] = reader_example
SLUG='reproducible-experiments'
SCOPE='CPU single-thread replay, actual checkpoint round trip, synthetic task; incomplete branch jointly omits optimizer and RNG, not a separate ablation of each'
PROTOCOL=dict(config=CONFIG,data_seed=2800,batch_seed=2801,split=[768,256],device='cpu',threads=1)

# %%
# region evidence
result['scope'] = SCOPE
result['seeds'] = list(SEEDS)
result['protocol'] = PROTOCOL
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / (SLUG + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# ## 读图练习
# 先检查每张图的样本、轴、单位与对照条件；再联系实际指标解释。
# 误差线为三次实验的最小到最大范围，不是置信区间。性能耗时图使用实测重复，
# 每次重跑都可变化；内存账本与设备分配器峰值是不同口径。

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
