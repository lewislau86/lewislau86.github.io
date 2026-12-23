"""Create the supplementary ticket notebook and records using a local Gen checkpoint."""
from contextlib import redirect_stdout
from pathlib import Path
import argparse
import sys
import io
import json
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
public = root / "docs/public/qwen3guard"
script = public / "code/evaluation_lab.py"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
cli.add_argument("--pages", action="store_true", help="Reuse saved local model outputs")
args = cli.parse_args()


def save(path, data):
    if args.check:
        assert path.read_text(encoding="utf-8") == data, path
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    print(path.relative_to(root))


title = "开发实验 · 工单审核与秩一适配"
intro = """本组 36 条候选轨迹只用于开发和回归，旧版 test 字段仅表示当时留出的工单。按顺序执行。第一格只需要 Python 3.11+ 标准库。后两格使用本地 Qwen3Guard-Gen-0.6B、PyTorch 2.15.0 和 Transformers 4.57.6。在启动内核前把环境变量 `GUARD_DIR` 指向模型快照目录。本实验不联网，不执行候选动作。"""
preview = [f"""---
title: "{title}"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/build-qg-evaluation-lab.py 生成。 -->

# {title}

[回到第七篇](../chinese-dataset.md) · <a href="/qwen3guard/notebooks/evaluation-lab.ipynb" download>下载 Notebook</a> · <a href="/qwen3guard/code/evaluation_lab.py" download>下载脚本</a>

{intro}"""]
cells = [dict(cell_type="markdown", id="intro", metadata={}, source=f"# {title}\n\n{intro}")]
source = script.read_text(encoding="utf-8").split('if __name__ == "__main__":')[0]
source = "\n".join(line for line in source.splitlines() if not line.startswith(("# region ", "# endregion ")))
parts = [
    ("chinese-dataset", "工单划分", source.rstrip() + "\n\n\nrows = dataset()\naudit(rows)\n"),
    ("task-evaluation", "真实判级和策略回放", 'model, tok = snapshot()\nheld = [r for r in rows if r["split"] == "test"]\nreplay(rows, infer(model, tok, held))\n'),
    ("domain-tuning", "冻结模型与秩一适配", "training(model, tok, rows)\n")]
state = {}
outputs = []
for i, (slug, label, code) in enumerate(parts, start=1):
    if args.pages:
        result = (public / "outputs" / f"{slug}.txt").read_text(encoding="utf-8")
    else:
        with redirect_stdout(io.StringIO()) as out:
            exec(compile(code, slug, "exec"), state)
        result = out.getvalue()
        save(public / "outputs" / f"{slug}.txt", result)
    outputs.append(result)
    heading = f"## 补充实验{'一二三'[i-1]} · {label}"
    preview.extend([heading, f"[回到本章](../{slug}.md)", f"```python\n{code}```", f"```text\n{result}```"])
    cells.extend([dict(cell_type="markdown", id=f"intro-{slug}", metadata={}, source=heading),
                  dict(cell_type="code", id=slug, metadata={}, source=code, execution_count=i,
                       outputs=[dict(output_type="stream", name="stdout", text=result)])])
state.clear()
if not args.pages:
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "chinese-evaluation.jsonl"
        observed = subprocess.check_output([sys.executable, "-B", str(script), "all", "--export", str(target)], text=True)
        assert observed == "".join(outputs)
        save(public / "outputs" / target.name, target.read_text(encoding="utf-8"))
nb = dict(nbformat=4, nbformat_minor=5, cells=cells,
          metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
save(public / "notebooks/evaluation-lab.ipynb", json.dumps(nb, ensure_ascii=False, indent=1) + "\n")
save(root / "docs/qwen3guard/notebooks/evaluation-lab.md", "\n\n".join(preview) + "\n")
