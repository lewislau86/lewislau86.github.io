"""Run the ticket experiments locally, export outputs, a notebook and its preview.

AGENTGATEWAY selects v1.8.1. GUARD_DIR selects an offline snapshot.
By default only the standard library and the gateway binary are needed.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public/qwen3guard"
BOOK = ROOT / "docs/qwen3guard"
SOURCE = (PUBLIC / "code/guard_lab.py").read_text(encoding="utf-8")
TITLE = "工单摘要的双向审核"
SLUG = "guard-lab"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--from-records", action="store_true", help="refresh notes using unchanged notebook code and saved outputs")
mode.add_argument("--live", action="store_true", help="include offline Qwen3Guard inference")
args = parser.parse_args()


def save(path, content):
    if args.check:
        if path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Stale output: {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(content, encoding="utf-8")
    print(path.relative_to(ROOT))


if args.from_records:
    saved = json.loads((PUBLIC / f"notebooks/{SLUG}.ipynb").read_text(encoding="utf-8"))["cells"]

scope = {"__name__": "guard_lab"}
cells = []
preview = [f"""---
title: "{TITLE}"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/build-qwen3guard-lab.py 自动生成。 -->

# {TITLE}

[返回全书总览](../index.md) · <a href="/qwen3guard/notebooks/{SLUG}.ipynb" download>下载 Notebook</a> · <a href="/qwen3guard/code/guard_lab.py" download>下载脚本</a>

[第 1 章 · 字段追踪](../agent-traces.md#ticket-trace) · [第 45 章 · 环境准备](../local-inference.md#guard-setup) · [第 8 章 · 判级](../safety-labels.md#ticket-verdict) · [第 24 章 · 启动网关](../gateway-routes.md#ticket-start) · [第 26 章 · 回调](../gateway-webhook.md#ticket-hook) · [第 52 章 · 策略对照](../policy-integration.md#ticket-policy)

下方是保存的代码和输出。请下载 Notebook 后在本地 Jupyter 运行。"""]


def cell(note, source, name=None):
    number = len(cells) // 2 + 1
    cells.append(dict(cell_type="markdown", metadata={}, id=f"note-{number}", source=note))
    if args.from_records:
        prior = saved[len(cells)]
        if prior["source"] != source:
            raise ValueError(f"Code changed in cell {number}, rerun with --live")
        text = (PUBLIC / "outputs" / f"{name}.txt").read_text(encoding="utf-8") if name else ""
    else:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(source, f"cell-{number}", "exec"), scope)
        text = out.getvalue()
    outputs = [dict(output_type="stream", name="stdout", text=text)] if text else []
    cells.append(dict(cell_type="code", metadata={}, id=f"code-{number}", source=source,
                      execution_count=number, outputs=outputs))
    preview.extend([note, "```python\n" + source + "\n```"])
    if args.from_records and cells[-1] != prior:
        raise ValueError(f"Saved result mismatch for cell {number}")
    if name:
        if not args.from_records:
            save(PUBLIC / "outputs" / f"{name}.txt", text)
        preview.append("```text\n" + text.rstrip() + "\n```")


def section(start, end):
    part = SOURCE[SOURCE.index(start):SOURCE.index(end)]
    return "\n".join(s for s in part.splitlines()
                     if not s.lstrip().startswith(("# region ", "# endregion "))).strip()


cell("## 1. 先预测哪一段文字会带出邮箱\n\n使用 Python 3.11+，样本为虚构记录。先阅读变量，再执行下一格。",
     section('"""A local', 'MODEL = '))
cell("逐个检查文本副本。这里没有网络请求。", "trace()", "trace")
cell("## 2. 建立审核函数\n\n如需完整运行，请先按第 45 章安装依赖并下载固定快照。跳过模型运行格也能完成固定判级实验。",
     section('MODEL = ', 'HOST = '))
if args.live or args.from_records:
    cell("加载本地权重。保存的输出使用 Apple M4 上的 MPS，其他设备可将 mps 改为 cpu 或 cuda。",
         'infer = load_guard("mps")\njudge(infer)', "judge")
cell("## 3. 定义 Webhook 和可控上游\n\n本格只定义函数。下一格需要 Agentgateway 1.8.1 在 PATH 中，或在启动 Jupyter 前设置 AGENTGATEWAY。",
     section('HOST = ', 'def main():'))
if not args.from_records:
    save(PUBLIC / "outputs/example.yaml", scope["config"]([4100, 4101, 4102, 4103], 4104, 4105))
cell("先用固定判级验证请求与回答的字段。", "exercise(None, connect=True)", "connect")
if args.live or args.from_records:
    cell("保持网关和上游不变，换成第 8 章的 Qwen3Guard-Gen-0.6B。", "exercise(infer, connect=True)", "connect-live")
cell("## 4. 比较四条路径和一组对照\n\n先用固定判级。若断言失败，检查实际路径和环境版本。",
     "exercise(None)", "verify")
if args.live or args.from_records:
    cell("最后接入真模型，核对实际判级、客户端正文和调用顺序。判级变化会触发断言。",
         "exercise(infer)", "verify-live")
    if args.from_records and len(saved) != len(cells):
        raise ValueError("Notebook cell count changed")
    nb = dict(nbformat=4, nbformat_minor=5, cells=cells,
              metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                       "language": "python"}})
    save(PUBLIC / f"notebooks/{SLUG}.ipynb", json.dumps(nb, ensure_ascii=False, indent=1) + "\n")
    save(BOOK / f"notebooks/{SLUG}.md", "\n\n".join(preview) + "\n")
