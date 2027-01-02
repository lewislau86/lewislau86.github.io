"""Review a simulated account locally from a bounded quote and intent tape."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from performance import CAPITAL


def ledger(tape):
    if (
        not isinstance(tape, dict)
        or set(tape) != {"schema", "mode", "asset", "events", "fee", "slip"}
        or tape["schema"] != "paper/1"
    ):
        raise ValueError("请选择模拟账户 JSON")
    events, mode, asset, fee, slip = (tape[k] for k in ["events", "mode", "asset", "fee", "slip"])
    if (
        mode not in ("live", "history")
        or asset not in ("eth", "btc")
        or not isinstance(events, list)
        or not 1 <= len(events) <= 5000
    ):
        raise ValueError("需要 1 至 5000 条有效记录")
    if any(type(n) is not int or not 0 <= n <= 100 for n in [fee, slip]):
        raise ValueError("费用设置无效")
    cash, qty = CAPITAL, 0
    last, pending, submitted = 0, 0, 0
    equity = peak = CAPITAL
    days = {}
    fills = 0
    orders = []
    for i, event in enumerate(events):
        if not isinstance(event, list) or len(event) != 5 or any(type(v) is not int for v in event):
            raise ValueError("模拟事件格式不正确")
        time, op, close, amount, stamp = event
        if not (
            last < time < 7_258_118_400_000
            and 0 < min(op, close) <= max(op, close) <= 10**8
            and abs(amount) <= 10**6
            and (time <= stamp < 7_258_118_400_000 if amount else stamp == 0)
        ):
            raise ValueError("行情时间、价格或委托数量无效")
        day = datetime.fromtimestamp(time // 1000, timezone.utc).date().isoformat()
        if mode == "history" and day in days:
            raise ValueError("历史回放的每根日线必须在不同日期")
        if day not in days:
            days[day] = {
                "date": day,
                "start": equity,
                "fees": 0,
                "fills": 0,
                "rejected": 0,
                "high": equity,
                "low": equity,
            }
        entry = days[day]
        if pending and time > submitted:
            direction = 1 if pending > 0 else -1
            price = op + direction * ((op * slip + 5000) // 10000)
            total = (price * abs(pending) + 500) // 1000
            commission = (total * fee + 5000) // 10000
            cost = total * direction + commission
            reason = "成交"
            if not total:
                reason = "金额过小"
            elif cash < cost:
                reason = "现金不足"
            elif qty + pending < 0:
                reason = "持仓不足"
            if reason == "成交":
                cash -= cost
                qty += pending
                fills += 1
                entry["fills"] += 1
                entry["fees"] += commission
            else:
                entry["rejected"] += 1
            orders.append(
                {
                    "submitted": submitted,
                    "time": time,
                    "amount": pending,
                    "price": price,
                    "fee": commission if reason == "成交" else 0,
                    "status": reason,
                    "cash": cash,
                    "qty": qty,
                }
            )
            pending = 0
        if amount:
            if pending:
                raise ValueError("仍有待成交委托")
            pending, submitted = amount, stamp
        equity = cash + (qty * close + 500) // 1000
        if equity > 8 * 10**11:
            raise ValueError("超出记账范围")
        peak = max(peak, equity)
        entry.update(
            price=close,
            qty=qty,
            cash=cash,
            equity=equity,
            pnl=equity - entry["start"],
            high=max(entry["high"], equity),
            low=min(entry["low"], equity),
            drawdown=equity / peak - 1 if peak else None,
            pending=pending,
        )
        last = time
    return {"days": list(days.values()), "fills": fills, "orders": orders, "pending": pending}


def review(day):
    risk = []
    if day["rejected"]:
        risk.append("检查下单前的现金、价格与可卖数量。")
    if day["pending"]:
        risk.append("下一次报价前仍有委托，不能提前算入收益。")
    if day["drawdown"] <= -0.1:
        risk.append("回撤已达到 10%，复核仓位和价格变化。")
    if day["fees"] and day["fees"] >= abs(day["pnl"]):
        risk.append("手续费不小于当日净变动的绝对值，复核换手。")
    if day["equity"] and day["qty"] * day["price"] / 1000 > 0.8 * day["equity"]:
        risk.append("超过八成权益集中在单一品种，检查集中风险。")
    return risk or ["对照上一日持仓与今日价格，区分持有损益、成交影响和费用。"]


def daily(tape):
    result = ledger(tape)
    for d in result["days"]:
        d["review"] = review(d)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("journal", type=Path)
    p.add_argument("--date", help="只复盘一个 UTC 日期")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.journal.stat().st_size > 1024 * 1024:
        raise ValueError("账户超过 1 MB")
    tape = json.loads(args.journal.read_text(encoding="utf-8"))
    account = daily(tape)
    lines = [
        "# 模拟账户复盘 · " + tape["asset"].upper() + " / USDT",
        "",
        "历史回放。" if tape["mode"] == "history" else "公开成交价采样，日末指最后一次采样。",
        "",
    ]
    for d in account["days"]:
        if args.date and args.date != d["date"]:
            continue
        lines.extend(
            [
                f"## {d['date']} UTC",
                "",
                (
                    f"期初 {d['start'] / 100:.2f}，期末 {d['equity'] / 100:.2f}，净变动 {d['pnl'] / 100:+.2f}。"
                    f"成交 {d['fills']} 笔，拒单 {d['rejected']} 笔，手续费 {d['fees'] / 100:.2f}。"
                ),
                f"持仓 {d['qty'] / 1000}，现金 {d['cash'] / 100:.2f}，回撤 {d['drawdown']:.2%}。",
                *d["review"],
                "",
            ]
        )
    if len(lines) == 4:
        p.error("没有对应日期")
    text = "\n".join(lines)
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(text)
    print(text)
