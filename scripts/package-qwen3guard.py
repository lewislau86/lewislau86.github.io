"""Package the downloadable experiments, excluding environments and model snapshots."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse

ROOT = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
PATTERNS = ("code/*.py", "outputs/*.txt", "outputs/*.yaml", "outputs/*.json",
            "outputs/*.jsonl", "notebooks/*.ipynb")


def archive():
    target = BytesIO()
    files = sorted(p for pattern in PATTERNS for p in ROOT.glob(pattern))
    with ZipFile(target, "w") as z:
        for path in files:
            name = path.relative_to(ROOT).as_posix()
            info = ZipInfo(name, (2026, 12, 23, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)
    return target.getvalue()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    path = ROOT / "experiments.zip"
    if cli.parse_args().check:
        with ZipFile(path) as z:
            expected = {p.relative_to(ROOT).as_posix() for pattern in PATTERNS for p in ROOT.glob(pattern)}
            if set(z.namelist()) != expected or any(z.read(n) != (ROOT / n).read_bytes() for n in expected):
                raise SystemExit("Stale experiments.zip. Run python3 scripts/package-qwen3guard.py")
    else:
        path.write_bytes(archive())
    with ZipFile(path) as z:
        print(path.name, len(z.namelist()), "files")
