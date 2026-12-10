---
title: "第 18 章：从 L1／L2 数据到预测任务"
description: "把字段、接收时刻、决策时刻和标签终点写成可检查的契约。"
pageClass: representation-learning-course
prev:
  text: 第 17 章 · 用检索验证语义表征
  link: /representation-learning/semantic-retrieval
next:
  text: 第 19 章 · 盘口、订单流与人工表征
  link: /representation-learning/order-book-features
---

# 第 18 章：从 L1／L2 数据到预测任务

<a href="/representation-learning/notebooks/market-data-and-targets.ipynb" download>下载 .ipynb</a> · [在线预览 notebook](./notebooks/market-data-and-targets.md)

[全书目录](./index.md#book-contents) · [上一章](./semantic-retrieval.md) · [实验 notebook](./notebooks/market-data-and-targets.md)

::: tip 本章学习目标
- 把字段、接收时刻、决策时刻和标签终点写成可检查的契约。
- 构造过去 12 条快照与未来 4 个事件的预测样本。
- 按完整信息区间隔离切分，并实际拦截五种坏数据。

**前置：** [第 4 章的评估边界](./evaluating-representations.md)。

**实践方式：** [已执行 notebook](./notebooks/market-data-and-targets.md)与[行情实验环境](./setup.md#market-labs)。使用本地合成三档快照，CPU 即可，不下载行情或预训练权重。
:::

你已经有很多 L1、L2 数据。第一步先挑一条记录：它代表撮合后的状态、一次报价更新，还是逐笔委托？模型做出预测时，这条记录真的已经到达了吗？本章从这些可以画出时间线的问题开始，把“预测未来方向或收益”变成一个明确任务。

<RepresentationLearningMap active="market-data-and-targets" />

::: info 实验与代码范围
正文片段来自<a href="/representation-learning/code/market-data-and-targets.py" download>完整独立脚本</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/representation-learning/code/market-data-and-targets.py)），关键数据边界、形状与训练步骤已加注释。notebook 由脚本生成并实际执行。第 18 章是确定性机制检查，第 19～21 章的训练比较报告三个初始化；全部为合成行情，没有接入你的真实 L1／L2，也没有计算交易盈亏。
:::

## 入门例子：先认一张三档盘口

![买卖两侧按价格排列，买一卖一决定当前最优报价，中间价与可成交价承担不同用途。](/representation-learning/figures/reader-order-book.svg)

**怎么读这张图：** 买方希望低价买，买一是买方最高报价；卖方希望高价卖，卖一是卖方最低报价。同一价位的数量表示当前聚合挂单量，不保证你能立即按该价成交全部数量。

取一份教学快照，买价依次为 100.00、99.99、99.98，卖价为 100.02、100.03、100.04，tick=0.01。最优报价差为 0.02，即 2 tick；中间价是 100.01。若四条快照后的中间价为 100.02，未来中间价收益为 $10^4(100.02/100.01-1)\approx0.9999$ bps。1 bp 是 0.01%，所以 100 bps 是 1%。

假想四条后续记录的事件时刻为 30、80、160、300 ms，四事件期限就是到 300 ms，而不是固定四毫秒。事件发生后若 2 ms 才收到，决策可见性仍按接收时刻检查。

本章脚本增加了一个 **16 行教学 CSV 的实际往返**：由固定教学数据写到临时 CSV，再从 CSV 读回字段、切出过去 12 条及未来 4 条的首个样本，手算标签并断言一致。它使用合成记录，不是交易所行情。下载整包后可用 `--export-csv` 写出这份文件，用 `--csv` 读取你映射成相同 schema 的小文件，具体命令见后面的“自己的 CSV”。

## 1. 先为 L1／L2 建立字段字典

L1 常指最优买卖报价与对应数量，L2 常指多档深度；具体粒度由数据产品定义。聚合价位、逐笔订单、快照和增量消息不是同一种接口。先向提供方核对交易所、资产、价格单位、数量单位、深度、时间精度、序号及缺档规则。

本实验选择三档**聚合快照**，并约定它在撮合状态更新后发出。每个连续片段 384 行，片段间不连接窗口。`day=0` 等只是模拟片段编号，不是真实交易日期。

| 字段 | 形状或单位 | 本实验的约定 |
| --- | --- | --- |
| bid、ask | 各 `[N,3]`，价格 | 买价严格递减，卖价严格递增，最优买价小于卖价 |
| bid_qty、ask_qty | 各 `[N,3]` | 正的聚合队列数量，未模拟委托 ID |
| exchange_us | `[N]`，微秒 | 数据源事件时间；模拟间隔为 25～150 ms |
| receipt_us | `[N]`，微秒 | 本地收到数据时间，本例固定比事件晚 2 ms |
| seq | `[N]` | 本片段严格递增；同时间戳时也要有确定顺序 |
| tick | 标量 | 本资产最小报价单位；基础资产为 0.01 |

先运行 `validate_book`，再看后面的模型。真实产品可能允许锁盘、缺档或零数量，这些应在接入层转换成明确的状态和掩码。本例选择拒绝这些情况，让入门实验的接口保持简单。

<<< @/public/representation-learning/code/market-data-and-targets.py#market

模拟器有意让当前队列压力影响下一步价格，并叠加独立噪声。这提供一个可控学习问题。训练程序只拿价格和数量，拿不到模拟器的压力状态；真实行情是否存在这种强度的信号，需要另外实验。

## 2. 以决策时刻定义输入和目标

令 $t$ 表示最后一个已收到快照的行号，窗口 $W=12$，标签期限 $H=4$。输入和收益定义为

$$
X_t=[x_{t-11},\ldots,x_t],\qquad
m_t=\frac{b_t^{(1)}+a_t^{(1)}}2,\qquad
r_{t,4}=10^4\left(\frac{m_{t+4}}{m_t}-1\right).
$$

收益单位是 bps，1 bp 等于万分之一。回归目标为 $r$；需要方向时可以再定义上涨、下跌和平价。本部分计分把 $|r|\leq0.01$ bp 归入平价，这只是合成数据中的数值容差，不是交易成本门槛。

![输入窗口在决策点结束；未来标签终点只在离线标注时读取，不能进入模型输入。](/representation-learning/figures/market-data-timeline.svg)

[打开时间线原图](/representation-learning/figures/market-data-timeline.svg)

预测中间价和预测可成交收益需要不同标签。买入按卖价、卖出按买价，还涉及手续费、延迟、成交量与排队位置。本部分先验证预测任务，未计算策略盈亏。

## 3. 四个事件不等于固定毫秒数

这里 $H=4$ 指四条后续快照。交易活跃时它可能很短，安静时则更长。若业务要求未来 500 ms，应在时间戳上查找对应目标，并定义使用首条不早于目标时刻的报价，还是其他采样规则；还需限制报价陈旧时间。

同样，`exchange_us` 不等于模型可见时刻。真实接入可能乱序、有延迟和重传。本例检查最后一条输入的接收时间早于标签事件时间；固定 2 ms 延迟让这条检查容易成立，未模拟整条生产行情链路。

## 4. 切分的是整个信息区间

一个样本支持区间为 $[t-W+1,t+H]$。在第 192 行切分时，只检查 $t<192$，仍会保留四个标签越界的训练样本。

本例采用较严格的协议：训练、验证、测试各段只保留输入与标签全部落在段内的窗口。每个长度为 $N$ 的连续段保留 $N-W-H+1$ 个样本。段长 192、96、96，得到 177、81、81。

<<< @/public/representation-learning/code/market-data-and-targets.py#windows

部署在未来第一刻时可以利用此前已知历史；完整输入区间不相交是本例为便于审计采用的更保守设定。无论是否允许测试窗口借用历史，训练标签和预训练目标都应在训练截止前结束。gap 的长度要按实际时间、窗口与标签支持决定，不能机械复制“空四行”。

归一化、缺失值填补和特征选择也属于拟合过程。先切分，再用训练数据拟合参数，验证与测试复用；居中滚动平均、反向填充等步骤可能把未来带进当前输入。

## 5. 先验证数据管道

脚本故意制造交叉盘口、负数量、档位错序、重复序号和 NaN，确认五种情况全部被拦截；再手算首个标签，并检查两个切分之间的支持区间没有交集。

<<< @/public/representation-learning/code/market-data-and-targets.py#audit

<<< @/public/representation-learning/outputs/market-data-and-targets.txt

![严格切分留下 177、81、81 个窗口；同为四个事件的标签期限在实际毫秒数上仍会变化。](/representation-learning/figures/market-data-and-targets-experiment.svg)

[打开原尺寸实验图](/representation-learning/figures/market-data-and-targets-experiment.svg)

左图展示边界处理的样本成本；右图展示时间尺度的变化。本次四事件期限最短约 187 ms、最长约 576 ms，说明固定事件数和固定时长对应不同问题。这是一次确定性管道检查，没有训练模型。

## 6. 自己的 CSV：先跑通 16 行往返

下载并解压[完整实验包](./setup.md#first-notebook)，在解压后的 `representation-learning` 目录运行。命令使用已经安装本书依赖的 Python；Windows 未激活环境时把 `python` 换成 `.venv\Scripts\python.exe`。

```sh
python code/market-data-and-targets.py --export-csv teaching-book.csv
python code/market-data-and-targets.py --csv teaching-book.csv
```

第一条生成 **16 行合成教学记录**，第二条实际读回并送入 `make_windows`。脚本还会继续执行原有 384 行管道检查；`Own CSV` 行才对应你传入的文件，两者分别报告。

CSV 一行一个三档聚合快照，字段恰为以下 17 列；列顺序可改变，列名保持一致。一个文件只放一个资产的一个连续片段；`day` 是该片段的整数标识，`tick` 是恒定的正数。

| 字段组 | CSV 列名 | 读取后 |
| --- | --- | --- |
| 片段与最小报价单位 | `day, tick` | 各一个标量 |
| 排序和时间 | `seq, exchange_us, receipt_us` | 各 `[N]` 整数，时间单位微秒 |
| 买价 | `bid_1, bid_2, bid_3` | `[N,3]` 浮点 |
| 卖价 | `ask_1, ask_2, ask_3` | `[N,3]` 浮点 |
| 买量 | `bid_qty_1, bid_qty_2, bid_qty_3` | `[N,3]` 浮点 |
| 卖量 | `ask_qty_1, ask_qty_2, ask_qty_3` | `[N,3]` 浮点 |

教学文件的第 i 行（i 从 0 开始）：买一 `100+0.01*i`，卖一比买一高 0.02；其他档各相差一个 tick。买量固定为 30／20／10，卖量固定为 10／20／10，事件间隔 100,000 μs，接收延迟 2,000 μs。这一规则明确生成全部 16 行，没有省略掉需要读者补造的记录。

| 行号 | 买一 | 卖一 | 中间价 | exchange_us | receipt_us | 用途 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 100.00 | 100.02 | 100.01 | 0 | 2,000 | 输入起点 |
| 11 | 100.11 | 100.13 | 100.12 | 1,100,000 | 1,102,000 | 最后输入／决策 |
| 15 | 100.15 | 100.17 | 100.16 | 1,500,000 | 1,502,000 | 未来标签终点 |

由此得到 **一个 `[1,12,12]` 输入窗口**，未来收益 $10^4(100.16/100.12-1)\approx3.995206$ bps。最后输入已接收，再到未来标签事件，满足可见性断言；中间第 12～14 行不属于输入。读取用 float64 保留小数精度，原有合成实验继续保持原来的 float32 口径。

<<< @/public/representation-learning/code/market-data-and-targets.py#csv_adapter

`read_book_csv(path)` 就是替换模拟器的入口：它返回与 `make_session` 相同字段的字典，随后调用 `make_windows(book)`。时间与序号直接按整数解析；缺列、混片段、NaN、非法 tick、重复序号都有实际坏文件测试。若不满足接收时刻与目标时间关系，读取阶段也会拒绝。

**动手：**先不要改列名，只把第 15 行的三档买卖价格同时降低 0.08，再重读；输入窗口应不变，首个未来收益应变负。第 19～21 章仍使用各自的合成器；本例提供输入契约与切窗入口，批量真实行情训练还需按日期／资产组织训练、验证与测试。

## 7. 接到你自己的数据时替换什么

保留窗口、标签和断言，先把数据源映射到本章字段：统一价格和数量单位，按资产与连续交易片段排序，处理增量重建、序号缺口与停牌。若只有定期快照，就把它当快照分析，不推断中间发生了哪些逐笔事件。

记录原始文件摘要、交易日、资产、时区、接收时间语义、缺档处理、窗口和标签版本。优先抽几个窗口人工核对，确认预测时点与未来标签，再扩大训练量。

## 本章结论

先确定模型在决策时能看到什么，再定义未来标签。完整支持区间、接收时刻和坏数据检查让后续比较建立在同一个任务上。

::: warning 常见误区
事件数期限和毫秒期限不同。快照不能还原逐笔过程；实际数据源的缺档、锁盘和时间语义需单独映射。中间价标签仍需与成交和成本区分。
:::

## 检查理解

1. 为什么仅按 t 切分会泄漏？

   <details><summary>参考答案</summary>

   标签终点在 t+H，训练决策时刻虽早于边界，标签仍可能读取边界后的价格。应按标签区间清除。

   </details>

2. 严格切分后每段少了多少窗口？

   <details><summary>参考答案</summary>

   每段长度 N 留下 N−W−H+1 个，损失开头 W−1 和结尾 H 个。本例 W=12、H=4，共少15个。

   </details>

3. 若只有交易所时间，能否直接确认在线可见性？

   <details><summary>参考答案</summary>

   还需要接收延迟、排序与链路语义。只有事件时间的离线实验应记录这一可见性假设。

   </details>

## 参考资料

- [Nasdaq TotalView-ITCH 5.0 规范](https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/NQTVITCHSpecification.pdf)：逐笔消息、订单引用号、价格和纳秒时间字段；本例未实现该协议。
- [scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)：按时间分割与 gap 接口。
- Zhang et al., [DeepLOB](https://arxiv.org/abs/1808.03668)：限价订单簿与未来价格变化预测；本例未复现其标签或训练。

继续阅读：[第 19 章：盘口、订单流与人工表征 →](./order-book-features.md)。
