# %% [markdown]
# # 对比学习：什么应该靠近
# 固定正样本索引、视图与批次，比较温度和破坏任务语义的增强。
# 运行：python contrastive-learning.py
# 正文：https://lewislau86.github.io/representation-learning/contrastive-learning

# %% [markdown]
# ## 入门手算：四个视图的配对与损失
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(temperature):
    assert temperature>0
    z = torch.tensor([[1.,0.],[0.,1.],[1.,0.],[0.,1.]],dtype=torch.float64)
    scores = z @ z.T / temperature
    scores.fill_diagonal_(-torch.inf)  # 自身排除；其余候选仍包括正例。
    positive = torch.tensor([2,3,0,1])
    losses = torch.nn.functional.cross_entropy(scores,positive,reduction='none')
    return dict(positive_indices=positive.tolist(), first_row_probabilities=scores[0].softmax(0).tolist(),
                mean_loss=losses.mean().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改成 temperature=0.5；本例正例最相似，损失应减小。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_temperature = 1.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_temperature)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改成 temperature=0.5；本例正例最相似，损失应减小。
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
# region views
# 两个增强视图必须保留任务语义；destroy 分支故意违反这一假设。
def make_data(n, seed):
    g=torch.Generator().manual_seed(seed)
    x=torch.randn(n,8,generator=g)
    x[:,2:]*=3
    return x,x[:,0]>0


def view(x, noise, destroy=False):
    out=x.clone()
    # Shared first two coordinates define the assumed content.
    out[:,:2]+=.05*noise[:,:2]
    out[:,2:]=3*noise[:,2:]
    if destroy: out[:,0]=noise[:,0]
    return out


def ntxent(z1,z2,temperature):
    z=F.normalize(torch.cat((z1,z2)),dim=1)
    n=len(z1)
    logits=z@z.T/temperature
    logits=logits.masked_fill(torch.eye(2*n,dtype=torch.bool),float('-inf'))
    targets=(torch.arange(2*n)+n)%(2*n)
    return F.cross_entropy(logits,targets)

# Exact pair-index test: paired orthogonal vectors are much easier than a rolled pairing.
a=torch.eye(4)
assert ntxent(a,a,.1)<ntxent(a,a.roll(1,0),.1)
train,train_y=make_data(1024,910)
validation,validation_y=make_data(256,911)
test,test_y=make_data(512,912)
steps,batch_size=400,64
g=torch.Generator().manual_seed(920)
batches=torch.randint(len(train),(steps,batch_size),generator=g)
noise1=torch.randn(steps,batch_size,8,generator=g)
noise2=torch.randn(steps,batch_size,8,generator=g)
g=torch.Generator().manual_seed(921)
eval1=view(test,torch.randn(test.shape,generator=g))
eval2=view(test,torch.randn(test.shape,generator=g))
# endregion views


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
# 编码器 h 与投影 z 分别评价，避免把训练空间和交付表示混为一谈。
rows={}
for name,temperature,destroy in (('preserve_t0.1',.1,False),('preserve_t0.5',.5,False),('destroy_t0.1',.1,True)):
    rows[name]=[]
    for seed in SEEDS:
        torch.manual_seed(seed)
        encoder=nn.Sequential(nn.Linear(8,32),nn.ReLU(),nn.Linear(32,8))
        projector=nn.Sequential(nn.Linear(8,8),nn.ReLU(),nn.Linear(8,8))
        opt=torch.optim.Adam([*encoder.parameters(),*projector.parameters()],lr=.003)
        history=[]
        for step,idx in enumerate(batches):
            h1=encoder(view(train[idx],noise1[step],destroy))
            h2=encoder(view(train[idx],noise2[step],destroy))
            loss=ntxent(projector(h1),projector(h2),temperature)
            opt.zero_grad();loss.backward();opt.step()
            if (step+1)%100==0: history.append({'step':step+1,'train_loss':loss.item()})
        encoder.eval();projector.eval()
        with torch.no_grad():
            ztrain,ztest=encoder(train),encoder(test)
            p1,p2=F.normalize(projector(encoder(eval1)),dim=1),F.normalize(projector(encoder(eval2)),dim=1)
            row={'seed':seed,'probe':probe(ztrain[:256],train_y[:256],ztest,test_y),
                 'validation_probe':probe(ztrain[:256],train_y[:256],encoder(validation),validation_y),
                 'projector_probe':probe(projector(ztrain[:256]),train_y[:256],projector(ztest),test_y),
                 'positive_cosine':(p1*p2).sum(1).mean().item(),
                 'different_sample_cosine':(p1*p2.roll(1,0)).sum(1).mean().item(),
                 'history':history,'temperature':temperature,'destroy_signal':destroy}
        if seed == 11:
            if name == 'preserve_t0.1': visual_good = (ztrain.detach().clone(),ztest.detach().clone())
            if name == 'destroy_t0.1': visual_bad = (ztrain.detach().clone(),ztest.detach().clone())
        rows[name].append(row)
# endregion train

# %%
for name,rs in rows.items():
    print(f"{name}: encoder probe {summary([r['probe'] for r in rs])}; projector probe {summary([r['projector_probe'] for r in rs])}; positive cosine {summary([r['positive_cosine'] for r in rs])}")
print('Protocol: 1024 unlabeled / 256 validation / 512 test; 256 training probe labels; 400 updates; batch64; Adam0.003; 3 seeds')
result={'rows':rows,'protocol':{'data_seeds':[910,911,912],'batch_seed':920,'eval_seed':921,
        'steps':steps,'batch_size':batch_size,'parameters':sum(p.numel() for p in [*encoder.parameters(),*projector.parameters()])},
        'panels':[{'title':'Frozen encoder; 256 training labels','ylabel':'Held-out probe accuracy','labels':list(rows),
                   'groups':[[r['probe'] for r in rs] for rs in rows.values()]},
                  {'title':'Common content-preserving test views','ylabel':'Mean positive cosine','labels':list(rows),
                   'groups':[[r['positive_cosine'] for r in rs] for rs in rows.values()]}]}
result['reader_walkthrough'] = reader_example

result['views'] = [
    visual_projection(train,test,test_y,'Before: high-variance nuisance inputs'),
    visual_projection(visual_good[0],visual_good[1],test_y,'After: content-preserving contrastive training'),
    visual_projection(visual_bad[0],visual_bad[1],test_y,'After: signal-destroying contrastive training'),
    dict(title='Same sample: two augmented input views',xlabel='channel',ylabel='input value',traces=[
        dict(name='original',x=list(range(8)),y=test[0].tolist()),
        dict(name='view 1',x=list(range(8)),y=eval1[0].tolist()),
        dict(name='view 2',x=list(range(8)),y=eval2[0].tolist())])]

# %%
# region evidence
# 保存同一运行的数值证据，正文输出、notebook 与配图由构建器逐项核对。
assert all(torch.isfinite(torch.tensor(v)).all() for p in result["panels"]
           for v in p.get("groups", []) + [t["y"] for t in p.get("traces", [])])
output_dir = os.environ.get("REPRESENTATION_OUTPUT_DIR")
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / "contrastive-learning.json").write_text(json.dumps(result, indent=2) + "\n")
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
SLUG='contrastive-learning'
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
