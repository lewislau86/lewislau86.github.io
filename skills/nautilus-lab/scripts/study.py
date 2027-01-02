"""Research pipeline for the offline Skill and the browser worker. No network or real orders."""

import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path

from lab import (
    DEFAULTS,
    FIELDS,
    ROOT,
    backtest,
    check_bars,
    load_csv,
    run_native,
    samples,
    summary,
    tape,
)
from performance import performance

TEMPLATES = ("momentum", "reversion", "bollinger", "roc")
STRATEGIES = ("ma", "breakout", "hold", *TEMPLATES, "python")
MARKETS = ("eth", "btc", "trend", "range", "gap")
GRID = ([3, 5, 10], [15, 20, 30])


def market(name):
    if name in ("eth", "btc"):
        obj = json.loads((ROOT / f"assets/{name}-usdt.json").read_text(encoding="utf-8"))
        return [dict(zip(FIELDS, row)) for row in obj["rows"]]
    return samples()[MARKETS.index(name) - 2]["bars"]


def fingerprint(code):
    return hashlib.sha256(code.strip().replace("\r\n", "\n").encode()).hexdigest() if code else ""


def new_job(bars, cfg, label, code="", folds=3, periods=365, grid=GRID):
    return {
        "schema": "study-job/1",
        "bars": bars,
        "label": label,
        "settings": cfg,
        "source": fingerprint(code) if cfg["strategy"] == "python" else "",
        "folds": folds,
        "periods": periods,
        "grid": list(grid),
    }


def unpack(job, code=""):
    if (
        not isinstance(job, dict)
        or set(job) != {"schema", "bars", "label", "settings", "source", "folds", "periods", "grid"}
        or job["schema"] != "study-job/1"
    ):
        raise ValueError("研究任务格式错误")
    bars, cfg = job["bars"], job["settings"]
    if not isinstance(bars, list) or any(not isinstance(b, dict) or set(b) != set(FIELDS) for b in bars):
        raise ValueError("需要完整日线")
    check_bars(bars)
    if (
        job["label"] not in (*MARKETS, "csv")
        or type(job["folds"]) is not int
        or not 2 <= job["folds"] <= 6
    ):
        raise ValueError("数据来源错误或滚动轮数超出 2 至 6")
    if job["periods"] not in (252, 365) or not isinstance(cfg, dict) or set(cfg) != set(DEFAULTS):
        raise ValueError("检查参数和年化口径")
    if any(type(cfg[k]) is not int for k in ("fast", "slow", "fee", "slip", "exposure")) or not (
        0 <= cfg["fee"] <= 100
        and 0 <= cfg["slip"] <= 100
        and 1 <= cfg["exposure"] <= 100
        and 1 <= cfg["fast"] < cfg["slow"] <= 2999
        and cfg["strategy"] in STRATEGIES
    ):
        raise ValueError("检查策略、窗口、手续费、滑点和仓位")
    if (
        not isinstance(job["grid"], list)
        or len(job["grid"]) != 2
        or any(
            not isinstance(a, list)
            or not 1 <= len(a) <= 6
            or any(type(n) is not int or not 1 <= n <= 2999 for n in a)
            for a in job["grid"]
        )
    ):
        raise ValueError("每列至多 6 个正整数")
    if cfg["strategy"] != "python" and job["source"] != "":
        raise ValueError("内置策略无需外部源码")
    strategy = cfg["strategy"]
    if strategy == "python":
        if not code or fingerprint(code) != job["source"]:
            raise ValueError("自定义策略需要另行提供匹配的 .py 文件，报告不含代码")
    elif strategy in TEMPLATES:
        code = (ROOT / f"assets/{strategy}.py").read_text(encoding="utf-8")
        cfg = dict(cfg, strategy="python")
    else:
        code = ""
    return bars, cfg, code


def trial(bars, cfg, source):
    r, _ = backtest(bars, cfg, source)
    ref, _ = backtest(bars, dict(cfg, strategy="hold"))
    return {
        "net": summary(r)["net"],
        "benchmark": summary(ref)["net"],
        "excess": summary(r)["net"] - summary(ref)["net"],
        "fills": len(r["orders"]),
        "worst": -r["drawdown"],
    }


def training(bars, cfg, source, grid, width):
    if cfg["strategy"] == "hold":
        pairs = [(cfg["fast"], cfg["slow"])]
    else:
        pairs = [(a, b) for a in sorted(set(grid[0])) for b in sorted(set(grid[1])) if a < b < width - 1]
        if len(pairs) < 2:
            raise ValueError("有效窗口不足两组，请减小长窗或轮数，或增加样本")
    rows = []
    for a, b in pairs:
        r, _ = backtest(bars, dict(cfg, fast=a, slow=b), source)
        rows.append(dict(fast=a, slow=b, **summary(r)))
    rows.sort(key=lambda x: (-x["equity"], -x["worst"], x["fast"], x["slow"]))
    best = rows[0]
    # Immediate horizontal and vertical neighbours on the actual candidate grid.
    adjacent = []
    for key, other in [("fast", "slow"), ("slow", "fast")]:
        for direction in (1, -1):
            line = [x for x in rows if x[other] == best[other] and (x[key] - best[key]) * direction > 0]
            if line:
                adjacent.append(min(line, key=lambda x: abs(x[key] - best[key]))["net"])
    return {
        "rows": rows,
        "median": statistics.median(x["net"] for x in rows),
        "adjacent": statistics.median(adjacent) if adjacent else None,
        "start": bars[0]["date"],
        "end": bars[-1]["date"],
    }


def walk(bars, cfg, code, folds, grid, preview=False):
    n = len(bars)
    train = n // 2
    width = (n - train) // folds
    if width < 20:
        raise ValueError("每轮验证至少 20 根日线，请减少轮数或增加样本")
    rounds = []
    for i in range(folds):
        cut = train + (n - train) * i // folds
        end = train + (n - train) * (i + 1) // folds
        chosen = training(bars[cut - train : cut], cfg, code, grid, width)
        if preview:
            return chosen
        best = chosen["rows"][0]
        selected = dict(cfg, fast=best["fast"], slow=best["slow"])
        # Cold starts. No liquidation or reinvestment across folds.
        test = trial(bars[cut:end], selected, code)
        rounds.append(
            dict(
                train=chosen, first=bars[cut]["date"], last=bars[end - 1]["date"], days=end - cut, **test
            )
        )
    return {
        "rounds": rounds,
        "mean": statistics.mean(x["net"] for x in rounds),
        "benchmark": statistics.mean(x["benchmark"] for x in rounds),
        "wins": sum(x["excess"] > 0 for x in rounds),
        "stable": sum(
            x["train"]["adjacent"] is not None
            and x["train"]["rows"][0]["net"] - x["train"]["adjacent"] <= 0.05
            for x in rounds
        ),
    }


def shocks(bars, cfg, code, r):
    result = {}
    for key in ["fee", "slip"]:
        levels = sorted({0, 5, 10, 15, 20, 25, 50, 100, cfg[key]})
        result[key] = [
            dict(bp=level, **trial(bars, dict(cfg, **{key: level}), code)) for level in levels
        ]
    # Recompute all indicators after a permanent 20% price step at the open after first entry.
    shock = None
    if r["orders"] and r["orders"][0][0] + 1 < len(bars):
        pos = r["orders"][0][0] + 1
        changed = bars[:pos] + [
            dict(date=b["date"], **{k: max(1, (b[k] * 8 + 5) // 10) for k in FIELDS[1:]})
            for b in bars[pos:]
        ]
        shock = dict(date=bars[pos]["date"], **trial(changed, cfg, code))
    result["gap"] = shock
    return result


def regimes(bars, equity):
    groups = {"up": [], "flat": [], "down": []}
    start = 0
    for i, b in enumerate(bars):
        if i + 1 < len(bars) and bars[i + 1]["date"][:7] == b["date"][:7]:
            continue
        change = b["close"] / bars[max(0, start - 1)]["close"] - 1
        group = "up" if change > 0.05 else "down" if change < -0.05 else "flat"
        groups[group].append(equity[i] / (equity[start - 1] if start else 10_000_000) - 1)
        start = i + 1
    return [
        {"key": k, "count": len(v), "net": statistics.mean(v) if v else None} for k, v in groups.items()
    ]


def audit(bars, cfg, code, r, metrics, stress, walks):
    checks = []

    def check(label, flag, detail):
        checks.append({"label": label, "flag": flag, "detail": detail})

    check(
        "样本量",
        len(metrics["closed"]) < 10,
        f"已平仓 {len(metrics['closed'])} 轮，少于 10 轮时需扩大样本。",
    )
    check("资金回撤", metrics["worst"] <= -0.30, f"最大回撤 {metrics['worst']:.2%}，警戒线为 30%。")
    check("连亏", metrics["streak"] >= 3, f"最多连续亏损 {metrics['streak']} 轮，连续 3 轮起提示。")
    share = metrics["topShare"]
    check(
        "利润集中",
        share is None or share > 0.5,
        "没有已实现盈利。"
        if share is None
        else f"最大盈利单占已实现正利润 {share:.2%}，超过一半需复核。",
    )
    for key, title in [("fee", "手续费"), ("slip", "滑点")]:
        adverse = [x["bp"] for x in stress[key] if x["bp"] >= cfg[key] and x["excess"] <= 0]
        check(
            title,
            bool(adverse),
            f"从当前值往上，首个未跑赢基准的测试档为 {min(adverse)} bp。"
            if adverse
            else "所测不低于当前值的档位均跑赢基准。",
        )
    if walks:
        count = len(walks["rounds"])
        check(
            "滚动验证",
            walks["wins"] * 2 <= count,
            f"{count} 轮中 {walks['wins']} 轮超过同期买入持有，至多半数时提示。",
        )
        if cfg["strategy"] != "hold":
            check(
                "相邻参数",
                walks["stable"] * 2 <= count,
                f"{walks['stable']} / {count} 轮的第一名领先相邻中位数不超过 5 个百分点，至多半数时提示。",
            )
    pos = len(bars) // 2
    if pos > cfg["slow"] or cfg["strategy"] == "hold":
        first, _ = backtest(bars[:pos], cfg, code)
        ok = first["signals"] == r["signals"][:pos] and first["equity"] == r["equity"][:pos]
        check(
            "前缀复算",
            not ok,
            f"截断至第 {pos} 根后重算信号和权益，" + ("前段一致。" if ok else "前段不同。"),
        )
    return checks


def analyse(job, code="", preview=False):
    bars, cfg, code = unpack(job, code)
    if preview:
        return walk(bars, cfg, code, job["folds"], job["grid"], True)
    r, _ = backtest(bars, cfg, code)
    metrics = performance(bars, r, job["periods"])
    stress = shocks(bars, cfg, code, r)
    walks = walk(bars, cfg, code, job["folds"], job["grid"])
    return {
        "schema": "study-report/1",
        "job": job,
        "metrics": metrics,
        "stress": stress,
        "walk": walks,
        "regimes": regimes(bars, r["equity"]),
        "orders": r["orders"],
        "checks": audit(bars, cfg, code, r, metrics, stress, walks),
    }


def same(a, b):
    if type(a) is float and type(b) in (int, float):
        return math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-10)
    if type(a) is dict:
        return type(b) is dict and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if type(a) is list:
        return type(b) is list and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def verify(report, code=""):
    if not isinstance(report, dict) or report.get("schema") != "study-report/1":
        raise ValueError("请选择研究报告 JSON，不是原生成交报告")
    fresh = analyse(report["job"], code)
    if "commentary" in report:
        note = report["commentary"]
        if not isinstance(note, str) or len(note) > 4000:
            raise ValueError("评语需为不超过 4000 字的纯文本")
        fresh["commentary"] = note
    if not same(fresh, report):
        raise ValueError("复算不一致。请检查版本、行情、参数或报告内容。")
    return fresh


def markdown(report):
    job, m, w = report["job"], report["metrics"], report["walk"]
    s, bars = job["settings"], job["bars"]

    def fmt(n):
        return "样本不足或分母为零" if n is None else f"{n:.3f}"

    lines = [
        "# 量化研究报告",
        "",
        f"{job['label']} · {bars[0]['date']} 至 {bars[-1]['date']} · {s['strategy']} {s['fast']}/{s['slow']}",
        f"初始资金 100000，仓位 {s['exposure']}%，单边费 {s['fee']} bp、滑点 {s['slip']} bp。收盘产生信号，下一开盘成交，期末不强平。",
        "",
        "## 固定参数 · 全样本",
        "",
        f"净收益 {m['net']:.2%}，最大回撤 {m['worst']:.2%}，最长水下 {m['longest']} 根，成交 {m['fills']} 笔。",
        f"按每年 {job['periods']} 根、无风险利率 0 计算。夏普 {fmt(m['sharpe'])}，索提诺 {fmt(m['sortino'])}，卡玛 {fmt(m['calmar'])}。",
        "",
        "## 复核清单",
        "",
    ]
    lines.append("单策略按整数单位成交。成本从当前档往上检查，当前档落后不代表低费时曾有优势。\n")
    lines.extend(
        f"- {'需检查' if x['flag'] else '已核对'} · {x['label']}　{x['detail']}"
        for x in report["checks"]
    )
    lines += [
        "",
        "## 单因素压力测试",
        "",
        "| 条件 | 策略 | 买入持有 | 超额（百分点） | 回撤 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, title in [("fee", "费"), ("slip", "滑点"), ("gap", "首次买入次日跳空")]:
        for x in [report["stress"][key]] if key == "gap" else report["stress"][key]:
            if x:
                label = title + (" -20%" if key == "gap" else f" {x['bp']} bp")
                lines.append(
                    f"| {label} | {x['net']:.2%} | {x['benchmark']:.2%} | {100 * x['excess']:+.2f} | {x['worst']:.2%} |"
                )
    lines += [
        "",
        "## 滚动验证",
        "",
        f"候选参数 {job['grid']}。训练期末权益优先，持平再比较回撤和窗口。各段空仓独立预热。",
        "",
        "| 训练区间 | 窗口 | 验证区间 | 策略 | 买入持有 | 回撤 |",
        "| --- | --- | --- | ---: | ---: | ---: |",
    ]
    for x in w["rounds"]:
        segment = [b for b in bars if x["first"] <= b["date"] <= x["last"]]
        held, _ = backtest(segment, dict(s, strategy="hold"))
        actual = f"{x['net']:.2%}" if x["fills"] else "未成交（0%）"
        base = f"{x['benchmark']:.2%}" if held["orders"] else "未成交（0%）"
        t = x["train"]
        best = t["rows"][0]
        lines.append(
            f"| {t['start']} — {t['end']} | {best['fast']}/{best['slow']} | {x['first']} — {x['last']} | {actual} | {base} | {x['worst']:.2%} |"
        )
    lines += [
        "",
        (
            f"分段收益算术平均 {w['mean']:.2%}，基准 {w['benchmark']:.2%}。"
            f"共 {w['wins']} / {len(w['rounds'])} 轮超越基准。各轮独立记账，不能当作连续账户收益。"
        ),
        "",
        "## 研究边界",
        "",
        (
            "未成交时检查信号与整数单位预算，持有现金的收益不等于市场涨跌。阈值为教学提示。前缀一致只能检查此次截断，不能排除数据本身的偏差。"
            "已看过的区间不能作为再次调参后的独立验证。需在未观察的行情上复核。模拟结果不代表未来表现。"
        ),
    ]
    if report.get("commentary"):
        lines += ["", "## 附加评语（未经核验）", ""]
        lines += ["    " + line for line in report["commentary"].splitlines()]
    return "\n".join(lines) + "\n"


def read_file(path, limit):
    if path.stat().st_size > limit:
        raise ValueError(f"文件过大，上限 {limit} 字节")
    return path.read_text(encoding="utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--job", type=Path)
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--sample", choices=MARKETS, default="eth")
    mode.add_argument("--csv", type=Path)
    parser.add_argument("--strategy", choices=STRATEGIES, default="ma")
    parser.add_argument("--python", type=Path)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--periods", type=int, choices=[252, 365], default=365)
    for k, v in DEFAULTS.items():
        if k != "strategy":
            parser.add_argument("--" + k, type=int, default=v)
    for key, values in zip(["short", "long"], GRID):
        parser.add_argument("--" + key, default=",".join(map(str, values)))
    parser.add_argument("--output", type=Path, help="新目录，存放 report.json 和 report.md")
    parser.add_argument("--notes", type=Path, help="附上单独撰写的纯文本评语，上限 4000 字")
    parser.add_argument("--native", action="store_true", help="同时核对全样本及每轮验证段的原生成交")
    args = parser.parse_args()
    code = read_file(args.python, 16384) if args.python else ""
    if args.verify:
        report = verify(json.loads(read_file(args.verify, 4 * 1024 * 1024)), code)
        job = report["job"]
    else:
        if args.job:
            job = json.loads(read_file(args.job, 1024 * 1024))
        else:
            if args.csv and args.csv.stat().st_size > 1024 * 1024:
                parser.error("CSV 超过 1 MB")
            cfg = {k: getattr(args, k) for k in DEFAULTS}
            if args.python:
                cfg["strategy"] = "python"
            bars = load_csv(args.csv) if args.csv else market(args.sample)
            grid = [list(map(int, t.split(","))) for t in [args.short, args.long]]
            job = new_job(
                bars, cfg, "csv" if args.csv else args.sample, code, args.folds, args.periods, grid
            )
        report = analyse(job, code)
    if job["label"] != "csv" and job["bars"] != market(job["label"]):
        parser.error("行情与随包数据不符")
    if args.notes:
        note = read_file(args.notes, 16384).strip()
        if not 1 <= len(note) <= 4000:
            parser.error("评语需为 1 至 4000 字")
        report["commentary"] = note
    doc = markdown(report)
    output = {}
    if args.native:
        bars, cfg, code = unpack(job, code)
        sections = [("full", bars, cfg)]
        for i, item in enumerate(report["walk"]["rounds"], 1):
            win = item["train"]["rows"][0]
            sections.append(
                (
                    f"fold-{i}",
                    [b for b in bars if item["first"] <= b["date"] <= item["last"]],
                    dict(cfg, fast=win["fast"], slow=win["slow"]),
                )
            )
        for name, sample, settings in sections:
            r, _ = backtest(sample, settings, code)
            native = run_native(tape(sample, r["signals"], settings))
            if not native["matched"]:
                raise ValueError("原生复核不一致 " + name)
            output[name + "-native.json"] = native
        doc += f"\n原生引擎 {native['version']} 已核对全段与 {len(sections) - 1} 轮验证段的成交、权益、现金和持仓。\n"
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        output["report.json"] = report
        for name, value in output.items():
            (args.output / name).write_text(
                json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False),
                encoding="utf-8",
            )
        (args.output / "report.md").write_text(doc, encoding="utf-8")
    print(doc)


if __name__ == "__main__":
    main()
