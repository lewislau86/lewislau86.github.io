# %% [markdown]
# # 展开优化与白盒 Transformer
# 稀疏编码展开、可学习展开和共享投影注意力的两组独立检查。
# 运行：python unrolled-white-box-models.py
# 正文：https://lewislau86.github.io/representation-learning/unrolled-white-box-models

# %% [markdown]
# ## 入门手算：一次软阈值更新
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(threshold):
    assert threshold>=0
    values=torch.tensor([-2.,-.2,.8],dtype=torch.float64)
    soft=lambda x:x.sign()*(x.abs()-threshold).clamp_min(0)
    x=torch.tensor(2.,dtype=torch.float64)
    z=torch.tensor(0.,dtype=torch.float64)
    next_z=soft(z-(z-x))
    return dict(thresholded=soft(values).tolist(), one_step=next_z.item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改为 threshold=1，较小坐标更容易归零。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_threshold = 0.5
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_threshold)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改为 threshold=1，较小坐标更容易归零。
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
# region ista
# 固定字典和步长的 ISTA 是参照；可学习展开把部分迭代参数改为可训练。
g=torch.Generator().manual_seed(1210)
dictionary=F.normalize(torch.randn(8,12,generator=g),dim=0)
L=torch.linalg.matrix_norm(dictionary,ord=2).square().item()
eta,lam=1/L,.1

def make_data(n,seed):
    g=torch.Generator().manual_seed(seed)
    indices=torch.rand(n,12,generator=g).argsort(1)[:,:2]
    z=torch.zeros(n,12).scatter(1,indices,torch.randn(n,2,generator=g))
    return z@dictionary.T+.05*torch.randn(n,8,generator=g),z


def energy(z,x):
    return (.5*(z@dictionary.T-x).square().sum(1)+lam*z.abs().sum(1)).mean()


def soft_threshold(z,threshold):
    return z.sign()*F.relu(z.abs()-threshold)


def ista(x,depth,trace=False):
    z=torch.zeros(len(x),12)
    values=[energy(z,x).item()]
    for _ in range(depth):
        z=soft_threshold(z-eta*(z@dictionary.T-x)@dictionary,eta*lam)
        if trace: values.append(energy(z,x).item())
    return (z,values) if trace else z
# %% [markdown]
# ### 模型定义：`LearnedISTA`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


class LearnedISTA(nn.Module):
    def __init__(self):
        super().__init__()
        self.input=nn.Parameter(eta*dictionary.clone())
        self.recurrent=nn.Parameter(torch.eye(12)-eta*dictionary.T@dictionary)
        self.log_threshold=nn.Parameter(torch.full((12,),torch.log(torch.expm1(torch.tensor(eta*lam)))))
        with torch.no_grad():
            self.input.add_(.001*torch.randn_like(self.input))
            self.recurrent.add_(.001*torch.randn_like(self.recurrent))
    def forward(self,x,trace=False):
        z=torch.zeros(len(x),12)
        values=[energy(z,x).item()] if trace else []
        for _ in range(5):
            z=soft_threshold(x@self.input+z@self.recurrent,F.softplus(self.log_threshold))
            if trace: values.append(energy(z,x).item())
        return (z,values) if trace else z
# endregion ista

# %%
# region train
# 同批次比较展开与 MLP，并报告参数量，避免把结构差异解释为单一因素。
train,_=make_data(1024,1211)
validation,_=make_data(256,1212)
test,true_z=make_data(512,1213)
g=torch.Generator().manual_seed(1220)
steps,batch_size=400,128
batches=torch.randint(len(train),(steps,batch_size),generator=g)
rows={name:[] for name in ('learned_ista','mlp')}
for name in rows:
    for seed in SEEDS:
        torch.manual_seed(seed)
        model=LearnedISTA() if name=='learned_ista' else nn.Sequential(nn.Linear(8,32),nn.ReLU(),nn.Linear(32,12))
        opt=torch.optim.Adam(model.parameters(),lr=.003)
        for idx in batches:
            loss=energy(model(train[idx]),train[idx])
            opt.zero_grad();loss.backward();opt.step()
        model.eval()
        with torch.no_grad():
            z=model(test)
            record={'seed':seed,'test_energy':energy(z,test).item(),
                    'validation_energy':energy(model(validation),validation).item(),
                    'true_code_mse':F.mse_loss(z,true_z).item(),
                    'zero_fraction':(z.abs()<1e-5).float().mean().item(),
                    'parameters':sum(p.numel() for p in model.parameters())}
            if name=='learned_ista': record['layer_energy']=model(test,trace=True)[1]
        rows[name].append(record)
with torch.no_grad():
    ista5,ista_trace=ista(test,5,trace=True)
    ista100=ista(test,100)
assert all(b<=a+1e-6 for a,b in zip(ista_trace,ista_trace[1:]))
baselines={name:{'test_energy':energy(z,test).item(),'true_code_mse':F.mse_loss(z,true_z).item()}
           for name,z in (('ista5',ista5),('ista100',ista100))}
# endregion train

# %%
# region attention
# 这一段只核对投影编码率梯度与简化更新，不是完整 CRATE 的训练复现。
def projected_rate(tokens,u):
    v=tokens@u
    alpha=v.shape[-1]/(len(tokens)*.5**2)
    return .5*torch.linalg.slogdet(torch.eye(v.shape[-1],dtype=v.dtype)+alpha*v.T@v)[1]


def exact_rate_gradient(tokens,u):
    v=tokens@u
    alpha=v.shape[-1]/(len(tokens)*.5**2)
    # Solve, rather than form an explicit inverse.
    system=torch.eye(v.shape[-1],dtype=v.dtype)+alpha*v.T@v
    return alpha*torch.linalg.solve(system,v.T).T@u.T


def shared_projection_attention(tokens,u):
    q=tokens@u             # the SAME projection for query, key and value
    weights=(q@q.T/q.shape[-1]**.5).softmax(-1)
    return (weights@q)@u.T,weights


def nonnegative_sparse_step(x,d,step=.1):
    # One proximal step for 0.5||c D^T-x||^2 + lambda||c||_1, c>=0, starting c=x.
    gradient=(x@d.T-x)@d
    return F.relu(x-step*gradient-step*lam)

u=torch.linalg.qr(torch.randn(4,2,generator=g,dtype=torch.float64)).Q
tokens=torch.randn(8,4,generator=g,dtype=torch.float64,requires_grad=True)
autograd_gradient=torch.autograd.grad(projected_rate(tokens,u),tokens)[0]
analytic=exact_rate_gradient(tokens.detach(),u)
gradient_error=(autograd_gradient-analytic).abs().max().item()
assert gradient_error<1e-10
exact=tokens.detach().clone()
residual=tokens.detach().clone()
exact_rates=[projected_rate(exact,u).item()]
residual_rates=[projected_rate(residual,u).item()]
for _ in range(5):
    exact=exact-.1*exact_rate_gradient(exact,u)
    update,weights=shared_projection_attention(residual,u)
    assert torch.allclose(weights.sum(-1),torch.ones(8,dtype=weights.dtype))
    # An untrained positive residual is not an exact rate-descent step.
    residual=residual+.1*update
    exact_rates.append(projected_rate(exact,u).item())
    residual_rates.append(projected_rate(residual,u).item())
block_output=nonnegative_sparse_step(residual,torch.eye(4,dtype=residual.dtype))
assert (block_output>=0).all()
# endregion attention

# %%
for name,rs in rows.items():
    print(f"{name}: test energy {summary([r['test_energy'] for r in rs])}; true-code MSE {summary([r['true_code_mse'] for r in rs])}; parameters={rs[0]['parameters']}")
for name,r in baselines.items(): print(f"{name}: test energy={r['test_energy']:.6f}; true-code MSE={r['true_code_mse']:.6f}")
print('Exact ISTA test energy by layer: '+', '.join(f'{v:.6f}' for v in ista_trace))
print(f'Projected-rate gradient maximum error={gradient_error:.3e}; attention rows sum to1; sparse block nonnegative: verified')
print('Protocol: fixed dictionary; train1024/val256/test512; 400 updates; batch128; Adam0.003; 3 seeds; true sparse codes used ONLY for evaluation')
result={'rows':rows,'baselines':baselines,'ista_trace':ista_trace,
        'attention':{'gradient_error':gradient_error,'exact_rates':exact_rates,'residual_rates':residual_rates,
                     'input':tokens.detach().tolist(),'output':block_output.tolist()},
        'protocol':{'data_seeds':[1211,1212,1213],'dictionary_seed':1210,'batch_seed':1220,'steps':steps,
                    'batch_size':batch_size,'L':L,'eta':eta,'lambda':lam},
        'panels':[{'title':'Sparse coding objective; mean / range','ylabel':'Held-out energy','labels':['LISTA5','MLP','ISTA5','ISTA100'],
            'groups':[[r['test_energy'] for r in rs] for rs in rows.values()]+[[r['test_energy']] for r in baselines.values()]},
            {'title':'Exact descent and untrained attention differ','ylabel':'Projected log-det rate (nats)','xlabel':'steps',
             'traces':[{'name':'exact rate descent','x':list(range(6)),'y':exact_rates},
                       {'name':'positive attention residual','x':list(range(6)),'y':residual_rates}]}]}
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
    (target / "unrolled-white-box-models.json").write_text(json.dumps(result, indent=2) + "\n")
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
