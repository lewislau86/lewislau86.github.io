"""《思考与行动之间》专题一（注意力机制）1.2–1.9 的配图。

由 scripts/generate-thinking-acting-figures.py 调用（--only flash / flash2 / kv / rope / sink / linear / sparse / hybrid），
也可以单独运行：python scripts/thinking-acting-attention-figures.py [名字 ...]

数据图只读取 scripts/data/thinking-acting/ 下由各章代码 --export 生成的 JSON，
以及从论文转录的数字（写在各函数里，注明出处）；不在这里做任何实验。
示意图手写 SVG（文字可选中），数据图用 matplotlib（文字转路径）。
"""

from html import escape
from pathlib import Path
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/public/thinking-and-acting/figures"
DATA = ROOT / "scripts/data/thinking-acting"
BLUE, TEAL, ORANGE, RED, GRAY, PURPLE = "#2563eb", "#0f766e", "#b45309", "#b91c1c", "#64748b", "#7c3aed"
INK, SOFT = "#172033", "#475569"
FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif'
plt = None


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# ---------- 手写 SVG ----------

def svg(name, title, desc, height, body, width=960):
    OUT.mkdir(parents=True, exist_ok=True)
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
           f'aria-labelledby="title desc" font-family=\'{FONT}\'>'
           f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>'
           f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{GRAY}"/></marker></defs>'
           f'<rect width="{width}" height="{height}" fill="#f8fafc"/>{body}</svg>\n')
    (OUT / name).write_text(doc, encoding="utf-8")
    print("Generated", (OUT / name).relative_to(ROOT))


def t(x, y, s, size=15, color=INK, weight="normal", anchor="middle"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(s))}</text>')


def rect(x, y, w, h, stroke="#cbd5e1", fill="#ffffff", dash=False, sw=2, rx=8):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def line(x1, y1, x2, y2, color=GRAY, sw=2, arrow=True, dash=False):
    m = ' marker-end="url(#arrow)"' if arrow else ""
    d = ' stroke-dasharray="6 5"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{m}{d}/>'


# ---------- matplotlib ----------

def configure():
    global plt
    if plt is not None:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    from matplotlib import font_manager
    plt = _plt
    family = "sans-serif"
    for p in [Path("C:/Windows/Fonts/msyh.ttc"), Path("/System/Library/Fonts/PingFang.ttc"),
              Path("/System/Library/Fonts/STHeiti Light.ttc"), *Path("/usr/share/fonts").rglob("NotoSansCJK-Regular.ttc")]:
        if p.exists():
            font_manager.fontManager.addfont(str(p))
            family = font_manager.FontProperties(fname=str(p)).get_name()
            break
    plt.rcParams.update({"font.family": family, "font.size": 12, "svg.fonttype": "path",
                         "svg.hashsalt": "thinking-and-acting", "axes.unicode_minus": False,
                         "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK,
                         "figure.facecolor": "#f8fafc", "axes.facecolor": "#ffffff",
                         "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name, title, desc):
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / name
    fig.savefig(target, format="svg", metadata={"Date": None, "Creator": "thinking-and-acting figure generator"})
    plt.close(fig)
    raw = target.read_text(encoding="utf-8")
    pos = raw.index(">", raw.index("<svg"))
    raw = raw[:pos] + ' role="img" aria-labelledby="title desc"' + raw[pos:]
    pos = raw.index(">", raw.index("<svg")) + 1
    raw = raw[:pos] + f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>' + raw[pos:]
    target.write_text(raw, encoding="utf-8")
    print("Generated", target.relative_to(ROOT))


# =====================================================================
# 1.2 FlashAttention
# =====================================================================

def flash_io_sweep():
    d = load("flashattention.json")
    N, dh = d["N"], d["d"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
    Ms = [m for m, _, _ in d["sweep"]]
    a1.plot(Ms, [f / 1e6 for _, _, f in d["sweep"]], "o-", color=BLUE, lw=2, label="FlashAttention 算法 1（实际记账）")
    a1.plot(Ms, [12 * N * N * dh * dh / m / 1e6 for m in Ms], "--", color=BLUE, lw=1.2, alpha=0.7, label="12·N²d²/M")
    a1.plot(Ms, [s / 1e6 for _, s, _ in d["sweep"]], "s-", color=ORANGE, lw=2, label="标准实现（算法 0）")
    cross = 3 * dh * dh
    a1.axvline(cross, color=GRAY, ls=":", lw=1.2)
    a1.text(cross * 1.08, 30, f"M = 3d² ≈ {cross:,}\n两者持平", fontsize=10, color=GRAY)
    a1.set_xscale("log", base=2)
    a1.set_yscale("log")
    a1.set_xlabel("SRAM 能放的元素数 M（对数坐标）")
    a1.set_ylabel("前向 HBM 读写（百万个元素）")
    a1.set_title(f"N = {N}，d = {dh}：SRAM 翻倍，搬运减半", fontsize=12.5)
    a1.legend(fontsize=9.5, loc="lower left")
    a1.grid(alpha=0.25, which="both")
    ds = [x for x, _, _ in d["head_dim"]]
    ratio = [f / s for _, s, f in d["head_dim"]]
    colors = [TEAL if r < 1 else RED for r in ratio]
    bars = a2.bar([str(x) for x in ds], ratio, color=colors, width=0.55)
    for b, r in zip(bars, ratio):
        a2.text(b.get_x() + b.get_width() / 2, r + 0.08, f"{r:.0%}", ha="center", fontsize=11)
    a2.axhline(1, color=INK, lw=1)
    a2.text(-0.4, 1.06, "持平线：读写和标准实现一样多", fontsize=9.5, color=GRAY)
    a2.set_ylim(0, 4.2)
    a2.set_xlabel("头维度 d")
    a2.set_ylabel("FlashAttention ÷ 标准实现（前向 HBM 读写）")
    a2.set_title("固定 M = 51200（约 100KB、16 位），d 越大省得越少", fontsize=12.5)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "数据：本站 flashattention.py 按论文算法 0、算法 1 逐块记账（单位：元素个数），不是 GPU 实测。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "flashattention-io-sweep.svg", "定理 2 的数字版：HBM 读写随 SRAM 大小和头维度的变化",
         "左：N=1024、d=64 时，FlashAttention 的前向读写随 SRAM 容量 M 成反比下降，约等于 12·N²d²/M；"
         "标准实现不随 M 变化，两者在 M≈3d² 处持平。右：M 固定为 51200 个元素时，d=32、64、128、256 的读写分别是标准实现的 "
         + "、".join(f"{r:.0%}" for r in ratio) + "。")


def flash_ledger_diagram():
    """标准实现 vs FlashAttention：哪些东西在 HBM 和 SRAM 之间来回搬。"""
    b = t(480, 34, "同一个注意力，两种搬法（论文 §2.2 算法 0 与 §3.1 算法 1）", 20, INK, "bold")
    # 左：标准
    b += rect(30, 60, 430, 380, "#cbd5e1", "#ffffff")
    b += t(245, 90, "标准实现：三次往返，两张 N×N 的表", 16, ORANGE, "bold")
    b += rect(60, 110, 370, 60, ORANGE, "#fff7ed")
    b += t(245, 135, "HBM（A100：40–80GB，1.5–2.0TB/s）", 14, ORANGE)
    b += t(245, 157, "Q  K  V  ·  S (N×N)  ·  P (N×N)  ·  O", 14, INK)
    for i, (lab, y) in enumerate([("① 读 Q、K → 算 S → 写 S", 215), ("② 读 S → softmax → 写 P", 265), ("③ 读 P、V → 算 O → 写 O", 315)]):
        b += line(110 + i * 20, 172, 110 + i * 20, y - 14, ORANGE, 1.5)
        b += t(250, y, lab, 14, SOFT)
    b += rect(60, 350, 370, 60, GRAY, "#f1f5f9")
    b += t(245, 375, "SRAM（每个 SM 192KB）：只是过路", 14, GRAY)
    b += t(245, 397, "读写 Θ(Nd + N²)，与 SRAM 大小无关", 14, INK, "bold")
    # 右：flash
    b += rect(500, 60, 430, 380, "#cbd5e1", "#ffffff")
    b += t(715, 90, "FlashAttention：分块、融合成一个内核", 16, BLUE, "bold")
    b += rect(530, 110, 370, 60, BLUE, "#eff6ff")
    b += t(715, 135, "HBM", 14, BLUE)
    b += t(715, 157, "Q  K  V  ·  O  ·  每行两个数 ℓ、m", 14, INK)
    b += line(600, 172, 600, 240, BLUE, 1.5)
    b += line(830, 240, 830, 172, BLUE, 1.5)
    b += t(560, 210, "K、V 块", 13, BLUE, anchor="start")
    b += t(840, 210, "O 块、ℓ、m", 13, BLUE, anchor="start")
    b += rect(530, 245, 370, 120, BLUE, "#ffffff")
    b += t(715, 270, "SRAM：S、P 只在这里出现，用完即弃", 14, BLUE)
    b += t(715, 296, "外层：每块 K、V 读一次", 13, SOFT)
    b += t(715, 318, "内层：Q、O、ℓ、m 逐块读入、更新、写回", 13, SOFT)
    b += t(715, 340, "反向：用 ℓ、m 把 S、P 重算一遍", 13, SOFT)
    b += t(715, 397, "读写 Θ(N²d²/M)：SRAM 越大越省", 14, INK, "bold")
    b += t(715, 420, "代价：FLOPs 变多（反向多算一次 QKᵀ）", 13, RED)
    svg("flashattention-io-ledger.svg", "标准注意力与 FlashAttention 的数据搬运对比",
        "左：标准实现把 N×N 的分数表 S 和概率表 P 都写回 HBM 再读出，读写 Θ(Nd+N²)。右：FlashAttention 把 Q、K、V 分块送进 SRAM，"
        "S、P 只在片上出现，HBM 里只存输出 O 和每行两个统计量，读写 Θ(N²d²/M)，代价是反向要重算 S、P。", 460, b)


def flash_figures():
    configure()
    flash_ledger_diagram()
    flash_io_sweep()


# =====================================================================
# 1.3 FlashAttention 2–4
# =====================================================================

def flash2_bottleneck():
    """各代 GPU 上一块注意力的周期账：矩阵乘、exp、SMEM（B200 取 FA4 表 1）。"""
    d = load("flashattention-2-4.json")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.15, 1]})
    names = [r[0].split("（")[0] for r in d["roofline"]]
    mma = [r[2] for r in d["roofline"]]
    exp = [r[3] for r in d["roofline"]]
    x = range(len(names))
    a1.bar([i - 0.2 for i in x], mma, 0.38, color=BLUE, label="矩阵乘（Tensor Core）")
    a1.bar([i + 0.2 for i in x], exp, 0.38, color=ORANGE, label="exp（MUFU，16 次/周期/SM）")
    a1.bar([2 + 0.2 + 0.4], [768], 0.38, color=TEAL, label="SMEM 读写（FA4 表 1，仅 B200）")
    for i, (m, e) in enumerate(zip(mma, exp)):
        a1.text(i - 0.2, m + 60, f"{m:.0f}", ha="center", fontsize=10)
        a1.text(i + 0.2, e + 60, f"{e:.0f}", ha="center", fontsize=10)
    a1.text(2.6, 828, "768", ha="center", fontsize=10)
    a1.set_xticks(list(x), names)
    a1.set_ylabel("一块 128×128、d=128 的前向所需周期")
    a1.set_title("矩阵乘每代快一倍，exp 原地不动", fontsize=12.5)
    a1.legend(fontsize=9.5)
    a1.grid(axis="y", alpha=0.25)
    # 右：各代内核达到的峰值比例（论文自报）
    rows = [("FA1\nA100", 25, 40, GRAY), ("FA2\nA100", 50, 73, BLUE), ("FA2\nH100", 35, 35, GRAY),
            ("FA3\nH100", 75, 75, TEAL), ("FA4\nB200", 71, 71, PURPLE)]
    for i, (lab, lo, hi, c) in enumerate(rows):
        a2.plot([i, i], [lo, hi], color=c, lw=10, solid_capstyle="butt")
        a2.scatter([i], [hi], color=c, s=40, zorder=4)
        a2.text(i, hi + 3, f"{lo}–{hi}%" if lo != hi else f"{hi}%", ha="center", fontsize=10)
    a2.set_xticks(range(len(rows)), [r[0] for r in rows])
    a2.set_ylim(0, 90)
    a2.set_ylabel("达到的 16 位矩阵乘峰值比例（%）")
    a2.set_title("每一代都从“只用到一小半”重新开始", fontsize=12.5)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "左：本站 flashattention-2-4.py 按公开硬件参数换算（B200 的 SMEM 一栏转引 FA4 表 1）。"
             "右：各论文自报（FA1 数字转引 FA2 摘要；FA3 取 arXiv v2；FA4 取 arXiv v1）。",
             ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "flashattention-bottleneck.svg", "瓶颈搬家：矩阵乘与 exp 的周期账，以及各代内核达到的峰值比例",
         f"左：一块 128×128、d=128 的注意力，矩阵乘在 A100、H100、B200 上分别要约 {mma[0]:.0f}、{mma[1]:.0f}、{mma[2]:.0f} 个周期，"
         f"exp 一直是 {exp[0]:.0f} 个周期，到 B200 两者持平。右：FA1 在 A100 上 25–40%，FA2 50–73%，FA2 在 H100 上 35%，FA3 75%，FA4 在 B200 上 71%。")


def flash2_fp8():
    d = load("flashattention-2-4.json")
    ours = d["fp8"]
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    labels = ["整张量缩放\n（基线）", "分块缩放", "Hadamard 旋转", "分块 + 旋转\n（FA3 的做法）"]
    keys = list(ours.keys())
    paper = [2.4e-2, 2.4e-2, 9.3e-3, 9.1e-3]     # FA3 表 3：基线、无旋转、无分块、完整
    x = range(4)
    ax.bar([i - 0.2 for i in x], [ours[k] for k in keys], 0.38, color=BLUE, label="本站模拟（CPU，float64 参照）")
    ax.bar([i + 0.2 for i in x], paper, 0.38, color=GRAY, alpha=0.6, label="FA3 论文表 3（H100）")
    for i, k in enumerate(keys):
        ax.text(i - 0.2, ours[k] * 1.03, f"{ours[k]:.1e}", ha="center", fontsize=9.5)
        ax.text(i + 0.2, paper[i] * 1.03, f"{paper[i]:.1e}", ha="center", fontsize=9.5, color=SOFT)
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("输出 RMSE（越低越好）")
    ax.set_title("FP8 注意力的误差：几乎全部改善来自旋转，不是分块", fontsize=12.5)
    ax.legend(fontsize=9.5)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "数据分布照 FA3 §4.3：N(0,1) 上 0.1% 的元素叠加 N(0,10²)；论文表 3 的“分块缩放”一栏是“去掉旋转”，"
             "“旋转”一栏是“去掉分块”。", ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "flashattention-fp8.svg", "FP8 注意力的误差：本站模拟与 FA3 表 3",
         "本站模拟：整张量缩放 {:.1e}，分块缩放 {:.1e}，Hadamard 旋转 {:.1e}，两者都用 {:.1e}；FA3 表 3 依次为 2.4e-2、2.4e-2、9.3e-3、9.1e-3。".format(
             *[ours[k] for k in keys]))


def flash2_figures():
    configure()
    flash2_bottleneck()
    flash2_fp8()


FIGURES = {"flash": flash_figures, "flash2": flash2_figures}


# =====================================================================
# 1.4 KV 缓存瘦身
# =====================================================================

LAB = "attention-lab.json"
LAB_NOTE = "本站 attention-lab.py：唐诗按字建模，4 层、宽 128、上下文 128，600 步，3 个种子"


def kv_diagram():
    """四种注意力每个 token 往缓存里放什么。"""
    b = t(480, 34, "每个 token 每层往 KV 缓存里放什么（8 个 query 头，每头 16 维）", 20, INK, "bold")
    cols = [("MHA", "8 组 K、V", 256, BLUE), ("GQA-2", "2 组 K、V", 64, TEAL), ("MQA", "1 组 K、V", 32, ORANGE),
            ("MLA", "潜在向量 c + 位置 key", 72, PURPLE)]
    for i, (name, sub, n, col) in enumerate(cols):
        x = 30 + i * 235
        b += rect(x, 60, 215, 300, "#cbd5e1", "#ffffff")
        b += t(x + 107, 90, name, 19, col, "bold")
        b += t(x + 107, 114, sub, 14, SOFT)
        # 8 个 query 头
        for h in range(8):
            b += rect(x + 15 + h * 24, 132, 20, 22, col, "#ffffff", sw=1.5, rx=3)
        b += t(x + 107, 172, "query 头（不缓存）", 12, GRAY)
        if name == "MLA":
            b += rect(x + 30, 200, 155, 26, col, "#f5f3ff", sw=2, rx=4)
            b += t(x + 107, 218, "c^KV：64 维", 13, col)
            b += rect(x + 75, 232, 65, 18, col, "#ede9fe", sw=1.5, rx=4)
            b += t(x + 107, 246, "k^R 8 维", 11, col)
            b += t(x + 107, 272, "推理时 W^UK、W^UV 并进", 12, SOFT)
            b += t(x + 107, 289, "query 和输出，不解压", 12, SOFT)
        else:
            g = {"MHA": 8, "GQA-2": 2, "MQA": 1}[name]
            w = 190 / 8 * (8 // g) - 4
            for j in range(g):
                b += rect(x + 15 + j * (190 / g), 200, w, 22, col, "#eff6ff" if col == BLUE else "#f8fafc", sw=1.5, rx=3)
                b += rect(x + 15 + j * (190 / g), 228, w, 22, col, "#ffffff", sw=1.5, rx=3, dash=True)
            b += t(x + 107, 272, "实线 K，虚线 V", 12, SOFT)
            b += t(x + 107, 289, f"每 {8 // g} 个 query 头共用一组", 12, SOFT)
        b += t(x + 107, 330, f"{n} 个数", 22, col, "bold")
        b += t(x + 107, 350, f"MHA 的 {n / 256:.0%}", 13, GRAY)
    b += t(480, 392, "MLA 按 DeepSeek-V2 的比例取 d_c = 4·d_h、d_h^R = d_h / 2，缓存相当于 2.25 组 K、V（论文表 1）", 14, SOFT)
    svg("kv-cache-layouts.svg", "MHA、GQA、MQA、MLA 每个 token 缓存的内容",
        "8 个 query 头、每头 16 维时，每个 token 每层的缓存：MHA 8 组 K、V 共 256 个数；GQA-2 两组共 64 个；MQA 一组共 32 个；"
        "MLA 只缓存 64 维潜在向量和 8 维共享位置 key，共 72 个，推理时把解压矩阵并进 query 和输出投影。", 410, b)


def kv_lab_plot():
    d = load(LAB)["kv"]
    rows, cache, up = d["rows"], d["cache"], d["uptrain"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1, 1.15]})
    names = list(rows)
    colors = [BLUE, TEAL, ORANGE, PURPLE, GRAY]
    for i, (n, c) in enumerate(zip(names, colors)):
        v = rows[n]
        m = sum(v) / len(v)
        a1.plot([i, i], [min(v), max(v)], color=c, lw=6, alpha=0.35, solid_capstyle="butt")
        a1.scatter([i] * len(v), v, color=c, s=18, zorder=3)
        a1.scatter([i], [m], color=c, s=90, marker="_", zorder=4, linewidths=3)
        a1.text(i, max(v) + 0.008, f"{m:.3f}\n缓存 {cache[n]}", ha="center", fontsize=9.5, color=c)
    a1.set_xticks(range(len(names)), [n.replace("（2 头）", "\n（2 头）") for n in names])
    a1.set_ylim(4.42, 4.6)
    a1.set_ylabel("验证损失（nats/字，越低越好）")
    a1.set_title("参数量对齐后，五种注意力的损失几乎分不开", fontsize=12.5)
    a1.grid(axis="y", alpha=0.25)
    steps = [0, 30, 60, 120]
    styles = {"GQA-2，平均": (TEAL, "o-"), "GQA-2，取第一个头": (TEAL, "s--"), "GQA-2，随机初始化": (RED, "^:"),
              "MQA，平均": (ORANGE, "o-"), "MHA，不转换，继续训练": (BLUE, "d-")}
    for k, (c, st) in styles.items():
        ys = [sum(up[k][str(u)]) / 3 for u in steps]
        a2.plot([600 + u for u in steps], ys, st, color=c, lw=1.8, ms=6, label=k)
    gq = sum(rows["GQA-2"]) / 3
    a2.axhline(gq, color=TEAL, lw=1, ls=":", alpha=0.8)
    a2.text(602, gq - 0.03, f"从头训练的 GQA-2（600 步）：{gq:.3f}", fontsize=9.5, color=TEAL)
    a2.set_ylim(4.35, 5.4)
    a2.set_xlabel("总训练步数（前 600 步是 MHA 预训练）")
    a2.set_ylabel("验证损失")
    a2.set_title("从 MHA 转换：平均 ≈ 取一个头 > 随机；都没追上从头训练", fontsize=12.5)
    a2.legend(fontsize=9, loc="upper right")
    a2.grid(alpha=0.25)
    a2.text(665, 5.3, "转换当时（0 步）：6.1～6.4，在图外", fontsize=9.5, color=GRAY)
    fig.text(0.5, 0.005, LAB_NOTE + "；右图继续训练的学习率峰值 1e-3、余弦衰减。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "kv-lab-results.svg", "本站实验：五种注意力的验证损失与 GQA 转换",
         "左：MHA、GQA-2、MQA、MLA、两头 MHA 的验证损失平均分别为 " + "、".join(f"{sum(rows[n]) / 3:.3f}" for n in names)
         + "，种子间的范围互相重叠。右：从训练好的 MHA 转换成 GQA-2，按头平均或取第一个头，继续训练 120 步后约 4.51～4.53，"
         "随机初始化 4.69，MQA 4.62，都没有追上从头训练 600 步的 GQA-2（4.468）。")


def kv_decode_plot():
    d = load(LAB)["kv"]["real"]
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    merged = {}
    for name, kv, ai in d:
        merged.setdefault((round(kv), round(ai, 1)), []).append(name)
    offsets = {"Qwen3": (-8, 8, "right"), "Llama 3.1 405B（GQA": (8, 8, "left"), "DeepSeek": (8, -12, "left"),
               "Kimi": (8, -12, "left")}
    for (kv, ai), names in merged.items():
        name = " / ".join(n.split("（")[0] for n in names) + "（" + names[0].split("（")[1] if len(names) > 1 else names[0]
        c = PURPLE if "MLA" in name else (GRAY if "假想" in name else BLUE)
        ax.scatter([kv / 1000], [ai], s=70, color=c, zorder=3, edgecolor="white")
        dx, dy, ha = next((v for k, v in offsets.items() if name.startswith(k)), (8, 4, "left"))
        ax.annotate(name, (kv / 1000, ai), xytext=(dx, dy), textcoords="offset points", fontsize=9.5, color=c, ha=ha)
    ax.axhline(295, color=RED, ls="--", lw=1.2)
    ax.text(1000, 340, "H100 的拐点 ≈ 295 FLOPs/字节：低于它，解码受显存带宽限制", fontsize=10, color=RED, ha="center")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(50, 20000)
    ax.set_ylim(0.7, 600)
    ax.set_xlabel("每个 token 的 KV 缓存（KB，BF16，对数坐标）")
    ax.set_ylabel("解码时注意力的算术强度（FLOPs/字节）")
    ax.set_title("GQA 省缓存靠“共用”，MLA 省缓存靠“压缩”：后者把解码推近计算瓶颈", fontsize=12.5)
    ax.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, "按各模型 config.json 计算：GQA 的强度 = query 头数 ÷ KV 头数；MLA 吸收后 ≈ 1.89 × 头数。不计权重读取与批处理。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "kv-decode-intensity.svg", "真实模型的 KV 缓存与解码算术强度",
         "横轴是每 token 的 KV 缓存，纵轴是解码时注意力每读 1 字节 KV 做多少次运算。GQA 模型在 8 到 16，假想的 MHA 版 Llama 3.1 405B 为 1，"
         "DeepSeek-V3 的 MLA 约 242、Kimi K2 约 121，接近 H100 约 295 的拐点。")


def kv_figures():
    configure()
    kv_diagram()
    kv_lab_plot()
    kv_decode_plot()


FIGURES["kv"] = kv_figures


# =====================================================================
# 1.5 位置编码与长上下文
# =====================================================================

def rope_decay_plot():
    import numpy as np
    d = 128
    theta = 10000.0 ** (-np.arange(0, d, 2) / d)
    dist = np.unique(np.round(np.logspace(0, np.log10(8192), 300)).astype(int))
    ang = dist[:, None] * theta
    S = np.cumsum(np.exp(1j * ang), -1)
    bound = np.abs(S).mean(-1) / 32.5
    ones = np.cos(ang).sum(-1) * 2 / d
    rng = np.random.default_rng(0)
    q, k = rng.standard_normal((4000, d)), rng.standard_normal((4000, d))
    sel = dist[::15]
    means, sds = [], []
    for m in sel:
        a = m * theta
        k1, k2 = k[:, 0::2], k[:, 1::2]
        kr = np.stack([k1 * np.cos(a) - k2 * np.sin(a), k1 * np.sin(a) + k2 * np.cos(a)], -1).reshape(4000, d)
        dots = (q * kr).sum(-1) / d
        means.append(dots.mean()); sds.append(dots.std())
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.plot(dist, bound, color=BLUE, lw=2.2, label="RoFormer 图 2 的“相对上界”（按距离 0 归一化）")
    ax.plot(dist, ones, color=ORANGE, lw=1.8, label="q = k = 全 1 向量时的 q·Rk（归一化）")
    ax.errorbar(sel, means, yerr=sds, fmt="o", color=TEAL, ms=4, capsize=2, lw=1,
                label="高斯随机 q、k：均值 ± 标准差（Barbero 等命题 3.2：期望恒为 0）")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("相对距离 m − n（对数坐标）")
    ax.set_ylabel("归一化的值")
    ax.set_ylim(-0.35, 1.08)
    ax.set_title("“远程衰减”衰减的是上界，不是注意力：内容随机时，分数的期望在任何距离都是 0", fontsize=12.5)
    ax.legend(fontsize=9.5, loc="upper right")
    ax.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, "d = 128、base = 10000。上界和全 1 曲线是解析计算；高斯点为 4000 对随机向量。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "rope-decay.svg", "RoPE 的远程衰减：上界、特例与随机向量",
         "RoFormer 图 2 的相对上界随距离衰减；q、k 都是全 1 向量时点积也衰减；但 q、k 为高斯随机向量时，点积在任何距离上的均值都约为 0，标准差不变。")


def rope_lab_plot():
    d = load(LAB)["rope"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ctx = [64 * s for s in d["scales"]]
    colors = {"直接外推": ORANGE, "位置插值（PI）": RED, "NTK-aware": BLUE, "NTK-by-parts（β=32）": GRAY, "NTK-by-parts（β=4）": TEAL}
    for k, v in d["methods"].items():
        a1.plot([64] + ctx, [d["base"]] + v, "o-", color=colors[k], lw=2, ms=5, label=k)
    a1.axhline(d["base"], color=INK, lw=0.8, ls=":")
    a1.text(70, d["base"] - 0.09, f"训练长度 64 上的损失 {d['base']:.2f}", fontsize=9.5, color=SOFT)
    a1.set_xscale("log", base=2)
    a1.set_xticks([64, 128, 256, 512], ["64\n（训练）", "128", "256", "512"])
    a1.set_ylabel("验证损失（3 个种子平均）")
    a1.set_xlabel("评估时的上下文长度")
    a1.set_title("不训练，直接拉长上下文", fontsize=12.5)
    a1.legend(fontsize=9, loc="upper left")
    a1.grid(alpha=0.25)
    grid = d["grid"]
    for s, c in zip(d["scales"], (BLUE, TEAL, PURPLE)):
        curve = d["temp_curves"][str(s)]
        a2.plot(grid, [v - curve[11] for v in curve], "-", color=c, lw=2, label=f"s = {s}（上下文 {64 * s}）")
        paper = 0.1 * math.log(s) + 1
        a2.axvline(paper, color=c, ls="--", lw=1)
    a2.axhline(0, color=INK, lw=0.8)
    a2.text(1.07, 0.28, "竖虚线：YaRN 公式 0.1·ln s + 1\n给出的位置（颜色对应 s）", fontsize=9.5, color=SOFT)
    a2.set_xlabel("√(1/t)：大于 1 把注意力调尖，小于 1 调平")
    a2.set_ylabel("相对不加温度的损失变化")
    a2.set_title("NTK-by-parts（β=4）上加温度：这个模型要的是调平", fontsize=12.5)
    a2.legend(fontsize=9.5, loc="lower right")
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-lab.py --part rope：4 层、4 头 × 32 维，在 64 字的上下文上训练 600 步，3 个种子；评估不做任何微调。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "rope-lab-results.svg", "本站实验：不微调时的上下文扩展与 YaRN 温度",
         "左：训练长度 64 的模型直接用到 128、256、512，NTK-aware 和按训练长度调整的 NTK-by-parts 最好，位置插值和照搬论文参数的 NTK-by-parts 最差。"
         "右：在 NTK-by-parts 上调温度，三个扩展倍数的最优点都在 √(1/t) ≤ 1，而 YaRN 公式给出 1.07 到 1.21。")


def rope_figures():
    configure()
    rope_decay_plot()
    rope_lab_plot()


FIGURES["rope"] = rope_figures


# =====================================================================
# 1.6 注意力汇聚与门控
# =====================================================================

def sink_pythia_plot():
    d = load("attention-sink.json")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.7), gridspec_kw={"width_ratios": [1.2, 1]})
    layers = list(range(len(d["share"])))
    a1.bar(layers, [v * 100 for v in d["share"]], color=BLUE, alpha=0.85, label="分给第 1 个 token 的注意力（%）")
    a1.set_xlabel("层")
    a1.set_ylabel("分给第 1 个 token 的注意力（%）", color=BLUE)
    a1.set_xticks(layers)
    ax2 = a1.twinx()
    ax2.plot(layers, [m[0] for m in d["mact"]], "o-", color=RED, lw=2, label="残差流最大值")
    ax2.set_ylabel("残差流的最大绝对值（中位数约 0.2–0.6）", color=RED)
    ax2.spines["right"].set_visible(True)
    a1.set_title("Pythia-160M：中间几层把 10%–14% 的注意力给第 1 个 token", fontsize=12)
    a1.text(0, 12.5, "均匀分配时约 0.2%", fontsize=9.5, color=SOFT)
    rows = d["stream"]
    keys = list(rows)
    colors = [TEAL] + [RED] + [BLUE] * (len(keys) - 2)
    bars = a2.bar(range(len(keys)), [rows[k] for k in keys], color=colors)
    for b, k in zip(bars, keys):
        a2.text(b.get_x() + b.get_width() / 2, rows[k] + 0.12, f"{rows[k]:.2f}", ha="center", fontsize=10)
    a2.set_xticks(range(len(keys)), ["整段" if k == "整段注意力" else ("只留窗口\n0+128" if k.startswith("0+") else k) for k in keys])
    a2.set_ylabel("位置 128 之后的平均损失")
    a2.set_ylim(0, 10.2)
    a2.set_title("窗口注意力：踢掉开头就崩，留 1 个就好", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-sink.py：EleutherAI/pythia-160m，验证集唐诗 8 条 × 1024 个 token；窗口 128，“n+128”表示另留最开头 n 个 token。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "sink-pythia.svg", "Pythia-160M 上的注意力汇聚与窗口注意力",
         "左：第 4 到 7 层分给第 1 个 token 的注意力约 10% 到 14%，残差流最大值在第 3 层后升到约 270 到 296，都出现在换行符的第 393 维。"
         f"右：整段注意力损失 {rows['整段注意力']:.2f}；只留最近 128 个 token 时升到 {rows['0+128']:.2f}；另留开头 1 个 token 即回到 {rows['1+128']:.2f}。")


def sink_figures():
    configure()
    sink_pythia_plot()


FIGURES["sink"] = sink_figures


# =====================================================================
# 1.7 线性注意力与状态空间
# =====================================================================

def linear_recurrence_diagram():
    b = t(480, 34, "四种线性层：状态 S（d_v × d_k 的矩阵）每一步怎样更新", 20, INK, "bold")
    rows = [("线性注意力", "S_t = S_{t−1} + v_t k_tᵀ", "只加不减：写多了互相串扰", GRAY),
            ("Mamba-2（SSD）", "S_t = α_t S_{t−1} + v_t k_tᵀ", "整体按比例遗忘：α_t 由输入决定，每头一个数", ORANGE),
            ("DeltaNet", "S_t = S_{t−1}(I − β_t k_t k_tᵀ) + β_t v_t k_tᵀ", "先擦掉 k_t 方向上的旧值再写：定点改写", BLUE),
            ("Gated DeltaNet", "S_t = α_t S_{t−1}(I − β_t k_t k_tᵀ) + β_t v_t k_tᵀ", "两者合一：α 负责快速清空，β 负责定点改写", TEAL)]
    for i, (name, eq, note, col) in enumerate(rows):
        y = 64 + i * 78
        b += rect(30, y, 900, 64, col, "#ffffff")
        b += t(130, y + 38, name, 17, col, "bold")
        b += t(470, y + 30, eq, 17, INK)
        b += t(470, y + 52, note, 13, SOFT)
    b += t(480, 395, "读出都是 o_t = S_t q_t；状态大小固定，和读过多少 token 无关。注意力则把每个 (k, v) 都留在 KV 缓存里。", 14, SOFT)
    svg("linear-recurrences.svg", "四种线性层的状态更新规则",
        "线性注意力只累加 v kᵀ；Mamba-2 每步先把状态乘一个由输入决定的衰减 α；DeltaNet 先擦掉 k 方向上的旧值再写入；"
        "Gated DeltaNet 同时有衰减和擦写。读出都是 o = S q，状态大小固定。", 415, b)


def linear_lab_plot():
    d = load(LAB)["linear"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.7), gridspec_kw={"width_ratios": [1.25, 1]})
    colors = {"softmax（KV 缓存）": INK, "线性（求和）": GRAY, "衰减": ORANGE, "delta": BLUE, "门控 delta": TEAL}
    for r, accs in d["capacity"].items():
        a1.plot(d["ns"], [a * 100 for a in accs], "o-", color=colors[r], lw=2, ms=5, label=r)
    a1.axvline(32, color=RED, ls="--", lw=1)
    a1.text(33.5, 60, "d_k = 32", color=RED, fontsize=10)
    a1.set_xlabel("写进状态的（键，值）对数")
    a1.set_ylabel("查询时取回正确值的比例（%）")
    a1.set_title("不训练，只考状态：超过 d_k 对以后，所有线性规则都开始丢", fontsize=12)
    a1.legend(fontsize=9.5, loc="lower left")
    a1.grid(alpha=0.25)
    names = list(d["lm"])
    cs = [INK, GRAY, ORANGE, BLUE, TEAL]
    for i, (n, c) in enumerate(zip(names, cs)):
        v = d["lm"][n]
        m = sum(v) / len(v)
        a2.plot([i, i], [min(v), max(v)], color=c, lw=6, alpha=0.35, solid_capstyle="butt")
        a2.scatter([i] * len(v), v, color=c, s=18, zorder=3)
        a2.text(i, max(v) + 0.012, f"{m:.3f}", ha="center", fontsize=10, color=c)
    a2.set_xticks(range(len(names)), [n.replace(" ", "\n", 1) if len(n) > 8 else n for n in names], fontsize=9.5)
    a2.set_ylim(4.46, max(max(v) for v in d["lm"].values()) + 0.03)
    a2.set_ylabel("唐诗验证损失（3 个种子）")
    a2.set_title("4 层语言模型：delta 和衰减把差距缩小了大半", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "左：32 维单位向量作键和值，每个点 40 次随机试验；衰减 α = 0.95，delta 的 β = 1。右：" + LAB_NOTE + "；所有层带长度 4 的短卷积。",
             ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "linear-lab-results.svg", "本站实验：状态容量与线性层语言模型",
         "左：往 32×32 的状态里依次写入随机的键值对再查询，KV 缓存始终 100%；求和规则在 32 对以内几乎全对、96 对时 62%；衰减与 delta 更早下降；"
         "门控 delta 最低。右：4 层唐诗语言模型的验证损失，完整注意力 "
         + "、".join(f"{n} {sum(v) / len(v):.3f}" for n, v in d["lm"].items()) + "。")


def linear_figures():
    configure()
    linear_recurrence_diagram()
    linear_lab_plot()


FIGURES["linear"] = linear_figures


# =====================================================================
# 1.8 可训练稀疏注意力
# =====================================================================

def sparse_diagram():
    b = t(480, 34, "一个 query 该看哪些 key：三种做法", 20, INK, "bold")
    # 一排 key
    def keys(y, marks, color, label, sub):
        out = t(30, y + 14, label, 15, color, "bold", "start") + t(30, y + 34, sub, 12, SOFT, "normal", "start")
        for i in range(48):
            x = 250 + i * 14
            fill = marks.get(i, "#f1f5f9")
            out += f'<rect x="{x}" y="{y}" width="11" height="26" rx="2" fill="{fill}" stroke="#cbd5e1" stroke-width="0.8"/>'
        out += f'<rect x="{250 + 48 * 14 + 6}" y="{y}" width="14" height="26" rx="2" fill="{INK}"/>'
        return out
    win = {i: "#99f6e4" for i in range(40, 48)}
    b += keys(70, win, TEAL, "滑动窗口", "只看最近 w 个")
    nsa = {i: "#bfdbfe" for i in list(range(0, 8)) + list(range(16, 24)) + list(range(40, 48))}
    for i in range(0, 48, 4):
        b += f'<rect x="{250 + i * 14}" y="128" width="{4 * 14 - 3}" height="8" rx="2" fill="{ORANGE}" opacity="0.7"/>'
    b += keys(140, nsa, BLUE, "NSA（2025）", "压缩块打分 → 选块 + 窗口")
    b += t(250, 124, "压缩分支：每块一个摘要 key", 11, ORANGE, anchor="start")
    dsa = {i: "#c4b5fd" for i in (2, 5, 6, 13, 19, 22, 27, 31, 36, 41, 44, 46, 47)}
    b += keys(230, dsa, PURPLE, "DSA（2025）", "索引器给每个 token 打分 → top-k")
    b += t(250, 285, "闪电索引器：维度小、ReLU、FP8，只有一个所有头共用的 key；它本身仍要给全部 token 打分", 12, PURPLE, anchor="start")
    b += t(930, 60, "当前 query", 12, INK, anchor="end")
    b += t(480, 330, "共同点：选中的集合在同一组的所有 query 头之间共享（GQA / MLA 的 MQA 模式），这样每个 key 只从显存读一次。", 13, SOFT)
    svg("sparse-selection.svg", "滑动窗口、NSA 与 DSA 选择 key 的方式",
        "滑动窗口只看最近的若干个 key；NSA 先把 key 分块压缩成摘要、按摘要打分选出若干块，再加上最近的窗口；"
        "DSA 用一个轻量的索引器给每个 token 打分，取分数最高的 k 个。两者选出的集合都在一组 query 头之间共享。", 350, b)


def sparse_lab_plot():
    d = load(LAB)["sparse"]
    rows, ks = d["rows"], d["budgets"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.7), gridspec_kw={"width_ratios": [1.35, 1]})
    dense = sum(rows["稠密"]) / len(rows["稠密"])
    styles = [("窗口", TEAL, "s-"), ("块选择（8 个一块）", ORANGE, "^-"), ("精确 top-k（每头各选）", GRAY, "o--"),
              ("精确 top-k（各头共用）", INK, "o-"), ("DSA 索引器", PURPLE, "d-")]
    for name, c, st in styles:
        ys = [sum(rows[f"{name}|{k}"]) / len(rows[f"{name}|{k}"]) for k in ks]
        a1.plot(ks, ys, st, color=c, lw=2, ms=6, label=name)
    a1.axhline(dense, color=RED, ls=":", lw=1.2)
    a1.text(8.3, dense - 0.012, f"稠密（看全部 128 个）{dense:.3f}", color=RED, fontsize=9.5)
    a1.set_xscale("log", base=2)
    a1.set_xticks(ks, [str(k) for k in ks])
    a1.set_ylim(dense - 0.02, 4.6)
    blk8 = sum(rows["块选择（8 个一块）|8"]) / len(rows["块选择（8 个一块）|8"])
    a1.text(9.5, 4.585, f"块选择 k=8 只剩当前块：{blk8:.2f}，在图外", color=ORANGE, fontsize=9)
    a1.set_xlabel("每个 query 只看 k 个 key（上下文 128）")
    a1.set_ylabel("验证损失（3 个种子平均）")
    a1.set_title("不重新训练，直接稀疏化：会选的比只看附近的好", fontsize=12)
    a1.legend(fontsize=9, loc="upper right")
    a1.grid(alpha=0.25)
    st = d["stage2"]
    names = list(st)
    vals = [sum(v) / len(v) for v in st.values()]
    lo = [min(v) for v in st.values()]
    hi = [max(v) for v in st.values()]
    bars = a2.bar(range(3), vals, color=[GRAY, PURPLE, BLUE], width=0.55)
    a2.errorbar(range(3), vals, yerr=[[v - l for v, l in zip(vals, lo)], [h - v for v, h in zip(vals, hi)]],
                fmt="none", ecolor=INK, capsize=4)
    for b_, v in zip(bars, vals):
        a2.text(b_.get_x() + b_.get_width() / 2, v + 0.045, f"{v:.3f}", ha="center", fontsize=10)
    a2.set_xticks(range(3), [n.replace("，", "\n") for n in names], fontsize=9.5)
    a2.set_ylim(4.3, 4.56)
    a2.set_ylabel("验证损失")
    a2.set_title(f"再训 150 步：只看 {d['k']} 个 key 与稠密打平", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-lab.py --part sparse：第 1.4 章的 MHA 基线（3 个种子）；索引器 4 头 × 16 维，先冻结主模型热身 300 步。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "sparse-lab-results.svg", "本站实验：几种稀疏选择与 DSA 式两阶段训练",
         f"左：稠密损失 {dense:.3f}；k = 16 时窗口 {sum(rows['窗口|16']) / 3:.3f}，块选择 {sum(rows['块选择（8 个一块）|16']) / 3:.3f}，"
         f"各头共用的精确 top-k {sum(rows['精确 top-k（各头共用）|16']) / 3:.3f}，DSA 索引器 {sum(rows['DSA 索引器|16']) / 3:.3f}。"
         "右：再训练 150 步后，稠密继续训练与稀疏训练（top-16）的损失几乎相同。")


def sparse_figures():
    configure()
    sparse_diagram()
    sparse_lab_plot()


FIGURES["sparse"] = sparse_figures


# =====================================================================
# 1.9 混合架构
# =====================================================================

def hybrid_lab_plot():
    d = load(LAB)["hybrid"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.1, 1]})
    pats = list(d["lm"])
    color = {"AAAA": INK, "GGGG": TEAL, "GGGA": BLUE, "GAGG": BLUE, "AGGG": BLUE, "SSSA": ORANGE, "SSSS": ORANGE}
    for i, p in enumerate(pats):
        v = d["lm"][p]
        m = sum(v) / len(v)
        a1.plot([i, i], [min(v), max(v)], color=color[p], lw=6, alpha=0.35, solid_capstyle="butt")
        a1.scatter([i] * len(v), v, color=color[p], s=18, zorder=3)
        a1.text(i, max(v) + 0.006, f"{m:.3f}", ha="center", fontsize=10, color=color[p])
    a1.set_xticks(range(len(pats)), pats)
    a1.set_ylim(4.46, max(max(v) for v in d["lm"].values()) + 0.015)
    a1.set_ylabel("唐诗验证损失（3 个种子）")
    a1.set_title("4 层：A 完整注意力、G Gated DeltaNet、S 滑动窗口（32）", fontsize=12)
    a1.grid(axis="y", alpha=0.25)
    ns = [int(k) for k in d["mqar"]["AA"]]
    sty = {"AA": (INK, "o-"), "AG": (BLUE, "s-"), "GA": (BLUE, "s--"), "GG": (TEAL, "^-"), "SS": (ORANGE, "d-"), "SA": (ORANGE, "d--")}
    for p, (c, st) in sty.items():
        a2.plot(ns, [d["mqar"][p][str(n)] * 100 for n in ns], st, color=c, lw=2, ms=5, label=p)
    a2.set_xlabel("键值对的数量")
    a2.set_ylabel("联想回忆准确率（%，2 个种子平均）")
    a2.set_title("2 层联想回忆：有一层完整注意力，就找得回来", fontsize=12)
    a2.legend(fontsize=9.5, ncol=2)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-lab.py --part hybrid：左图训练 600 步；右图训练 1200 步，种子间差异大（滑动窗口两个种子一个学会、一个没学会）。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "hybrid-lab-results.svg", "本站实验：混合架构的语言模型损失与联想回忆",
         "左：4 层唐诗语言模型，" + "，".join(f"{p} {sum(v) / len(v):.3f}" for p, v in d["lm"].items())
         + "。右：2 层联想回忆，两层完整注意力与“先注意力后 Gated DeltaNet”约 81% 到 96%，两层 Gated DeltaNet 只有 3% 到 21%。")


def hybrid_figures():
    configure()
    hybrid_lab_plot()


FIGURES["hybrid"] = hybrid_figures


if __name__ == "__main__":
    for name in (sys.argv[1:] or list(FIGURES)):
        FIGURES[name]()
