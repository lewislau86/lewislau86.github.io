---
title: "第 28 章：报告、统计与可视化"
description: 回测结束后 BacktestResult 里有什么；Portfolio 的统计怎样由 PortfolioAnalyzer 算出，三类统计各用什么输入；仓位收益和组合收益两条收益序列的区别；夏普比率、盈亏比、期望值等指标的具体公式和几个容易误解的细节；怎样写自定义统计；Python 的 ReportProvider 报表和 Plotly 业绩报告。
---

# 第 28 章：报告、统计与可视化

[全书目录](./index.md) · [上一章](./behavioral-models.md) · [下一章](./tokio-runtime.md)

::: tip 本章学习目标
能说出一次回测结束后有哪些结果可看、各自从哪里来；能解释三类统计（盈亏、收益、一般）分别用什么数据计算；知道统计用的收益序列在什么条件下是“组合日收益”、什么条件下退回“仓位收益”；能手算胜率、期望值、夏普比率，知道 NautilusTrader 的夏普比率不扣无风险利率、盈亏比是用收益而不是盈亏算的；会注册一个自定义统计；知道报表和业绩报告目前只在 Python 里有。

**源码版本：** `develop` 分支，提交 `364254f`（2026-11-18）。分析器和统计在 `crates/analysis/src/`（`analyzer.rs`、`statistic.rs`、`statistics/`），回测结果在 `crates/backtest/src/result.rs` 和 `engine.rs`（`get_result`、`log_post_run`），仓位收益在 `crates/model/src/position.rs`，报表和业绩报告在 `python/nautilus_trader/analysis/`（`reporter.py`、`tearsheet.py`）。

**对应官方文档：** [Reports](https://nautilustrader.io/docs/latest/concepts/reports/) · [Portfolio](https://nautilustrader.io/docs/latest/concepts/portfolio/)（Portfolio statistics、Returns 两节） · [Visualization](https://nautilustrader.io/docs/latest/concepts/visualization/)

**前置：** [第 22 章 · Portfolio：净头寸、盈亏与账户状态](./portfolio.md)、[第 24 章 · BacktestEngine 与 BacktestNode](./backtest-engine.md)。
:::

第 24 章的回测跑完后，`get_result()` 返回一个 `BacktestResult`，日志里还会打印一段“PORTFOLIO PERFORMANCE”。这一章看这些数字是怎样算出来的，以及怎样把它们变成表格和图。

主线例子用两组小数字，方便手算：一个 10 万美元的账户先后平掉了四个仓位，已实现盈亏依次是 +120、-50、+80、-30 美元；另有三天的组合日收益 +1%、-0.5%、+0.2%。

::: tip 动手验证
在[量化实验室](./lab.md)固定双均线结果，再用通道突破跑一组。切换「权益」和「回撤」，找出权益距此前峰值跌幅最大的一天。它一定是权益最低的一天吗？
:::

## 1. 跑完以后有什么 {#outputs}

`BacktestResult` 的字段分三组：

- **运行信息**：交易员 ID、实例 ID、运行配置 ID、运行 ID、运行的实际开始和结束时间（墙上时间）、回测数据的起止时间、迭代次数、事件数、订单数、仓位数（含快照）。注意 `elapsed_time_secs` 是**回测数据覆盖的时间跨度**（回测结束时间减开始时间），不是程序运行了多久；运行耗时要用 `run_finished - run_started`。
- **摘要** `summary`：一张字符串字典，有订单的开、平、仿真、在途数量，仓位的开、平、快照数量，每个场所账户的类型、基础货币和各币种余额。
- **统计**：`stats_pnls`（按币种，再按统计名）、`stats_returns`、`stats_general`，以及统计所用的收益序列 `returns_series`。

三类统计都来自 `Portfolio.statistics()`（第 22 章第 7 节）。`BacktestEngineConfig.run_analysis` 默认是 `true`，这时 `end()` 之后会把这三类统计打印到日志里，标题是 `PORTFOLIO PERFORMANCE`。

## 2. 统计从哪里来 {#analyzer}

Portfolio 内部有一个 `PortfolioAnalyzer`。调用 `statistics()` 时，Portfolio 把这些数据交给它：

- 每个账户的**初始余额**和**当前余额**；
- 缓存里的所有仓位，加上仓位快照（NETTING 下同一个 ID 的历史轮次，第 6 章）；
- 每个仓位平仓时记录下来的已实现盈亏（第 22 章第 4 节）；
- 组合快照（每日权益曲线，第 22 章第 7 节）。

分析器把它们整理成三种输入，每个统计按自己实现了哪个方法，归入对应的类别：

| 统计方法 | 输入 | 归入 |
| --- | --- | --- |
| `calculate_from_realized_pnls` | 某个币种按时间排列的每笔已实现盈亏 | `stats_pnls` |
| `calculate_from_returns` | 收益序列（第 3 节） | `stats_returns` |
| `calculate_from_positions` | 仓位和仓位快照 | `stats_general` |

一个统计可以实现多个方法，就会出现在多个类别里。除了注册的统计，盈亏类别里总有两项：`PnL (total)` 和 `PnL% (total)`，后者是 `(当前余额 + 未实现盈亏 - 初始余额) ÷ 初始余额 × 100`。

Portfolio 默认注册 20 个统计（`PortfolioAnalyzer::default`）：

- **按已实现盈亏**：最大、平均、最小盈利（`Max/Avg/Min Winner`），最小、平均、最大亏损（`Min/Avg/Max Loser`），期望值 `Expectancy`，胜率 `Win Rate`；
- **按收益**：年化波动率、偏度、峰度，平均收益、平均亏损收益、平均盈利收益，夏普比率、索提诺比率、尾部比率、盈亏比 `Profit Factor`、风险收益比 `Risk Return Ratio`；
- **按仓位**：多头比例 `Long Ratio`。

官方文档只说默认集合“包括”胜率、盈亏比、夏普比率和多头比例，完整列表要看源码。最大回撤 `MaxDrawdown`、卡玛比率、CAGR 等另外 14 个统计虽然已经实现，但默认没有注册，需要自己调用 `register_statistic` 加上。

## 3. 两条收益序列 {#returns}

收益类的统计用哪条序列，结果会很不一样。分析器维护两条：

- **仓位收益**：每个仓位平仓时记一个点，时间是平仓时间，值是这个仓位的 `realized_return`，即“按方向算的价格变动 ÷ 开仓均价”：多头是 `(平仓均价 - 开仓均价) ÷ 开仓均价`，空头相反。它只看价格变了百分之几，和仓位大小、杠杆、账户规模都无关。
- **组合收益**：从每日的组合快照算出的账户权益日变化率。一个 10 万美元账户某天赚了 900 美元，这一天的收益约是 0.9%。

规则是：组合快照覆盖**至少两个不同的 UTC 日期**时，用组合收益；否则退回仓位收益。所以一个只跑了 12 分钟的回测（比如第 24 章的例子），收益统计用的是仓位收益；而一个跨好几个月的回测，用的是组合收益。两者的夏普比率可能相差很大，比较两次回测的统计之前，先确认它们用的是同一种序列。

收益类统计在计算前还会做一步**按日合并**：同一个 UTC 日内的多个收益按复利合并成一个日收益。仓位收益如果一天平了很多仓位，也会被合成一个点。

## 4. 手算几个统计 {#examples}

**按已实现盈亏。** 四笔盈亏 +120、-50、+80、-30：

| 统计 | 计算 | 结果 |
| --- | --- | --- |
| 胜率 | 盈利笔数 ÷ (盈利 + 亏损笔数) | 2 ÷ 4 = 0.5 |
| 平均盈利 | (120 + 80) ÷ 2 | 100 |
| 平均亏损 | (-50 - 30) ÷ 2 | -40 |
| 期望值 | 平均盈利 × 胜率 + 平均亏损 × 败率 | 100 × 0.5 - 40 × 0.5 = 30 |
| 合计盈亏 | 求和 | 120 |

盈亏恰好为 0 的仓位既不算盈利也不算亏损，胜率和期望值的分母都不含它们。

**按收益。** 三个日收益 +1%、-0.5%、+0.2%：

- **夏普比率**：`均值 ÷ 样本标准差 × √252`。均值 0.2333%，样本标准差（除以 n-1）0.7506%，结果 `0.3109 × 15.87 ≈ 4.94`。注意两点：它**不扣无风险利率**；`252` 是 `SharpeRatio::new(None)` 的默认周期，可以换成别的值。
- **风险收益比**：同样的 `均值 ÷ 标准差`，但不年化，约 0.311。
- **盈亏比**：`正收益之和 ÷ |负收益之和|` = 1.2% ÷ 0.5% = 2.4。名字叫 Profit Factor，但源码里它实现的是 `calculate_from_returns`，用的是**收益**而不是盈亏，所以它出现在 `stats_returns` 里，而不是 `stats_pnls`。传统意义上“总盈利 ÷ 总亏损”的盈亏比，用第一组数字算是 200 ÷ 80 = 2.5，要自己写一个统计。
- **最大回撤**（需要先注册）：从 1 开始复利累乘，1.01、1.00495、1.00696，峰值 1.01 之后最低点 1.00495，回撤 0.5%，返回值是负数 `-0.005`。

数据不够时，多数统计返回 `NaN`：比如没有任何已实现盈亏时胜率是 `NaN`，只有一个日收益时标准差无法估计，夏普比率是 `NaN`。

## 5. 自定义统计 {#custom}

Rust 里的统计实现 `PortfolioStatistic` trait。要注意一个细节：`calculate_from_returns`、`calculate_from_realized_pnls`、`calculate_from_positions` 三个方法的默认实现会 **panic**，而分析器对每个注册的统计都会调用这三个方法，所以三个都要实现，不支持的类别返回 `None`（只有和基准比较的那个方法默认返回 `None`）。Python 的 `PortfolioStatistic` 则相反，没覆盖的方法不贡献结果。按传统定义算盈亏比：

```rust
#[derive(Debug)]
struct GrossProfitFactor;

impl PortfolioStatistic for GrossProfitFactor {
    type Item = f64;

    fn name(&self) -> String { "Gross Profit Factor".to_string() }

    fn calculate_from_realized_pnls(&self, pnls: &[f64]) -> Option<f64> {
        let profit: f64 = pnls.iter().filter(|p| **p > 0.0).sum();
        let loss: f64 = pnls.iter().filter(|p| **p < 0.0).sum();
        (loss < 0.0).then(|| profit / -loss)       // 没有亏损时返回 None
    }

    // 默认实现会 panic，不支持的类别显式返回 None
    fn calculate_from_returns(&self, _: &Returns) -> Option<f64> { None }
    fn calculate_from_positions(&self, _: &[Position]) -> Option<f64> { None }
}

engine.kernel().portfolio.borrow_mut().register_statistic(Arc::new(GrossProfitFactor));
```

同名的统计会被替换；在运行之前注册，回测结果和运行后的日志里才会有它。统计的计算方法在 Portfolio 持有内部借用时被调用，所以不要在里面再去调用会修改 Portfolio 的方法，否则会 panic；它应该是输入数据的纯函数。Python 里继承 `PortfolioStatistic`，规则相同。

如果要和基准比较（阿尔法、贝塔、信息比率、跟踪误差、上下行捕获率），这些统计实现的是 `calculate_from_returns_with_benchmark`，要用 `PortfolioAnalyzer.get_performance_stats_returns_vs_benchmark()` 并自己传入基准收益序列，Portfolio 的 `statistics()` 不会计算它们。

## 6. 报表 {#reports}

报表是把缓存里的订单、成交、仓位、账户状态转成 pandas `DataFrame`，由 Python 的 `ReportProvider` 生成，回测和实盘用法相同：

| 报表 | 每行是 | 生成方法 |
| --- | --- | --- |
| 订单 | 一张订单 | `generate_orders_report` |
| 已成交订单 | 一张有成交的订单 | `generate_order_fills_report` |
| 成交 | 一笔成交 | `generate_fills_report` |
| 仓位 | 一个仓位（可含快照） | `generate_positions_report` |
| 账户 | 一次账户状态的一个币种余额 | `generate_account_report` |

回测引擎和回测节点都有同名的便捷方法，直接读引擎自己的缓存。生成仓位报表时要把仓位快照一起传进去，否则 NETTING 下同一个 ID 多次开平的历史盈亏会丢失。价格、数量这类字段在报表里是字符串，保留了原始精度，做数值计算前要先转换。

Rust 这边目前没有对应的报表模块：Rust 程序直接从缓存读订单、成交和仓位，自己汇总。

## 7. 业绩报告 {#tearsheet}

`create_tearsheet` 用 Plotly 生成一个独立的 HTML 文件，可以直接在浏览器里打开，也可以导出成静态图片。需要安装 `visualization` 附加依赖（pandas、Plotly、Kaleido）。内置的图表有：运行信息表、统计表、权益曲线（可叠加基准）、回撤、月度收益热力图、收益分布、60 天滚动夏普、年度收益，以及带成交标记的 K 线图。图表和主题都可以注册自定义的。

```python
from nautilus_trader.analysis import create_tearsheet

engine.run()
create_tearsheet(engine=engine, output_path="backtest_results.html")
```

业绩报告里的收益序列和第 3 节的规则一致：有足够的组合快照就用组合收益，否则用仓位收益，再不行退回账户报表。

![回测结果的分析流程：左边是账户余额、仓位与快照、平仓时记录的已实现盈亏、每日组合快照四类输入；中间的 PortfolioAnalyzer 把它们整理成按币种的盈亏序列、收益序列（组合收益优先，否则仓位收益）和仓位列表，分别交给统计的三个计算方法；右边输出为三类统计、BacktestResult、运行后日志，以及 Python 的报表和业绩报告](/nautilus-trader/figures/analysis-pipeline.svg)

怎么读这张图：从左到右是数据的流向。中间三条横线对应第 2 节表格的三行。收益那一行有一个分叉：组合快照够两天就走上面，否则走下面，这决定了右边所有收益类统计的含义。

::: warning 常见误区
- **把 `elapsed_time_secs` 当成程序运行时间。** 它是回测数据的时间跨度。
- **比较两次回测的夏普比率，没注意收益序列不同。** 一次用组合日收益，另一次用仓位收益，数值不可比。
- **以为夏普比率扣了无风险利率。** 没有扣，周期默认 252。
- **把 `Profit Factor` 当成总盈利 ÷ 总亏损。** 源码用的是收益序列。
- **找不到最大回撤。** 它默认没有注册，要先 `register_statistic`。
- **生成仓位报表时不传快照。** NETTING 下的历史轮次会丢失。
- **在自定义统计里调用 Portfolio 的修改方法。** 会因为重复借用而 panic。
- **Rust 自定义统计只实现了一个计算方法。** 另外两个的默认实现会 panic，三个都要写。
:::

## 8. 选参以后，怎样检查过拟合 {#validation}

在[量化实验室](./lab.md)选择 ETH/USDT 和「参数扫描」。默认用较早的 70% 日线训练，剩下的 30% 留作验证。训练阶段只比较各组参数的训练期末权益，持平先看回撤再看较短窗口。锁定第一名后，才在留出的后段运行这组参数。两段都从空仓和相同的初始资金开始，各自预热。样本外验证只描述留出段的表现。

先看训练第一名比中位数高多少，再看相邻组合。单独一个窗口表现突出，可能只是恰好踩中了少数交易。两段长度不同，按「期末权益除以期初权益，取 30 除以天数次方，再减 1」比较 30 日等效收益。再核对验证段的最大回撤、成交笔数和同成本买入持有。把手续费和滑点归零是成本敏感性检查，成本也会改变下单数量。验证段明显退化可能来自过拟合，也可能来自市场变化或成交过少。一次切分无法区分这些原因。

看过验证结果后再换参数，这段数据就已经参与了选择。即便关闭浏览器，之前看过的行情也不会重新变成未知数据。保留实验记录，用新的未观察数据复核。

## 9. 同一条规则，向前滚动三次 {#walk-forward}

先写一个可以被推翻的假设。假设双均线跟随趋势，在三轮验证中至少两轮能跑赢同期买入持有。打开[策略体检](./lab.md?desk=study)，保留 ETH/USDT、单边手续费 5 bp、滑点 3 bp 和 90% 仓位。点击「只看首轮训练」，此时还看不到后段成绩。短窗从 3、5、10 中选，长窗从 15、20、30 中选。先按训练期末权益排序，持平时依次选回撤较浅、短窗较短、长窗较短的组合。

### 每次只向前看一段

这份历史样本有 1,096 根 UTC 日线。前 548 根是第一次训练窗口。锁定规则以后，后 548 根依次分成 182、183、183 根。每验证完一段，训练窗向前移同样的长度。验证从空仓和 100,000 现金重新开始，指标重新预热，收盘给信号，下一根开盘按整数单位成交。基准在每段的首日收盘发出买入信号，采用相同仓位和成本。

| 轮次 | 训练最后一天 | 入选短窗 / 长窗 | 验证区间 | 策略净收益 | 基准净收益 |
| --- | --- | --- | --- | ---: | ---: |
| 1 | 2024-07-01 | 3 / 15 | 2024-07-02 至 2024-12-30 | −9.72% | −1.62% |
| 2 | 2024-12-30 | 3 / 15 | 2024-12-31 至 2025-07-01 | +3.81% | −24.32% |
| 3 | 2025-07-01 | 3 / 30 | 2025-07-02 至 2025-12-31 | −14.73% | +13.57% |

只有第二轮跑赢，最初的假设在这组样本上没有得到支持。三段收益的算术平均为 −6.88%，基准为 −4.12%。每段独立记账，不能把平均数当作连续账户的收益。到第二轮时，第一轮的行情已经发生，可以进入训练窗。第二轮验证段的任何一天都不能用于第二轮选参。

点开每轮的热力图。固定长窗，找最佳短窗左右最近的格子，再固定短窗找上下最近的格子。若第一名远高于这些邻居的中位数，参数稍微变动就可能改写结论。实验室把相差 5 个百分点作为教学提示，不能据此给策略颁发合格证。

### 固定策略经得起费用变化吗

切回「体检清单」。这里对完整区间使用固定的 5 / 20，净收益 +0.29%，最大回撤 −41.85%。最长有 502 根日线收盘未回到此前峰值。把鼠标移到水下曲线的谷底，再向右找回到零的那一天。盈利因子只用已经卖出的轮次，尚未平仓的浮盈亏仍在权益里。

到「压力测试」只改手续费。滑点保持 3 bp，把单边费用提到 20 bp 后，净收益变为 −8.89%。另一个实验把首次买入次日起的开高低收整体下移 20%，重新计算指标和成交。这是人为冲击，不能当作那天真实发生的价格变化。

## 10. 用净贡献核对组合账本 {#portfolio}

[组合回测](./lab.md?desk=portfolio)默认把初始资金的 60% 分配给 ETH，40% 分配给 BTC，两边都选买入持有。先将调仓间隔改为「仅信号切换」，策略与静态基准应重合。再只改成每 30 根调仓。沿用上面的费率和滑点，在同一段历史上，两者净收益分别为 +252.39% 和 +259.24%。调仓改变了持仓路径，也产生费用。

组合只保留所有资产共同的交易日。每根收盘产生目标，下一根开盘先卖出，再按买入需求分配现金，数量精确到百万分之一单位。每个资产的净贡献等于期末持仓市值加上卖出所得，减去买入成本和全部手续费。把各项相加，应当等于期末权益减 100,000。只配九成时，剩下一成留作现金。不要用两条单资产回测的收益简单相加。

日收益相关系数用共同日期的相邻收盘价计算。这个样本中两者的相关系数约为 0.791。两种资产经常同向变动，仍要单独观察组合回撤。导入自己的股票或 ETF 日线时，先统一币种和复权口径，再检查共同日期是否丢掉了重要行情。教学账户不处理整手、汇率、分红或税费。

### 手续费能解释多少差距？ {#cost-attribution}

打开 [AI 研究室](./lab.md?desk=advisor)，选择「主要是手续费吗？」，先做「只做免手续费」。保持 ETH 60%、BTC 40%、每 30 根调仓、滑点 3 bp 不变。原策略和静态持有基准同时从 5 bp 改成零。用基准净收益减策略净收益，得到两次差距。

| 2023–2025 年，共 1,096 根日线 | 原条件 | 免手续费 | 免滑点 |
| --- | ---: | ---: | ---: |
| 落后基准的百分点 | 6.85005 | 6.59621 | 6.69778 |
| 追回原差距的比例 | — | 3.71% | 2.22% |

第一项对照的计算是 $(6.85005-6.59621)/6.85005 \approx 3.71\%$。本题事先约定，追回超过一半才能把这项成本称为主要因素。策略原本持平或领先时不算这个比例。组合多付了 232.54 的手续费，免手续费后却追回 253.84，因为现金余额还会影响后续买入量。两项单因素实验改变的持仓路径不同，追回比例不能相加。

再点「自动研究 · 本机」。观察策略回撤从 2024-12-16 的峰值到 2025-04-08 的谷底达到 51.26%，直到 2025-07-19 才恢复。固定参数把行情等分为三段，每段空仓起步，组合只在一段跑赢。这里没有重新选参，不能替代前文的滚动验证。

试着推翻刚才的结论。在组合回测里把间隔改成 7 根，先以 5 bp 手续费运行，再把手续费单独提高到 100 bp 做压力实验，两次都传入研究室。免手续费分别能追回 11.62% 和 71.79%。只有后一次越过本题阈值。高成本是人为设置的压力条件，不能用来解释原样本。

从单策略入口还能带入图表光标。先点一笔成交，再观察前一天收盘信号与次日开盘成交价。最后一根收盘信号缺少下一次开盘，不能算作成交。研究室始终以同成本持有为基准，固定的 A 组只用于看板对照。

## 本章结论

回测结果由运行信息、摘要和三类统计组成，统计来自 Portfolio 内部的 `PortfolioAnalyzer`：按已实现盈亏算的进 `stats_pnls`，按收益序列算的进 `stats_returns`，按仓位算的进 `stats_general`。收益序列在组合快照覆盖两个以上 UTC 日期时用组合日收益，否则用仓位的价格收益，并且按日复利合并。默认注册 20 个统计，夏普比率不扣无风险利率、按 252 年化，盈亏比用的是收益，最大回撤需要手动注册。自定义统计实现 `PortfolioStatistic` 的某个计算方法后注册即可。报表和 HTML 业绩报告目前由 Python 提供。

## 检查理解

1. 已平仓交易中有 6 笔盈利、4 笔亏损，没有持平交易。胜率是多少？

   <details><summary>参考答案</summary>

   60%。盈利笔数除以已平仓总笔数，即 6 ÷ 10。

   </details>

2. 一个只跑了一个交易日（UTC 同一天）的回测，平了 30 个仓位。夏普比率是多少？为什么？

   <details><summary>参考答案</summary>

   组合快照只覆盖一个 UTC 日期，用不了组合收益，退回仓位收益；30 个仓位的收益都在同一天，按日合并后只剩一个点。一个点算不出样本标准差，夏普比率是 `NaN`。想在日内回测上评估风险调整后的收益，要自己写一个不按日合并的统计，或者用多天的数据。

   </details>

3. 已实现盈亏是 +300、+300、-100、0。胜率、期望值、合计盈亏各是多少？

   <details><summary>参考答案</summary>

   0 不算盈利也不算亏损。胜率 = 2 ÷ 3 ≈ 0.667；平均盈利 300，平均亏损 -100，期望值 = 300 × 2/3 + (-100) × 1/3 ≈ 166.67；合计盈亏 500。注意期望值不是 500 ÷ 4 = 125，因为分母不含盈亏为 0 的那一笔。

   </details>

4. 你想在回测结果里看到最大回撤和一个“按盈亏算的传统盈亏比”。应该怎样做？

   <details><summary>参考答案</summary>

   在运行之前，对引擎的 Portfolio 调用 `register_statistic`，注册内置的 `MaxDrawdown` 和一个自定义统计（实现 `calculate_from_realized_pnls`，返回总盈利 ÷ 总亏损的绝对值）。运行后它们会出现在 `stats_returns` 和 `stats_pnls` 里，也会打印在运行后的日志中。最大回撤是负数，比如 -0.05 表示回撤 5%。

   </details>

## 参考资料

- 官方文档：[Reports](https://nautilustrader.io/docs/latest/concepts/reports/) · [Portfolio](https://nautilustrader.io/docs/latest/concepts/portfolio/) · [Visualization](https://nautilustrader.io/docs/latest/concepts/visualization/)
- 源码：[`crates/analysis/src/analyzer.rs`](https://github.com/nautechsystems/nautilus_trader/blob/develop/crates/analysis/src/analyzer.rs) · [`crates/analysis/src/statistic.rs`](https://github.com/nautechsystems/nautilus_trader/blob/develop/crates/analysis/src/statistic.rs) · [`crates/analysis/src/statistics/`](https://github.com/nautechsystems/nautilus_trader/tree/develop/crates/analysis/src/statistics) · [`crates/backtest/src/result.rs`](https://github.com/nautechsystems/nautilus_trader/blob/develop/crates/backtest/src/result.rs) · [`python/nautilus_trader/analysis/`](https://github.com/nautechsystems/nautilus_trader/tree/develop/python/nautilus_trader/analysis)
- 配图由 `scripts/generate-nautilus-trader-figures.py` 生成。

第四部分到这里结束。第五部分离开历史数据，进入实盘：网络、真实时间和并发。先看所有异步工作共用的那个 Tokio 运行时。[第 29 章：全局 Tokio 运行时](./tokio-runtime.md)。
