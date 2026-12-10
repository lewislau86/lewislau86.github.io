# %% [markdown]
# # 压缩、信息与编码率
# 量化失真和探针分别测量；编码率降低依赖几何、划分和尺度。
# 运行：python compression-and-coding.py
# 正文：https://lewislau86.github.io/representation-learning/compression-and-coding

# %% [markdown]
# ## 入门手算：频数、熵和对角 log-det
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(counts):
    frequencies=torch.tensor(counts,dtype=torch.float64)
    assert (frequencies>=0).all() and frequencies.sum()>0
    p=frequencies[frequencies>0]/frequencies.sum()
    entropy=-(p*p.log2()).sum()
    values=torch.tensor([.1,.6,1.1],dtype=torch.float64)
    matrix=torch.diag(torch.tensor([2.,3.],dtype=torch.float64))
    return dict(entropy_bits=entropy.item(), entropy_nats=(-(p*p.log()).sum()).item(),
                quantized=(.5*(values/.5).round()).tolist(),logdet=torch.linalg.slogdet(matrix).logabsdet.item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改为 (7,1)，经验熵应下降；它仍不是实际文件大小。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_counts = (4,4)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_counts)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改为 (7,1)，经验熵应下降；它仍不是实际文件大小。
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
# region rate
# log-det 编码率是数学代理量；下面的边际经验熵也不等于实际文件压缩字节数。
def coding_rate(z,epsilon=.5):
    z=z.double()
    n,d=z.shape
    matrix=torch.eye(d,dtype=z.dtype)+(d/(n*epsilon**2))*(z.T@z)
    sign,logdet=torch.linalg.slogdet(matrix)
    assert sign>0
    return logdet/2


def rate_reduction(z,labels,epsilon=.5):
    conditional=sum((labels==label).double().mean()*coding_rate(z[labels==label],epsilon)
                    for label in labels.unique())
    return (coding_rate(z,epsilon)-conditional).item()


def marginal_entropy_bits(quantized):
    # Sum of marginal entropies; no entropy coder or dependency model is fitted.
    total=0.
    for column in quantized.T:
        _,counts=column.unique(return_counts=True)
        p=counts.double()/len(column)
        total+=(-(p*p.log2()).sum()).item()
    return total
# endregion rate

# %%
# region experiments
# 量化用三个数据种子；每组分别记录失真、经验熵和冻结读出。
rows={str(q):[] for q in (.125,.5,2.)}
geometry={name:[] for name in ('orthogonal','shared','collapsed')}
for seed in (1100,1101,1102):
    g=torch.Generator().manual_seed(seed)
    train=torch.randn(1024,3,generator=g)*torch.tensor([3.,.25,.05])
    test=torch.randn(512,3,generator=g)*torch.tensor([3.,.25,.05])
    train_y,test_y=train[:,1]>0,test[:,1]>0
    for q in (.125,.5,2.):
        qtrain,qtest=torch.round(train/q)*q,torch.round(test/q)*q
        rows[str(q)].append({'data_seed':seed,'test_mse':F.mse_loss(qtest,test).item(),
            'train_marginal_bits':marginal_entropy_bits(qtrain),'probe':probe(qtrain,train_y,qtest,test_y)})
    labels=torch.arange(512)%2
    amplitude=torch.randn(512,generator=g)
    # All noncollapsed vectors have exactly unit norm; no label-dependent scale.
    orthogonal=F.one_hot(labels,num_classes=2).float()*amplitude.sign()[:,None]
    shared=torch.stack((amplitude.sign(),torch.zeros(512)),1)
    shuffled=labels[torch.randperm(len(labels),generator=g)]
    for name,z in (('orthogonal',orthogonal),('shared',shared),('collapsed',torch.zeros_like(shared))):
        geometry[name].append({'data_seed':seed,'known_partition':rate_reduction(z,labels),
            'shuffled_partition':rate_reduction(z,shuffled),'rate':coding_rate(z).item()})
    assert abs(coding_rate(orthogonal)-coding_rate(orthogonal@torch.tensor([[0.,-1.],[1.,0.]])))<1e-12
    assert coding_rate(orthogonal*2)>coding_rate(orthogonal)
# endregion experiments

# %%
for name,rs in rows.items():
    print(f"quantization step={name}: test MSE {summary([r['test_mse'] for r in rs])}; train marginal bits {summary([r['train_marginal_bits'] for r in rs])}; probe {summary([r['probe'] for r in rs])}")
for name,rs in geometry.items():
    print(f"{name}: rate reduction known {summary([r['known_partition'] for r in rs])}; shuffled {summary([r['shuffled_partition'] for r in rs])}")
print('Protocol: 3 data seeds; quantization train1024/test512; no model selection; rate uses natural log (nats), entropy uses log2 (bits)')
result={'rows':rows,'geometry':geometry,'protocol':{'data_seeds':[1100,1101,1102],'epsilon':.5},
    'panels':[{'title':'Quantization discards different information','ylabel':'Held-out probe accuracy','labels':list(rows),
               'groups':[[r['probe'] for r in rs] for rs in rows.values()]},
              {'title':'Geometry and the supplied partition','ylabel':'Rate reduction (nats)','labels':list(geometry),
               'groups':[[r['known_partition'] for r in rs] for rs in geometry.values()]},
              {'title':'Same geometry; shuffled partition','ylabel':'Rate reduction (nats)','labels':list(geometry),
               'groups':[[r['shuffled_partition'] for r in rs] for rs in geometry.values()]}]}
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
    (target / "compression-and-coding.json").write_text(json.dumps(result, indent=2) + "\n")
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
