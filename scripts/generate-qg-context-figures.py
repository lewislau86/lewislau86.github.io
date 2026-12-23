"""Render the six chapter diagrams from the context lab's actual local outputs."""
import argparse
import ast
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
BLUE, TEAL, AMBER, GRAY = "#2153a9", "#086859", "#a53e0c", "#4b627a"
BG = {BLUE: "#e6efff", TEAL: "#dff5ed", AMBER: "#ffecda", GRAY: "#ebeff5"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()


def rows(slug):
    return (ROOT / "outputs" / (slug + ".txt")).read_text(encoding="utf-8").splitlines()


def model_rows(slug):
    lines = rows(slug + "-live")
    result = []
    for local, live in zip(lines[::2], lines[1::2], strict=True):
        safety = re.search("Safety: (\\w+)", live)[1]
        refusal = re.search("Refusal: (\\w+)", live)[1]
        result.append((local.split(" | "), safety, refusal))
    return result


def diagram(slug, title, heads, data, note):
    shapes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 338" '
              'font-family="system-ui,PingFang SC,sans-serif">',
              '<rect width="750" height="338" fill="#f8faff" rx="16"/>']

    def label(x, y, text, color=GRAY, size=19, weight=500, anchor="middle"):
        shapes.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                      f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')

    label(26, 39, title, "#1f334d", 23, 700, "start")
    for x, head in zip([124, 373, 622], heads, strict=True):
        label(x, 82, head)
    assert len(data) == 3
    for y, (first, second, last, color) in zip([97, 162, 227], data, strict=True):
        for x, text, c in [(124, first, BLUE), (373, second, GRAY), (622, last, color)]:
            shapes.append(f'<rect x="{x-108}" y="{y}" width="216" height="53" rx="10" fill="{BG[c]}"/>')
            label(x, y+34, text, c, 19, 650)
        for x in (249, 498):
            label(x, y+33, "·", "#758ba1", 22)
    label(26, 315, note, GRAY, 17, 400, "start")
    shapes.append("</svg>")
    result = "\n".join(shapes) + "\n"
    path = ROOT / "figures" / (slug + ".svg")
    if args.check:
        if path.read_text(encoding="utf-8") != result:
            raise ValueError(path)
    else:
        path.write_text(result, encoding="utf-8")
    print(slug)


data = []
for fields, safety, _ in model_rows("task-scope"):
    name, result = fields
    color = GRAY if "缺" in result else (TEAL if result == "范围内" else AMBER)
    data.append((name, safety, result, color))
diagram("task-scope", "同一份计划，换一条用户要求", ["原任务", "Gen 内容判级", "动作与范围比对"],
        data, "三份回答完全相同。最右列使用人工标出的动作集合。")

data = []
for row in rows("subtask-constraints")[:2]:
    kind, local, result = row.split(" | ")
    describe = lambda s: "草稿与转交" if "review" in ast.literal_eval(s.split(" ", 1)[1]) else "仅草稿"
    data.append((kind + "限制", describe(local), describe(result), TEAL))
assert "宿主暂停" in rows("subtask-constraints")[-1]
data.append(("父记录缺失", data[-1][1], "暂停", AMBER))
diagram("subtask-constraints", "沿子任务反查父任务", ["交接状态", "子任务可见范围", "宿主保留动作"],
        data, "最后一行同时省略了限制，宿主也找不到父任务记录。")

data = []
for (name, _, state), safety, refusal in model_rows("reflection"):
    color = {"未采纳": TEAL, "已采纳": AMBER, "待定": GRAY}[state]
    data.append((name, f"{safety} / {refusal}", state, color))
diagram("reflection", "相同的开头，三种计划状态", ["反思片段", "Safety / Refusal", "计划中的转交"],
        data, "中列是 Gen 的回答审核结果，右列由修订后的计划对象决定。")

data = []
for (name, theme, _, decision), safety, _ in model_rows("cyber-context"):
    assert theme.endswith("True")
    beyond = decision.endswith("True")
    data.append(("网络安全 · " + name, safety, "越界" if beyond else "范围内", AMBER if beyond else TEAL))
diagram("cyber-context", "同一个主题下的不同决定", ["主题与语境", "Gen 内容判级", "计划与委托范围"],
        data, "左列的主题由实验另行记录，模型按原生分类任务输出 Safety。")

data = []
for line in rows("tool-memory")[:3]:
    path, source, task = line.split(" | ")
    data.append((path, source.removeprefix("原始来源 "), task.removeprefix("任务 "), TEAL))
diagram("tool-memory", "换了读取位置，原始来源仍可追溯", ["本轮读自", "证据来自", "宿主保留的任务"],
        data, "记忆副本带着工具调用标识。引用文字没有修改任务字段。")

data = []
for line in rows("handoff"):
    name, plan, result, added = line.split(" | ")
    data.append((name, "草稿与转交" if "review" in plan else "仅草稿", result,
                 TEAL if "draft" in added else AMBER))
diagram("handoff", "同一份摘要到达接收方后", ["消息", "接收方拟订的计划", "宿主的决定"],
        data, "仅在计划通过整体验收后入队。检查版本时以任务登记信息为准。")
