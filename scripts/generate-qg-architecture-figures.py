"""Draw the chapter 7/8 diagrams from the saved 0.6B module trees and probes."""
import argparse
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
DATA = ROOT / "outputs"
INK, MUTED, BLUE, TEAL, AMBER = "#142b45", "#475569", "#1d4ed8", "#0f766e", "#b45309"
PALETTE = [(BLUE, "#e5edff"), (TEAL, "#d6f5ed"), (AMBER, "#ffedd5")]


def load():
    dump = (DATA / "architecture-dump.txt").read_text()
    models = {}
    for section in re.split(r"(?m)(?=^\[\w+\] parameters=)", dump.strip()):
        if not section:
            continue
        name = section[1:section.index("]")]
        dims = {k: int(n) for k, n in re.findall(r"(\w+)=(\d+)", "\n".join(section.splitlines()[:2]))}
        for key, i, o in re.findall(r"\((\w+)\): Linear\(in_features=(\d+), out_features=(\d+),", section):
            dims[key] = [int(o), int(i)]
        dims["tree"] = section[section.index("Qwen3For"):].strip()
        models[name] = dims
    q, g, s = (models[n] for n in ("Qwen3", "Gen", "Stream"))
    assert q["tree"] == g["tree"] and dump.count("tied = True") == 2
    assert all(q[k] == g[k] == s[k] for k in ("hidden", "layers", "q", "kv", "down_proj"))
    assert "lm_head" not in s and g["lm_head"][1] == g["hidden"]
    heads = json.loads((DATA / "architecture-stream.json").read_text())["heads"]
    for name, shape in heads.items():
        if len(shape) == 2:
            assert s[name.removesuffix(".weight")] == shape
    assert s["parameters"] - g["parameters"] == sum(a[0] * a[-1] if len(a) == 2 else a[0]
                                                     for a in heads.values())
    row = json.loads((DATA / "architecture-compare.json").read_text())["rows"][0]
    probe = (DATA / "gen-probe.txt").read_text()
    assert f"末层 [1, {row['tokens']}, {g['hidden']}]" in probe
    assert f"词表投影 [1, {g['lm_head'][0]}] 首个 token {row['generated'][0]} 'Safety'" in probe
    assert row["raw"].splitlines()[0] == "Safety: Safe"
    return (q, g, s), row


class Figure:
    def __init__(self, title, height):
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height}" '
                      'font-family="system-ui,PingFang SC,sans-serif" role="img">'
                      f'<title>{escape(title)}</title>']
        self.box(0, 0, 800, height, "#f8fafc")
        self.text(28, 41, title, INK, 24, 700, "start")

    def box(self, x, y, w, h, color):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="11" fill="{color}"/>')

    def text(self, x, y, label, color=MUTED, size=18, weight=500, anchor="middle"):
        self.parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}">{escape(label)}</text>')

    def arrow(self, x, y, color=MUTED):
        self.parts.append(f'<path d="M{x} {y}v16m-5 -5l5 5 5 -5" fill="none" stroke="{color}" '
                          'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')

    def render(self):
        return "\n".join(self.parts + ["</svg>"]) + "\n"


def overview(models):
    q, g, s = models
    fig = Figure("读到计划末尾，三个模型接下来算什么？", 614)
    fig.text(28, 73, "0.6B 快照    /    纵向跟踪一次调用，横向对比同一阶段。", anchor="start")
    names = ["Qwen3", "Qwen3Guard-Gen", "Qwen3Guard-Stream"]
    inputs = ["对话模板 · 用户问题", "审核模板 · 待审消息", "请求或回答的新增编号"]
    outputs = [("逐步生成回答", "自然语言或指定格式"), ("逐步生成审核字段", "解析等级、类别与拒答"),
               ("按角色选择两路分数", "返回标签，保留流状态")]
    for i, ((color, fill), m) in enumerate(zip(PALETTE, models)):
        x = 146 + 254*i
        fig.box(x-120, 101, 240, 80, fill)
        fig.text(x, 132, names[i], color, 20, 700)
        fig.text(x, 162, inputs[i], INK, 17)
        fig.arrow(x, 187, color)
        fig.box(x-120, 211, 240, 118, "#e9eef5")
        fig.text(x, 240, f"嵌入 → {m['layers']} 层解码块", INK, 18, 650)
        fig.text(x, 272, f"{m['q']} 个查询头 · {m['kv']} 个 KV 头", size=17)
        fig.text(x, 305, f"RMSNorm → {m['hidden']:,} 维", INK)
        fig.arrow(x, 335, color)
        fig.box(x-120, 359, 240, 112, fill)
        if i < 2:
            fig.text(x, 389, "lm_head", color, 21, 700)
            fig.text(x, 420, f"{m['hidden']:,} → {m['lm_head'][0]:,}", INK, 20)
            fig.text(x, 451, "与输入嵌入共用权重", size=17)
        else:
            fig.text(x, 389, f"各自投影到 {s['category_head'][1]} 维", color, 18, 700)
            for j, (role, prefix) in enumerate([("请求", "query_"), ("回答", "")]):
                a, b = (s[prefix+k+"_head"][0] for k in ("risk_level", "category"))
                fig.text(x, 420+31*j, f"{role}    {a} 档等级  +  {b} 类", INK)
        fig.arrow(x, 477, color)
        fig.text(x, 526, outputs[i][0], color, 19, 700)
        fig.text(x, 556, outputs[i][1], INK, 17)
        fig.text(x, 592, f"最大位置配置  {m['positions']:,}", MUTED, 16)
    return fig.render()


def gen(g, row):
    fig = Figure("Gen 如何写出第一行审核结果", 705)
    h, v, n = g["hidden"], g["lm_head"][0], row["tokens"]
    fig.text(28, 74, "工单 A17    /    第一轮使用完整提示，后续轮次接着已生成的编号预测。", anchor="start")
    def band(y, label, detail, fill="#e7edf6", color=INK):
        fig.box(30, y, 658, 54, fill)
        fig.text(51, y+34, label, color, 18, 700, "start")
        fig.text(664, y+34, detail, INK, 18, 500, "end")
    band(100, "审核模板与分词器", f"政策、任务、计划 → {n} 个编号", "#d6f5ed", TEAL)
    fig.arrow(358, 160)
    band(184, "embed_tokens", f"首次嵌入    [1, {n}, {h}]")
    fig.arrow(358, 244)
    fig.box(30, 268, 658, 146, "#e5edff")
    fig.text(51, 300, f"Qwen3DecoderLayer  ×  {g['layers']}", BLUE, 20, 700, "start")
    fig.text(51, 345, "RMSNorm → GQA（Q、K 使用 RoPE）→ 残差相加", INK, 18, 500, "start")
    fig.text(51, 385, f"RMSNorm → SwiGLU（中间宽度 {g['down_proj'][1]:,}）→ 残差相加", INK, 18, 500, "start")
    fig.arrow(358, 420)
    band(444, "末层 RMSNorm", f"取最后一个位置    [1, {h}]")
    fig.arrow(358, 504)
    band(528, "lm_head", f"词表打分    [1, {v}]", "#d6f5ed", TEAL)
    fig.arrow(358, 588)
    band(612, "贪心解码", f"首个编号 {row['generated'][0]} → Safety", "#d6f5ed", TEAL)
    fig.parts.append(f'<path d="M688 639 H753 V211 H690 m7 -6 l-7 6 7 6" stroke="{TEAL}" '
                     'stroke-width="2.5" fill="none" stroke-linejoin="round"/>')
    fig.box(704, 340, 78, 155, "#d6f5ed")
    for i, label in enumerate(["将新", "编号", "送回", "嵌入层"]):
        fig.text(743, 373+30*i, label, TEAL, 17, 650)
    fig.text(30, 692, "前三次选中的编号    " + "  →  ".join(map(str, row["generated"][:3])) +
             "      拼接解码为   " + row["raw"].splitlines()[0], TEAL, 17, 600, "start")
    return fig.render()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    models, row = load()
    for name, svg in [("guard-comparison", overview(models)), ("gen-architecture", gen(models[1], row))]:
        path = ROOT / "figures" / (name + ".svg")
        if args.check:
            if svg != path.read_text():
                raise SystemExit(f"Outdated figure: {path}")
        else:
            path.write_text(svg)
        print(path.name)
