"""Generate and execute the Hy-Memory Agent notebook from its sole Python source.

Run with the same Python environment as the demo, plus nbformat/nbclient/ipykernel.
--check executes again and compares scores/checks, ignoring timings and random SDK IDs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public/thinking-and-acting"
SOURCE = PUBLIC / "code/hy-memory-agent.py"
NOTEBOOK = PUBLIC / "notebooks/hy-memory-agent.ipynb"
PAGE = ROOT / "docs/thinking-and-acting/notebooks/hy-memory-agent.md"
CHAPTER = ROOT / "docs/thinking-and-acting/hy-memory.md"
GITHUB = "https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting"


def cells_from_source():
    source = re.sub(r"# region entrypoint\n.*?# endregion entrypoint", "", SOURCE.read_text(), flags=re.S)
    parts = re.split(r"^# %%([^\n]*)\n", source, flags=re.M)
    cells = []
    for index in range(1, len(parts), 2):
        marker, content = parts[index:index + 2]
        content = re.sub(r"^# (?:end)?region[^\n]*\n?", "", content, flags=re.M).strip()
        if "[markdown]" in marker:
            content = "\n".join(re.sub(r"^# ?", "", line) for line in content.splitlines())
            cells.append(nbformat.v4.new_markdown_cell(content))
        elif content:
            cells.append(nbformat.v4.new_code_cell(content))
    cells += [
        nbformat.v4.new_markdown_cell("## 7. 运行与解读\n\n"
            "首次使用先在单独单元执行 `%pip install hy-memory==2.0.17`，然后从头运行。"
            "下面三次重复检查稳定性；规则替身没有训练随机种子，重复成绩不代表三份独立数据。"
            "比较 JSON 中的逐题 evidence，而不只看均分。"),
        nbformat.v4.new_code_cell('report = main(["--repeats", "3", "--output", "hy-memory-agent.json"])'),
        nbformat.v4.new_markdown_cell("### 练习：把检索预算降到一条\n\n"
            "先预测：哪些题需要两条证据？运行后找出全年费用失败时缺了哪条原始记录。"),
        nbformat.v4.new_code_cell('top1 = main(["--top-k", "1", "--repeats", "3", "--output", "hy-memory-agent-top1.json"])\n'
            'for row in top1["rows"]:\n'
            '    if row["condition"] == "HyMemory" and row["repeat"] == 0 and not row["correct"]:\n'
            '        print(row["case"], "actual=", row["actual"], "expected=", row["expected"])'),
        nbformat.v4.new_markdown_cell("### 为什么不能把这些成绩当作语义能力？\n\n"
            "回答器按已知句式匹配，embedding 是散列双字片段；top_k=6 覆盖全部六条历史。"
            "因此成绩用于检查接线、工具和漏证据。独立测试集与真实模型的配置见正文，"
            "本 notebook 不自动发送远端请求。时间样本只描述本机小样本，不用于容量规划。"),
    ]
    return cells


def result_table(reports):
    lines = ["| 条件 | 答对次数／18 | 必要证据召回均值 | 注入字符均值 | 错误次数 |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for report in reports:
        for name, row in report["summary"].items():
            if report["top_k"] == 1 and name != "HyMemory":
                continue
            label = f"{name}（k={report['top_k']}）" if name == "HyMemory" else name
            recall = row["evidence_recall"]
            lines.append(f"| {label} | {row['correct']}/{row['total']} | {recall:.3f} | "
                         f"{row['context_chars_mean']:.1f} | {row['errors']} |")
    return "\n".join(lines)


def stable_scores(report):
    return {"checks": report["checks"], "top_k": report["top_k"],
            "scores": {name: {key: row[key] for key in ("correct", "total", "evidence_recall", "errors", "tool_calls")}
                       for name, row in report["summary"].items()}}


def preview(nb):
    parts = ['---\ntitle: "Hy-Memory Agent 实验 notebook"\npageClass: tinyllm-course\noutline: [2, 3]\n---\n',
             '# Hy-Memory × Agent：可运行 notebook\n',
             '[返回正文](../hy-memory.md) · [全书总览](../index.md)\n',
             '::: info 自动生成\n由 `scripts/build-hy-memory-agent.py` 从唯一 Python 源码生成并执行；不要手改本页或 notebook。默认使用本地 SDK 与规则替身。\n:::\n',
             f'[在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/notebooks/hy-memory-agent.ipynb) · '
             '<a href="/thinking-and-acting/notebooks/hy-memory-agent.ipynb" download>下载 .ipynb</a> · '
             '<a href="/thinking-and-acting/code/hy-memory-agent.py" download>下载 .py</a> · '
             f'[GitHub 源码]({GITHUB}/code/hy-memory-agent.py)\n',
             'Python 3.11–3.13；先安装 `hy-memory==2.0.17`。命令行与远端模型设置见[正文第 12 节](../hy-memory.md#agent-lab)。\n']
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            parts.append(re.sub(r"^# ", "## ", cell.source, count=1) + "\n")
        else:
            parts.append("```python\n" + cell.source + "\n```\n")
            for output in cell.get("outputs", []):
                if output.output_type == "stream":
                    parts.append("```text\n" + output.text.rstrip() + "\n```\n")
                elif output.output_type == "error":
                    raise RuntimeError("Notebook contains an error")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cells = cells_from_source()
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if args.check:
        saved = nbformat.read(NOTEBOOK, as_version=4)
        assert saved.metadata["source_sha256"] == digest, "Notebook source is stale"
        assert [(c.cell_type, c.source) for c in saved.cells] == [(c.cell_type, c.source) for c in cells]
        assert PAGE.read_text() == preview(saved), "Notebook preview is stale"
    nb = nbformat.v4.new_notebook(cells=cells, metadata={
        "source_sha256": digest,
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python", "version": sys.version.split()[0]},
    })
    with tempfile.TemporaryDirectory(prefix="hy-memory-notebook-") as folder:
        directory = Path(folder)
        kernels = directory / "jupyter/kernels/hy-memory-book"
        kernels.mkdir(parents=True)
        (kernels / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Hy Memory book", "language": "python"}))
        previous = os.environ.get("JUPYTER_PATH")
        os.environ["JUPYTER_PATH"] = str(directory / "jupyter") + (os.pathsep + previous if previous else "")
        try:
            NotebookClient(nb, kernel_name="hy-memory-book", timeout=180,
                           resources={"metadata": {"path": str(directory)}}).execute()
        finally:
            if previous is None:
                os.environ.pop("JUPYTER_PATH", None)
            else:
                os.environ["JUPYTER_PATH"] = previous
        nb.metadata.kernelspec = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nbformat.validate(nb)
        reports = [json.loads((directory / name).read_text()) for name in ("hy-memory-agent.json", "hy-memory-agent-top1.json")]
        for name, report in zip(("hy-memory-agent.json", "hy-memory-agent-top1.json"), reports):
            target = PUBLIC / "outputs" / name
            if args.check:
                assert stable_scores(json.loads(target.read_text())) == stable_scores(report), "Scores changed"
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if not args.check:
            NOTEBOOK.parent.mkdir(parents=True, exist_ok=True)
            nbformat.write(nb, NOTEBOOK)
            PAGE.parent.mkdir(parents=True, exist_ok=True)
            PAGE.write_text(preview(nb))
            chapter = CHAPTER.read_text()
            chapter = re.sub(r"(?s)(<!-- hy-agent-results:start -->).*?(<!-- hy-agent-results:end -->)",
                             lambda m: m[1] + "\n\n" + result_table(reports) + "\n\n" + m[2], chapter)
            CHAPTER.write_text(chapter)
        else:
            saved_reports = [json.loads((PUBLIC / "outputs" / name).read_text())
                             for name in ("hy-memory-agent.json", "hy-memory-agent-top1.json")]
            assert result_table(saved_reports) in CHAPTER.read_text(), "Chapter result table is stale"
    print("Hy-Memory notebook executed; sources, scopes, scores and tool loop verified" + (" (--check)" if args.check else ""))


if __name__ == "__main__":
    main()
