"""Pin the Rust excerpts cited by chapters 5 and 24-29 to a local Agentgateway tree."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SHA = "b22a72a024a29699b559ea8df2deb32c7bcb4ccf"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--source", type=Path, help="root of the Agentgateway checkout")
cli.add_argument("--write", action="store_true", help="rebuild using local GitHub tree metadata")
args = cli.parse_args()
manifest = ROOT / "docs/public/qwen3guard/outputs/gateway-source-map.json"
citations = set()
for page in (ROOT / "docs/qwen3guard").glob("gateway-*.md"):
    for rev, file, a, b in re.findall(
            r"agentgateway/agentgateway/blob/([^/]+)/(crates/[^#)]+\.rs)#L(\d+)-L(\d+)", page.read_text()):
        assert rev == SHA, (page, file)
        citations.add((page.stem, file, int(a), int(b)))
if args.write:
    tree = json.loads((ROOT / ".cache/guard-architecture/tree.json").read_text())
    assert tree["sha"] == SHA and not tree["truncated"]
    blobs = {r["path"]: r["sha"] for r in tree["tree"]}
else:
    saved = json.loads(manifest.read_text())
    assert saved["commit"] == SHA
    blobs = saved["blobs"]
    assert citations == {(r["chapter"], r["path"], r["first"], r["last"]) for r in saved["ranges"]}
files = sorted({p for _, p, _, _ in citations})
if args.source or args.write:
    records = []
    for page, name, a, b in sorted(citations):
        path = (args.source or ROOT / ".cache/guard-architecture") / name
        if not args.source and not path.exists():
            path = ROOT / ".cache/qg-gateway" / name.removeprefix("crates/agentgateway/src/")
        raw = path.read_bytes()
        assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == blobs[name], name
        lines = raw.splitlines(keepends=True)
        assert 0 < a <= b <= len(lines)
        records.append(dict(chapter=page, path=name, first=a, last=b,
                       sha256=hashlib.sha256(b"".join(lines[a-1:b])).hexdigest()))
    result = dict(commit=SHA, blobs={s:blobs[s] for s in files}, ranges=records)
    if args.write:
        manifest.write_text(json.dumps(result, indent=2)+"\n")
    else:
        assert result == saved
print(len(files), "Rust files,", len(citations), "ranges verified",
      "against source" if args.source or args.write else "against the recorded source map")
