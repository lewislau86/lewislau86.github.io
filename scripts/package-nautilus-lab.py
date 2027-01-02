"""Package offline skill, preserve old .py URL and optionally recompute native reference tapes."""
import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/nautilus-lab"
PUBLIC = ROOT / "docs/public/nautilus-trader"
REF = ROOT / "scripts/data/nautilus-native.json"


def generate():
    sys.path.insert(0, str(SKILL / "scripts"))
    from lab import DEFAULTS, backtest, historical, run_native, samples, tape
    from study import market

    reports = []
    for data in [s["bars"] for s in samples()] + [historical(), market("btc")]:
        for strategy in ("ma", "breakout", "hold"):
            settings = {**DEFAULTS, "strategy": strategy}
            result, _ = backtest(data, settings)
            report = run_native(tape(data, result["signals"], settings))
            if not report["matched"] or report["iterations"] != 2 * len(data):
                raise ValueError(f"Disagreement for {strategy}")
            print(data[0]["date"], strategy, len(report["equity"]), len(report["orders"]), report["cash"])
            reports.append(report)
    return json.dumps(reports, separators=(",", ":")) + "\n"


def package():
    dest = PUBLIC / "lab-assets"
    dest.mkdir(exist_ok=True)
    entries = ["SKILL.md", "agents/openai.yaml", "assets/eth-usdt.json", "assets/momentum.py",
               "assets/reversion.py", "scripts/quant_lab.py", "scripts/lab.py", "scripts/research.py", "scripts/native.py"]
    entries += ["assets/btc-usdt.json", "assets/roc.py", "assets/bollinger.py",
                "scripts/performance.py", "scripts/study.py", "scripts/allocation.py", "scripts/paper.py",
                "scripts/advisor.py", "references/advisor.md"]
    with zipfile.ZipFile(dest / "nautilus-lab.zip", "w") as archive:
        for path in entries:
            meta = zipfile.ZipInfo("nautilus-lab/" + path, (2026, 1, 1, 0, 0, 0))
            meta.external_attr = 0o100644 << 16
            archive.writestr(meta, (SKILL / path).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    (PUBLIC / "code/quant_lab.py").write_bytes((SKILL / "scripts/quant_lab.py").read_bytes())
    (dest / "native.json").write_bytes(REF.read_bytes())
    (dest / "btc-usdt.json").write_bytes((SKILL / "assets/btc-usdt.json").read_bytes())
    (dest / "eth-usdt.json").write_bytes((SKILL / "assets/eth-usdt.json").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate", action="store_true")
    mode.add_argument("--check-native", action="store_true")
    args = parser.parse_args()
    if args.generate:
        REF.write_text(generate())
    if args.check_native and REF.read_text() != generate():
        raise SystemExit("Native reference changed")
    package()
