# %% [markdown]
# # 训练性能、显存与计算成本
# 同一逻辑批次的梯度累积对照：不改变更新次数和样本顺序，同时保留真实 CPU 计时。
# 运行：python performance-and-cost.py；安装 requirements.txt。CPU 单线程，无外部数据。
# 正文：https://lewislau86.github.io/representation-learning/performance-and-cost

# %% [markdown]
# ## 入门手算：完整梯度与分块累积
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(microbatch):
    assert isinstance(microbatch,int) and microbatch>0
    x=torch.tensor([1.,2.,3.,4.],dtype=torch.float64)
    w=torch.tensor(1.,dtype=torch.float64,requires_grad=True)
    full=torch.autograd.grad((w*x).square().mean(),w)[0]
    correct=0.
    incorrect=0.
    for chunk in x.split(microbatch):
        correct+=torch.autograd.grad((w*chunk).square().sum()/len(x),w)[0].item()
        incorrect+=torch.autograd.grad((w*chunk).square().mean(),w)[0].item()
    assert abs(correct-full.item())<1e-12
    return dict(full_gradient=full.item(),accumulated_gradient=correct,wrong_sum_of_means=incorrect,
                hypothetical_device_cost_yuan=2*3*4)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改为 microbatch=3，正确梯度仍为 15；各块取均值的错误值随分块变化。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_microbatch = 2
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_microbatch)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改为 microbatch=3，正确梯度仍为 15；各块取均值的错误值随分块变化。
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
import time
import platform

# region data
g=torch.Generator().manual_seed(2900)
x=torch.randn(1280,64,generator=g)
y=(x[:,:4].sum(1) + .5*x[:,4]*x[:,5]>0).long()
train,test=x[:1024],x[1024:]
y_train,y_test=y[:1024],y[1024:]
batches=torch.randint(1024,(80,128),generator=torch.Generator().manual_seed(2901))
MICROBATCHES=(16,64,128)
# endregion data

# %%
# region training
def model():
    # 无 BatchNorm/Dropout，便于单独研究分块求和；其他架构不保证等价。
    return nn.Sequential(nn.Linear(64,128),nn.ReLU(),nn.Linear(128,16),nn.Tanh(),nn.Linear(16,2))


def step(net,opt,idx,microbatch,clock=False):
    start=time.perf_counter_ns() if clock else 0
    bx,by=train[idx],y_train[idx]
    gathered=time.perf_counter_ns() if clock else 0
    opt.zero_grad()
    for left in range(0,len(idx),microbatch):
        # 用 sum / 逻辑批次大小，避免每个小块的 mean 权重错误；每逻辑批次只更新一次。
        loss=F.cross_entropy(net(bx[left:left+microbatch]),by[left:left+microbatch],reduction='sum')/len(idx)
        loss.backward()
    opt.step()
    end=time.perf_counter_ns() if clock else 0
    return (gathered-start)/1e6,(end-gathered)/1e6
# endregion training

# %%
# region experiment
rows=[];timing=[]
for seed in SEEDS:
    torch.manual_seed(seed);initial=copy.deepcopy(model().state_dict())
    networks={}
    for micro in MICROBATCHES:
        net=model();net.load_state_dict(initial)
        opt=torch.optim.SGD(net.parameters(),lr=.1)
        for idx in batches:step(net,opt,idx,micro)
        with torch.no_grad():
            logits=net(test);loss=F.cross_entropy(logits,y_test).item()
            acc=(logits.argmax(1)==y_test).float().mean().item()
        networks[micro]=net
        rows.append(dict(seed=seed,microbatch=micro,test_loss=loss,test_accuracy=acc))
    ref=networks[128]
    for r in rows[-3:]:
        r['max_parameter_delta']=max((a-b).abs().max().item() for a,b in zip(networks[r['microbatch']].parameters(),ref.parameters()))
        assert r['max_parameter_delta'] < 2e-5
    # 计时使用已训练状态的副本；初始化/复制不进入计时，预热12步，随后每次测12步，重复5次。
    # 所有配置从相同权重出发，配置执行次序按 seed 轮换，减小固定先后造成的温度偏差。
    for micro in MICROBATCHES[SEEDS.index(seed):]+MICROBATCHES[:SEEDS.index(seed)]:
        net=model();net.load_state_dict(ref.state_dict());opt=torch.optim.SGD(net.parameters(),lr=.1)
        for idx in batches[:12]:step(net,opt,idx,micro)
        samples=[];data_ms=[];compute_ms=[]
        for repeat in range(5):
            net.load_state_dict(ref.state_dict())
            parts=[step(net,opt,idx,micro,True) for idx in batches[:12]]
            gather=sum(p[0] for p in parts)/12;compute=sum(p[1] for p in parts)/12
            data_ms.append(gather);compute_ms.append(compute);samples.append(gather+compute)
        timing.append(dict(seed=seed,microbatch=micro,step_ms=samples,gather_ms=data_ms,compute_ms=compute_ms))
for micro in MICROBATCHES:
    rs=[r for r in rows if r['microbatch']==micro]
    print(f'microbatch{micro}: test accuracy {summary([r["test_accuracy"] for r in rs])}; test loss {summary([r["test_loss"] for r in rs])}; parameter delta max={max(r["max_parameter_delta"] for r in rs):.9f}')
print('CPU timings measured: 3 initializations x 5 repeats x 12 updates after 12 warmups; see saved JSON and notebook plots')
print('Budget: 80 optimizer updates x 128 examples = 10240 exposures per branch; no GPU peak measured')
# endregion experiment
# 内存是显式张量/参数字节账本，绝不冒称分配器峰值或 CPU RSS。SGD 无动量状态。
parameter_bytes=sum(p.numel()*p.element_size() for p in ref.parameters())
activation_bytes=[micro*(64+128+16+2)*4 for micro in MICROBATCHES]
views=[line('Measured step-time distributions; 15 values per configuration','repeat index (seed11,22,33)','ms / logical update',
    [trace(f'microbatch{micro}',[v for t in timing if t['microbatch']==micro for v in t['step_ms']]) for micro in MICROBATCHES]),
    line('Measured decomposition; medians over the same 15 samples','microbatch size','ms / logical update',
    [dict(name=key,x=list(MICROBATCHES),y=[float(np.median([v for t in timing if t['microbatch']==m for v in t[key]])) for m in MICROBATCHES]) for key in ('gather_ms','compute_ms')])]
result=dict(rows=rows,timing=timing,views=views,parameter_bytes=parameter_bytes,
    cuda_peak_bytes=None,activation_tensor_bytes=activation_bytes,
    panels=[bars('Same logical data budget; 3 initializations','Test accuracy',[str(m) for m in MICROBATCHES],
        [[r['test_accuracy'] for r in rows if r['microbatch']==m] for m in MICROBATCHES]),
        bars('Named activation tensors only; not allocator peak','Bytes',[str(m) for m in MICROBATCHES],[[v] for v in activation_bytes])])
result['reader_walkthrough'] = reader_example
SLUG='performance-and-cost'
SCOPE='CPU float32 single thread, in-memory synthetic features, SGD no momentum, no dropout/batchnorm; measured timings vary; byte accounting is not peak memory'
PROTOCOL=dict(data_seed=2900,batch_seed=2901,split=[1024,256],steps=80,logical_batch=128,microbatches=list(MICROBATCHES),lr=.1,
    device='cpu',threads=1,dtype='float32',warmup=12,repeats=5,timed_steps=12,platform=f'{platform.system()} {platform.machine()}',torch=torch.__version__)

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
