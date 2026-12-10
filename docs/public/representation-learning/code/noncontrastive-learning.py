# %% [markdown]
# # 非对比学习与表征坍塌
# 分开移除方差、协方差约束，同时测量绝对尺度、有效秩与标签读出。
# 运行：python noncontrastive-learning.py
# 正文：https://lewislau86.github.io/representation-learning/noncontrastive-learning

# %% [markdown]
# ## 入门手算：小尺度不等于没有差异
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(scale):
    x = torch.tensor([-scale,scale],dtype=torch.float64)
    normalized = (x-x.mean())/x.std(unbiased=False).clamp_min(1e-8)
    ranks=[]
    for spectrum in (torch.tensor([1.,0.]),torch.tensor([1.,1.])):
        p=spectrum[spectrum>0]/spectrum.sum()
        ranks.append((-(p*p.log()).sum()).exp().item())
    return dict(raw=x.tolist(), standardized=normalized.tolist(), effective_ranks=ranks)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 scale 改为 0，原有差异消失；比较标准化输出。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_scale = 0.001
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_scale)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 scale 改为 0，原有差异消失；比较标准化输出。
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
# region loss
# 一致性拉近配对向量，方差约束防止维度趋于常数，协方差约束减少冗余。
def statistics(z):
    centered=z-z.mean(0)
    covariance=centered.T@centered/(len(z)-1)
    std=(z.var(0,unbiased=True)+1e-4).sqrt()
    variance=F.relu(1-std).mean()
    off=covariance-torch.diag(torch.diag(covariance))
    decorrelation=off.square().sum()/z.shape[1]
    eigenvalues=torch.linalg.eigvalsh(covariance.double()).clamp_min(0)
    if eigenvalues.sum()<1e-12: rank=0.
    else:
        p=eigenvalues/eigenvalues.sum()
        rank=torch.exp(-(p*p.clamp_min(1e-20).log()).sum()).item()
    return variance,decorrelation,std.mean().item(),rank,eigenvalues.tolist()


def objective(a,b,var_weight,cov_weight):
    va,ca,*_=statistics(a)
    vb,cb,*_=statistics(b)
    return 25*F.mse_loss(a,b)+var_weight*(va+vb)/2+cov_weight*(ca+cb)

constant=torch.zeros(32,4)
duplicate=torch.linspace(-2,2,32)[:,None].repeat(1,4)
assert statistics(constant)[3]==0 and abs(statistics(duplicate)[3]-1)<1e-6
assert F.mse_loss(constant,constant)==0
# endregion loss

# %%
# region data
def make_data(n,seed):
    g=torch.Generator().manual_seed(seed)
    x=torch.randn(n,4,generator=g)
    return x,x[:,0]>0

train,train_y=make_data(1024,1010)
validation,_=make_data(256,1011)
test,test_y=make_data(512,1012)
steps,batch_size=500,128
g=torch.Generator().manual_seed(1020)
batches=torch.randint(len(train),(steps,batch_size),generator=g)
noise1=torch.randn(steps,batch_size,2,generator=g)
noise2=torch.randn(steps,batch_size,2,generator=g)
def view(x,noise):
    return torch.cat((x[:,:2],noise),1)
# endregion data

# %%
# region train
# 消融只改变损失权重，数据、增强和批次固定；几何指标与读出同时记录。
rows={}
for name,var_weight,cov_weight in (('invariance',0.,0.),('no_variance',0.,1.),('no_covariance',25.,0.),('full',25.,1.)):
    rows[name]=[]
    for seed in SEEDS:
        torch.manual_seed(seed)
        encoder=nn.Sequential(nn.Linear(4,32),nn.ReLU(),nn.Linear(32,4))
        opt=torch.optim.Adam(encoder.parameters(),lr=.003)
        history=[]
        for step,idx in enumerate(batches):
            a=encoder(view(train[idx],noise1[step]))
            b=encoder(view(train[idx],noise2[step]))
            loss=objective(a,b,var_weight,cov_weight)
            opt.zero_grad();loss.backward();opt.step()
            if (step+1)%100==0:
                with torch.no_grad():
                    _,_,std,rank,_=statistics(encoder(validation))
                history.append({'step':step+1,'validation_std':std,'validation_rank':rank})
        encoder.eval()
        with torch.no_grad():
            z=encoder(test)
            var,cov,std,rank,spectrum=statistics(z)
            rows[name].append({'seed':seed,'mean_std':std,'effective_rank':rank,'covariance_penalty':cov.item(),
                'probe':probe(encoder(train),train_y,z,test_y),'spectrum':spectrum,'history':history})
# endregion train

# %%
for name,rs in rows.items():
    print(f"{name}: mean std {summary([r['mean_std'] for r in rs])}; effective rank {summary([r['effective_rank'] for r in rs])}; probe {summary([r['probe'] for r in rs])}")
print('Constant output: zero invariance, rank0; duplicated output: rank1; checks passed')
print('Protocol: splits1024/256/512; 500 updates; batch128; Adam0.003; 3 seeds; shared encoder, no teacher/predictor/projector')
result={'rows':rows,'protocol':{'data_seeds':[1010,1011,1012],'batch_seed':1020,
        'steps':steps,'batch_size':batch_size,'parameters':sum(p.numel() for p in encoder.parameters())},
        'panels':[{'title':'Scale is separate from usefulness','ylabel':'Mean coordinate standard deviation','labels':list(rows),
                   'groups':[[r['mean_std'] for r in rs] for rs in rows.values()]},
                  {'title':'Covariance spectrum; 4 output coordinates','ylabel':'Entropy effective rank','labels':list(rows),
                   'groups':[[r['effective_rank'] for r in rs] for rs in rows.values()]},
                  {'title':'Train-standardized ridge readout','ylabel':'Held-out probe accuracy','labels':list(rows),
                   'groups':[[r['probe'] for r in rs] for rs in rows.values()]}]}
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
    (target / "noncontrastive-learning.json").write_text(json.dumps(result, indent=2) + "\n")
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
