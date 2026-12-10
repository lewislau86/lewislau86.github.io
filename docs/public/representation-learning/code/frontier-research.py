# %% [markdown]
# # 前沿研究：把开放问题变成可检验的诊断
# 三个受控机制：坍塌/白化、跨表示对齐与置换、可读出信息与实际干预。不是六篇前沿论文的完整复现。
# 运行：python frontier-research.py；安装 requirements.txt。CPU 单线程，无外部数据。
# 正文：https://lewislau86.github.io/representation-learning/frontier-research

# %% [markdown]
# ## 入门手算：坐标旋转后关系可以相同
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(angle_degrees):
    import math
    angle=math.radians(angle_degrees)
    points=torch.tensor([[1.,0.],[0.,1.],[1.,1.]],dtype=torch.float64)
    rotation=torch.tensor([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]],dtype=points.dtype)
    transformed=points@rotation
    gram_before=points@points.T
    gram_after=transformed@transformed.T
    torch.testing.assert_close(gram_before,gram_after)
    return dict(rotated_points=transformed.tolist(),max_gram_difference=(gram_before-gram_after).abs().max().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把角度改为 45，Gram 矩阵仍应在浮点容差内相同。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_angle_degrees = 90.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_angle_degrees)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把角度改为 45，Gram 矩阵仍应在浮点容差内相同。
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
# region geometry
def covariance(z):
    z=z-z.mean(0)
    return z.T@z/(len(z)-1)


def effective_rank(z):
    # 用协方差特征值的熵有效秩；零矩阵约定返回0。
    eig=torch.linalg.eigvalsh(covariance(z)).clamp_min(0)
    if eig.sum()<1e-10:return 0.
    p=eig/eig.sum();p=p[p>1e-10]
    return torch.exp(-(p*p.log()).sum()).item()


def probe(train,y,test):
    a=torch.cat([train,torch.ones(len(train),1)],1)
    b=torch.cat([test,torch.ones(len(test),1)],1)
    weights=torch.linalg.solve(a.T@a+.01*torch.eye(a.shape[1]),a.T@y.float())
    return (b@weights>0).long()


def linear_cka(a,b):
    a=a-a.mean(0);b=b-b.mean(0)
    return ((a.T@b).square().sum()/((a.T@a).norm()*(b.T@b).norm()).clamp_min(1e-12)).item()


def neighbors(a,k=5):
    a=F.normalize(a,dim=1);s=a@a.T;s.fill_diagonal_(-float('inf'))
    return s.topk(k,dim=1).indices
# %% [markdown]
# ### 工具函数：`neighbor_overlap`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def neighbor_overlap(a,b):
    na,nb=neighbors(a),neighbors(b)
    return (na[:,:,None]==nb[:,None,:]).any(2).float().mean().item()
# endregion geometry

# %%
# region experiment
rows=[];permutations=[]
for seed in SEEDS:
    g=torch.Generator().manual_seed(seed)
    z=torch.randn(768,4,generator=g)
    z[:,0]*=4;z[:,1]*=.2
    train,test=z[:512],z[512:]
    y=(z[:,0]*.2+z[:,1]*2>0).long()
    mean=train.mean(0);eig,axes=torch.linalg.eigh(covariance(train))
    whiten=axes@torch.diag(eig.clamp_min(1e-6).rsqrt())@axes.T
    white_train=(train-mean)@whiten;white_test=(test-mean)@whiten
    collapsed=torch.zeros_like(z)
    # 无关噪声可以满秩，却不提供目标信息。并非所有非坍塌表征都有用。
    noise=torch.randn(z.shape,generator=g)
    scores=[]
    for a,b in ((collapsed[:512],collapsed[512:]),(noise[:512],noise[512:]),(train,test),(white_train,white_test)):
        scores.append((probe(a,2*y[:512]-1,b)==y[512:]).float().mean().item())
    # 同一留出样本的正交旋转：坐标改变，内积及局部邻居保持。
    q,_=torch.linalg.qr(torch.randn(4,4,generator=g))
    a=white_test;b=a@q
    cka=linear_cka(a,b);overlap=neighbor_overlap(a,b)
    null=[];local_null=[]
    for _ in range(32):
        shuffled=b[torch.randperm(len(b),generator=g)]
        null.append(linear_cka(a,shuffled));local_null.append(neighbor_overlap(a,shuffled))
    permutations.append(dict(seed=seed,cka=null,neighbor_overlap=local_null))
    # 高维独立噪声也可有较高有偏 CKA：增加维度但不改变样本数，展示校准必要性。
    independent_a=torch.randn(64,512,generator=g);independent_b=torch.randn(64,512,generator=g)
    wide=linear_cka(independent_a,independent_b)
    wide_null=[linear_cka(independent_a,independent_b[torch.randperm(64,generator=g)]) for _ in range(32)]
    # 已知小电路：两个隐藏通道都携带相同概念，但输出只读取通道0。
    # 通道1的探针完美，消融它却不改变输出；这给“可读出=被使用”一个反例。
    hidden=torch.stack([a[:,0],a[:,0],a[:,1]],1)
    target=(hidden[:,0]>0).long();weight=torch.tensor([1.,0.,0.])
    base=(hidden@weight>0).long()
    ablated_unused=hidden.clone();ablated_unused[:,1]=0
    ablated_used=hidden.clone();ablated_used[:,0]=0
    donor=torch.arange(len(hidden)-1,-1,-1)
    patched=hidden.clone();patched[:,0]=hidden[donor,0]
    concept_probe=(hidden[:,1]>0).long()
    r=dict(seed=seed,probe_accuracy=scores,
        ranks=[effective_rank(t) for t in (collapsed[:512],noise[:512],train,white_train)],
        cka=cka,neighbor_overlap=overlap,null_cka_mean=float(np.mean(null)),null_neighbor_mean=float(np.mean(local_null)),
        independent_wide_cka=wide,independent_wide_null_mean=float(np.mean(wide_null)),
        unused_probe_accuracy=(concept_probe==target).float().mean().item(),
        unused_ablation_flip=(base!=(ablated_unused@weight>0).long()).float().mean().item(),
        used_ablation_flip=(base!=(ablated_used@weight>0).long()).float().mean().item(),
        donor_patch_agreement=(((patched@weight)>0).long()==target[donor]).float().mean().item())
    assert r['unused_probe_accuracy']==1 and r['unused_ablation_flip']==0 and r['donor_patch_agreement']==1
    rows.append(r)
    if seed==11:example=(train,test,white_train,white_test)
    print(f'seed{seed}: rank collapse/noise/raw/white={r["ranks"]}; test probes='+','.join(f'{s:.6f}' for s in scores))
    print(f'  CKA aligned/null={cka:.6f}/{r["null_cka_mean"]:.6f}; neighbor aligned/null={overlap:.6f}/{r["null_neighbor_mean"]:.6f}; independent512 CKA/null={wide:.6f}/{r["independent_wide_null_mean"]:.6f}')
    print(f'  Unused feature probe={r["unused_probe_accuracy"]:.6f}, ablation flip={r["unused_ablation_flip"]:.6f}; used ablation flip={r["used_ablation_flip"]:.6f}, donor patch agreement={r["donor_patch_agreement"]:.6f}')
print('Diagnostics only: whitening is not SIGReg; biased linear CKA/simple permutations are not the 2026 paper method; constructed circuit is not LLM circuit tracing')
# endregion experiment
a,b,c,d=example
labels=((b[:,0]*.2+b[:,1]*2)>0).long().tolist()
views=[dict(kind='scatter',title='Before: anisotropic latent coordinates, seed11',points=b[:,:2].tolist(),labels=labels,xlabel='coordinate 0',ylabel='coordinate 1'),
       dict(kind='scatter',title='After: train-fitted whitening, same samples',points=d[:,:2].tolist(),labels=labels,xlabel='whitened coordinate 0',ylabel='whitened coordinate 1'),
       heat('Before: training covariance',covariance(a)),heat('After: training whitened covariance',covariance(c))]
result=dict(rows=rows,permutations=permutations,views=views,
    panels=[bars('Geometry and useful information differ','Held-out probe accuracy',['collapse','noise','raw','white'],[[r['probe_accuracy'][i] for r in rows] for i in range(4)]),
        bars('Same samples vs shuffled sample correspondence','Linear CKA',['aligned','permuted','indep512','indep512 perm'],
            [[r[k] for r in rows] for k in ('cka','null_cka_mean','independent_wide_cka','independent_wide_null_mean')]),
        bars('Known circuit: readout does not establish use','Fraction',['unused probe','unused flip','used flip','donor agreement'],
            [[r[k] for r in rows] for k in ('unused_probe_accuracy','unused_ablation_flip','used_ablation_flip','donor_patch_agreement')]),
        bars('Training covariance spectrum; dimension4','Entropy effective rank',['collapse','noise','raw','white'],
            [[r['ranks'][i] for r in rows] for i in range(4)])])
result['reader_walkthrough'] = reader_example
SLUG='frontier-research'
SCOPE='Three-seed synthetic analytic mechanisms; whitening and ridge are deterministic fits; constructed known circuit; no frontier-paper training/checkpoint, LLM causal circuit, or causal-factor identification reproduced'
PROTOCOL=dict(split=[512,256],seeds_role='data and diagnostic random draws; no iterative training comparison',permutations=32,neighbors=5,cka='biased centered linear CKA',wide_case=[64,512])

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
