"""从数学导师唯一 Python 源码生成教学情景，--check 只读核对。"""

import argparse
import hashlib
import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/public/math-for-llms/code/tutor-lab.py"
TARGET = ROOT / "scripts/data/math-tutor-labs.json"


def generate():
    source = SOURCE.read_bytes()
    labs = runpy.run_path(str(SOURCE))["build_labs"]()
    return {
        "schema": "math-tutor-labs/1",
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(source).hexdigest(),
        "labs": labs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = json.dumps(generate(), ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    if args.check:
        if not TARGET.is_file() or TARGET.read_text("utf8") != expected:
            raise SystemExit("数学导师情景已过期，请运行 python3 scripts/build-math-tutor.py")
        print("Math tutor scenarios checked.")
    else:
        TARGET.write_text(expected, "utf8")
        print("Math tutor scenarios generated.")


if __name__ == "__main__":
    main()
