---
name: nautilus-lab
description: 使用本地 Python 驱动 NautilusTrader 量化实验室。适用于编写日线指标和策略、回测本机 CSV 或 ETH 历史行情、参数扫描、样本外与过拟合诊断、核对网页导出的订单回放任务。仅用于离线研究，不下实盘单。
---

# NautilusTrader 量化实验室

从本 Skill 目录运行命令，用户的输入和新建的策略、报告使用绝对路径。先确认使用哪段行情和哪些交易假设。没有指定时用随包 ETH/USDT 现货日线和默认参数，并注明采用了示例设置。执行脚本后，根据输出回答，不凭代码猜测结果。

## 选择任务

- 回测或诊断用 `python3 scripts/lab.py`。添加 `--csv /path/bars.csv` 使用本机文件，或用 `--sample trend|range|gap` 做合成实验。策略为 `--strategy ma|breakout|hold`，默认双均线。数字参数 `--fast 5 --slow 20 --fee 5 --slip 3 --exposure 90` 分别控制窗口、单边费率与滑点（bp）、仓位百分比。用 `--help` 查看选项。
- 编写策略先读 [动量模板](assets/momentum.py) 或 [均值回归模板](assets/reversion.py)，在用户工作区另存 .py，跑 `python3 scripts/lab.py --python /path/strategy.py`。同一源码可以粘到网页。用已知短序列验证边界和预热。只写 `indicator(close, fast, slow)` 和 `signal(close, fast, slow, value)`，前者返回数值或 None，后者用 1、-1、0 表示入场、离场、保持。close 是截至当日的收盘价元组。支持局部赋值、切片、条件、四则运算、abs/min/max/sum/len/round/sqrt，不支持导入或循环。只运行可信代码，不直接用解释器执行外来策略。
- 选参用 `python3 scripts/lab.py --scan --short 3,5,10 --long 15,20,30 --split 70`。按用户需要带上同一份数据、策略和费用参数。锁定训练排名第一的窗口后，用相同命令加 `--validate` 查看尾段。两段分别从空仓预热，训练期末权益排序，平手时优先回撤较小和窗口较短者。报告切分日期、候选数、训练中位数、冠军、验证期表现及同区间买入持有。不同长度区间用 30 日等效收益比较。留意小样本、冠军孤立和成本敏感性。看过留出段再调参就失去独立性，换未观察数据才能复核。单次表现不足以认定或排除过拟合。
- 原生重放先用 Python 3.12 的独立环境安装 `python -m pip install nautilus_trader==1.231.0`，也可用 `uv run --python 3.12 --with nautilus_trader==1.231.0 scripts/lab.py` 代替下列命令的前两项。对网页下载的任务执行 `python scripts/lab.py --job /path/job.json --native /path/report.json`。输出文件须为新路径，保留报告供网页同一配置导入。直接在回测命令后加 `--native /path/report.json` 可验证本地策略，也可加 `--export /path/job.json` 保存信号。未运行依赖、报错或 matched 为假时不能称原生一致。给验证命令直接加 `--validate --export /path/validation-job.json --native /path/validation-report.json` 即可只重放验证段。settings 展示入选参数。报告中 orders 为从零起算的日序号、方向、数量、成交价分、手续费分，日期对应 fillDates，equity 和 cash 单位为分。

## 解释口径

CSV 首行为 `date,open,high,low,close`，日期 YYYY-MM-DD 严格升序，3–3000 行，最多两位小数。内置 [历史数据](assets/eth-usdt.json) 来自 Binance 官方公开月包，UTC 2023–2025，记录下载目录与各包校验值。输入只在本机脚本中处理。不要读取交易密钥、联系交易所、上传文件或把私有代码和行情写进公开仓库。使用远程模型时先确认哪些摘要允许外发。

起始 100000，单品种整数单位只做多，收盘决定信号，下一根开盘按资金比例预留手续费执行，收盘盯市，末日不强平。净收益和回撤为小数，乘 100 才是百分数。对照 withoutCost 时数量也可能变化。核对最早一笔分歧再解释。原生端用 BacktestEngine、LAB.SIM 教学品种和现金账户，每日开收两次报价，开盘买卖价加入滑点。网页只导出行情与信号，原生端重新发单、撮合和计费。它检验的是执行与记账，不能证明信号有效或复制真实交易所的深度、交易限制与延迟。
