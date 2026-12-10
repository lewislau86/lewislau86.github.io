# %% [markdown]
# # 从 L1／L2 数据到预测任务
# 核对快照、接收时刻、输入支持和未来标签，先检验边界再训练。
# 运行：python market-data-and-targets.py
# 正文：https://lewislau86.github.io/representation-learning/market-data-and-targets
# 全部盘口在本地合成，不下载行情；数据生成器有意植入可预测信号，结果只检验机制。

# %% [markdown]
# ## 入门手算：从中间价计算 bps
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(future_mid):
    bid,ask,tick=100.,100.02,.01
    mid=(bid+ask)/2
    return dict(mid=mid, spread_ticks=(ask-bid)/tick, future_mid=future_mid,
                return_bps=10000*(future_mid/mid-1))
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：改为 future_mid=100.00，未来收益应为负；它仍是中间价目标。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_future_mid = 100.02
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_future_mid)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 改为 future_mid=100.00，未来收益应为负；它仍是中间价目标。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import copy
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
# ## 从教学 CSV 到一个窗口
# 先运行读写函数；它们只接收一个资产的一个连续片段，不自动猜测真实行情字段。
# 下一格实际写出并读回 16 行，核对窗口 [0,11]、目标 15 与未来收益。

# %%
# region csv_adapter
import argparse
import csv
import math
import tempfile

CSV_COLUMNS = ['day', 'tick', 'seq', 'exchange_us', 'receipt_us'] + [
    f'{name}_{level}' for name in ('bid', 'ask', 'bid_qty', 'ask_qty') for level in (1, 2, 3)]


def teaching_book():
    # 明确的手算数据：每条最优报价都比前条高一个 tick，间隔 100 ms。
    row = torch.arange(16, dtype=torch.float64)[:, None]
    bid = 100. + .01 * row - .01 * torch.arange(3, dtype=torch.float64)
    return dict(day=0, tick=.01, bid=bid, ask=bid[:, :1] + .02 + .01 * torch.arange(3),
        bid_qty=torch.tensor([30., 20., 10.], dtype=torch.float64).repeat(16, 1),
        ask_qty=torch.tensor([10., 20., 10.], dtype=torch.float64).repeat(16, 1),
        seq=torch.arange(16), exchange_us=torch.arange(16)*100_000,
        receipt_us=torch.arange(16)*100_000+2_000)


def write_book_csv(book, path):
    validate_book(book)
    with Path(path).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for i in range(len(book['seq'])):
            row = dict(day=book['day'], tick=book['tick'])
            row.update({k: int(book[k][i]) for k in ('seq', 'exchange_us', 'receipt_us')})
            row.update({f'{k}_{j+1}': float(book[k][i,j])
                        for k in ('bid','ask','bid_qty','ask_qty') for j in range(3)})
            writer.writerow(row)
# %% [markdown]
# ### 工具函数：`read_book_csv`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def read_book_csv(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError('CSV 缺少表头，或存在重复列名')
        if set(reader.fieldnames) != set(CSV_COLUMNS):
            raise ValueError('CSV 列必须与 CSV_COLUMNS 完全对应；先按资产和连续片段拆文件')
        rows = list(reader)
    if len(rows) < WINDOW + HORIZON:
        raise ValueError('至少需要 16 行连续快照')
    try:
        # 时间与序号直接解析为整数，避免微秒时间经过 float 丢失精度。
        ints = {k: torch.tensor([int(r[k]) for r in rows], dtype=torch.int64)
                for k in ('day','seq','exchange_us','receipt_us')}
        ticks = [float(r['tick']) for r in rows]
        if not all(math.isfinite(t) and t > 0 and t == ticks[0] for t in ticks):
            raise ValueError('同一片段 tick 必须恒定、有限且为正')
        if not torch.all(ints['day'] == ints['day'][0]):
            raise ValueError('同一文件只能包含一个连续片段 day')
        book = dict(day=int(ints['day'][0]), tick=ticks[0],
                    **{k: ints[k] for k in ('seq','exchange_us','receipt_us')})
        for key in ('bid','ask','bid_qty','ask_qty'):
            book[key] = torch.tensor([[float(r[f'{key}_{j}']) for j in (1,2,3)]
                                      for r in rows], dtype=torch.float64)
        validate_book(book)
        make_windows(book)  # 同时检查最后输入的接收时刻早于未来标签事件。
    except (AssertionError, TypeError, KeyError, OverflowError, RuntimeError, ValueError) as exc:
        raise ValueError('CSV 数据不符合字段、盘口顺序、序号或时间边界契约：' + str(exc)) from exc
    return book
# endregion csv_adapter

# %%
# region csv_check
with tempfile.TemporaryDirectory() as temporary:
    path = Path(temporary) / 'teaching-book.csv'
    write_book_csv(teaching_book(), path)
    restored = read_book_csv(path)
    csv_sample = make_windows(restored)
    assert list(csv_sample['x'].shape) == [1, 12, 12]
    assert int(csv_sample['begin'][0]) == 0 and int(csv_sample['target'][0]) == 15
    manual_bps = 10_000 * (100.16 / 100.12 - 1.)
    assert abs(float(csv_sample['y'][0]) - manual_bps) < 1e-9
    # 五种坏 CSV 均通过真实读文件路径检查。
    original = list(csv.DictReader(path.open(encoding='utf-8')))
    csv_rejected = []
    for failure in ('missing_column','mixed_session','nan','bad_tick','duplicate_seq'):
        bad = copy.deepcopy(original)
        fields = CSV_COLUMNS.copy()
        if failure == 'missing_column':
            fields.remove('ask_3')
            for row in bad: row.pop('ask_3')
        if failure == 'mixed_session': bad[-1]['day'] = '1'
        if failure == 'nan': bad[-1]['bid_1'] = 'nan'
        if failure == 'bad_tick': bad[-1]['tick'] = '0'
        if failure == 'duplicate_seq': bad[-1]['seq'] = bad[-2]['seq']
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader(); writer.writerows(bad)
        try:
            read_book_csv(path)
        except ValueError:
            csv_rejected.append(failure)
    assert len(csv_rejected) == 5
print(f'CSV roundtrip: rows=16; x={list(csv_sample["x"].shape)}; input=[0,11]; target=15; return_bps={manual_bps:.6f}')
print('Rejected CSV fixtures: ' + ', '.join(csv_rejected))

# notebook 由内核提供参数，不能误解析为脚本 CLI。
if __name__ == '__main__' and 'ipykernel' not in sys.modules:
    parser = argparse.ArgumentParser(description='三档快照 CSV 教学适配器')
    parser.add_argument('--export-csv', type=Path, help='导出 16 行合成教学数据')
    parser.add_argument('--csv', type=Path, help='校验自己的单资产连续片段并切窗')
    options = parser.parse_args()
    if options.export_csv:
        write_book_csv(teaching_book(), options.export_csv)
        print('Exported teaching CSV: 16 synthetic rows')
    if options.csv:
        own = make_windows(read_book_csv(options.csv))
        print(f'Own CSV: x={list(own["x"].shape)}; first_target={int(own["target"][0])}; first_return_bps={float(own["y"][0]):.6f}')
# endregion csv_check

# %%
# region audit
book = make_session(0)
validate_book(book)
# 人为制造五种坏记录，确认校验实际拦截，而不只是写在说明里。
rejected = []
for failure in ('crossed', 'negative_qty', 'unsorted_level', 'duplicate_seq', 'nan'):
    bad = copy.deepcopy(book)
    if failure == 'crossed': bad['bid'][10, 0] = bad['ask'][10, 0] + 1
    if failure == 'negative_qty': bad['bid_qty'][10, 0] = -1
    if failure == 'unsorted_level': bad['ask'][10, 1] = bad['ask'][10, 0] - 1
    if failure == 'duplicate_seq': bad['seq'][10] = bad['seq'][9]
    if failure == 'nan': bad['ask_qty'][10, 0] = float('nan')
    try:
        validate_book(bad)
    except AssertionError:
        rejected.append(failure)
assert len(rejected) == 5

cuts = (0, 192, 288, 384)
splits = [make_windows(book, start=a, stop=b) for a, b in zip(cuts, cuts[1:])]
# 同一日内也按完整 [输入起点, 标签终点] 隔离，而不只按预测时刻隔离。
for left, right in zip(splits, splits[1:]):
    assert left['target'].max() < right['begin'].min()
end = torch.arange(WINDOW - 1, len(book['seq']) - HORIZON)
naive_crossing = int(((end < 192) & (end + HORIZON >= 192)).sum())
assert naive_crossing == HORIZON
first = splits[0]
t = int(first['end'][0])
# 标签手算核对：未来中间价收益，以万分之一为单位。
mid = midpoint(book)
assert torch.allclose(first['y'][0], 10_000 * (mid[t + HORIZON] / mid[t] - 1.))
future_changed = copy.deepcopy(book)
future_changed['bid_qty'][t + 1:] *= 10
assert torch.equal(make_windows(future_changed, start=0, stop=192)['x'][0],first['x'][0])
elapsed_ms = (book['exchange_us'][end + HORIZON] - book['exchange_us'][end]).float() / 1000
print(f"Window: W={WINDOW}, H={HORIZON}; input [t-11,t], target t+4; tensor={list(first['x'].shape)}")
print('Strict same-session split counts: ' + '/'.join(str(len(s['y'])) for s in splits))
print(f"Decision-only split would keep {naive_crossing} training labels crossing the first boundary")
print(f"Four-event horizon duration (ms): min={elapsed_ms.min():.3f}, median={elapsed_ms.median():.3f}, max={elapsed_ms.max():.3f}")
print('Rejected quality fixtures: ' + ', '.join(rejected))
print('Protocol: synthetic 384 snapshots, 3 levels; fixed data seed1800; boundary/label/receipt assertions passed; no model training')
# endregion audit
result = dict(counts=[len(s['y']) for s in splits], rejected=rejected,
              boundaries=[dict(start=int(s['begin'][0]), last_target=int(s['target'][-1])) for s in splits],
              example=dict(t=t, input_start=t-WINDOW+1, target=t+HORIZON, return_bps=float(first['y'][0])),
              duration_ms=dict(min=float(elapsed_ms.min()),median=float(elapsed_ms.median()),max=float(elapsed_ms.max())),
              panels=[dict(title='Strict support split; one synthetic session',ylabel='Usable windows',labels=['train','validation','test'],groups=[[len(s['y'])] for s in splits]),
                      dict(title='Four events have variable elapsed time',ylabel='Duration (ms)',xlabel='decision row',traces=[dict(name='horizon',x=end[::8].tolist(),y=elapsed_ms[::8].tolist())])])
result['reader_walkthrough'] = reader_example

# %%
# region evidence
# 图和 stdout 都从同一 result 生成；网站构建器在临时目录核对脚本与 notebook。
for panel in result['panels']:
    values = panel.get('groups', []) + [t['y'] for t in panel.get('traces', [])]
    assert all(torch.isfinite(torch.tensor(v)).all() for v in values)
result['csv_roundtrip'] = dict(rows=16, shape=list(csv_sample['x'].shape), return_bps=manual_bps, rejected=csv_rejected)
result['scope'] = 'Synthetic aggregated snapshots; not real exchange events, paper reproduction or trading PnL'
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / 'market-data-and-targets.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# 练习：先预测改变窗口或标签期限会影响哪些边界，再修改完整脚本重跑。
# 本章只有确定性管道检查；这里的条形数值是可用窗口数量。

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
