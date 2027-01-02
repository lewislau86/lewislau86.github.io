"""Deterministic research tools shared by the local Skill and Pyodide.

run returns summaries only. A CLI bundle intentionally includes the input snapshot
for offline reproduction, never custom strategy source. No network is used.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path

import allocation
import study
from lab import DEFAULTS, backtest, run_native, tape
from performance import CAPITAL

ACTIONS = ("baseline", "fee", "slip", "risk", "stability", "verify")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def identity(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def _execute(job, code=""):
    if not isinstance(job, dict) or set(job) != {"kind", "args"}:
        raise ValueError("需要 kind 和 args 的研究快照")
    args = job["args"]
    if job["kind"] == "portfolio":
        if (
            not isinstance(args, dict)
            or "legs" not in args
            or set(args) - {"legs", "fee", "slip", "interval", "fast", "slow", "periods"}
        ):
            raise ValueError("组合参数错误")
        result = allocation.portfolio(**args)
        dates = result["dates"]
        tables = [{b["date"]: b for b in leg["bars"]} for leg in args["legs"]]
        assets = [[t[d] for d in dates] for t in tables]
        return dates, assets, result["run"], result["base"]
    if job["kind"] == "single":
        bars, cfg, source = study.unpack(args, code)
        actual, _ = backtest(bars, cfg, source)
        base, _ = backtest(bars, dict(cfg, strategy="hold"))
        return [b["date"] for b in bars], [bars], actual, base
    raise ValueError("未知研究类型")


def _settings(job):
    return job["args"] if job["kind"] == "portfolio" else job["args"]["settings"]


def _worst(equity, dates):
    peak, peak_i, worst, start, end = CAPITAL, None, 0, None, None
    for i, value in enumerate(equity):
        if value > peak:
            peak, peak_i = value, i
        draw = value / peak - 1
        if draw < worst:
            worst, start, end = draw, peak_i, i
    recovery = (
        next(
            (
                dates[i]
                for i in range((end or 0) + 1, len(equity))
                if equity[i] >= (equity[start] if start is not None else CAPITAL)
            ),
            None,
        )
        if end is not None
        else None
    )
    return {
        "worst": worst,
        "peakDate": dates[start] if start is not None else None,
        "peakAtInitialCapital": worst < 0 and start is None,
        "troughDate": dates[end] if end is not None else None,
        "recoveryDate": recovery,
    }


def _compact(r, dates):
    return dict(
        net=r["equity"][-1] / CAPITAL - 1,
        equityCents=r["equity"][-1],
        feesCents=r.get("fees", r.get("fee")),
        fills=len(r["orders"]),
        worst=_worst(r["equity"], dates)["worst"],
    )


def _comparison(dates, actual, base):
    gap = base["equity"][-1] - actual["equity"][-1]
    out = {
        "strategy": _compact(actual, dates),
        "benchmark": _compact(base, dates),
        "gapCents": gap,
        "gapPP": gap / CAPITAL * 100,
        "excessFeesCents": actual.get("fees", actual.get("fee")) - base.get("fees", base.get("fee")),
    }
    if "contribution" in actual:
        out["assetContributionDeltaCents"] = [
            a - b for a, b in zip(actual["contribution"], base["contribution"])
        ]
    return out


def reconstruct(kind, dates, assets, result, fee, slip):
    """Independent fill cashflow and daily mark reconstruction; not a second signal engine."""
    cash, positions, fees = CAPITAL, [0] * len(assets), 0
    contribution = [0] * len(assets)
    grouped = {}
    problems = []
    for order in result["orders"]:
        day = dates.index(order[0]) if kind == "portfolio" else order[0]
        grouped.setdefault(day, []).append(order)
    rebuilt = []
    for day in range(len(dates)):
        for order in grouped.get(day, []):
            if kind == "portfolio":
                _, leg, side, qty, price, charge, reported_cash = order
                unit = allocation.UNIT
            else:
                _, direction, qty, price, charge, reported_cash = order
                side, leg, unit = (1 if direction == "buy" else -1), 0, 1
            op = assets[leg][day]["open"]
            expected_price = op + side * ((op * slip + 5000) // 10000)
            amount = (qty * price + unit // 2) // unit
            expected_fee = (amount * fee + 5000) // 10000
            cash -= side * amount + charge
            contribution[leg] -= side * amount + charge
            positions[leg] += side * qty
            fees += charge
            if (
                price != expected_price
                or charge != expected_fee
                or cash != reported_cash
                or cash < 0
                or positions[leg] < 0
            ):
                problems.append({"day": dates[day], "kind": "fill_cashflow"})
        value = cash + sum(
            q * a[day]["close"] // (allocation.UNIT if kind == "portfolio" else 1)
            for q, a in zip(positions, assets)
        )
        rebuilt.append(value)
        if value != result["equity"][day]:
            problems.append(
                {"day": dates[day], "kind": "equity", "deltaCents": value - result["equity"][day]}
            )
    final_positions = result["positions"] if kind == "portfolio" else [result["qty"]]
    final_cash = result["cash"]
    final_fee = result.get("fees", result.get("fee"))
    if kind == "portfolio":
        rebuilt_contribution = [
            c + q * a[-1]["close"] // allocation.UNIT for c, q, a in zip(contribution, positions, assets)
        ]
        if (
            rebuilt_contribution != result["contribution"]
            or sum(rebuilt_contribution) != rebuilt[-1] - CAPITAL
        ):
            problems.append({"day": dates[-1], "kind": "contribution"})
    matched = not problems and positions == final_positions and cash == final_cash and fees == final_fee
    return {
        "matched": matched,
        "method": "independent-fill-cashflow-and-daily-mark",
        "days": len(dates),
        "fills": len(result["orders"]),
        "cashCents": cash,
        "feesCents": fees,
        "finalEquityCents": rebuilt[-1],
        "equityDeltaCents": rebuilt[-1] - result["equity"][-1],
        "firstMismatch": problems[0] if problems else None,
    }


def _audit_pair(job, dates, assets, actual, base):
    cfg = _settings(job)
    audit = {
        name: reconstruct(job["kind"], dates, assets, result, cfg.get("fee", 5), cfg.get("slip", 3))
        for name, result in [("strategy", actual), ("benchmark", base)]
    }
    audit["matched"] = all(x["matched"] for x in audit.values())
    return audit


def run(job, action, code=""):
    if action not in ACTIONS:
        raise ValueError("未知研究动作")
    # Copy before invoking engines: callers can safely cache immutable snapshots.
    job = copy.deepcopy(job)
    dates, assets, actual, base = _execute(job, code)
    cfg = _settings(job)
    original = _comparison(dates, actual, base)
    out = {
        "schema": "advisor-evidence/1",
        "jobId": identity(job),
        "id": identity({"job": job, "action": action}),
        "kind": job["kind"],
        "action": action,
        "context": {
            "start": dates[0],
            "end": dates[-1],
            "days": len(dates),
            "fee": cfg.get("fee", 5),
            "slip": cfg.get("slip", 3),
            "benchmark": "same-account-static-weights"
            if job["kind"] == "portfolio"
            else "same-cost-buy-and-hold",
            "units": "money=cents; net/worst=ratio; gapPP=percentage-points",
        },
        "original": original,
        "counterfactual": None,
        "attribution": None,
        "limits": [
            "离线历史样本；不代表未来收益。",
            "单因素重跑影响不能直接相加。",
            "角色采用可控规则，不代表多个云模型的独立判断。",
        ],
    }
    control_audit, segment_audits = None, []
    if action in ("fee", "slip"):
        changed = copy.deepcopy(job)
        _settings(changed)[action] = 0
        d, control_assets, a, b = _execute(changed, code)
        control_audit = _audit_pair(changed, d, control_assets, a, b)
        control = _comparison(d, a, b)
        recovered = original["gapCents"] - control["gapCents"]
        applicable = original["gapCents"] > 0
        out.update(
            counterfactual=control,
            attribution={
                "reductionCents": recovered,
                "reductionRatio": recovered / original["gapCents"] if applicable else None,
                "threshold": 0.5,
                "mainCause": recovered * 2 > original["gapCents"] if applicable else None,
                "rule": "原本落后且差距缩小严格超过一半，才称本题主要因素；两边同时免除该成本。",
            },
        )
    if action == "risk":
        out["risk"] = {
            "strategy": _worst(actual["equity"], dates),
            "benchmark": _worst(base["equity"], dates),
            "threshold": -0.30,
            "flag": _worst(actual["equity"], dates)["worst"] <= -0.30,
        }
    if action == "stability":
        segments = []
        for i in range(3):
            start, stop = len(dates) * i // 3, len(dates) * (i + 1) // 3
            changed = copy.deepcopy(job)
            if job["kind"] == "portfolio":
                for leg in changed["args"]["legs"]:
                    leg["bars"] = [
                        b for b in leg["bars"] if dates[start] <= b["date"] <= dates[stop - 1]
                    ]
            else:
                changed["args"]["bars"] = changed["args"]["bars"][start:stop]
            if stop - start < 20 or cfg.get("slow", 20) >= stop - start - 1:
                segments.append(
                    {
                        "start": dates[start],
                        "end": dates[stop - 1],
                        "status": "insufficient",
                        "comparison": None,
                        "verification": None,
                    }
                )
                continue
            d, segment_assets, a, b = _execute(changed, code)
            segment_audit = _audit_pair(changed, d, segment_assets, a, b)
            segment_audits.append(segment_audit)
            segments.append(
                {
                    "start": d[0],
                    "end": d[-1],
                    "status": "computed",
                    "comparison": _comparison(d, a, b),
                    "verification": segment_audit,
                }
            )
        valid = [s for s in segments if s["status"] == "computed"]
        out["stability"] = {
            "status": "computed" if len(valid) == 3 else "insufficient",
            "method": "three-fixed-parameter-cold-start-segments",
            "segments": segments,
            "wins": sum(s["comparison"]["gapCents"] < 0 for s in valid),
            "computed": len(valid),
            "scope": "固定参数分段体检，各段独立空仓预热；未重新选参，收益不能串联。",
        }
    # Reviewer takes evidence directly from fills and closes, independently of interpretation.
    verification = _audit_pair(job, dates, assets, actual, base)
    verification["counterfactual"] = control_audit
    verification["segments"] = segment_audits
    verification["matched"] = (
        verification["matched"]
        and (control_audit is None or control_audit["matched"])
        and all(x["matched"] for x in segment_audits)
    )
    out["verification"] = verification
    out["verified"] = verification["matched"]
    out["suggestedActions"] = [x for x in ("fee", "slip", "risk", "stability", "verify") if x != action]
    out["native"] = {
        "status": "not-run",
        "scope": "本地 CLI --native 可选核对单策略与同成本基准；组合未支持。",
    }
    claim = out["attribution"]
    finding = (
        ("主要因素" if claim["mainCause"] else "影响未过半")
        if claim and claim["mainCause"] is not None
        else "按当前快照记录证据；无落后时不计算缩小比例。"
    )
    out["team"] = [
        {
            "role": "researcher",
            "evidence": ["original", "counterfactual", "attribution"],
            "finding": finding,
            "status": "computed",
        },
        {
            "role": "risk",
            "evidence": ["original.strategy.worst"],
            "finding": f"最大回撤 {original['strategy']['worst']:.2%}；30% 为教学提示阈值。",
            "status": "computed",
        },
        {
            "role": "reviewer",
            "evidence": ["verification"],
            "finding": "成交现金流与逐日盯市一致。"
            if verification["matched"]
            else "核算冲突，暂停因果解释。",
            "status": "matched" if verification["matched"] else "conflict",
        },
        {
            "role": "synthesis",
            "evidence": ["attribution", "verification", "limits"],
            "finding": finding if verification["matched"] else "存在核算分歧，修正假设后重新计算。",
            "status": "supported" if verification["matched"] else "blocked",
        },
    ]
    if not verification["matched"]:
        out["attribution"] = None
    return out


def verify(bundle, code=""):
    if (
        not isinstance(bundle, dict)
        or set(bundle) != {"schema", "job", "evidence"}
        or bundle["schema"] != "advisor-bundle/1"
    ):
        raise ValueError("研究证据包格式错误")
    if isinstance(bundle["evidence"], list):
        if [x.get("action") for x in bundle["evidence"]] != list(ACTIONS):
            raise ValueError("完整证据包须按顺序包含所有动作")
        return [
            verify({"schema": "advisor-bundle/1", "job": bundle["job"], "evidence": item}, code)
            for item in bundle["evidence"]
        ]
    fresh = run(bundle["job"], bundle["evidence"]["action"], code)
    claimed = copy.deepcopy(bundle["evidence"])
    # Native files are separately rerun by CLI; ordinary verification never asserts native success.
    if claimed.get("native", {}).get("status") != "not-run":
        raise ValueError("请提供未附原生报告的证据包；原生文件须单独核对")
    if canonical(fresh) != canonical(claimed):
        raise ValueError("复算不一致：行情、参数或证据被修改")
    return fresh


def markdown(evidence):
    if isinstance(evidence, list):
        return "\n".join(markdown(item) for item in evidence)
    x = evidence["original"]
    gap = (
        f"落后 {x['gapPP']:.5f}"
        if x["gapPP"] > 0
        else f"领先 {-x['gapPP']:.5f}"
        if x["gapPP"] < 0
        else "持平，相差 0"
    )
    lines = [
        "# 研究证据报告",
        "",
        f"动作：{evidence['action']}；{evidence['context']['start']} 至 {evidence['context']['end']}。",
        f"策略收益 {x['strategy']['net']:.3%}；基准收益 {x['benchmark']['net']:.3%}，{gap} 个百分点。",
        "",
    ]
    if evidence["attribution"]:
        a = evidence["attribution"]
        ratio = "不适用" if a["reductionRatio"] is None else f"{a['reductionRatio']:.2%}"
        lines += [f"差距缩小 {a['reductionCents'] / 100:.2f}，缩小比例 {ratio}。", a["rule"], ""]
    for member in evidence["team"]:
        lines.append(f"- {member['role']}：{member['finding']}（证据：{', '.join(member['evidence'])}）")
    for key in ("risk", "stability"):
        if key in evidence:
            lines += [
                "",
                f"{key}：",
                "```json",
                json.dumps(evidence[key], ensure_ascii=False, indent=2),
                "```",
            ]
    lines += ["", "原生状态：" + evidence["native"]["status"], "", *evidence["limits"]]
    return "\n".join(lines) + "\n"


def _claim_value(evidence, path):
    import re

    if (
        not isinstance(path, str)
        or len(path) > 140
        or not re.fullmatch(r"[a-zA-Z]+(?:\.[a-zA-Z]+|\[[0-9]{1,3}\])*", path)
    ):
        raise ValueError("无效的证据字段路径")
    item = evidence
    for key in path.replace("[", ".").replace("]", "").split("."):
        if type(item) is list and key.isdecimal() and int(key) < len(item):
            item = item[int(key)]
        elif type(item) is dict and key in item:
            item = item[key]
        else:
            raise ValueError("证据中没有字段 " + path)
    return item


def check_team(rows, records):
    """Check references against freshly computed evidence. Prose and provenance remain untrusted."""
    scopes = {
        "researcher": {"baseline", "fee", "slip"},
        "risk": {"risk", "stability"},
        "reviewer": {"verify"},
        "synthesis": set(ACTIONS),
    }
    if (
        not isinstance(rows, list)
        or [e["action"] for e in rows] != list(ACTIONS)
        or not all(e["verified"] for e in rows)
    ):
        raise ValueError("团队复核需要六项完整且一致的研究证据")
    if not isinstance(records, list) or len(records) != 4:
        raise ValueError("需要四份角色记录")
    by_action = {e["action"]: e["id"] for e in rows}
    by_id = {e["id"]: e for e in rows}
    checked = {}

    def brief(s):
        return type(s) is str and 0 < len(s.strip()) <= 800

    for r in records:
        role = r.get("role")
        if role not in scopes or role in checked or r.get("jobId") != rows[0]["jobId"]:
            raise ValueError("角色重复、缺失或研究指纹不同")
        if r.get("verdict") != "supported":
            raise ValueError(f"{role} 提出异议或尚待修正，暂停综合")
        if r.get("executionMode") not in ("independent-agent", "sequential-single-agent"):
            raise ValueError("未说明执行方式")
        acts = r["actions"]
        if (
            not isinstance(acts, list)
            or not scopes[role] <= set(acts) <= set(ACTIONS)
            or len(set(acts)) != len(acts)
            or sorted(r["evidenceIds"]) != sorted(by_action[a] for a in acts)
        ):
            raise ValueError(f"{role} 缺少对应的动作或证据编号")
        if (
            not isinstance(r["claims"], list)
            or not 1 <= len(r["claims"]) <= 50
            or not isinstance(r["gaps"], list)
            or not all(map(brief, r["gaps"]))
        ):
            raise ValueError("缺少主张或证据边界")
        claims = []
        for c in r["claims"]:
            if (
                c["evidenceId"] not in r["evidenceIds"]
                or not brief(c["text"])
                or not brief(c["interpretation"])
            ):
                raise ValueError("主张未绑定该角色的证据")
            fact = _claim_value(by_id[c["evidenceId"]], c["path"])
            if not study.same(fact, c["observed"]):
                raise ValueError(f"{role} 引用与复算不符，暂停综合。请核对 {c['path']}")
            claims.append(
                {k: c[k] for k in ("text", "path", "evidenceId", "observed", "interpretation")}
            )
        checked[role] = {
            k: r[k]
            for k in ("role", "executionMode", "jobId", "actions", "evidenceIds", "gaps", "verdict")
        }
        checked[role]["claims"] = claims
    return [checked[k] for k in scopes]


def team_markdown(records):
    # Indent all agent text as literal code, never embed HTML or executable Markdown.
    lines = [
        "# 联合评议",
        "",
        "已检查证据编号、字段和数值。文字评议与身份由提交者提供，仍需人工判断。",
        "",
    ]
    for r in records:
        lines.extend(["## " + r["role"] + " · " + r["executionMode"], ""])
        for c in r["claims"]:
            lines.append("    " + " ".join((c["text"] + " " + c["interpretation"]).split()))
            lines.append("    " + c["path"] + " · " + c["evidenceId"])
        for gap in r["gaps"]:
            lines.append("    待查 " + " ".join(gap.split()))
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--job", type=Path)
    group.add_argument("--verify", type=Path)
    p.add_argument("--example", choices=("portfolio", "single"), default="portfolio")
    p.add_argument("--action", choices=(*ACTIONS, "all"), default="fee")
    p.add_argument("--python", type=Path)
    p.add_argument("--output", type=Path, help="新目录，保存 evidence.json、bundle.json、report.md")
    p.add_argument("--native", action="store_true")
    p.add_argument("--team", type=Path, nargs=4, help="策略、风险、独立复核、综合四份 JSON 交接记录")
    args = p.parse_args()
    if args.team and not (args.output and args.verify):
        p.error("--team 需指定 --verify 完整证据包及 --output 新目录")

    def read(path):
        if path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError("输入超过 4 MB")
        return path.read_text(encoding="utf-8-sig")

    code = read(args.python) if args.python else ""
    if args.verify:
        bundle = json.loads(read(args.verify))
        job, evidence = bundle["job"], verify(bundle, code)
    else:
        if args.job:
            job = json.loads(read(args.job))
        elif args.example == "portfolio":
            job = {
                "kind": "portfolio",
                "args": {
                    "legs": [
                        dict(bars=study.market(k), weight=w, strategy="hold")
                        for k, w in [("eth", 60), ("btc", 40)]
                    ]
                },
            }
        else:
            job = {"kind": "single", "args": study.new_job(study.market("eth"), dict(DEFAULTS), "eth")}
        evidence = (
            [run(job, action, code) for action in ACTIONS]
            if args.action == "all"
            else run(job, args.action, code)
        )
    bundle = {"schema": "advisor-bundle/1", "job": job, "evidence": copy.deepcopy(evidence)}
    records = check_team(evidence, [json.loads(read(f)) for f in args.team]) if args.team else None
    native_files = {}
    if args.native:
        if job["kind"] != "single":
            raise ValueError("组合原生核对尚未支持；请运行独立现金流复核")
        sections = [("original", job)]
        items = evidence if isinstance(evidence, list) else [evidence]
        for item in items:
            if item["action"] in ("fee", "slip"):
                changed = copy.deepcopy(job)
                _settings(changed)[item["action"]] = 0
                sections.append((item["action"] + "-zero", changed))
            if item["action"] == "stability":
                for index, segment in enumerate(item["stability"]["segments"]):
                    if segment["status"] != "computed":
                        continue
                    changed = copy.deepcopy(job)
                    changed["args"]["bars"] = [
                        b
                        for b in changed["args"]["bars"]
                        if segment["start"] <= b["date"] <= segment["end"]
                    ]
                    sections.append((f"segment-{index + 1}", changed))
        for section, snapshot in sections:
            bars, cfg, source = study.unpack(snapshot["args"], code)
            for name, settings, src in [
                ("strategy", cfg, source),
                ("benchmark", dict(cfg, strategy="hold"), ""),
            ]:
                result, _ = backtest(bars, settings, src)
                native_files[section + "-" + name] = run_native(tape(bars, result["signals"], settings))
        native_summary = {
            "status": "matched" if all(x["matched"] for x in native_files.values()) else "conflict",
            "version": next(iter(native_files.values()))["version"],
            "scope": "原条件与本次动作的全部可计算对照/分段，各含策略和同成本基准",
            "sections": [name for name, _ in sections],
            "reports": len(native_files),
        }
        for item in items:
            item["native"] = native_summary
        if native_summary["status"] != "matched":
            raise ValueError("原生复核不一致")
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        for name, value in [
            ("evidence.json", evidence),
            ("bundle.json", bundle),
            *[(k + "-native.json", v) for k, v in native_files.items()],
        ]:
            (args.output / name).write_text(
                json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                encoding="utf-8",
            )
        if records:
            team = {"schema": "advisor-team/1", "bundle": bundle, "records": records}
            (args.output / "team.json").write_text(
                json.dumps(team, allow_nan=False, ensure_ascii=False), encoding="utf-8"
            )
        (args.output / "report.md").write_text(
            (team_markdown(records) if records else "") + markdown(evidence), encoding="utf-8"
        )
    print(json.dumps(evidence, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
