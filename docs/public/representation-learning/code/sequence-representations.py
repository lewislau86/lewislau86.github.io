# %% [markdown]
# # 序列编码与自监督预训练
# 在训练日做未来特征预测，比较冻结、微调、随机编码器与监督步数对照。
# 运行：python sequence-representations.py
# 正文：https://lewislau86.github.io/representation-learning/sequence-representations
# 全部盘口在本地合成，不下载行情；数据生成器有意植入可预测信号，结果只检验机制。

# %% [markdown]
# ## 入门手算：三次递推怎样保留历史
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(retention):
    state=0.
    history=[]
    for value in (1.,2.,3.):
        state=retention*state+value
        history.append(state)
    return dict(states=history,final_state=state)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 retention 改为 0，最后状态只剩当前输入 3。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_retention = 0.5
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_retention)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 retention 改为 0，最后状态只剩当前输入 3。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import copy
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
WINDOW, HORIZON = 12, 4


def summary(values):
    return f"{sum(values)/len(values):.6f} [{min(values):.6f}, {max(values):.6f}]"

# %% [markdown]
# 一行是一个已到达的三档聚合快照，形状 [N, 3]；不是逐笔委托消息。
# 收到快照后才能决策。序号负责同一时间戳内排序，receipt_us 表示本地可用时间。

# %%
# region market

def make_session(day, seed=1800, price_scale=1., size_scale=1., noise=1., effect=1.):
    """生成单个连续交易片段；隐状态只供模拟器生成下一步价格，不进入模型。"""
    g = torch.Generator().manual_seed(seed + day)
    n, levels = 384, 3
    pressure = torch.zeros(n)
    shocks = torch.randn(n, generator=g)
    for t in range(1, n):
        pressure[t] = .86 * pressure[t - 1] + .4 * shocks[t]
    pressure = pressure.tanh()
    # t 时刻的队列压力影响 t+1 的价格；不能倒过来用 t+1 信息构造 t 的输入。
    movement = torch.zeros(n)
    movement[1:] = (.65 * effect * pressure[:-1] + .75 * noise *
                    torch.randn(n - 1, generator=g)).round()
    tick = .01 * price_scale
    mid = price_scale * 100. + tick * movement.cumsum(0)
    half_spread = 1 + (torch.rand(n, generator=g) < .12).float()
    offset = half_spread[:, None] + torch.arange(levels)[None, :]
    bid = mid[:, None] - tick * offset
    ask = mid[:, None] + tick * offset
    # 两侧共同的深度噪声使绝对数量难学；不平衡比率可消掉这一尺度。
    depth = 100 * torch.exp(.8 * torch.randn(n, 1, generator=g))
    decay = torch.tensor([1., .8, .6])[None, :]
    imbalance = pressure[:, None] * torch.tensor([1.5, 1., .6])[None, :]
    bid_qty = (depth * decay * torch.exp(imbalance + .12 * torch.randn(n, levels, generator=g))).round().clamp_min(1) * size_scale
    ask_qty = (depth * decay * torch.exp(-imbalance + .12 * torch.randn(n, levels, generator=g))).round().clamp_min(1) * size_scale
    exchange_us = (torch.randint(25_000, 150_001, (n,), generator=g).cumsum(0) + day * 86_400_000_000)
    receipt_us = exchange_us + 2_000  # 固定延迟仅为例子；真实链路需处理乱序、丢包与重建。
    return dict(day=day, tick=tick, bid=bid, ask=ask, bid_qty=bid_qty, ask_qty=ask_qty,
                exchange_us=exchange_us, receipt_us=receipt_us, seq=torch.arange(n))
# %% [markdown]
# ### 工具函数：`validate_book`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def validate_book(book):
    """演示字段契约：顺序、有限值、正数量、档位顺序和未交叉盘口。"""
    n = len(book['seq'])
    assert n >= WINDOW + HORIZON
    for name in ('bid', 'ask', 'bid_qty', 'ask_qty'):
        assert book[name].shape == (n, 3) and torch.isfinite(book[name]).all(), name
    assert torch.all(book['bid_qty'] > 0) and torch.all(book['ask_qty'] > 0)
    assert torch.all(book['bid'][:, 1:] < book['bid'][:, :-1])
    assert torch.all(book['ask'][:, 1:] > book['ask'][:, :-1])
    assert torch.all(book['bid'][:, 0] < book['ask'][:, 0])
    assert torch.all(book['seq'][1:] > book['seq'][:-1])
    assert torch.all(book['exchange_us'][1:] >= book['exchange_us'][:-1])
    assert torch.all(book['receipt_us'][1:] >= book['receipt_us'][:-1])
    assert torch.all(book['receipt_us'] >= book['exchange_us'])
# %% [markdown]
# ### 工具函数：`midpoint`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def midpoint(book):
    return (book['bid'][:, 0] + book['ask'][:, 0]) / 2
# %% [markdown]
# ### 工具函数：`raw_features`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def raw_features(book):
    """每个快照 12 维：[买价3，卖价3，买量3，卖量3]。"""
    return torch.cat([book[k] for k in ('bid', 'ask', 'bid_qty', 'ask_qty')], dim=1)
# endregion market

# %%
# region features

def engineered_features(book):
    """仍为 12 维：相对报价6、不平衡3、档位总深度占比的对数3。"""
    mid = midpoint(book)[:, None]
    relative_bid = (book['bid'] - mid) / book['tick']
    relative_ask = (book['ask'] - mid) / book['tick']
    depth = book['bid_qty'] + book['ask_qty']
    imbalance = (book['bid_qty'] - book['ask_qty']) / depth
    # 当前快照内归一化，不用未来快照；整体数量缩放后占比仍相同。
    log_share = (depth / depth.sum(1, keepdim=True)).log()
    return torch.cat((relative_bid, relative_ask, imbalance, log_share), dim=1)


def best_level_ofi(book):
    """相邻快照最优档的 OFI；采样之间发生过哪些委托，不能由此还原。"""
    b, a = book['bid'][:, 0], book['ask'][:, 0]
    qb, qa = book['bid_qty'][:, 0], book['ask_qty'][:, 0]
    out = torch.zeros(len(b))  # 每个片段第一条没有前态，不跨交易片段做差。
    out[1:] = ((b[1:] >= b[:-1]) * qb[1:] - (b[1:] <= b[:-1]) * qb[:-1]
               - (a[1:] <= a[:-1]) * qa[1:] + (a[1:] >= a[:-1]) * qa[:-1])
    return out
# endregion features

# %% [markdown]
# 一个样本的输入为 [t-W+1, t]，标签终点为 t+H。
# 这里选择严格隔离：窗口和标签都完整落在指定连续片段内，切分边缘舍弃样本。

# %%
# region windows

def make_windows(book, kind='engineered', start=0, stop=None):
    """返回 x:[样本,时间,通道]、未来中间价收益(bps)和可审计的行号边界。"""
    validate_book(book)
    stop = len(book['seq']) if stop is None else stop
    assert 0 <= start < stop <= len(book['seq'])
    values = raw_features(book) if kind == 'raw' else engineered_features(book)
    if kind == 'combined':
        values = torch.cat((raw_features(book), engineered_features(book)), 1)
    assert kind in ('raw', 'engineered', 'combined')
    end = torch.arange(start + WINDOW - 1, stop - HORIZON)
    assert len(end) > 0
    begin, target = end - WINDOW + 1, end + HORIZON
    x = torch.stack([values[t - WINDOW + 1:t + 1] for t in end])
    mid = midpoint(book)
    y = 10_000 * (mid[target] / mid[end] - 1.)
    # 决策时已收到最后一个输入；未来标签严格晚于决策时刻。
    assert torch.all(begin >= start) and torch.all(target < stop)
    assert torch.all(book['receipt_us'][end] < book['exchange_us'][target])
    return dict(x=x, y=y, begin=begin, end=end, target=target,
                day=torch.full_like(end, book['day']))


def join_sessions(days, kind='engineered', **kwargs):
    # 各片段先独立切窗，再拼样本；窗口绝不跨隔夜或中断边界。
    pieces = [make_windows(make_session(day, **kwargs), kind) for day in days]
    return {key: torch.cat([p[key] for p in pieces]) for key in pieces[0]}
# endregion windows

# %% [markdown]
# 标准化器和目标尺度只从训练窗口拟合。验证集负责选择，未来测试只报告结果。
# 所有方法共用预先生成的 batch 计划；初始化随机数不会改变见到哪些样本。

# %%
# region training

def standardize(train, *others):
    """按训练窗口的通道统计量变换 [N,T,C]；返回均值与尺度以便上线保存。"""
    mean = train.mean((0, 1), keepdim=True)
    scale = train.std((0, 1), keepdim=True).clamp_min(1e-3)
    return [(x - mean) / scale for x in (train, *others)], mean, scale


def batch_plan(n, steps, seed, batch_size=64):
    return torch.randint(n, (steps, batch_size), generator=torch.Generator().manual_seed(seed))


@torch.no_grad()
def metrics(prediction, target):
    # 中间价方向只在非平价样本上计分；同时保留平价数量，避免暗中改变分母。
    active = target.abs() > .01
    up, down = target > .01, target < -.01
    direction = ((prediction[active] > 0) == (target[active] > 0)).float().mean().item()
    balanced = .5 * ((prediction[up] > 0).float().mean() + (prediction[down] < 0).float().mean()).item()
    p, y = prediction - prediction.mean(), target - target.mean()
    corr = (p @ y / (p.norm() * y.norm()).clamp_min(1e-9)).item()
    return dict(mse=F.mse_loss(prediction, target).item(), mae=(prediction-target).abs().mean().item(),
                direction=direction, balanced_direction=balanced, correlation=corr,
                n=len(target), up=int(up.sum()), down=int(down.sum()), flat=int((~active).sum()))


def fit_linear(x, y, plan, seed, steps=None):
    """展平窗口后做线性回归；目标用训练标准差缩放，输出再恢复为 bps。"""
    torch.manual_seed(seed)
    model = nn.Linear(x.shape[1] * x.shape[2], 1)
    target_scale = y.std().clamp_min(.01)
    opt = torch.optim.Adam(model.parameters(), lr=.003)
    for idx in plan[:steps]:
        prediction = model(x[idx].flatten(1)).squeeze(1)
        loss = F.mse_loss(prediction, y[idx] / target_scale)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model.eval(), target_scale


# %% [markdown]
# ### 工具函数：`predict_linear`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%
@torch.no_grad()
def predict_linear(model, x, scale):
    return model(x.flatten(1)).squeeze(1) * scale
# endregion training

# %% [markdown]
# 编码器接收 [B,12,12]，GRU 输出 [B,12,12]；最后状态压成 [B,12]，预测头输出 [B]。
# 自监督目标是预测下一快照的已标准化特征，不使用未来测试日做预训练。

# %%
# region encoder
class SequenceModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.GRU(12, 12, batch_first=True)
        self.head = nn.Linear(12, 1)

    def encode(self, x):
        _, final = self.encoder(x)
        return final[-1]  # [layers=1,B,12] -> [B,12]，最后输入时刻的状态。

    def forward(self, x):
        return self.head(self.encode(x)).squeeze(1)
# endregion encoder

# %%
# region pretraining
train, validation, test = [join_sessions(days) for days in (range(4), range(4,6), range(6,8))]
(xtrain, xval, xtest), mean, scale = standardize(train['x'],validation['x'],test['x'])
# 只生成训练日的 t+1 特征；make_windows 已保证 t+H 仍在该日内，H>=1。
next_feature = []
for day in range(4):
    book = make_session(day)
    sample = make_windows(book)
    next_feature.append(engineered_features(book)[sample['end'] + 1])
next_feature = ((torch.cat(next_feature) - mean[0,0]) / scale[0,0])
# 稀疏监督仍只从训练日抽样，取每8个窗口一个标签：共185条，不声称独立样本。
labeled = torch.arange(0,len(xtrain),8)
label_scale = train['y'][labeled].std().clamp_min(.01)
pre_plan = batch_plan(len(xtrain),150,2010)
sup_plan = batch_plan(len(labeled),300,2011)

def pretrain(model):
    predictor = nn.Linear(12,12)
    opt = torch.optim.Adam([*model.encoder.parameters(),*predictor.parameters()],lr=.003)
    for idx in pre_plan:
        # 目标来自训练范围内的下一快照；推断时只交付编码器，不需要这个预测器。
        loss = F.mse_loss(predictor(model.encode(xtrain[idx])),next_feature[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()
    return float(loss.detach())


def supervised(model, steps, frozen):
    model.encoder.requires_grad_(not frozen)
    before = {k:v.detach().clone() for k,v in model.encoder.state_dict().items()}
    opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad],lr=.003)
    for choices in sup_plan[:steps]:
        idx = labeled[choices]
        loss = F.mse_loss(model(xtrain[idx]),train['y'][idx] / label_scale)
        opt.zero_grad()
        loss.backward()
        opt.step()
    if frozen:
        assert all(torch.equal(before[k],v) for k,v in model.encoder.state_dict().items())
    return model.eval()
# endregion pretraining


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
# region experiment
conditions = dict(random_frozen=(False,True,150),scratch150=(False,False,150),
                  scratch300=(False,False,300),pre_frozen=(True,True,150),pre_finetune=(True,False,150))
rows={name:[] for name in conditions}
for seed in SEEDS:
    torch.manual_seed(seed)
    initial = SequenceModel()
    pretrained = copy.deepcopy(initial)
    pre_loss = pretrain(pretrained)
    for name,(use_pretrained,frozen,steps) in conditions.items():
        model = copy.deepcopy(pretrained if use_pretrained else initial)
        # 预训练未更新收益头；所有分支从同一个收益头开始，避免初始化差异混入对比。
        supervised(model,steps,frozen)
        with torch.no_grad():
            row=dict(seed=seed,**metrics(model(xtest)*label_scale,test['y']),
                     validation=metrics(model(xval)*label_scale,validation['y']),
                     pretrain_updates=150 if use_pretrained else 0,supervised_updates=steps,
                     parameters=sum(p.numel() for p in model.parameters()),
                     trainable_supervised=sum(p.numel() for p in model.parameters() if p.requires_grad))
        if seed == 11 and name == 'pre_frozen':
            with torch.no_grad():
                visual_train,visual_test=model.encode(xtrain).detach(),model.encode(xtest).detach()
                visual_window=xtest[0].T.clone()
        rows[name].append(row)
for name,records in rows.items():
    print(f"{name}: MSE(bps^2) {summary([r['mse'] for r in records])}; balanced direction {summary([r['balanced_direction'] for r in records])}; pre/supervised updates={records[0]['pretrain_updates']}/{records[0]['supervised_updates']}")
print(f"Labels: {len(labeled)} of {len(xtrain)} training windows; encoder/head parameters={rows['scratch150'][0]['parameters']}; frozen head parameters={rows['pre_frozen'][0]['trainable_supervised']}")
print('Protocol: same day split as chapter19; pretrain targets train-only t+1 features; final checkpoints; 3 seeds; equal updates do NOT imply equal FLOPs; not a TS2Vec reproduction')
# endregion experiment
result=dict(rows=rows,labeled_count=len(labeled),protocol=dict(pre_plan_seed=2010,sup_plan_seed=2011,window=WINDOW,horizon=HORIZON,label_stride=8),
            panels=[dict(title='Future synthetic days; final checkpoints',ylabel='Test MSE (bps squared)',labels=['random','scratch150','scratch300','pre+freeze','pre+fine'],groups=[[r['mse'] for r in rs] for rs in rows.values()]),
                    dict(title='Sparse labels; 3 initialization seeds',ylabel='Balanced direction accuracy',labels=['random','scratch150','scratch300','pre+freeze','pre+fine'],groups=[[r['balanced_direction'] for r in rs] for rs in rows.values()])])
result['reader_walkthrough'] = reader_example

result['views'] = [
    dict(kind='heatmap',title='Before encoder: one 12-step standardized input',z=visual_window.tolist(),xlabel='time step (old to new)',ylabel='feature channel'),
    dict(kind='heatmap',title='After encoder: same window, GRU state12',z=visual_test[:1].tolist(),xlabel='state coordinate',ylabel='one window'),
    visual_projection(xtrain.flatten(1),xtest.flatten(1),(test['y']>0).long(),'Before: flattened-history PCA; sign colors'),
    visual_projection(visual_train,visual_test,(test['y']>0).long(),'After: pretrained frozen-state PCA; same windows')]

# %%
# region evidence
# 图和 stdout 都从同一 result 生成；网站构建器在临时目录核对脚本与 notebook。
for panel in result['panels']:
    values = panel.get('groups', []) + [t['y'] for t in panel.get('traces', [])]
    assert all(torch.isfinite(torch.tensor(v)).all() for v in values)
result['scope'] = 'Synthetic aggregated snapshots; not real exchange events, paper reproduction or trading PnL'
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / 'sequence-representations.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# 练习：先预测改变窗口或标签期限会影响哪些边界，再修改完整脚本重跑。
# 图中训练对照的误差线为三个初始化的最小值到最大值，不是置信区间。

# %%
if 'ipykernel' in sys.modules:
    panels = result['panels']
    fig = make_subplots(rows=1, cols=len(panels), subplot_titles=[p['title'] for p in panels])
    for i, panel in enumerate(panels, 1):
        if 'groups' in panel:
            means = [sum(v)/len(v) for v in panel['groups']]
            fig.add_trace(go.Bar(x=panel['labels'], y=means,
                error_y=dict(type='data', symmetric=False,
                    array=[max(v)-m for v,m in zip(panel['groups'],means)],
                    arrayminus=[m-min(v) for v,m in zip(panel['groups'],means)]), showlegend=False), row=1,col=i)
        else:
            for trace in panel['traces']:
                fig.add_trace(go.Scatter(x=trace['x'],y=trace['y'],name=trace['name'],mode='lines+markers'),row=1,col=i)
        fig.update_yaxes(title_text=panel['ylabel'],row=1,col=i)
        fig.update_xaxes(title_text=panel.get('xlabel',''),row=1,col=i)
    fig.update_layout(template='plotly_white',height=440,width=1100)
    fig.show(renderer='plotly_mimetype')

# %% [markdown]
# ## 表征前后对照
# 使用实际留出样本；二维投影坐标分别拟合，不能跨图直接比较距离。
# 单次示例固定为初始化11，模型效果以三种子指标为准。

# %%
SLUG='sequence-representations'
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
