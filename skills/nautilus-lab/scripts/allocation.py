"""Cash-only, fractional, common-calendar portfolio experiment."""

import argparse
import json
import math
from pathlib import Path

from lab import ROOT, check_bars, evaluate, load_csv
from performance import CAPITAL, path_stats, returns
from quant_lab import action_for
from study import STRATEGIES, TEMPLATES, market

UNIT = 1_000_000


def corr(x, y):
    a, b = sum(x) / len(x), sum(y) / len(y)
    scale = math.sqrt(sum((v - a) ** 2 for v in x) * sum((v - b) ** 2 for v in y))
    return sum((u - a) * (v - b) for u, v in zip(x, y)) / scale if scale else None


def targets(bars, name, fast, slow):
    series = None
    if name in TEMPLATES:
        source = (ROOT / f"assets/{name}.py").read_text(encoding="utf-8")
        series = evaluate(source, tuple(b["close"] / 100 for b in bars), fast, slow)
        name = "python"
    active = False
    schedule = []
    for i in range(len(bars)):
        action = action_for(bars, i, name, fast, slow, series)
        if action:
            active = action > 0
        schedule.append(active)
    return schedule


def account(dates, assets, weights, decisions, fee, slip, interval, periods):
    cash = CAPITAL
    positions = [0] * len(assets)
    contribution = [0] * len(assets)
    equity, orders = [], []
    costs = 0
    for i, date in enumerate(dates):
        # At open we only know the previous close's target. Trade only on a change or rebalance.
        if i and (
            i == 1
            or (interval and (i - 1) % interval == 0)
            or any(d[i - 1] != d[i - 2] for d in decisions)
        ):
            px = [bars[i]["open"] for bars in assets]
            value = cash + sum(q * p // UNIT for q, p in zip(positions, px))
            desired = [
                value * w * UNIT // (100 * p) if d[i - 1] else 0
                for w, p, d in zip(weights, px, decisions)
            ]
            delta = [v - q for v, q in zip(desired, positions)]
            for side in (-1, 1):
                cash_pool = cash
                need = sum(max(n, 0) * p for n, p in zip(delta, px))
                for k, n in enumerate(delta):
                    if n * side <= 0:
                        continue
                    price = px[k] + side * ((px[k] * slip + 5000) // 10000)
                    qty = abs(n)
                    if side == 1:
                        # Proportional allocation with a fixed budget per leg avoids order-dependent leverage.
                        budget = cash_pool * (qty * px[k]) // need
                        qty = min(qty, budget * UNIT * 10000 // (price * (10000 + fee)))
                    amount = (qty * price + UNIT // 2) // UNIT
                    charge = (amount * fee + 5000) // 10000
                    if side == 1 and amount + charge > budget:
                        qty = (budget - 1) * UNIT * 10000 // (price * (10000 + fee))
                        amount = (qty * price + UNIT // 2) // UNIT
                        charge = (amount * fee + 5000) // 10000
                    if qty <= 0 or not amount:
                        continue
                    cost = amount * side + charge
                    cash -= cost
                    costs += charge
                    positions[k] += qty * side
                    contribution[k] -= cost
                    orders.append([date, k, side, qty, price, charge, cash])
                    if cash < 0 or positions[k] < 0:
                        raise ValueError("拒绝透支或卖空")
        marked = [q * a[i]["close"] // UNIT for q, a in zip(positions, assets)]
        total = cash + sum(marked)
        if not 0 < total <= 8e11 or any(n > 9_000_000_000_000_000 for n in positions):
            raise ValueError("组合超出精确记账范围")
        equity.append(total)
    stats = path_stats(dates, equity, periods)
    stats.update(
        cash=cash,
        positions=positions,
        fees=costs,
        orders=orders,
        values=marked,
        contribution=[x + y for x, y in zip(marked, contribution)],
    )
    return stats


def portfolio(legs, fee=5, slip=3, interval=30, fast=5, slow=20, periods=365):
    if (
        not 2 <= len(legs) <= 6
        or any(type(x) is not int for x in [fee, slip, interval, fast, slow, periods])
        or not (
            0 <= fee <= 100 and 0 <= slip <= 100 and interval in (0, 7, 30, 90) and periods in (252, 365)
        )
    ):
        raise ValueError("需要 2 至 6 个资产，费率和滑点须为 0 至 100 bp 的整数")
    weights = [a["weight"] for a in legs]
    if not all(type(w) is int and 0 < w <= 100 for w in weights) or sum(weights) > 100:
        raise ValueError("各权重须为正整数，总和不超过 100%")
    tables = []
    for leg in legs:
        if leg["strategy"] not in STRATEGIES[:-1]:
            raise ValueError("组合仅使用策略库中的已知策略")
        check_bars(leg["bars"])
        tables.append({b["date"]: b for b in leg["bars"]})
    dates = sorted(set.intersection(*(set(t) for t in tables)))
    if not 1 <= fast < slow < len(dates) - 1:
        raise ValueError("共同日期不足。需要 0 < 短窗 < 长窗 < 共同日线数减一")
    assets = [[t[d] for d in dates] for t in tables]
    changes = [returns([b["close"] for b in series])[1:] for series in assets]
    matrix = [[corr(x, y) for y in changes] for x in changes]
    signals = [targets(a, l["strategy"], fast, slow) for a, l in zip(assets, legs)]
    run = account(dates, assets, weights, signals, fee, slip, interval, periods)
    base = account(dates, assets, weights, [[True] * len(dates)] * len(legs), fee, slip, 0, periods)
    return {"dates": dates, "matrix": matrix, "run": run, "base": base}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--leg", nargs=3, action="append", metavar=("ASSET", "PERCENT", "STRATEGY"))
    p.add_argument("--output", type=Path)
    for k, v in {"fee": 5, "slip": 3, "interval": 30, "fast": 5, "slow": 20, "periods": 365}.items():
        p.add_argument("--" + k, default=v, type=int)
    a = vars(p.parse_args())
    choices = a.pop("leg") or [("eth", "60", "hold"), ("btc", "40", "hold")]
    out = a.pop("output")

    def dataset(path):
        if path in ("eth", "btc"):
            return market(path)
        if Path(path).stat().st_size > 1024 * 1024:
            raise ValueError("CSV 超过 1 MB")
        return load_csv(path)

    result = portfolio(
        [{"bars": dataset(n), "weight": int(w), "strategy": s} for n, w, s in choices], **a
    )
    if out:
        with out.open("x", encoding="utf-8") as f:
            json.dump(result, f, allow_nan=False)
    print(
        json.dumps(
            {
                "days": len(result["dates"]),
                "matrix": result["matrix"],
                "strategy": result["run"]["net"],
                "benchmark": result["base"]["net"],
                "worst": result["run"]["worst"],
                "contributionCents": result["run"]["contribution"],
                "feesCents": result["run"]["fees"],
            }
        )
    )
