"""可复现的日线实验。只用标准库，不连接券商或调用 NautilusTrader。

python3 quant_lab.py                         # 输出三组实验的摘要
python3 quant_lab.py --csv prices.csv        # 读取实验室下载的日线数据
python3 quant_lab.py --write samples.json    # 重建站内合成行情
"""
import argparse
import csv
import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

# 百分之一货币单位记账。合成序列用于观察算法，日历日不代表交易所开市日。
def samples():
    sets = []
    for k, (title, drifts) in enumerate([
        ("趋势与反转", [21, 32, -35, -12, 42, 15]),
        ("区间震荡", [0, 0, 0, 0, 0, 0]),
        ("跳空与修复", [15, 8, 9, -30, 25, 33]),
    ]):
        rng = random.Random(430 + k)
        rows, close = [], 10000
        for i in range(240):
            gap = -1450 if k == 2 and i == 115 else rng.randint(-45, 45)
            op = close + gap
            drift = drifts[i // 40] + ((10000 - op) // 7 if k == 1 else 0)
            close = op + drift + rng.randint(-115, 115)
            high = max(close, op) + rng.randint(5, 95)
            low = min(close, op) - rng.randint(5, 95)
            assert low > 0
            rows.append(dict(date=str(date(2025, 1, 1) + timedelta(days=i)), open=op,
                             high=high, low=low, close=close))
        sets.append(dict(title=title, bars=rows))
    return sets


def load_csv(path):
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            stamp = date.fromisoformat(row["date"]).isoformat()
            if rows and stamp <= rows[-1]["date"]:
                raise ValueError("日期需严格递增")
            prices = {key: Decimal(row[key]) * 100 for key in ("open", "high", "low", "close")}
            if not all(0 < x <= 100000000 and x == int(x) for x in prices.values()):
                raise ValueError("价格须为正数，最多两位小数且不超过 100 万")
            if not prices["low"] <= min(prices.values()) <= max(prices.values()) <= prices["high"]:
                raise ValueError("最高价或最低价错误")
            rows.append(dict(date=stamp, **{key: int(x) for key, x in prices.items()}))
    return rows


def simulate(bars, strategy="ma", fast=5, slow=20, fee=5, slip=3, exposure=90, series=None):
    """信号收盘后确定，次日开盘模拟成交。仅做多，最多一个仓位。"""
    if not (3 <= len(bars) <= 3000 and (strategy == "hold" or 1 <= fast < slow < len(bars))
            and 1 <= exposure <= 100 and
            0 <= fee <= 100 and 0 <= slip <= 100 and strategy in ("ma", "breakout", "hold", "python")):
        raise ValueError("检查窗口、策略、样本长度或费率")
    def cost(n, rate):
        return (n * rate + 5000) // 10000

    cash, qty, peak, worst, paid = 10000000, 0, 10000000, 0, 0
    orders, equity, signals = [], [], []
    pending = None
    for i, bar in enumerate(bars):
        if pending:
            direction = 1 if pending == "buy" else -1
            price = bar["open"] + direction * cost(bar["open"], slip)
            size = (cash * exposure // 100 * 10000 // (price * (10000 + fee))
                    if direction == 1 else qty)
            commission = cost(price * size, fee)
            if size:
                cash -= direction * price * size + commission
                qty += direction * size
                paid += commission
                orders.append([i, pending, size, price, commission, cash])
            pending = None
        value = cash + qty * bar["close"]
        if value > 8 * 10**11 or cash < 0:
            raise ValueError("数据超出精确记账范围")
        peak = max(peak, value)
        worst = max(worst, 1 - value / peak)
        equity.append(value)
        if strategy == "python":
            action = series[i][0]
            if not qty and action == 1:
                pending = "buy"
            if qty and action == -1:
                pending = "sell"
        elif strategy == "hold":
            if i == 0:
                pending = "buy"
        elif strategy == "ma" and i + 1 >= slow:
            spread = (sum(x["close"] for x in bars[i+1-fast:i+1]) * slow
                      - sum(x["close"] for x in bars[i+1-slow:i+1]) * fast)
            if not qty and spread > 0:
                pending = "buy"
            elif qty and spread < 0:
                pending = "sell"
        elif strategy == "breakout" and i >= slow:
            if not qty and bar["close"] > max(x["high"] for x in bars[i-slow:i]):
                pending = "buy"
            elif qty and bar["close"] < min(x["low"] for x in bars[i-fast:i]):
                pending = "sell"
        signals.append(1 if pending == "buy" else -1 if pending == "sell" else 0)
    return dict(signals=signals, equity=equity, orders=orders, cash=cash, qty=qty, fee=paid,
                drawdown=worst, pending=pending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--strategy", choices=["ma", "breakout", "hold"], default="ma")
    for name, default in (("fast", 5), ("slow", 20), ("fee", 5), ("slip", 3), ("exposure", 90)):
        parser.add_argument("--" + name, type=int, default=default)
    args = vars(parser.parse_args())
    out, source = args.pop("write"), args.pop("csv")
    if out:
        out.write_text(json.dumps(samples(), ensure_ascii=False, separators=(",", ":"))+"\n",
                       encoding="utf-8")
    for data in ([dict(title=str(source), bars=load_csv(source))] if source else samples()):
        result = simulate(data["bars"], **args)
        print(data["title"], "期末权益 %.2f" % (result["equity"][-1]/100),
              "最大回撤 %.2f%%" % (-100 * result["drawdown"] or 0), "成交笔数", len(result["orders"]))
