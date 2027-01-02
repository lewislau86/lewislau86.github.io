"""Offline lab and shared chronological parameter scan. Prices are integer cents."""
import argparse
import hashlib
import json
import sys
import statistics
from datetime import date
from pathlib import Path

from quant_lab import load_csv, samples, simulate
from research import evaluate

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("date", "open", "high", "low", "close")
DEFAULTS = dict(strategy="ma", fast=5, slow=20, fee=5, slip=3, exposure=90)


def historical():
    obj = json.loads((ROOT / "assets/eth-usdt.json").read_text(encoding="utf-8"))
    return [dict(zip(FIELDS, row)) for row in obj["rows"]]


def check_bars(bars):
    if not 3 <= len(bars) <= 3000:
        raise ValueError("需要 3 至 3000 根日线")
    last = ""
    for bar in bars:
        stamp, op, high, low, close = (bar[k] for k in FIELDS)
        if date.fromisoformat(stamp).isoformat() != stamp or stamp <= last:
            raise ValueError("日期须为升序 YYYY-MM-DD")
        if not all(type(p) is int and 0 < p <= 100000000 for p in [op, high, low, close]):
            raise ValueError("价格精度或范围错误")
        if not low <= min(op, close) <= max(op, close) <= high:
            raise ValueError("OHLC 价格不一致")
        last = stamp


def backtest(bars, settings, source=""):
    series = None
    if settings["strategy"] == "python":
        series = evaluate(source, tuple(b["close"] / 100 for b in bars), settings["fast"], settings["slow"])
    result = simulate(bars, series=series, **settings)
    return result, series


def summary(r):
    return dict(net=r["equity"][-1] / 10000000 - 1, worst=-r["drawdown"],
                trades=len(r["orders"]), fees=r["fee"] / 100, equity=r["equity"][-1] / 100,
                unfilled=r["pending"])


def diagnose(bars, settings, source=""):
    result, _ = backtest(bars, settings, source)
    free, _ = backtest(bars, {**settings, "fee": 0, "slip": 0}, source)
    peak, top, trough, worst = 10000000, 0, 0, 0
    start = 0
    for i, val in enumerate(result["equity"]):
        if val > peak:
            peak, top = val, i
        if val / peak - 1 < worst:
            worst, start, trough = val / peak - 1, top, i
    return {**summary(result), "withoutCost": summary(free)["net"],
            "drawdownDates": [bars[start]["date"], bars[trough]["date"]] if worst else [],
            "daysInvested": sum((o[0] if o[1] == "sell" else -o[0]) for o in result["orders"])
            + (len(bars) if result["qty"] else 0)}


def scan(bars, settings, source, fast, slow, split=70, reveal=False):
    if type(split) is not int or split not in (60, 70, 80) or settings["strategy"] == "hold":
        raise ValueError("请选择有双窗口的策略及有效时间切分")
    cut = len(bars) * split // 100
    if min(cut, len(bars) - cut) < 10:
        raise ValueError("每个区间至少需要 10 根日线")
    if not (1 <= len(fast) <= 6 and 1 <= len(slow) <= 6 and
            all(type(n) is int and 1 <= n <= 2999 for n in fast + slow)):
        raise ValueError("每列输入 1 至 6 个正整数")
    # Only the prefix is passed to every candidate. The tie-break is independent of validation.
    rows = []
    for a in sorted(set(fast)):
        for b in sorted(set(slow)):
            if a < b < min(cut, len(bars) - cut):
                r, _ = backtest(bars[:cut], {**settings, "fast": a, "slow": b}, source)
                rows.append(dict(fast=a, slow=b, **summary(r)))
    if len(rows) < 2:
        raise ValueError("至少需要两组有效组合。短窗 < 长窗 < 较短区间长度")
    rows.sort(key=lambda x: (-x["equity"], -x["worst"], x["fast"], x["slow"]))
    best = rows[0]
    report = dict(cut=cut, rows=rows, median=statistics.median(x["net"] for x in rows))
    if reveal:
        chosen = {**settings, "fast": best["fast"], "slow": best["slow"]}
        test = diagnose(bars[cut:], chosen, source)
        baseline, _ = backtest(bars[cut:], {**settings, "strategy": "hold"})
        report.update(validation=test, benchmark=summary(baseline),
                      train30=(1 + best["net"]) ** (30 / cut) - 1,
                      test30=(1 + test["net"]) ** (30 / (len(bars) - cut)) - 1)
    return report


def tape(bars, signals, settings):
    return dict(schema="nt-lab/1", rows=[[b[k] for k in FIELDS] for b in bars], signals=signals,
                fee=settings["fee"], slip=settings["slip"], exposure=settings["exposure"])


def read_tape(job):
    if not isinstance(job, dict) or set(job) != {"schema", "rows", "signals", "fee", "slip", "exposure"} or job["schema"] != "nt-lab/1":
        raise ValueError("不支持的任务格式")
    rows = job["rows"]
    if not isinstance(rows, list) or any(not isinstance(x, list) or len(x) != 5 for x in rows):
        raise ValueError("任务缺少日线")
    bars = [dict(zip(FIELDS, row)) for row in rows]
    check_bars(bars)
    sig = job["signals"]
    if not isinstance(sig, list) or len(sig) != len(rows) or not all(type(v) is int and -1 <= v <= 1 for v in sig):
        raise ValueError("无效信号")
    for k in ["fee", "slip", "exposure"]:
        if type(job[k]) is not int or not (int(k == "exposure") <= job[k] <= 100):
            raise ValueError("无效参数 " + k)
    return bars


def run_native(job):
    bars = read_tape(job)
    if not ("1970-01-02" <= bars[0]["date"] and bars[-1]["date"] < "2200-01-01"):
        raise ValueError("原生回放支持 1970-01-02 至 2199-12-31")
    args = {key: job[key] for key in ("fee", "slip", "exposure")}
    oracle = simulate(bars, "python", 1, 2, series=[[x] for x in job["signals"]], **args)
    from native import replay
    native = replay(bars, job["signals"], **args)
    fingerprint = json.dumps([job[k] for k in ("rows", "signals", "fee", "slip", "exposure")], separators=(",", ":"))
    native["orderFields"] = ["dayIndex", "side", "quantity", "priceCents", "feeCents"]
    native["fillDates"] = [bars[o[0]]["date"] for o in native["orders"]]
    native["start"], native["end"] = bars[0]["date"], bars[-1]["date"]
    native["input"] = hashlib.sha256(fingerprint.encode("ascii")).hexdigest()
    native["matched"] = (native["equity"] == oracle["equity"] and native["cash"] == oracle["cash"]
                         and native["qty"] == oracle["qty"] and native["orders"] == [o[:5] for o in oracle["orders"]])
    return native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    data = parser.add_mutually_exclusive_group()
    data.add_argument("--csv", type=Path)
    data.add_argument("--sample", choices=["eth", "trend", "range", "gap"], default="eth")
    data.add_argument("--job", type=Path, help="网页导出的原生回放任务，不含代码")
    parser.add_argument("--strategy", choices=["ma", "breakout", "hold"], default="ma")
    parser.add_argument("--python", type=Path, help="自定义指标与信号文件")
    for k, value in DEFAULTS.items():
        if k != "strategy":
            parser.add_argument("--" + k, type=int, default=value)
    parser.add_argument("--scan", action="store_true")
    parser.add_argument("--validate", action="store_true", help="锁定训练排名第一的参数再验证")
    parser.add_argument("--split", type=int, default=70)
    parser.add_argument("--short", default="3,5,10")
    parser.add_argument("--long", default="15,20,30")
    parser.add_argument("--native", type=Path, metavar="REPORT")
    parser.add_argument("--export", type=Path, metavar="JOB")
    args = parser.parse_args()
    if args.job:
        if not args.native or any(arg.split("=")[0] not in ("--native","--job") for arg in sys.argv[1:] if arg.startswith("--")):
            parser.error("--job 用于原样回放，请只搭配 --native")
        if args.job.stat().st_size > 1024 * 1024:
            parser.error("任务文件超过 1 MB")
        job = json.loads(args.job.read_text(encoding="utf-8"))
        info = {"mode": "replay"}
    else:
        if args.csv:
            if args.csv.stat().st_size > 1024 * 1024:
                parser.error("CSV 超过 1 MB")
            bars = load_csv(args.csv)
        elif args.sample == "eth":
            bars = historical()
        else:
            bars = samples()[["trend", "range", "gap"].index(args.sample)]["bars"]
        check_bars(bars)
        settings = {key: getattr(args, key) for key in DEFAULTS}
        source = ""
        if args.python:
            settings["strategy"] = "python"
            source = args.python.read_text(encoding="utf-8")
        info = dict(days=len(bars), start=bars[0]["date"], end=bars[-1]["date"], settings=settings)
        if args.scan or args.validate:
            if (args.native or args.export) and not args.validate:
                parser.error("需要 --validate 才能导出或重放选定组合的验证段")
            grid = scan(bars, settings, source, list(map(int, args.short.split(","))),
                        list(map(int, args.long.split(","))), args.split, args.validate)
            winner = grid["rows"][0]
            settings.update(fast=winner["fast"], slow=winner["slow"])
            info.update(scan=grid, holdoutStart=bars[grid["cut"]]["date"], selectedBy="training")
            if args.validate:
                bars = bars[grid["cut"]:]
                result, _ = backtest(bars, settings, source)
                job = tape(bars, result["signals"], settings)
                info["replayPeriod"] = [bars[0]["date"], bars[-1]["date"]]
        else:
            result, _ = backtest(bars, settings, source)
            job = tape(bars, result["signals"], settings)
            info.update(metrics=diagnose(bars, settings, source))
        if args.export:
            with args.export.open("x", encoding="utf-8") as f:
                json.dump(job, f)
    if args.native:
        native = run_native(job)
        with args.native.open("x", encoding="utf-8") as f:
            json.dump(native, f, separators=(",", ":"))
        info.update(native=dict(version=native["version"], matched=native["matched"],
                                fills=len(native["orders"]), days=len(native["equity"]),
                                final=native["equity"][-1] / 100))
    print(json.dumps(info, ensure_ascii=False, indent=2))
    if args.native and not native["matched"]:
        raise SystemExit("原生回放存在差异，请检查报告")


if __name__ == "__main__":
    main()
