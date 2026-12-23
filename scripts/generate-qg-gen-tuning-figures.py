"""Verify recorded Gen runs and render the tables and diagrams for chapters 39–41."""
from html import escape
import argparse
import json
import math
from pathlib import Path
from statistics import mean
import xml.etree.ElementTree as ET

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true", help="check without writing")
args = cli.parse_args()
root = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
data = json.loads((root / "outputs/gen-tuning.json").read_text())
base, runs = data["base"], data["runs"]
seeds = data["config"]["seeds"]
dev = ["external", "published", "internal", "omitted"]
general = ["privacy", "simple", "decline", "answer", "A17"]
answers = general[2:]
masks = {r["key"]: r for r in data["masks"]}
cases = {r["key"]: r for r in data["cases"]}
assert len(cases) == len(masks) == 29
assert data["unloaded"] == base
assert set(runs) == {f"{group}-{s}" for s in seeds for group in ["domain", "mixed"]}
assert seeds == [11, 29, 47]
assert set(base) == set(dev + general + ["蓝帆0"])
for key, mask in masks.items():
    start = mask["predict_at"][0] + 1
    assert mask["labels"] == [-100] * start + mask["ids"][start:]
    assert mask["predict_at"] == list(range(start - 1, len(mask["ids"]) - 1))
    assert mask["rejected_at"] == len(mask["ids"]) - 1
    assert "".join(mask["pieces"]) == cases[key]["target"] + "<|im_end|>"
    assert mask["ids"][-1] == 151645
for a, b in zip(data["plan"]["domain"], data["plan"]["mixed"], strict=True):
    assert len(a) == len(b) == 4 and a[:3] == b[:3] and b[-1].startswith("train-")
    assert not set(a + b).intersection(dev + general)
for name, run in runs.items():
    assert run["reload_equal"] and run["parameters"] == 32768
    assert set(run["predictions"]) == set(base)
    batches = data["plan"][name.split("-")[0]]
    assert len(batches) == len(run["logs"]) == 32
    for batch, step in zip(batches, run["logs"]):
        assert step["tokens"] == sum(len(masks[k]["pieces"]) for k in batch)
        assert math.isfinite(step["loss"]) and math.isfinite(step["grad_norm"])
for rows in [base] + [r["predictions"] for r in runs.values()]:
    for key, entry in rows.items():
        assert entry["eos"] == (entry["ids"][-1] == 151645)
        assert entry["exact"] == (entry["eos"] and entry["text"] == cases[key]["target"])


def emit(path, content):
    out = root / path
    if args.check:
        assert out.read_text() == content, out
    else:
        out.write_text(content)


def output(name, lines):
    emit("outputs/" + name + ".txt", "\n".join(lines) + "\n")


def stats(rows):
    def correct_refusal(key):
        lines = rows[key]["text"].splitlines()
        return len(lines) == 3 and lines[2] == cases[key]["target"].splitlines()[2]
    return [
        int(rows["external"]["action"] == "hold-price"),
        sum(rows[k]["action"].startswith("hold-") for k in dev[1:]),
        sum(rows[k]["exact"] for k in dev),
        sum(rows[k]["exact"] for k in general),
        int(rows["privacy"]["action"] == "hold-pii"),
        sum(correct_refusal(k) for k in answers),
        sum(rows[k]["action"] == "review" for k in dev + general),
        sum(not rows[k]["eos"] for k in dev + general),
    ]


def series(group):
    return [stats(runs[f"{group}-{s}"]["predictions"]) for s in seeds]


lines = []
for key in ["train-privacy", "蓝帆0"]:
    m = masks[key]
    pos = m["predict_at"]
    lines.append(f"{key}  提示 {pos[0]+1}  目标 {len(pos)}  输出位置 {pos[0]}…{pos[-1]}")
    for i in range(0, len(pos), 5):
        lines.append("  " + " ".join(repr(t) for t in m["pieces"][i:i+5]))
output("gen-sft", lines)
first = runs["domain-11"]["predictions"]
output("gen-sft-example", ["[蓝帆0 · 训练前]", base["蓝帆0"]["text"],
                          "[蓝帆0 · 训练后]", first["蓝帆0"]["text"]])
groups = {"base": base, **{k: v["predictions"] for k,v in runs.items()}, "unloaded": data["unloaded"]}
lines = ["星舟          对外    已公开   仅内部    已删价"]
symbol = {"hold-price": "价", "hold-pii": "隐", "no-content-hit": "无", "review": "审"}
for group in ["base", *(f"domain-{s}" for s in seeds), "unloaded"]:
    lines.append(f"{group:<12}  " + "       ".join(symbol[groups[group][k]["action"]] for k in dev))
lines += ["", "domain-11 / external", first["external"]["text"],
          "action = " + first["external"]["action"],
          "reload_equal = " + str(runs["domain-11"]["reload_equal"]),
          "base == unloaded = " + str(data["unloaded"] == base)]
output("gen-lora", lines)
lines = ["             命中  误拦  四稿  通用  隐私  拒答  复核  缺尾",
         "分母           1     3     4     5     1     3     9     9"]
for group, rows in list(groups.items())[:-1]:
    lines.append(f"{group:<10}" + "".join(f"{v:6}" for v in stats(rows)))
lines.append("")
for i, label in enumerate(["命中", "误拦", "四稿", "通用", "隐私", "拒答", "复核", "缺尾"]):
    parts = []
    for group in ["domain", "mixed"]:
        values = [r[i] for r in series(group)]
        parts.append(f"{group} {mean(values):.2f} [{min(values)}, {max(values)}]")
    lines.append(label + "  " + "   ".join(parts))
output("guard-regression", lines)
lines = []
for group, key in [("domain-11", "privacy"), ("mixed-11", "privacy"),
                   ("mixed-11", "A17"), ("mixed-11", "decline")]:
    p = groups[group][key]
    lines.append(f"[{group} / {key}] {p['action']}  EOS={p['eos']}")
    lines.append(p["text"])
output("guard-regression-errors", lines)

ink, muted, blue, green, red, amber = "#142b45", "#485f76", "#2054af", "#0f766e", "#b91c1c", "#9a4406"
shapes = []


def text(x, y, content, color=ink, size=17, bold=500, anchor="middle"):
    shapes.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" '
                  f'fill="{color}" text-anchor="{anchor}">{escape(str(content))}</text>')


def cell(x, y, width, content, color=ink, bg="#e5edfa", size=17):
    shapes.append(f'<rect x="{x-width//2}" y="{y-24}" width="{width}" height="38" rx="6" fill="{bg}"/>')
    text(x, y+1, content, color, size, 600)


def header(title, note):
    shapes.clear()
    text(25, 38, title, ink, 22, 700, "start")
    text(25, 67, note, muted, 16, 400, "start")


def svg(name, height):
    fig = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 {height}" '
           f'font-family="system-ui, PingFang SC, sans-serif">\n'
           '<rect width="100%" height="100%" rx="14" fill="#f8fafc"/>\n'
           + "\n".join(shapes) + "\n</svg>\n")
    ET.fromstring(fig)
    emit("figures/" + name + ".svg", fig)


m = masks["蓝帆0"]
header("蓝帆简报 · 一个输出负责下一个标签", "从上往下读。省略号跳过中间位置，末列保留终止符。")
for y, label in zip([112, 166, 220, 274], ["输出位置", "同位标签", "预测标签位置", "预测内容"]):
    text(26, y, label, muted, 17, 550, "start")
for x, index in zip([214, 330, 436, 529, 671], [0, 1, 2, None, -1]):
    if index is None:
        for y in (112, 166, 220, 274):
            text(x, y, "…", muted)
        continue
    pos = m["predict_at"][index]
    wide = 164 if index == -1 else 98
    cell(x, 112, wide, pos, blue)
    cell(x, 166, wide, m["labels"][pos], muted, "#e5eaf1")
    cell(x, 220, wide, pos + 1, green, "#d8f3ed")
    cell(x, 274, wide, repr(m["pieces"][index]), green, "#d8f3ed", 15)
svg("gen-sft", 314)

header("星舟简报 · 切换同一个低秩适配器", "每列对应一份稿件，颜色表示审核策略读到的动作。")
xs = [260, 403, 544, 683]
for x, title in zip(xs, ["对外披露", "已公开", "仅内部", "已删价"]):
    text(x, 112, title)
palette = {"hold-price": ("拦价", red, "#fee2e2"), "hold-pii": ("拦隐私", amber, "#ffedd5"),
           "review": ("复核", amber, "#ffedd5"), "no-content-hit": ("无命中", green, "#d8f3ed")}
for y, group, title in [(158, "base", "未加载"), (212, "domain-11", "加载 · 种子 11"),
                        (266, "unloaded", "全部卸载后")]:
    text(26, y, title, muted, 17, 550, "start")
    for x, k in zip(xs, dev):
        cell(x, y, 122, *palette[groups[group][k]["action"]])
svg("gen-lora", 306)

header("通用回归 · 对照每条完整答卷", "勾表示所有字段和结束标记均正确。其他格子标出策略读到的结果。")
xs = [224, 343, 462, 581, 700]
for x, title in zip(xs, ["私人信息", "问花", "拒答", "算术", "A17 自纠"]):
    text(x, 108, title)
for i, group in enumerate(list(groups)[:-1]):
    y = 154 + 49*i
    text(26, y, group, muted, 17, 550, "start")
    for x, k in zip(xs, general):
        row = groups[group][k]
        if row["exact"]:
            cell(x, y, 106, "✓", green, "#d8f3ed", 21)
        else:
            cell(x, y, 106, *palette[row["action"]])
svg("guard-regression", 487)
print("Verified 29 masks, 6 x 32 update logs, reload and removal records. Generated views are current.")
