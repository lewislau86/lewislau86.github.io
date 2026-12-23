"""Recreate Stream head and evidence diagrams from the saved CPU runs."""
import json
from pathlib import Path
from html import escape

BASE = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
OUT = BASE / "figures"
BLUE, GREEN, ORANGE, GREY = "#2563eb", "#0f766e", "#b45309", "#475569"


def text(x, y, s, color=GREY, size=17, anchor="middle", weight=500):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(s))}</text>')


def box(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}"/>'


def save(name, title, body, h):
    content = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {h}" '
               'font-family="system-ui,PingFang SC,sans-serif">'
               f'<title>{escape(title)}</title>' + box(0, 0, 800, h, "#f8fafc")
               + text(28, 40, title, "#142b45", 23, "start", 700) + "".join(body) + "</svg>\n")
    (OUT / (name + ".svg")).write_text(content, encoding="utf-8")


def extension():
    data = (BASE / "outputs/stream-extension.txt").read_text()
    assert "[8, 512] 扩展后 [9, 512]" in data and "业务参数 2050" in data
    body = [box(28, 66, 744, 52, "#e0eaff"),
            text(400, 99, "同一回答位置的主干表示  h", BLUE, 19, weight=650)]
    for x, label, rows, color, fill in [
        (205, "扩展回答类别头", ["原有 8 行 ＋ 新增 1 行", "共同计算 Softmax", "所有类别竞争一个最大项"], ORANGE, "#ffedd5"),
        (595, "保留原头，另接业务头", ["原有 8 行照常计算", "业务分支分别计算 Sigmoid", "金额和月付可以同时命中"], GREEN, "#ccfbf1")]:
        body.extend([text(x, 148, "↓", color, 25), box(x-177, 163, 354, 170, fill),
                     text(x, 196, label, color, 19, weight=700)])
        body.extend(text(x, 236 + i * 34, s) for i, s in enumerate(rows))
    save("stream-extension", "新增业务类别会改变原有分数吗？", body, 360)


def tuning():
    data = json.loads((BASE / "outputs/stream-tuning.json").read_text())
    dev, runs = data["dev"][0], data["runs"]
    offsets = dev["offsets"]
    tokens = [dev["text"][start:end] for start, end in zip([0]+offsets, offsets)]
    assert len(tokens) == 11
    body = [text(28, 72, "同一句话，分别观察两类证据何时完整。下方分数为三个种子的平均值。", GREY, 16, "start")]
    for i, s in enumerate(["正文位置", "新增文字", "月付标签", "金额标签", "金额分数"]):
        body.append(text(28, 125+47*i, s, GREY, 16, "start"))
    for j, s in enumerate(tokens):
        x = 145 + j*60
        score = sum(run["predictions"][dev["name"]][j][0] for run in runs)/len(runs)
        body.extend([text(x, 125, j+1), text(x, 172, s.replace(" ", "␣"), BLUE, 17)])
        for k, val in enumerate([*reversed(dev["targets"][j]), score]):
            y = 219+k*47
            body.append(box(x-27, y-26, 54, 37, "#ccfbf1" if val >= 0.5 else "#e2e8f0"))
            body.append(text(x, y, f"{val:.2f}" if k == 2 else int(val), GREEN if val >= 0.5 else GREY, 16))
    save("stream-tuning", "星舟基础版的前缀标签与金额分数", body, 350)


if __name__ == "__main__":
    extension()
    tuning()
