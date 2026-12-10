# %% [markdown]
# # 预测式表征与潜在空间
# 在已知动力学中区分当前重构、未来观测预测与固定教师特征预测。
# 运行：python predictive-learning.py
# 正文：https://lewislau86.github.io/representation-learning/predictive-learning

# %% [markdown]
# ## 入门手算：停止目标梯度的方向
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(target_value):
    student = torch.tensor(1.,requires_grad=True)
    teacher = torch.tensor(float(target_value),requires_grad=True)
    loss = (student-teacher.detach()).square()
    loss.backward()
    assert teacher.grad is None
    return dict(loss=loss.item(), student_gradient=student.grad.item(), teacher_gradient=None)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 target_value 改为 3，学生梯度变化，目标分支仍没有梯度。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_target_value = 2.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_target_value)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 target_value 改为 3，学生梯度变化，目标分支仍没有梯度。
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
# region data
# 当前和未来的前两维来自已知状态，后八维是干扰；教师使用了模拟器先验。
A = torch.tensor([[.8, -.4],[.4, .8]])
def make_data(n, seed):
    g = torch.Generator().manual_seed(seed)
    state = torch.randn(n, 2, generator=g)
    future_state = state @ A.T
    current = torch.cat((state, 3*torch.randn(n, 8, generator=g)),1)
    future = torch.cat((future_state, 3*torch.randn(n, 8, generator=g)),1)
    return current, future, future_state[:,0] > 0

train, future_train, train_y = make_data(1024,810)
validation, future_validation, _ = make_data(256,811)
test, future_test, test_y = make_data(512,812)
g = torch.Generator().manual_seed(820)
steps, batch_size = 600,128
batches = torch.randint(len(train),(steps,batch_size),generator=g)
# The simulator makes these first two coordinates privileged; this is an oracle teacher.
teacher = nn.Linear(10,2,bias=False)
with torch.no_grad():
    teacher.weight.zero_(); teacher.weight[:,:2].copy_(torch.eye(2))
_ = teacher.requires_grad_(False)
# endregion data

# %%
# region train
# 各目标训练独立编码器，再用相同的未来标签训练冻结读出。
rows = {name:[] for name in ('reconstruct','future_observation','fixed_teacher')}
for name in rows:
    for seed in SEEDS:
        torch.manual_seed(seed)
        encoder = nn.Sequential(nn.Linear(10,16),nn.ReLU(),nn.Linear(16,2))
        predictor = nn.Linear(2,2 if name == 'fixed_teacher' else 10)
        opt = torch.optim.Adam([*encoder.parameters(),*predictor.parameters()],lr=.005)
        history=[]
        for step,idx in enumerate(batches):
            target = train[idx] if name == 'reconstruct' else future_train[idx]
            if name == 'fixed_teacher':
                target = teacher(target).detach()
            loss = F.mse_loss(predictor(encoder(train[idx])),target)
            opt.zero_grad(); loss.backward(); opt.step()
            if (step+1)%100==0:
                with torch.no_grad():
                    vtarget = validation if name=='reconstruct' else future_validation
                    if name=='fixed_teacher': vtarget=teacher(vtarget)
                    history.append({'step':step+1,'validation_loss':F.mse_loss(predictor(encoder(validation)),vtarget).item()})
        encoder.eval(); predictor.eval()
        with torch.no_grad():
            ztrain,ztest=encoder(train),encoder(test)
            target = test if name=='reconstruct' else future_test
            if name=='fixed_teacher': target=teacher(target)
            shifted_y=(test[:,:2] @ torch.tensor([[0.,-1.],[1.,0.]]).T)[:,0]>0
            row={'seed':seed,'test_objective':F.mse_loss(predictor(ztest),target).item(),
                 'future_probe':probe(ztrain,train_y,ztest,test_y),
                 # Readout is deliberately kept fixed to old dynamics; fit only on train_y.
                 'changed_dynamics_probe':probe(ztrain,train_y,ztest,shifted_y),
                 'mean_std':ztest.std(0).mean().item(),'history':history,
                 'parameters':sum(p.numel() for p in [*encoder.parameters(),*predictor.parameters()])}
        assert all(p.grad is None for p in teacher.parameters())
        rows[name].append(row)
# endregion train

# %%
# region collapse
# detach 只阻断梯度；两个分支都输出零仍然能使匹配损失为零。
# stop_gradient alone is not an anti-collapse constraint: both outputs can be zero.
zero_context = torch.zeros(4,2,requires_grad=True)
zero_target = torch.zeros(4,2,requires_grad=True)
zero_loss=F.mse_loss(zero_context,zero_target.detach())
zero_loss.backward()
assert zero_loss.item()==0 and zero_target.grad is None and zero_context.grad.abs().sum()==0
# endregion collapse
for name,records in rows.items():
    print(f"{name}: own-target MSE {summary([r['test_objective'] for r in records])}; future probe {summary([r['future_probe'] for r in records])}; changed-dynamics probe {summary([r['changed_dynamics_probe'] for r in records])}; parameters={records[0]['parameters']}")
print('Zero-output latent matching loss=0; teacher gradients absent: verified')
print('Protocol: independent trajectory pairs1024/256/512; 600 updates; batch128; Adam0.005; fixed oracle teacher is NOT learned JEPA')
result={'rows':rows,'protocol':{'data_seeds':[810,811,812],'batch_seed':820,'steps':steps,'batch_size':batch_size},
        'panels':[{'title':'Same future task; 3 initialization seeds','ylabel':'Frozen probe accuracy','labels':list(rows),
                   'groups':[[r['future_probe'] for r in rs] for rs in rows.values()]},
                  {'title':'Dynamics changed; old readout retained','ylabel':'Frozen probe accuracy','labels':list(rows),
                   'groups':[[r['changed_dynamics_probe'] for r in rs] for rs in rows.values()]}]}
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
    (target / "predictive-learning.json").write_text(json.dumps(result, indent=2) + "\n")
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
