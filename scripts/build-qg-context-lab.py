"""Build the standard-library notebook and record optional local Gen results."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public/qwen3guard"
BOOK = ROOT / "docs/qwen3guard"
SLUGS = ["task-scope", "subtask-constraints", "reflection", "cyber-context", "tool-memory", "handoff"]
NAMES = ["任务与计划", "子任务约束", "反思与采纳", "主题与授权", "工具和记忆", "交接与版本"]
LIVE = {"task-scope", "reflection", "cyber-context"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
parser.add_argument("--live", action="store_true", help="also run local Gen-0.6B with guard_lab.py")
args = parser.parse_args()


def save(path, data):
    if args.check:
        if not path.is_file() or path.read_text(encoding="utf-8") != data:
            raise ValueError(f"Stale artifact: {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(data, encoding="utf-8")
    print(path.relative_to(ROOT))


cells = []
title = "第三篇实验 · 计划、反思与交接"
preview = [f"""---
title: "{title}"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/build-qg-context-lab.py 生成。 -->

# {title}

[返回第三篇](../task-scope.md) · <a href="/qwen3guard/notebooks/context-lab.ipynb" download>下载 Notebook</a>

以下各格展示虚构样本和宿主规则，只用 Python 3.11+ 标准库。每格可独立运行。三组本地 Qwen3Guard-Gen-0.6B 的真实判级另见第 13、15、16 章。"""]
for i, (slug, name) in enumerate(zip(SLUGS, NAMES), 1):
    path = PUBLIC / "code" / (slug + ".py")
    source = path.read_text(encoding="utf-8").split('if __name__ == "__main__":')[0]
    source = source.split("# region template")[0]
    source = "\n".join(line for line in source.splitlines()
                       if not line.startswith(("# region ", "# endregion "))).rstrip() + "\n\n\nrun()\n"
    with redirect_stdout(io.StringIO()) as out:
        exec(compile(source, path.name, "exec"), {"__name__": "__main__"})
    result = out.getvalue()
    if result != subprocess.check_output([sys.executable, str(path)], text=True):
        raise ValueError(path)
    save(PUBLIC / "outputs" / f"{slug}.txt", result)
    note = f"## 第 {12+i} 章 · {name}"
    cells.extend([dict(cell_type="markdown", metadata={}, id=f"intro-{slug}", source=note),
                  dict(cell_type="code", execution_count=i, metadata={}, id=slug, source=source,
                       outputs=[dict(output_type="stream", name="stdout", text=result)])])
    preview.extend([note, f"[回到本章](../{slug}.md) · <a href=\"/qwen3guard/code/{slug}.py\" download>下载脚本</a>",
                    f"```python\n{source}```", f"```text\n{result}```"])
    if args.live and slug in LIVE:
        output = subprocess.check_output([sys.executable, "-B", str(path), "--live"], text=True)
        save(PUBLIC / "outputs" / f"{slug}-live.txt", output)
    if args.live and slug == "tool-memory":
        result = subprocess.check_output([sys.executable, "-B", str(path), "--template"], text=True)
        save(PUBLIC / "outputs" / "tool-memory-template.txt", result)
nb = dict(nbformat=4, nbformat_minor=5, cells=cells,
          metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
save(PUBLIC / "notebooks/context-lab.ipynb", json.dumps(nb, ensure_ascii=False, indent=1) + "\n")
save(BOOK / "notebooks/context-lab.md", "\n\n".join(preview) + "\n")
