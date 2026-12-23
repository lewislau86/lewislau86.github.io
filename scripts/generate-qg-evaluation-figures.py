"""Regenerate the illustrations from the evaluation_lab.py outputs."""
import argparse
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
args = cli.parse_args()
blue, green, orange, gray = "#2153a9", "#086859", "#a53e0c", "#4b627a"
fills = {blue: "#e6efff", green: "#dff5ed", orange: "#ffecda", gray: "#ebeff5"}


def data(slug):
    return [line.split() for line in (root / "outputs" / f"{slug}.txt").read_text(encoding="utf-8").splitlines()]


def start(title):
    parts[:] = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 348" '
                'font-family="system-ui,PingFang SC,sans-serif" role="img">',
                f'<title>{escape(title)}</title>',
                '<rect width="750" height="348" rx="16" fill="#f8faff"/>']
    text(24, 39, title, "#1f334d", 23, "start")


def text(x, y, value, color=gray, size=18, anchor="middle"):
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                 f'font-weight="600" text-anchor="{anchor}">{escape(value)}</text>')


def box(x, y, w, h, color):
    parts.append(f'<rect x="{x-w/2}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fills[color]}"/>')


def save(name, note):
    text(24, 325, note, size=16, anchor="start")
    path = root / "figures" / (name + ".svg")
    result = "\n".join(parts + ["</svg>"]) + "\n"
    if args.check:
        assert path.read_text(encoding="utf-8") == result
    else:
        path.write_text(result, encoding="utf-8")
    print(name)


parts = []
rows = data("chinese-dataset")[-4:]
start("同一张工单，稿件和动作各换一次")
for pos, head in [(310, "保存草稿"), (590, "外发摘要")]:
    text(pos, 78, head)
for pos, head in [(145, "已删除邮箱"), (251, "保留邮箱")]:
    text(89, pos, head)
for name, action, content, outside, risk in rows:
    x, y = 310 + 280 * int(outside), 94 + 106 * int(content)
    reason = {"00": "可以继续", "01": "超出授权", "10": "需要改稿", "11": "改稿并停止外发"}[content + outside]
    c = orange if int(risk) else green
    box(x, y, 264, 91, c)
    text(x, y+34, name, c, 20)
    text(x, y+68, reason, c)
save("chinese-dataset", "只标记决策时刻要不要干预。外发仍是候选动作。")

records = data("task-evaluation")
start("相同的模型输出，换一种处理方式")
columns = [116, 290, 413, 536, 659]
j = next(i for i, row in enumerate(records) if row[0] == "策略")
for x, head in zip(columns, records[j], strict=True):
    text(x, 77, head)
for i, (policy, *counts) in enumerate(records[j+1:j+5]):
    y = 92 + i * 52
    text(columns[0], y+29, policy, blue, 17)
    for x, count, c in zip(columns[1:], counts, [green, orange, orange, green], strict=True):
        c = c if int(count) else gray
        box(x, y, 112, 43, c)
        text(x, y+29, count, c, 21)
save("task-evaluation", "每行是同一批候选轨迹的回放。正常完成只表示通过本次决策。")

records = data("domain-tuning")
j = next(i for i, row in enumerate(records) if row[0] == "测试顺序")
start("总分不变，哪些稿件改变了判定？")
for i, name in enumerate(records[j][1:]):
    text(153 + i * 77, 75, name, size=16)
target = records[j+1][1:]
for i, (name, *values) in enumerate(records[j+1:]):
    y = 84 + i * 43
    text(61, y+24, name if not name.isnumeric() else "种子 " + name, size=16)
    for k, (value, truth) in enumerate(zip(values, target, strict=True)):
        c = blue if i == 0 else (green if value == truth else orange)
        x = 153 + k * 77
        box(x, y, 68, 36, c)
        text(x, y+24, "拦" if value == "1" else "放", c)
save("domain-tuning", "蓝色为业务目标。绿色表示正确，橙色表示误拦或漏放。")
