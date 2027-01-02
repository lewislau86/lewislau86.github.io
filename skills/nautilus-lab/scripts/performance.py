"""Auditable single-account statistics. Money and trade P/L are in cents."""

import math
from statistics import mean, stdev

CAPITAL = 10_000_000


def returns(equity, initial=CAPITAL):
    return [now / last - 1 if last else 0 for last, now in zip([initial] + equity, equity)]


def path_stats(dates, equity, periods):
    if periods not in (252, 365) or len(equity) != len(dates) or len(equity) < 3:
        raise ValueError("检查年化口径和权益序列")
    change = returns(equity)
    n = len(change)
    net = equity[-1] / CAPITAL - 1
    # Suppress annualized estimates for very short runs and unrepresentable extrapolations.
    annual = (1 + net) ** (periods / n) - 1 if n >= 30 else None
    sd = stdev(change)
    downside = math.sqrt(mean(min(x, 0) ** 2 for x in change))
    peak, longest, duration = CAPITAL, 0, 0
    drawdown, months, rolling = [], {}, []
    for i, (date, value) in enumerate(zip(dates, equity)):
        peak = max(peak, value)
        duration = duration + 1 if value < peak else 0
        longest = max(longest, duration)
        drawdown.append(value / peak - 1)
        key = date[:7]
        months[key] = (1 + months.get(key, 0)) * (1 + change[i]) - 1
        if i >= 29:
            start = equity[i - 30] if i >= 30 else CAPITAL
            rolling.append(value / start - 1 if start else None)
    worst = min(drawdown)
    return {
        "net": net,
        "annual": annual,
        "volatility": sd * math.sqrt(periods) if n >= 30 else None,
        "sharpe": mean(change) * math.sqrt(periods) / sd if sd and n >= 30 else None,
        "sortino": mean(change) * math.sqrt(periods) / downside if downside and n >= 30 else None,
        "calmar": annual / -worst if worst and annual is not None else None,
        "worst": worst,
        "longest": longest,
        "underwater": duration,
        "drawdown": drawdown,
        "months": months,
        "rolling": rolling,
        "equity": equity,
    }


def performance(bars, result, periods):
    dates = [x["date"] for x in bars]
    out = path_stats(dates, result["equity"], periods)
    settled = []
    entry = None
    for index, side, qty, price, fee, _ in result["orders"]:
        if side == "buy":
            entry = (index, qty * price + fee)
        else:
            settled.append(
                {"start": dates[entry[0]], "end": dates[index], "pnl": qty * price - fee - entry[1]}
            )
            entry = None
    pnl = [x["pnl"] for x in settled]
    wins = [x for x in pnl if x > 0]
    losses = [-x for x in pnl if x < 0]
    streak = max_streak = 0
    for x in pnl:
        streak = streak + 1 if x < 0 else 0
        max_streak = max(max_streak, streak)
    out.update(
        closed=settled,
        streak=max_streak,
        fills=len(result["orders"]),
        fees=result["fee"],
        winRate=len(wins) / len(pnl) if pnl else None,
        profitFactor=sum(wins) / sum(losses) if losses else None,
        topShare=max(wins) / sum(wins) if wins else None,
        unrealized=result["qty"] * bars[-1]["close"] - entry[1] if entry else 0,
    )
    return out
