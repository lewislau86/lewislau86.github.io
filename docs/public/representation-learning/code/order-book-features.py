# %% [markdown]
# # 盘口、订单流与人工表征
# 比较同一窗口上的原始输入、尺度相对化和组合输入；快照 OFI 单独手算核对。
# 运行：python order-book-features.py
# 正文：https://lewislau86.github.io/representation-learning/order-book-features
# 全部盘口在本地合成，不下载行情；数据生成器有意植入可预测信号，结果只检验机制。

# %% [markdown]
# ## 入门手算：手算十二维盘口与 OFI
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(next_sell_qty):
    bid=torch.tensor([100.,99.99,99.98],dtype=torch.float64)
    ask=torch.tensor([100.02,100.03,100.04],dtype=torch.float64)
    qb=torch.tensor([30.,20.,10.],dtype=torch.float64)
    qa=torch.tensor([10.,20.,10.],dtype=torch.float64)
    mid=(bid[0]+ask[0])/2
    depth=qb+qa
    features=torch.cat(((bid-mid)/.01,(ask-mid)/.01,(qb-qa)/depth,(depth/depth.sum()).log()))
    assert len(features)==12
    return dict(features=features.tolist(),microprice=((ask[0]*qb[0]+bid[0]*qa[0])/depth[0]).item(),
                same_price_ofi=33-30-next_sell_qty+10)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 next_sell_qty 改为 13，OFI 将从 5 降为 0。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_next_sell_qty = 8.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_next_sell_qty)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 next_sell_qty 改为 13，OFI 将从 5 降为 0。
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

# %%
# region ofi_check
# 三个相邻状态：买量增加给 +3；随后买价上移取新量12、卖价上移取旧卖量8，合计+20。
fixture = dict(bid=torch.tensor([[99.],[99.],[100.]]), ask=torch.tensor([[101.],[101.],[102.]]),
               bid_qty=torch.tensor([[10.],[13.],[12.]]), ask_qty=torch.tensor([[8.],[8.],[9.]]))
ofi = best_level_ofi(fixture)
assert torch.equal(ofi, torch.tensor([0., 3., 20.]))
base = make_session(0)
scaled = copy.deepcopy(base)
for key in ('bid','ask'): scaled[key] = 10 * scaled[key]
for key in ('bid_qty','ask_qty'): scaled[key] = 5 * scaled[key]
scaled['tick'] *= 10
invariance = (engineered_features(base) - engineered_features(scaled)).abs().max().item()
assert invariance < .01  # float32 在约1000价格上计算价差，有有限精度误差。
# endregion ofi_check

# %%
# region experiment
rows, dimensions = {}, {}
# 三组使用相同窗口、标签、训练次数与批次；组合输入通道翻倍，参数量随之增加。
for kind in ('raw','engineered','combined'):
    train, validation, test = [join_sessions(days, kind) for days in (range(4), range(4,6), range(6,8))]
    (xtrain, xval, xtest), mean, scale = standardize(train['x'], validation['x'], test['x'])
    plan = batch_plan(len(xtrain), 400, 1910)
    rows[kind] = []
    dimensions[kind] = xtrain.shape[1] * xtrain.shape[2]
    for seed in SEEDS:
        model, yscale = fit_linear(xtrain, train['y'], plan, seed)
        rows[kind].append(dict(seed=seed, **metrics(predict_linear(model,xtest,yscale),test['y']),
                               validation=metrics(predict_linear(model,xval,yscale),validation['y']),
                               parameters=sum(p.numel() for p in model.parameters())))
zero = metrics(torch.zeros_like(test['y']),test['y'])
print(f"Snapshot OFI fixture: {ofi.tolist()}; engineered scaling max difference={invariance:.6f}")
for kind, records in rows.items():
    print(f"{kind}: MSE(bps^2) {summary([r['mse'] for r in records])}; balanced direction {summary([r['balanced_direction'] for r in records])}; parameters={records[0]['parameters']}")
print(f"Zero-return baseline: test MSE={zero['mse']:.6f}; test up/down/flat={zero['up']}/{zero['down']}/{zero['flat']}")
print('Protocol: days0-3 train /4-5 validation /6-7 test; 1476/738/738 windows; 400 updates; batch64; Adam0.003; 3 initialization seeds; no test selection')
# endregion experiment
result = dict(rows=rows,zero=zero,dimensions=dimensions,ofi_fixture=ofi.tolist(),invariance_max_diff=invariance,
              protocol=dict(data_seed=1800,batch_seed=1910,steps=400,window=WINDOW,horizon=HORIZON),
              panels=[dict(title='Future synthetic days; same linear predictor',ylabel='Test MSE (bps squared)',labels=list(rows),groups=[[r['mse'] for r in rs] for rs in rows.values()]),
                      dict(title='Non-flat targets; balanced up/down accuracy',ylabel='Balanced direction accuracy',labels=list(rows),groups=[[r['balanced_direction'] for r in rs] for rs in rows.values()])])
result['reader_walkthrough'] = reader_example

# 同一组160行快照及其精确缩放副本；只用输入字段生成图，不读取未来标签。
visual_book = make_session(6)
visual_scaled = copy.deepcopy(visual_book)
for key in ('bid','ask'): visual_scaled[key] *= 10
for key in ('bid_qty','ask_qty'): visual_scaled[key] *= 5
visual_scaled['tick'] *= 10
visual_original = engineered_features(visual_book)
visual_relative = engineered_features(visual_scaled)
steps=list(range(160))
result['views'] = [
    dict(title='Before: same path, different absolute price units',xlabel='snapshot',ylabel='best bid price',traces=[
        dict(name='base',x=steps,y=visual_book['bid'][:160,0].tolist()),
        dict(name='price x10',x=steps,y=visual_scaled['bid'][:160,0].tolist())]),
    dict(title='After: midpoint-relative tick coordinates overlap',xlabel='snapshot',ylabel='best bid offset (ticks)',traces=[
        dict(name='base',x=steps,y=visual_original[:160,0].tolist()),
        dict(name='scaled',x=steps,y=visual_relative[:160,0].tolist())]),
    dict(title='Before: common volume scale obscures pressure',xlabel='snapshot',ylabel='level1 quantity',traces=[
        dict(name='bid quantity',x=steps,y=visual_book['bid_qty'][:160,0].tolist()),
        dict(name='ask quantity',x=steps,y=visual_book['ask_qty'][:160,0].tolist())]),
    dict(title='After: imbalance ratio removes common scale',xlabel='snapshot',ylabel='level1 imbalance',traces=[
        dict(name='base',x=steps,y=visual_original[:160,6].tolist()),
        dict(name='quantity x5',x=steps,y=visual_relative[:160,6].tolist())])]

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
    (target / 'order-book-features.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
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
SLUG='order-book-features'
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
