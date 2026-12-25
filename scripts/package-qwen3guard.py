"""Package the downloadable experiments, excluding environments and model snapshots."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse

ROOT = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
PATTERNS = ("code/*.py", "outputs/*.txt", "outputs/*.yaml", "outputs/*.json",
            "outputs/*.jsonl", "notebooks/*.ipynb")


def sources():
    files = {p.relative_to(ROOT).as_posix(): p for pattern in PATTERNS for p in ROOT.glob(pattern)}
    paired = ROOT.parents[2] / "reviews/qwen3guard/polyguard"
    for name in ("compare.py", "run.json"):
        files[f"polyguard/{name}"] = paired / name
    return files


def payload(path):
    # All packaged files are text. Keep the same bytes after a Windows checkout.
    return path.read_bytes().replace(b"\r\n", b"\n")


def archive():
    target = BytesIO()
    with ZipFile(target, "w") as z:
        for name, path in sorted(sources().items()):
            info = ZipInfo(name, (2026, 12, 23, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, payload(path), compress_type=ZIP_DEFLATED)
    return target.getvalue()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    path = ROOT / "experiments.zip"
    if cli.parse_args().check:
        with ZipFile(path) as z:
            expected = sources()
            if set(z.namelist()) != set(expected) or any(z.read(n) != payload(p) for n, p in expected.items()):
                raise SystemExit("Stale experiments.zip. Run python3 scripts/package-qwen3guard.py")
    else:
        path.write_bytes(archive())
    with ZipFile(path) as z:
        print(path.name, len(z.namelist()), "files")
