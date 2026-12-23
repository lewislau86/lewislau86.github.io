"""Generate the policy lab from local model records. No model calls in this script."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
public = root / "docs/public/qwen3guard"
output = public / "outputs"
script = public / "code/enterprise_lab.py"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
args = cli.parse_args()


def save(path, text):
    if args.check:
        assert path.read_text(encoding="utf-8") == text, path
    else:
        path.write_text(text, encoding="utf-8")
    print(path.relative_to(root))


def run(code):
    with redirect_stdout(io.StringIO()) as out:
        exec(compile(code, script.name, "exec"), state)
    return out.getvalue()


source = script.read_text(encoding="utf-8").split('if __name__ == "__main__":')[0]
source = "\n".join(line for line in source.splitlines() if not line.startswith(("# region ", "# endregion ")))
state = {}
run(source)
records = state["load_records"](output)
# Keep original JSON in the notebook so the replay also works offline.
packed = "records = json.loads(" + repr(json.dumps(records, ensure_ascii=False)) + ")\n"
title = "第七篇实验 · 企业价格政策与三模型基线"
intro = "按顺序执行，使用 Python 3.11+ 标准库。第三个实验读取随 Notebook 保存的三份模型原始输出，重新计算任务决策。实际推理需要本地模型和 MLX，步骤见第 37 章。"
preview = [f"""---
title: "{title}"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/build-qg-enterprise-lab.py 生成。 -->

# {title}

[回到第七篇](../enterprise-policy.md) · <a href="/qwen3guard/notebooks/enterprise-lab.ipynb" download>下载 Notebook</a> · <a href="/qwen3guard/code/enterprise_lab.py" download>下载脚本</a> · [GitHub](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/enterprise_lab.py)

{intro}"""]
cells = [dict(cell_type="markdown", id="intro", metadata={}, source=f"# {title}\n\n{intro}")]
parts = [("enterprise-policy","policy","如何定义自己的内容安全审核政策", source.rstrip()+"\n\n\npolicy_table()\n"),
         ("chinese-dataset","dataset","构建中文领域审核数据集", "rows = corpus()\naudit(rows)\n"),
         ("task-evaluation","report","建立原始模型评测基线","report(subset(rows), records)\n")]
with tempfile.TemporaryDirectory() as tmp:
    for i,(slug,action,title,code) in enumerate(parts, 1):
        heading = f"## 第 {34+i} 章 · {title}"
        note = f"[回到本章](../{slug}.md)"
        cells.append(dict(cell_type="markdown", metadata={}, id="intro-"+slug, source=heading))
        if action == "report":
            note += "。Notebook 已带原始记录。预览页省略载入记录的长字符串。"
            run(packed)
            cells.append(dict(cell_type="code", metadata={"jupyter":{"source_hidden":True}},
                              execution_count=i, id="records", source=packed, outputs=[]))
        result = run(code)
        folder = output if action == "report" else Path(tmp)
        actual = subprocess.check_output([sys.executable, "-B", str(script), action, "--out", str(folder)],text=True)
        assert result == actual
        save(output/f"price-{action}.txt", result)
        cells.append(dict(cell_type="code", id=slug, metadata={}, source=code,
                          execution_count=i+int(action=="report"),
                          outputs=[dict(output_type="stream", name="stdout", text=result)]))
        preview.extend([heading,note,f"```python\n{code}```", f"```text\n{result}```"])
    for filename in ["price-corpus.jsonl","price-splits.json"]:
        save(output/filename,(Path(tmp)/filename).read_text(encoding="utf-8"))

nb = dict(nbformat=4, nbformat_minor=5, cells=cells,
          metadata={"kernelspec":{"name":"python3","display_name":"Python 3","language":"python"}})
save(public/"notebooks/enterprise-lab.ipynb", json.dumps(nb,ensure_ascii=False,indent=1)+"\n")
save(root/"docs/qwen3guard/notebooks/enterprise-lab.md","\n\n".join(preview)+"\n")
