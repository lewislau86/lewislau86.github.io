"""《思考与行动之间》专题一（注意力机制）1.2–1.9 的配图。

由 scripts/generate-thinking-acting-figures.py 调用（--only flash / flash2 / kv / rope / sink / linear / sparse / hybrid / arch / act 等），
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


# =====================================================================
# 1.0 先导：注意力的数学与多卡切分
# =====================================================================

def math_axes_diagram():
    """S[b,h,i,j] 的四个下标：三个可以直接切开，一个要合并。"""
    b = t(480, 34, "S[b, h, i, j] = q[b,h,i] · k[b,h,j]，输出 o[b,h,i] = Σ_j softmax_j(S) · v[b,h,j]", 18, INK, "bold")
    cols = [("b：第几条样本", "数据并行", "每条样本各算各的", TEAL),
            ("h：第几个头", "张量并行、Ulysses", "头之间不交换任何东西", BLUE),
            ("i：第几个 query", "FA2 按 Q 块并行、上下文并行", "每行只要读 K、V", PURPLE),
            ("j：第几个 key", "FlashAttention、Flash-Decoding\nRing Attention", "softmax 把一行绑在一起：\n切开以后要用 ⊕ 合并", ORANGE)]
    for k_, (name, tech, why, col) in enumerate(cols):
        x = 30 + k_ * 232
        b += rect(x, 62, 212, 200, col, "#ffffff")
        b += t(x + 106, 92, name, 16, col, "bold")
        b += t(x + 106, 120, "切开以后：", 13, SOFT)
        lines = why.split("\n")
        for n, ln in enumerate(lines):
            b += t(x + 106, 146 + n * 20, ln, 13, INK)
        b += t(x + 106, 210, "对应的技术：", 13, SOFT)
        for n, ln in enumerate(tech.split("\n")):
            b += t(x + 106, 234 + n * 18, ln, 12, col, "bold")
    b += rect(30, 280, 696, 34, TEAL, "#f0fdfa", rx=6)
    b += t(378, 302, "前三个：互不依赖，切开以后各算各的，结果直接拼起来", 14, TEAL, "bold")
    b += rect(734, 280, 212, 34, ORANGE, "#fff7ed", rx=6)
    b += t(840, 302, "最后一个：要做归约", 14, ORANGE, "bold")
    svg("attention-math-axes.svg", "注意力计算的四个下标",
        "注意力分数有四个下标：样本 b、头 h、query 位置 i、key 位置 j。前三个互不依赖，切开后各算各的，"
        "分别对应数据并行、张量并行与 Ulysses、按 Q 块并行；key 位置 j 被 softmax 绑在一起，切开后要用可结合的合并操作 ⊕ 合起来，"
        "对应 FlashAttention、Flash-Decoding 和 Ring Attention。", 330, b)


def math_parallel_diagram():
    """三种多卡切法：每张卡上放什么、卡之间交换什么。"""
    b = t(480, 32, "4 张卡，三种切法（每行是一段 token，每列是一组头；方块里的数字是放在哪张卡上）", 17, INK, "bold")
    colors = [BLUE, TEAL, ORANGE, PURPLE]

    def grid(x, y, own, label, sub):
        """4×4 网格：行 = token 段，列 = 头组；own(r, c) 返回这块归哪张卡。"""
        out = t(x + 80, y - 10, label, 15, INK, "bold") + t(x + 80, y + 182, sub, 12, SOFT)
        for r in range(4):
            for c in range(4):
                card = own(r, c)
                out += f'<rect x="{x + c * 40}" y="{y + r * 40}" width="36" height="36" rx="4" fill="{colors[card]}" opacity="0.75"/>'
                out += t(x + c * 40 + 18, y + r * 40 + 23, str(card), 12, "#ffffff", "bold")
        return out

    b += grid(50, 80, lambda r, c: c, "张量并行", "每张卡：全部 token × 1 组头")
    b += t(225, 160, "算完乘自己那几行 W_O", 12, BLUE, anchor="start") + t(225, 180, "→ all-reduce 求和", 12, BLUE, anchor="start")
    b += grid(430, 80, lambda r, c: r, "Ulysses：算注意力之前", "每张卡：1 段 token × 全部头")
    b += t(640, 130, "all_to_all", 13, TEAL, "bold", "start") + line(640, 140, 720, 140, TEAL)
    b += t(640, 165, "= 跨卡的转置", 12, TEAL, anchor="start")
    b += grid(740, 80, lambda r, c: c, "Ulysses：算注意力时", "每张卡：全部 token × 1 组头")
    b += t(480, 300, "Ring Attention：Q 留在原卡，K、V 块沿环 0 → 1 → 2 → 3 → 0 传 3 次，每收到一块用 ⊕ 合进来", 14, ORANGE, "bold")
    for k_ in range(4):
        x = 230 + k_ * 140
        b += rect(x, 320, 100, 40, colors[k_], "#ffffff")
        b += t(x + 50, 345, f"卡 {k_}：Q 段 {k_}", 13, colors[k_])
        if k_ < 3:
            b += line(x + 100, 340, x + 140, 340, ORANGE)
    b += f'<path d="M 750 360 Q 750 395 490 395 Q 230 395 230 362" fill="none" stroke="{ORANGE}" stroke-width="2" marker-end="url(#arrow)"/>'
    svg("attention-math-parallel.svg", "注意力在 4 张卡上的三种切法",
        "张量并行：每张卡拿全部 token 的一组头，最后 all-reduce 求和。Ulysses：先按 token 段切，用一次 all_to_all 换成按头切，"
        "算完再换回来，相当于跨卡的转置。Ring Attention：Q 留在原卡，K、V 块沿环传递，每收到一块用合并操作 ⊕ 合进结果。", 410, b)


def math_load_plot():
    d = load("attention-parallel.json")
    ranks = d["ranks"]
    fig, ax = plt.subplots(figsize=(9.5, 3.8))
    x = range(len(ranks))
    ax.bar([i - 0.2 for i in x], [r["ring_work"] for r in ranks], 0.38, color=ORANGE, label="连续切：卡 r 拿第 r 段")
    ax.bar([i + 0.2 for i in x], [r["zigzag_work"] for r in ranks], 0.38, color=TEAL, label="之字形：卡 r 拿第 r 段和第 2P−1−r 段（Llama 3）")
    for i, r in enumerate(ranks):
        ax.text(i - 0.2, r["ring_work"] + 4, str(r["ring_work"]), ha="center", fontsize=10)
        ax.text(i + 0.2, r["zigzag_work"] + 4, str(r["zigzag_work"]), ha="center", fontsize=10)
    ax.set_xticks(list(x), [f"卡 {i}" for i in x])
    ax.set_ylabel("因果掩码下要算的分数个数")
    ax.set_title("同样切 32 个 token：连续切最忙的卡是最闲的 6 倍多，之字形完全均衡", fontsize=12)
    ax.legend(fontsize=9.5, loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-parallel.py：4 个进程扮演 4 张卡，Ring Attention 实际运行时的计数。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "attention-math-load.svg", "因果掩码下 Ring Attention 各卡的工作量",
         "32 个 token 分给 4 张卡。连续切时，4 张卡要算的分数分别是 "
         + "、".join(str(r["ring_work"]) for r in ranks) + "；之字形切时每张卡都是 " + str(ranks[0]["zigzag_work"]) + "。")


def math_kv_diagram():
    """KV 缓存大小 = 各个因子的乘积，每个因子对应一类优化。"""
    b = t(480, 34, "每条序列的 KV 缓存 = 2 × 层数 × 序列长度 × KV 头数 × 每头维度 × 字节数", 19, INK, "bold")
    cols = [("2", "K 和 V", ["MLA 用一个潜在向量", "同时代替 K 和 V（1.4）"], GRAY),
            ("层数", "每层都要存", ["混合架构：3/4 的层", "只存固定状态（1.7、1.9）", "跨层共享 KV"], TEAL),
            ("序列长度", "随生成线性增长", ["窗口与汇聚（1.6）", "稀疏挑选（1.8）", "沿序列压缩（1.8）", "线性层的固定状态（1.7）"], ORANGE),
            ("KV 头数", "每个头一组", ["MQA、GQA 共用（1.4）", "多卡：按头切"], BLUE),
            ("每头维度", "通常 128", ["MLA 压成 512 + 64（1.4）"], PURPLE),
            ("字节数", "BF16 = 2", ["KV 量化：FP8、INT4", "DeepSeek-V4：", "大部分维度存 FP8"], RED)]
    w = 148
    for k_, (name, sub, ways, col) in enumerate(cols):
        x = 24 + k_ * (w + 6)
        b += rect(x, 60, w, 64, col, "#ffffff")
        b += t(x + w / 2, 88, name, 17, col, "bold")
        b += t(x + w / 2, 110, sub, 12, SOFT)
        b += line(x + w / 2, 126, x + w / 2, 152, col)
        b += rect(x, 156, w, 116, col, "#f8fafc", dash=True)
        for n, ln in enumerate(ways):
            b += t(x + w / 2, 180 + n * 23, ln, 12, INK)
    b += t(480, 298, "解码时每生成一个 token，都要把整个 KV 缓存读一遍；加大 batch 摊不薄这部分读取。", 14, SOFT)
    svg("attention-math-kv.svg", "KV 缓存的大小与对应的优化方法",
        "KV 缓存的大小是 2 × 层数 × 序列长度 × KV 头数 × 每头维度 × 字节数。每个因子对应一类优化："
        "MLA 用一个潜在向量代替 K 和 V；混合架构让大部分层只存固定状态；窗口、稀疏、压缩处理序列长度；"
        "MQA、GQA 减少 KV 头；MLA 压缩维度；量化减少字节数。", 316, b)


def _matrix(x, y, M, cell=40, hl_rows=(), hl_cols=(), hl_cells=(), dim=lambda i, j: False, color=BLUE, fmt="{:g}", label=None):
    """画一个小矩阵：hl_rows/hl_cols/hl_cells 高亮；dim(i, j) 为真的格子画成灰色（被掩码遮住）。"""
    out = ""
    for i, row in enumerate(M):
        for j, v in enumerate(row):
            fill, stroke, ink = "#ffffff", "#cbd5e1", INK
            if dim(i, j):
                fill, ink = "#f1f5f9", "#94a3b8"
            if i in hl_rows or j in hl_cols:
                fill, stroke = "#fff7ed", ORANGE
            if (i, j) in hl_cells:
                fill, stroke, ink = ORANGE, ORANGE, "#ffffff"
            out += f'<rect x="{x + j * cell}" y="{y + i * cell}" width="{cell - 3}" height="{cell - 3}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            out += t(x + j * cell + (cell - 3) / 2, y + i * cell + cell / 2 + 3, fmt.format(v), 14 if cell >= 40 else 12, ink, "bold" if (i, j) in hl_cells else "normal")
    if label:
        out += t(x + len(M[0]) * cell / 2, y - 12, label, 15, color, "bold")
    return out


def math_matmul_diagram():
    """S = Q Kᵀ：9 个格子，每格只用 Q 的一行和 K 的一行。"""
    m = load("attention-parallel.json")["matrix"]
    Q, K, S = m["Q"], m["K"], m["S"]
    KT = [list(r) for r in zip(*K)]
    b = t(480, 32, "第一次矩阵乘法 S = Q Kᵀ：每个格子是“一行 q”点乘“一行 k”，9 个格子互不依赖", 17, INK, "bold")
    b += _matrix(60, 90, Q, hl_rows=(2,), label="Q（3 个 token × 2 维）")
    b += t(160, 160, "×", 26, INK)
    b += _matrix(200, 110, KT, hl_cols=(1,), label="Kᵀ（2 维 × 3 个 token）")
    b += t(345, 160, "=", 26, INK)
    b += _matrix(380, 90, S, hl_cells={(2, 1)}, dim=lambda i, j: j > i, label="S（3 × 3）")
    b += t(380 + 60, 232, "灰色：因果掩码会遮住的格子", 12, GRAY)
    b += rect(560, 80, 370, 150, ORANGE, "#fff7ed")
    b += t(745, 108, "橙色那一格", 15, ORANGE, "bold")
    b += t(745, 138, "S[2][1] = q₂ · k₁ = 1×1 + 1×1 = 2", 15, INK)
    b += t(745, 168, "只用到 Q 的第 2 行和 K 的第 1 行", 13, SOFT)
    b += t(745, 192, "和其他 8 个格子没有任何关系", 13, SOFT)
    b += t(745, 216, "→ GPU 上 9 个点积可以同时算", 13, TEAL, "bold")
    b += rect(60, 262, 870, 70, TEAL, "#f0fdfa", rx=6)
    b += t(495, 290, "同样的结构放大：Llama 3 70B 一层、8192 个 token，S 有 64 × 8192 × 8192 ≈ 43 亿个格子，", 14, TEAL, "bold")
    b += t(495, 314, "每个格子都只要一行 q 和一行 k——这就是注意力能被几万个 GPU 线程同时算的原因", 14, TEAL, "bold")
    svg("attention-math-matmul.svg", "S = Q Kᵀ 的每个格子互不依赖",
        "3 个 token、每头 2 维的例子：Q 的第 2 行 [1, 1] 和 K 的第 1 行 [1, 1] 点乘得到 S[2][1] = 2。S 的 9 个格子各自只用 Q 的一行和 K 的一行，"
        "可以同时计算；因果掩码会遮住右上角的 3 个格子。真实规模下一层有几十亿个这样的格子。", 350, b)


def math_rows_diagram():
    """O = P V：每一行只用 P 的一行；一行之内要先求分母。"""
    m = load("attention-parallel.json")["matrix"]
    S, P, V, O = m["S"], m["P"], m["V"], m["O"]
    b = t(480, 32, "softmax 按行做，第二次矩阵乘法 O = P V 也按行独立：每一行是一个 token 的输出", 17, INK, "bold")
    b += _matrix(40, 90, S, dim=lambda i, j: j > i, label="S")
    b += t(185, 150, "按行", 13, SOFT) + t(185, 168, "softmax", 13, SOFT) + line(160, 178, 210, 178)
    b += _matrix(220, 90, P, cell=52, hl_rows=(2,), dim=lambda i, j: j > i, fmt="{:.2f}", label="P（每行加起来 = 1）")
    b += t(395, 160, "×", 26, INK)
    b += _matrix(425, 90, V, label="V")
    b += t(530, 160, "=", 26, INK)
    b += _matrix(560, 90, O, cell=52, hl_rows=(2,), fmt="{:.2f}", label="O")
    b += rect(690, 82, 250, 160, ORANGE, "#fff7ed")
    b += t(815, 108, "第 2 行（token 2 的输出）", 14, ORANGE, "bold")
    b += t(815, 134, "o₂ = 0.20·v₀ + 0.40·v₁ + 0.40·v₂", 13, INK)
    b += t(815, 156, "= [1.00, 1.20]", 13, INK)
    b += t(815, 184, "只用 P 的第 2 行和整个 V", 12, SOFT)
    b += t(815, 206, "→ 3 行可以分给 3 组线程", 12, TEAL, "bold")
    b += t(815, 226, "（按 query 并行：FA2、上下文并行）", 12, TEAL)
    b += rect(40, 262, 900, 70, PURPLE, "#faf5ff", rx=6)
    b += t(490, 290, "唯一的“牵连”在一行之内：P 的第 2 行要先对 S 的第 2 行全部 3 个数求 e^s 之和（softmax 的分母）", 14, PURPLE, "bold")
    b += t(490, 314, "所以沿 key（列）切开时不能各算各的，要用 ⊕ 合并（第 4 节，FlashAttention、Ring Attention）", 14, PURPLE, "bold")
    svg("attention-math-rows.svg", "softmax 按行做，O = P V 的每一行互不依赖",
        "S 按行做 softmax 得到 P，每行加起来等于 1；O 的第 2 行等于 0.20·v₀ + 0.40·v₁ + 0.40·v₂ = [1.00, 1.20]，只用 P 的第 2 行和整个 V，"
        "所以各行可以并行；唯一的依赖在一行之内，softmax 的分母要对整行求和，沿 key 切开时要用合并操作。", 350, b)


def math_heads_diagram():
    """多头：view + transpose 把头挪到批次维，一次 @ 就是很多个独立的矩阵乘法。"""
    b = t(480, 32, "多个头：不复制数据，只换个看法，头就变成了“批次”", 17, INK, "bold")
    heads = [BLUE, TEAL]
    # 左：[T, H·D] 按 token 存
    b += t(130, 74, "投影出的 Q：[token, 头×维度]", 14, INK, "bold")
    data = [[1, 2], [3, 4]]
    for i in range(2):
        b += t(40, 112 + i * 44, f"token {i}", 13, SOFT, anchor="start")
        for h in range(2):
            b += f'<rect x="{100 + h * 54}" y="{92 + i * 44}" width="50" height="38" rx="4" fill="{heads[h]}" opacity="0.8"/>'
            b += t(125 + h * 54, 116 + i * 44, str(data[i][h]), 15, "#ffffff", "bold")
    b += t(152, 200, "蓝 = 头 0，绿 = 头 1", 12, SOFT)
    b += line(230, 135, 300, 135, GRAY)
    b += t(265, 125, "view", 13, GRAY) + t(265, 160, "+ transpose", 12, GRAY)
    # 中：[H, T, D]
    b += t(400, 74, "[头, token, 维度]：每个头一张小表", 14, INK, "bold")
    for h in range(2):
        x = 320 + h * 110
        b += rect(x - 8, 86, 76, 104, heads[h], "#ffffff")
        b += t(x + 30, 104, f"头 {h}", 13, heads[h], "bold")
        for i in range(2):
            b += f'<rect x="{x + 5}" y="{112 + i * 38}" width="50" height="32" rx="4" fill="{heads[h]}" opacity="0.8"/>'
            b += t(x + 30, 133 + i * 38, str(data[i][h]), 14, "#ffffff", "bold")
    b += line(545, 135, 610, 135, GRAY)
    b += t(578, 125, "一次 @", 13, GRAY)
    # 右：H 个独立的 S
    b += t(770, 74, "[头, token, token]：H 个独立的 S", 14, INK, "bold")
    Ss = [[[1, 2], [3, 6]], [[6, 8], [12, 16]]]
    for h in range(2):
        x = 640 + h * 150
        b += rect(x - 8, 86, 110, 104, heads[h], "#ffffff")
        b += t(x + 47, 104, f"S{h} = Q{h} K{h}ᵀ", 13, heads[h], "bold")
        for i in range(2):
            for j in range(2):
                b += f'<rect x="{x + 5 + j * 46}" y="{112 + i * 38}" width="42" height="32" rx="4" fill="#ffffff" stroke="{heads[h]}" stroke-width="1.5"/>'
                b += t(x + 26 + j * 46, 133 + i * 38, str(Ss[h][i][j]), 14, INK)
    b += rect(40, 228, 900, 96, BLUE, "#eff6ff", rx=6)
    b += t(490, 256, "数据在内存里一个字节都没动，只是改了“怎样数下标”：先按 token 数，变成先按头数。", 14, BLUE, "bold")
    b += t(490, 282, "PyTorch 的 @ 把前面的维度都当批次，于是 [批, 头, token, 维度] @ [批, 头, 维度, token] = 批 × 头 个独立的矩阵乘法；", 13, INK)
    b += t(490, 304, "GPU 内核按 (批, 头, query 块) 分配线程块，每个线程块独立地算自己那一片——这就是 FlashAttention 的网格划分。", 13, INK)
    svg("attention-math-heads.svg", "多头注意力怎样变成批量矩阵乘法",
        "2 个 token、2 个头的例子：线性层的输出按 token 存放，每行先头 0 再头 1；view 加 transpose 不复制数据，改为按头存放，每个头一张小表；"
        "一次 @ 同时算出两个头的分数 S0 = [[1,2],[3,6]] 和 S1 = [[6,8],[12,16]]。GPU 内核按批、头、query 块分配线程块。", 340, b)


def math_principles_diagram():
    """五条加速原理：数学性质 → 它让什么变快 → 对应的技术。"""
    rows = [("① 互不依赖", "S 的 b、h、i 三个下标各算各的", "同时算：几十亿个点积分给\n成千上万个线程、多张卡", "批量矩阵乘；FA2 按 Q 块并行；\n数据并行、张量并行（1.2、1.3）", TEAL),
            ("② 可结合的合并", "softmax 写成 N/Z，⊕ 满足结合律", "不必一次看完整行：\n分块读、流式算、跨卡合并", "online softmax、Flash-Decoding、\nRing Attention（1.2、1.3）", PURPLE),
            ("③ 分块与转置", "分块矩阵乘法；all_to_all = 转置", "拆到多张卡上，\n只在块的边界通信", "张量并行的 all-reduce、\nUlysses、上下文并行（本章）", BLUE),
            ("④ 算术强度", "时间 ≈ max(运算÷算力, 字节÷带宽)", "找到真正的瓶颈：\n多半慢在搬运，不在计算", "FlashAttention 不写回 S；GQA、MLA、\n量化减少 KV 读取（1.2、1.4、1.10）", ORANGE),
            ("⑤ 只依赖前缀", "因果掩码：k_j、v_j 只取决于 j 之前", "算过的不再算：\n缓存、复用、共享", "KV 缓存、分页、前缀缓存、\n预填充/解码分离（1.10、1.11）", RED)]
    b = t(480, 30, "注意力为什么能加速：五条数学性质，各自对应一类技术", 18, INK, "bold")
    heads = [("原理", 30, 150), ("数学上是什么", 190, 250), ("它让什么变快", 450, 230), ("对应的技术（章节）", 690, 250)]
    for name, x, w in heads:
        b += t(x + w / 2, 62, name, 14, SOFT, "bold")
    for k_, (p_, math_, why, tech, col) in enumerate(rows):
        y = 76 + k_ * 64
        b += rect(30, y, 150, 54, col, "#ffffff")
        b += t(105, y + 32, p_, 15, col, "bold")
        b += rect(190, y, 250, 54, "#cbd5e1", "#ffffff")
        b += t(315, y + 32, math_, 12.5, INK)
        b += line(440, y + 27, 450, y + 27, GRAY, arrow=False)
        b += rect(450, y, 230, 54, col, "#ffffff", dash=True, sw=1.5)
        for n, ln in enumerate(why.split("\n")):
            b += t(565, y + 23 + n * 18, ln, 12.5, INK)
        b += line(680, y + 27, 690, y + 27, GRAY, arrow=False)
        b += rect(690, y, 250, 54, col, "#ffffff")
        for n, ln in enumerate(tech.split("\n")):
            b += t(815, y + 23 + n * 18, ln, 12, col, "bold")
    b += t(480, 412, "前三条回答“怎样同时算、分开算”，第四条回答“慢在哪里”，第五条回答“哪些可以不算”", 14, INK, "bold")
    svg("attention-math-principles.svg", "注意力加速的五条数学原理与对应技术",
        "① 互不依赖：b、h、i 三个下标各算各的，可以同时算，对应批量矩阵乘、按 Q 块并行和数据、张量并行；"
        "② 可结合的合并：softmax 可写成 N/Z，合并操作满足结合律，可以分块、流式、跨卡合并，对应 FlashAttention、Flash-Decoding、Ring Attention；"
        "③ 分块与转置：分块矩阵乘法与 all_to_all 即转置，对应张量并行、Ulysses、上下文并行；"
        "④ 算术强度：时间取运算÷算力与字节÷带宽中较大的，多半慢在搬运，对应 FlashAttention 不写回分数矩阵、GQA、MLA、量化；"
        "⑤ 只依赖前缀：因果掩码下 K、V 只取决于之前的 token，对应 KV 缓存、分页、前缀缓存和预填充解码分离。", 430, b)


def math_figures():
    configure()
    math_principles_diagram()
    math_matmul_diagram()
    math_rows_diagram()
    math_heads_diagram()
    math_axes_diagram()
    math_parallel_diagram()
    math_load_plot()
    math_kv_diagram()


FIGURES["math"] = math_figures


# =====================================================================
# 1.10 推理时的 KV 缓存压缩
# =====================================================================

def kvc_plot():
    d = load("kv-compression.json")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.4), gridspec_kw={"width_ratios": [1, 1.2]})
    names = list(d["quant"])
    short = ["INT8\n按 token", "INT4\n按 token", "INT4\nKIVI", "INT2\n按 token", "INT2\nKIVI", "INT2 KIVI\n最近 32 个不量化"]
    vals = [d["quant"][n][0] for n in names]
    cols = [TEAL if "KIVI" in n else ORANGE for n in names]
    a1.bar(range(len(names)), vals, color=cols)
    for i, v in enumerate(vals):
        a1.text(i, v * 1.15, f"{v:.2f}", ha="center", fontsize=9.5)
    a1.axhline(d["full"][0], color=INK, ls="--", lw=1)
    a1.axhline(d["blind"], color=RED, ls=":", lw=1.2)
    a1.text(5.4, d["blind"] * 1.12, f"上下文里没有这首诗：{d['blind']:.2f}", color=RED, fontsize=9, ha="right")
    a1.text(5.4, d["full"][0] * 1.25, f"完整缓存：{d['full'][0]:.3f}", color=INK, fontsize=9, ha="right")
    a1.set_yscale("log")
    a1.set_xticks(range(len(names)), short, fontsize=9)
    a1.set_ylabel("续写那首诗的损失（对数坐标，越低越好）")
    a1.set_title("量化：K 按通道（KIVI）让 INT4 几乎无损、INT2 仍可用", fontsize=12)
    a1.grid(axis="y", alpha=0.25, which="both")
    fr = [0.5, 0.25, 0.1]
    colors = {"StreamingLLM": GRAY, "H2O": ORANGE, "SnapKV": BLUE}
    for name, c in colors.items():
        a2.plot([f * 100 for f in fr], [d["evict"][f"{name}|{f}"][0] for f in fr], "o-", color=c, lw=2, label=f"{name}：第一次提起")
        a2.plot([f * 100 for f in fr], [d["evict"][f"{name}|{f}"][1] for f in fr], "s--", color=c, lw=1.5, label=f"{name}：第二次提起")
    a2.axhline(d["blind"], color=RED, ls=":", lw=1.2)
    a2.axhline(d["full"][0], color=INK, ls="--", lw=1)
    a2.set_xlabel("留下的上下文 token（%）")
    a2.set_ylabel("续写那首诗的损失")
    a2.set_xticks([10, 25, 50])
    a2.set_title("淘汰：要回忆的诗被丢掉，就和没见过一样", fontsize=12)
    a2.legend(fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.16), frameon=False)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 kv-compression.py：Qwen2.5-0.5B，6 组样本，上下文约 480 个 token（10 首诗），缓存在预填充之后压缩。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "kv-compression-results.svg", "本站实验：KV 量化与淘汰对“回忆上下文里的一首诗”的影响",
         "左：INT8 无损；INT4 按 token 量化损失 0.55，KIVI 0.05；INT2 按 token 7.04，比完全没见过这首诗还差，KIVI 0.88。"
         "右：留下 50% 的 token 时，三种淘汰方法第一次提起（第 4 首）的损失都在 2.6 以上，接近没见过（4.1）；第二次提起的那首在上下文末尾附近，窗口类方法留住了它，SnapKV 反而丢了。")


def kvc_figures():
    configure()
    kvc_plot()


FIGURES["kvc"] = kvc_figures


# =====================================================================
# 1.11 以 KV 缓存为中心的推理系统
# =====================================================================

def kvs_plot():
    d = load("kv-serving.json")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.4), gridspec_kw={"width_ratios": [1.35, 1]})
    caps = ["125000", "250000", "500000", "1000000", "2000000", str(10 ** 12)]
    xs = list(range(len(caps)))
    style = {"共享": (BLUE, "o-", "所有会话共享系统提示"), "按会话隔离": (TEAL, "s-", "每个会话单独缓存"),
             "JSON 重排": (ORANGE, "^-", "工具结果的 JSON 键顺序不固定")}
    for v, (c, m, label) in style.items():
        a1.plot(xs, [d["hit"][v][k] * 100 for k in caps], m, color=c, lw=2, label=label)
    a1.axhline(d["hit"]["时间戳"][str(10 ** 12)] * 100, color=RED, ls=":", lw=1.5)
    a1.text(0.1, 3, "系统提示开头每次都不同（时间戳）：0%", color=RED, fontsize=9.5)
    kib_llama, kib_ds = 320 * 1024, 61 * 576 * 2
    labels = [f"{int(k) // 1000}K\n{int(k) * kib_llama / 2 ** 30:.0f} / {int(k) * kib_ds / 2 ** 30:.0f} GiB" for k in caps[:-1]] + ["不限"]
    a1.set_xticks(xs, labels, fontsize=8.8)
    a1.set_xlabel("缓存容量（token；下一行：Llama 3 70B / DeepSeek-V3 需要的显存）")
    a1.set_ylabel("前缀缓存命中率（%）")
    a1.set_ylim(-2, 100)
    a1.set_title("Agent 会话的命中率：容量要装下同时在跑的会话，前缀要稳定", fontsize=12)
    a1.legend(fontsize=9, loc="center right")
    a1.grid(alpha=0.25)
    steps = d["pd_steps"]
    names = list(steps)
    short = ["纯解码", "同一步塞进\n8K 完整预填充", "分块预填充\n每步 2048", "分块预填充\n每步 512"]
    vals = [steps[n] for n in names]
    a2.bar(range(len(names)), vals, color=[TEAL, RED, ORANGE, ORANGE])
    for i, v in enumerate(vals):
        a2.text(i, v * 1.12, f"{v:.1f} ms" + ("" if i == 0 else f"\n×{v / vals[0]:.1f}"), ha="center", fontsize=9.5)
    a2.set_yscale("log")
    a2.set_ylim(3, 1500)
    a2.set_xticks(range(len(names)), short, fontsize=9)
    a2.set_ylabel("解码一步的耗时（ms，对数坐标）")
    a2.set_title("预填充和解码混在一起：正在生成的请求被拖慢", fontsize=12)
    a2.grid(axis="y", alpha=0.25, which="both")
    fig.text(0.5, 0.005, "本站 kv-serving.py 的模拟：左为 200 个 Agent 会话、3510 次请求，块大小 64；右为 Llama 3 70B、8 张 H100、32 个请求各 8K 上下文的估算。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "kv-serving-results.svg", "本站模拟：Agent 前缀缓存命中率与预填充对解码的干扰",
         "左：缓存不限时，共享系统提示的命中率 94.8%，每个会话单独缓存 93.0%；容量降到 25 万 token 时分别为 66.9% 和 26.8%；"
         "工具结果键顺序不固定时只有约 35%，系统提示开头每次不同时为 0。右：纯解码一步 8.5 ms，同一步塞进 8K 的完整预填充变成约 316 ms，"
         "分块预填充每步 2048 个 token 约 76 ms，每步 512 个约 19.5 ms。")


def kvs_figures():
    configure()
    kvs_plot()


FIGURES["kvs"] = kvs_figures


# =====================================================================
# 1.12 归纳头、检索头与有效上下文
# =====================================================================

def heads_plot():
    d = load("heads.json")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.4), gridspec_kw={"width_ratios": [1, 1.25]})
    ind = [x for row in d["ind"] for x in row]
    ret = [x for row in d["ret"] for x in row]
    layer = [l for l in range(12) for _ in range(12)]
    sc = a1.scatter(ind, ret, c=layer, cmap="viridis", s=34, edgecolors="white", linewidths=0.5)
    for l in range(12):
        for h in range(12):
            if d["ind"][l][h] > 0.7 or d["ret"][l][h] > 0.85:
                a1.annotate(f"{l}.{h}", (d["ind"][l][h], d["ret"][l][h]), textcoords="offset points", xytext=(5, -10), fontsize=8.5)
    a1.axvline(0.3, color=GRAY, ls=":", lw=1)
    a1.axhline(0.1, color=GRAY, ls=":", lw=1)
    cb = fig.colorbar(sc, ax=a1, pad=0.02)
    cb.set_label("层")
    a1.set_xlabel("归纳分数（随机 token 重复两遍）")
    a1.set_ylabel("检索分数（大海捞针时复制粘贴的比例）")
    a1.set_title("Pythia-160M 的 144 个头：检索头就是归纳头", fontsize=12)
    a1.grid(alpha=0.25)
    ab = d["ablate"]
    labels = ["不关", "关掉归纳\n最高 3 个", "关掉归纳\n最高 6 个", "随机关\n6 个", "关掉前一个\ntoken 头"]
    copy = [ab["不关"][0], ab["关掉归纳分数最高的 3 个"][0], ab["关掉归纳分数最高的 6 个"][0],
            ab["随机关掉 6 个（3 次平均）"][0], d["compose"][[k for k in d["compose"] if k.startswith("关掉前一个")][0]][1]]
    na = d["needle_ablate"]
    needle = [d["needle"]["1024"][2], na["3"][0], na["6"][0], na["6"][1], None]
    x = list(range(len(labels)))
    a2.bar([i - 0.2 for i in x], [v * 100 for v in copy], 0.4, color=BLUE, label="随机 token 第二遍的复制准确率")
    a2.bar([i + 0.2 for i in x[:-1]], [v * 100 for v in needle[:-1]], 0.4, color=ORANGE, label="大海捞针准确率（1024 token，深度 50%；关的是检索分数最高的头）")
    for i, v in enumerate(copy):
        a2.text(i - 0.2, v * 100 + 2, f"{v:.0%}", ha="center", fontsize=9)
    for i, v in enumerate(needle[:-1]):
        a2.text(i + 0.2, v * 100 + 2, f"{v:.0%}", ha="center", fontsize=9)
    a2.set_xticks(x, labels, fontsize=9.5)
    a2.set_ylim(0, 118)
    a2.set_ylabel("准确率（%）")
    a2.set_title("关掉少数几个头，复制和检索一起消失", fontsize=12)
    a2.legend(fontsize=8.8, loc="upper right", frameon=False)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 heads.py：Pythia-160M（12 层 × 12 头）；随机关掉的头不含归纳分数最高的 12 个，取 3 次平均。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "heads-pythia.svg", "本站实验：Pythia-160M 的归纳头与检索头",
         "左：每个点是一个头，横轴归纳分数，纵轴检索分数；检索分数最高的 4.10、4.6、8.2、5.0、5.6 都是归纳头。"
         "右：关掉归纳分数最高的 6 个头，随机 token 第二遍的复制准确率从 90% 降到 2%；关掉检索分数最高的 6 个头，大海捞针从 96% 降到 0%；"
         "随机关掉 6 个头几乎没有影响；关掉 3 个前一个 token 头，复制准确率降到 0%。")


def heads_figures():
    configure()
    heads_plot()


FIGURES["heads"] = heads_figures


# =====================================================================
# 1.6（补）数值稳定；1.13 前沿变体
# =====================================================================

def numerics_plot():
    d = load("attention-lab.json")["numerics"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.0, 4.8))
    lrs = ["0.003", "0.03", "0.1"]
    style = {"不做处理": (RED, "o-"), "QK-Norm": (TEAL, "s-"), "软上限 50": (ORANGE, "^-")}
    for name, (c, m) in style.items():
        vals = [sum(r[0] for r in d[f"{name}|{lr}"]) / len(d[f"{name}|{lr}"]) for lr in lrs]
        logit = [sum(r[1] for r in d[f"{name}|{lr}"]) / len(d[f"{name}|{lr}"]) for lr in lrs]
        a1.plot(range(3), vals, m, color=c, lw=2, label=name)
        a2.plot(range(3), logit, m, color=c, lw=2, label=name)
        a2.text(2.06, logit[-1], f"{logit[-1]:,.0f}", color=c, fontsize=9.5, va="center")
    for a in (a1, a2):
        a.set_xticks(range(3), ["3e-3（默认）", "3e-2", "1e-1"])
        a.set_xlabel("峰值学习率")
        a.grid(alpha=0.25, which="both")
    a1.set_ylabel("验证损失")
    a1.set_title("学习率调大：QK-Norm 几乎不受影响", fontsize=12)
    a1.legend(fontsize=9.5)
    a2.set_yscale("log")
    a2.set_xlim(-0.2, 2.5)
    a2.set_ylabel("注意力 logit 最大绝对值（对数坐标）")
    a2.set_title("软上限截住了 softmax 看到的值，截之前照样在长", fontsize=12)
    fig.text(0.5, 0.005, "本站 attention-lab.py --part numerics：4 层唐诗模型，600 步，2 个种子平均；软上限一组记录的是截之前的值。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "numerics-lab-results.svg", "本站实验：大学习率下的注意力 logit 失控、QK-Norm 与软上限",
         "左：学习率从 3e-3 调到 1e-1，不做处理时验证损失从 4.446 坏到 5.627，QK-Norm 只到 4.544，软上限 5.010。"
         "右：注意力 logit 最大绝对值，不做处理时从 37 涨到 17042，QK-Norm 压在 33，软上限截之前仍有 6193。")


def frontier_plot():
    d = load("attention-lab.json")["frontier"]
    names = list(d)
    short = ["softmax\n（RoPE）", "差分注意力\n（RoPE）", "sigmoid\n（RoPE）", "softmax\n无位置编码", "FoX\n无位置编码"]
    m = lambda n, k: sum(r[k] for r in d[n]) / len(d[n])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 4.9), gridspec_kw={"width_ratios": [1.4, 1]})
    x = list(range(len(names)))
    v128 = [m(n, "val") for n in names]
    v512 = [m(n, "val512") for n in names]
    a1.bar([i - 0.2 for i in x], v128, 0.4, color=BLUE, label="训练长度 128")
    a1.bar([i + 0.2 for i in x], v512, 0.4, color=ORANGE, label="评估长度 512（训练时没见过）")
    for i in x:
        a1.text(i - 0.2, v128[i] + 0.05, f"{v128[i]:.2f}", ha="center", fontsize=8.8)
        a1.text(i + 0.2, v512[i] + 0.05, f"{v512[i]:.2f}", ha="center", fontsize=8.8)
    a1.set_ylim(4.0, 8.6)
    a1.set_xticks(x, short, fontsize=9.5)
    a1.set_ylabel("验证损失（3 个种子平均）")
    a1.set_title("在 128 上谁都没赢基线；到了 512，只有 FoX 没有变差", fontsize=12)
    a1.legend(fontsize=9.5, loc="upper left")
    a1.grid(axis="y", alpha=0.25)
    rs = [m(n, "resid") for n in names]
    a2.bar(x, rs, color=[GRAY, TEAL, TEAL, GRAY, GRAY])
    for i in x:
        a2.text(i, rs[i] + 0.8, f"{rs[i]:.1f}", ha="center", fontsize=9)
    a2.set_xticks(x, short, fontsize=9.5)
    a2.set_ylabel("残差流最大绝对值")
    a2.set_title("差分、sigmoid 注意力的残差流峰值更低", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 attention-lab.py --part frontier：4 层唐诗模型，上下文 128，600 步，参数量都约 105 万。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "frontier-lab-results.svg", "本站实验：差分注意力、sigmoid 注意力、遗忘门注意力与基线的对照",
         "左：长度 128 上验证损失，基线 4.47，差分 4.60，sigmoid 4.51，无位置编码 4.89，FoX 4.67；长度 512 上，基线 5.77，差分 5.79，sigmoid 8.04，无位置编码 5.41，FoX 4.64。"
         "右：残差流最大绝对值，基线 38.4，差分 27.8，sigmoid 23.9，无位置编码 51.2，FoX 39.4。")


def numerics_figures():
    configure()
    numerics_plot()


def frontier_figures():
    configure()
    frontier_plot()


FIGURES["numerics"] = numerics_figures
FIGURES["frontier"] = frontier_figures


# =====================================================================
# 专题二：模型架构（arch-lab.py）
# =====================================================================
UNIGRAM = 6.127                                                   # 只按训练集字频猜的验证损失（arch-lab 的词表）


def _m(rows, k="val"):
    return sum(r[k] for r in rows) / len(rows)


def _bars(ax, names, rows, colors, k="val", fmt="{:.2f}"):
    vals = [_m(rows[n], k) for n in names]
    lo = [v - min(r[k] for r in rows[n]) for v, n in zip(vals, names)]
    hi = [max(r[k] for r in rows[n]) - v for v, n in zip(vals, names)]
    ax.bar(range(len(names)), vals, color=colors, yerr=[lo, hi], capsize=3, ecolor=INK)
    for i, v in enumerate(vals):
        ax.text(i, v + max(hi[i], 0) + 0.02, fmt.format(v), ha="center", fontsize=9.5)
    return vals


def arch_history_plot():
    d = load("arch-lab.json")["history"]
    names = list(d)
    short = ["LSTM\n（6 层）", "Transformer\n2017", "GPT-2\n2019", "LLaMA\n2023", "2017 原版\n学习率 1e-3\n预热 200 步"]
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    _bars(ax, names, d, [GRAY, RED, ORANGE, TEAL, PURPLE])
    ax.axhline(UNIGRAM, color=GRAY, ls="--", lw=1)
    ax.text(4.45, UNIGRAM + 0.04, "只按字频猜 6.13", color=GRAY, fontsize=9, ha="right")
    ax.set_xticks(range(len(names)), short, fontsize=10)
    ax.set_ylim(4.0, 6.6)
    ax.set_ylabel("验证损失（2 个种子，误差线为范围）")
    ax.set_title("同样约 79 万个非嵌入参数、同样 600 步：四代架构的标准配置", fontsize=12)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 arch-lab.py --part history：唐诗按字建模，峰值学习率 3e-3、预热 50 步（最后一组除外）。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arch-history.svg", "本站实验：四代架构在同一份唐诗数据上的验证损失",
         "LSTM 5.30；2017 原版 Transformer 在学习率 3e-3 下停在只按字频猜的水平 6.13，降到 1e-3 并预热 200 步后 5.06；GPT-2 配置 4.70；LLaMA 配方 4.47。")


def arch_block_plot():
    d = load("arch-lab.json")["block"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.9), gridspec_kw={"width_ratios": [1.6, 1]})
    keys = ["post|1", "post|50", "post-lr1e-3|1", "post-lr1e-3|200", "pre|1", "pre|50", "peri|1", "peri|50"]
    short = ["Post\n3e-3\n不预热", "Post\n3e-3\n预热 50", "Post\n1e-3\n不预热", "Post\n1e-3\n预热 200",
             "Pre\n不预热", "Pre\n预热 50", "Peri\n不预热", "Peri\n预热 50"]
    _bars(a1, keys, d["norm"], [RED, RED, RED, ORANGE, BLUE, BLUE, TEAL, TEAL])
    a1.axhline(UNIGRAM, color=GRAY, ls="--", lw=1)
    a1.set_xticks(range(len(keys)), short, fontsize=9)
    a1.set_ylim(4.0, 6.6)
    a1.set_ylabel("验证损失（2 个种子，误差线为范围）")
    a1.set_title("8 层：归一化的位置与预热", fontsize=12)
    a1.grid(axis="y", alpha=0.25)
    names = list(d["ffn"])
    _bars(a2, names, d["ffn"], [TEAL, ORANGE, BLUE], fmt="{:.3f}")
    a2.set_xticks(range(len(names)), ["SwiGLU", "GELU", "并行块"], fontsize=10)
    a2.set_ylim(4.3, 4.6)
    a2.set_title("4 层：前馈层与并行块（参数对齐）", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 arch-lab.py --part block；灰色虚线是只按字频猜的损失 6.13，停在那里就是没训起来。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arch-block.svg", "本站实验：归一化位置、预热、前馈层与并行块",
         "左：8 层模型，Post-LN 在学习率 3e-3 下无论是否预热都停在 6.13，学习率 1e-3 不预热同样失败，预热 200 步后 4.65；Pre-LN 不预热 4.70、预热 50 步 4.58；Peri-LN 4.62 与 4.66。"
         "右：SwiGLU 4.471、GELU 4.506、并行块 4.447。")


def arch_residual_plot():
    d = load("arch-lab.json")["residual"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.9))
    runs = d["runs"]
    names = list(runs)
    for j, mk in ((0, "o"), (1, "s")):
        a1.scatter(range(len(names)), [runs[n][j]["val"] for n in names], marker=mk, s=60,
                   color=[GRAY, ORANGE, TEAL, BLUE, PURPLE], label=f"种子 {j}", zorder=3)
    for i, n in enumerate(names):
        a1.plot([i, i], [runs[n][0]["val"], runs[n][1]["val"]], color=GRAY, lw=1, zorder=2)
    a1.set_xticks(range(len(names)), ["普通残差", "HC", "mHC", "注意力残差", "DenseFormer"], fontsize=10)
    a1.set_ylabel("验证损失（圆点种子 0，方块种子 1）")
    a1.set_title("8 层：四种新残差结构在两个种子上都好于普通残差", fontsize=12)
    a1.grid(axis="y", alpha=0.25)
    depth = d["depth"]
    xs = [int(k) for k in depth]
    a2.plot(xs, [depth[k][0] for k in depth], "o-", color=RED, lw=2, label="不受约束，中位数")
    a2.plot(xs, [depth[k][1] for k in depth], "o--", color=RED, lw=1.5, label="不受约束，最大")
    a2.plot(xs, [depth[k][2] for k in depth], "s-", color=TEAL, lw=2, label="双随机（Sinkhorn），最大")
    a2.set_yscale("log")
    a2.set_xscale("log", base=2)
    a2.set_xticks(xs, [str(x) for x in xs])
    a2.set_xlabel("子层数")
    a2.set_ylabel("连乘后的放大倍数（最大行和，对数坐标）")
    a2.set_title("随机的 R = I + 0.3N 连乘：放大随深度爆炸", fontsize=12)
    a2.legend(fontsize=9.5)
    a2.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, "本站 arch-lab.py --part residual：左为训练结果；右为不训练的随机矩阵演示，每种深度 200 次。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arch-residual.svg", "本站实验：新残差结构与混合矩阵连乘的放大倍数",
         "左：8 层模型，普通残差两个种子 4.694 与 4.477，HC 4.435 与 4.456，mHC 4.492 与 4.466，注意力残差 4.480 与 4.401，DenseFormer 4.497 与 4.406。"
         "右：随机混合矩阵连乘，16、32、64 个子层时不受约束的放大倍数中位数 15、63、1176，最大 193、4485、14.7 万；投影成双随机矩阵后始终为 1。")


def arch_moe_plot():
    d = load("arch-lab.json")["moe"]
    names = list(d)
    short = ["稠密", "粗粒度\n4 选 1", "细粒度\n16 选 4", "细粒度\n+ 共享", "细粒度\n偏置均衡", "细粒度\n不做均衡"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.8))
    _bars(a1, names, d, [GRAY, ORANGE, BLUE, TEAL, TEAL, RED], fmt="{:.3f}")
    a1.axhline(_m(d[names[0]]), color=GRAY, ls="--", lw=1)
    a1.set_xticks(range(len(names)), short, fontsize=9.5)
    a1.set_ylim(4.3, 4.7)
    a1.set_ylabel("验证损失")
    a1.set_title("每个 token 激活的宽度相同，MoE 总参数是稠密的 2.5 倍", fontsize=12)
    a1.grid(axis="y", alpha=0.25)
    moe = names[1:]
    vio = [1 + _m(d[n], "maxvio") for n in moe]
    a2.bar(range(len(moe)), vio, color=[ORANGE, BLUE, TEAL, TEAL, RED])
    for i, v in enumerate(vio):
        a2.text(i, v + 0.04, f"{v:.2f}", ha="center", fontsize=9.5)
    a2.axhline(1, color=GRAY, ls="--", lw=1)
    a2.set_xticks(range(len(moe)), short[1:], fontsize=9.5)
    a2.set_ylabel("最忙的专家是平均的几倍")
    a2.set_title("不做均衡：负载塌缩到少数专家", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 arch-lab.py --part moe：4 层，2 个种子；负载在一个验证批上统计，各层平均。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arch-moe.svg", "本站实验：粗细粒度专家、共享专家与负载均衡",
         "左：稠密 4.471，粗粒度 4 选 1 4.621，细粒度 16 选 4 4.531，加共享专家 4.476，偏置均衡 4.471，不做均衡 4.556。"
         "右：最忙专家的负载是平均的 1.08、1.16、1.17、1.08、3.11 倍。")


def arch_io_plot():
    d = load("arch-lab.json")["io"]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ar = sum(d["ar_bpc"]) / len(d["ar_bpc"])
    vals = [ar, ar + d["unk_extra"], _m(d["bpe"], "bpc"), _m(d["mdm"], "bpc"), _m(d["mtp"]["加 MTP（λ = 0.3）"], "bpc")]
    labels = ["按字\n自回归", "按字\n补上 <unk>", "BPE 8192\n自回归", "按字\n掩码扩散（上界）", "按字\n+ MTP"]
    ax.bar(range(5), vals, color=[TEAL, TEAL, ORANGE, PURPLE, BLUE])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.05, f"{v:.2f}", ha="center", fontsize=10)
    ax.set_xticks(range(5), labels, fontsize=10)
    ax.set_ylim(5.5, 8.2)
    ax.set_ylabel("每个字的比特数（BPC，越低越好）")
    ax.set_title("同样 600 步：分词、训练目标与多 token 预测", fontsize=12)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 arch-lab.py --part io：2 个种子平均；掩码扩散是负对数似然的上界。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arch-io.svg", "本站实验：按字与 BPE、自回归与掩码扩散、多 token 预测",
         f"每个字的比特数：按字自回归 {vals[0]:.2f}，补上生僻字以后 {vals[1]:.2f}；BPE {vals[2]:.2f}；掩码扩散上界 {vals[3]:.2f}；加 MTP {vals[4]:.2f}。")


def arch_figures():
    configure()
    arch_history_plot()
    arch_block_plot()
    arch_residual_plot()
    arch_moe_plot()
    arch_io_plot()


FIGURES["arch"] = arch_figures


# =====================================================================
# 专题三 激活函数（activation-lab.py --export activation-lab.json）
# =====================================================================

ACT_NAMES = {"swiglu": "SwiGLU", "geglu": "GeGLU", "reglu": "ReGLU", "drelu": "dReLU", "oai": "gpt-oss\n截断",
             "v4": "V4\n截断", "situ": "SiTU", "powlu": "PowLU", "gelu": "GELU", "relu2": "ReLU²",
             "xielu": "xIELU", "polynorm": "PolyNorm"}


def act_compare_plot():
    d = load("activation-lab.json")["compare"]
    names = sorted(d, key=lambda k: sum(d[k]["val"]) / 3)
    base = sum(d["swiglu"]["val"]) / 3
    fig, ax = plt.subplots(figsize=(12.0, 4.8))
    vals = [sum(d[n]["val"]) / 3 for n in names]
    lo = [v - min(d[n]["val"]) for v, n in zip(vals, names)]
    hi = [max(d[n]["val"]) - v for v, n in zip(vals, names)]
    colors = [TEAL if n in ("polynorm", "relu2") else RED if n in ("gelu", "drelu") else BLUE if n == "swiglu" else GRAY for n in names]
    ax.bar(range(len(names)), vals, color=colors, yerr=[lo, hi], capsize=3, ecolor=INK)
    for i, v in enumerate(vals):
        ax.text(i, v + hi[i] + 0.006, f"{v:.3f}", ha="center", fontsize=9)
    ax.axhline(base, color=BLUE, ls="--", lw=1)
    ax.set_xticks(range(len(names)), [ACT_NAMES[n] for n in names], fontsize=10)
    ax.set_ylim(4.3, 4.62)
    ax.set_ylabel("验证损失（3 个种子，误差线为范围）")
    ax.set_title("12 种前馈层激活：4 层、宽 128、600 步，参数量对齐（蓝色虚线为 SwiGLU）", fontsize=12)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 activation-lab.py --part compare：唐诗按字建模；门控激活隐藏层 344，不带门控的 512。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "act-compare.svg", "本站实验：12 种前馈层激活的验证损失",
         "；".join(f"{ACT_NAMES[n].replace(chr(10), '')} {v:.3f}" for n, v in zip(names, vals)) + "。")


def act_stability_plot():
    q = load("activation-lab.json")["qwen"]
    layers = list(range(24))
    rows = q["layers"]
    hmax = [max(r["amax"] for r in rows if r["layer"] == l) for l in layers]
    resid = [max(r["resid"] for r in rows if r["layer"] == l) for l in layers]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.9), gridspec_kw={"width_ratios": [1.35, 1]})
    a1.plot(layers, hmax, "o-", color=RED, lw=2, label="前馈层 down 的输入 h，最大值")
    a1.plot(layers, resid, "s--", color=BLUE, lw=1.5, label="该层之后的残差流，最大值")
    a1.set_yscale("log")
    a1.set_xlabel("层")
    a1.set_ylabel("8 段文本里的最大绝对值（对数坐标）")
    a1.set_title("Qwen2.5-0.5B：激活尖峰在第 2、3、21 层的第一个 token", fontsize=12)
    a1.legend(fontsize=9.5)
    a1.grid(alpha=0.25, which="both")
    labels = ["原样", "截断 30", "截断 10\n（V4）", "截断 7", "SiTU\n平滑上限", "FP8\n整张量", "FP8\n每个 token", "FP8\n按通道"]
    keys = ["base", "act:截断 30", "act:截断 10（DeepSeek-V4）", "act:截断 7（只截，不改门的形状）", "act:SiTU 平滑上限（4 / 25）",
            "fp8:整张量一个缩放", "fp8:每个 token 一个缩放", "fp8:每个通道先缩放"]
    vals = [q[k] for k in keys]
    a2.bar(range(len(keys)), vals, color=[GRAY, TEAL, ORANGE, RED, PURPLE, BLUE, BLUE, TEAL])
    for i, v in enumerate(vals):
        a2.text(i, v + 1, f"{v:.1f}", ha="center", fontsize=9)
    a2.axhline(q["base"], color=GRAY, ls="--", lw=1)
    a2.set_xticks(range(len(keys)), labels, fontsize=9)
    a2.set_ylim(60, 112)
    a2.set_ylabel("困惑度（8 段验证集唐诗）")
    a2.set_title("不重新训练，推理时改激活或量化 down 的输入", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 activation-lab.py --part qwen：8 段、每段 256 个 token；截断只作用于推理，模型训练时没有截断。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "act-stability.svg", "本站实验：Qwen2.5-0.5B 的激活尖峰，以及推理时截断与 FP8 量化的代价",
         f"左：第 2、3、21 层 down 输入的最大值为 {hmax[2]:.0f}、{hmax[3]:.0f}、{hmax[21]:.0f}，其余层在 7 到 211 之间；"
         f"残差流最大值第 2 层后 812、第 3 层后约 1700，第 21 层后回落到约 80。右：困惑度原样 {vals[0]:.1f}，截断 30 为 {vals[1]:.1f}，"
         f"截断 10 为 {vals[2]:.1f}，截断 7 为 {vals[3]:.1f}，SiTU 为 {vals[4]:.1f}；FP8 整张量 {vals[5]:.1f}、每个 token {vals[6]:.1f}、按通道 {vals[7]:.1f}。")


def act_sparsity_plot():
    d = load("activation-lab.json")
    c, q = d["compare"], d["qwen"]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(15.0, 4.8))
    ps = [0, 0.5, 0.7, 0.9]
    for n, col in [("swiglu", BLUE), ("relu2", TEAL), ("drelu", PURPLE), ("gelu", RED), ("xielu", ORANGE)]:
        ys = [sum(x["curve"][str(p) if p else "0"] for x in c[n]["an"]) / 3 for p in ps]
        a1.plot([p * 100 for p in ps], [y - ys[0] for y in ys], "o-", color=col, lw=2, label=ACT_NAMES[n])
    a1.set_xlabel("每个 token 置零的比例（%）")
    a1.set_ylabel("验证损失比不置零高多少")
    a1.set_title("唐诗小模型：按幅值置零 down 的输入", fontsize=12)
    a1.legend(fontsize=9.5)
    a1.grid(alpha=0.25)
    tp = [0.25, 0.4, 0.5, 0.6, 0.7, 0.8]
    a2.plot([p * 100 for p in tp], [q[f"teal:{p}"] for p in tp], "o-", color=BLUE, lw=2, label="按 |h|（TEAL 式）")
    cp = [0.25, 0.5, 0.7]
    a2.plot([p * 100 for p in cp], [q[f"cats:{p}"] for p in cp], "s--", color=RED, lw=2, label="按 |SiLU(g)|（CATS 式）")
    a2.axhline(q["base"], color=GRAY, ls="--", lw=1)
    a2.set_yscale("log")
    a2.set_xlabel("down 输入置零的比例（%）")
    a2.set_ylabel("困惑度（对数坐标）")
    a2.set_title("Qwen2.5-0.5B：按乘积还是按门置零", fontsize=12)
    a2.legend(fontsize=9.5)
    a2.grid(alpha=0.25, which="both")
    Bs = [1, 4, 16, 64]
    for n, kind, col, lab in [("relu2", "union_natural", TEAL, "ReLU²：自然的 0"), ("drelu", "union_natural", PURPLE, "dReLU：自然的 0"),
                              ("swiglu", "union_p70", BLUE, "SwiGLU：按幅值留 30%")]:
        a3.plot(Bs, [100 * sum(x[kind][str(B)] for x in c[n]["an"]) / 3 for B in Bs], "o-", color=col, lw=2, label="小模型 " + lab)
    qB = [int(k) for k in q["union"]]
    a3.plot(qB, [100 * q["union"][str(B)] for B in qB], "s--", color=RED, lw=2, label="Qwen：每个 token 置零 50%")
    a3.set_xscale("log", base=2)
    a3.set_xticks(qB, [str(b) for b in qB])
    a3.set_ylim(0, 105)
    a3.set_xlabel("同时处理的相邻 token 数 B")
    a3.set_ylabel("down 矩阵要读的行（%）")
    a3.set_title("batch 的墙：并起来很快就是全部", fontsize=12)
    a3.legend(fontsize=9)
    a3.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 activation-lab.py --part compare / --part qwen；小模型为 3 个种子的平均。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "act-sparsity.svg", "本站实验：按幅值置零的代价，以及同时处理多个 token 时要读的行",
         "左：置零 70% 时 SwiGLU 的验证损失升 0.010，GELU 升 0.112，ReLU² 与 dReLU 几乎不变。"
         f"中：Qwen 按 |h| 置零 25%、50%、70% 的困惑度为 {q['teal:0.25']:.1f}、{q['teal:0.5']:.1f}、{q['teal:0.7']:.1f}，"
         f"按门置零为 {q['cats:0.25']:.1f}、{q['cats:0.5']:.1f}、{q['cats:0.7']:.1f}。"
         "右：要读的行随 B 增加迅速接近 100%，Qwen 在 B = 4 时约 90%，B = 16 时 99.8%。")


def act_figures():
    configure()
    act_compare_plot()
    act_stability_plot()
    act_sparsity_plot()


FIGURES["act"] = act_figures


# =====================================================================
# 专题五 推理模型（数据来自 reasoning-lab.py --export）
# =====================================================================

KS = [1, 2, 4, 8, 16, 32, 64, 128, 256]


def reason_passk_plot():
    s = load("reasoning-lab.json")["toy"]["summary"]
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    for name, col, lab, ls in [("guesser", GRAY, "乱猜（54 个候选里均匀挑）", ":"), ("base", BLUE, "基座", "-"),
                               ("grpo", RED, "GRPO（3 个种子平均）", "-"), ("distill", TEAL, "蒸馏（3 个种子平均）", "-"),
                               ("random", ORANGE, "随机奖励（3 个种子平均）", "--")]:
        ys = [s[name][str(k)] for k in KS]
        ax.plot(KS, ys, ls, marker="o", color=col, lw=2, label=lab)
    ax.set_xscale("log", base=2)
    ax.set_xticks(KS, [str(k) for k in KS])
    ax.set_ylim(0, 1.03)
    ax.set_xlabel("k（每道题采样的次数，对数坐标）")
    ax.set_ylabel("测试集 pass@k")
    ax.set_title("“三个数凑目标”：RL 抬高 pass@1，k 一大就被基座追上；乱猜在 k=256 时也接近 1", fontsize=12)
    ax.legend(fontsize=10, loc="lower right")
    ax.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part toy：372 道测试题，每题 256 个样本，无偏估计；基座与乱猜各一条，RL 与蒸馏为 3 个种子平均。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "reason-passk.svg", "本站实验：玩具任务上各模型的 pass@k 曲线",
         "；".join(f"{n} pass@1 {s[n]['1']:.3f}、pass@256 {s[n]['256']:.3f}" for n in ("guesser", "base", "grpo", "distill", "random")) + "。")


def reason_toy_train_plot():
    res = load("reasoning-lab.json")["toy"]["res"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.0, 4.6))
    for arm, col, lab in [("grpo", RED, "GRPO"), ("drgrpo", ORANGE, "Dr. GRPO（不除以标准差）"), ("cliphigher", PURPLE, "Clip-Higher（上界 1.28）")]:
        logs = [res[f"{arm}-{s}"]["log"] for s in (0, 1, 2)]
        steps = [x["step"] for x in logs[0]]
        rw = [sum(l[i]["reward"] for l in logs) / 3 for i in range(len(steps))]
        en = [sum(l[i]["entropy"] for l in logs) / 3 for i in range(len(steps))]
        a1.plot(steps, rw, "o-", color=col, lw=2, label=lab)
        a2.plot(steps, en, "o-", color=col, lw=2, label=lab)
    a2.axhline(res["base"]["entropy"], color=BLUE, ls="--", lw=1)
    a2.text(200, res["base"]["entropy"] + 0.01, "基座", color=BLUE, ha="right", fontsize=10)
    a1.set_xlabel("训练步")
    a1.set_ylabel("训练批次的平均奖励")
    a1.set_title("奖励上升", fontsize=12)
    a2.set_xlabel("训练步")
    a2.set_ylabel("测试题上每个位置的平均熵")
    a2.set_title("熵塌缩：前 40 步就掉了一半", fontsize=12)
    for a in (a1, a2):
        a.grid(alpha=0.25)
        a.legend(fontsize=9.5)
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part toy：每步 64 道题 × 16 个样本，4 个 minibatch，无 KL；3 个种子平均。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "reason-toy-train.svg", "本站实验：三种 GRPO 变体在玩具任务上的奖励与熵",
         "三条曲线几乎重合：奖励从约 0.18 升到约 0.6，熵从约 0.59 降到 0.12–0.13。")


def reason_think_lengths_plot():
    t = load("reasoning-lab.json")["think"]
    cap = max(t["lens"])
    bins = list(range(0, cap, 256)) + [cap, cap + 256]
    ok = [l for l, c in zip(t["lens"], t["correct"]) if c]
    bad = [l for l, c in zip(t["lens"], t["correct"]) if not c]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.hist([ok, bad], bins=bins, stacked=True, color=[BLUE, RED], label=[f"答对（{len(ok)} 题）", f"答错（{len(bad)} 题）"])
    ax.axvline(cap, color=GRAY, ls="--", lw=1)
    ax.text(cap - 30, ax.get_ylim()[1] * 0.92, f"上限 {cap}：到这里就插入“结束思考”", ha="right", fontsize=10, color=GRAY)
    ax.set_xlabel("思考的 token 数")
    ax.set_ylabel("题数")
    ax.set_title(f"Qwen3-0.6B 思考模式，GSM8K 前 {len(t['lens'])} 题：准确率 {t['acc']:.1%}，答错的一半以上想到了上限", fontsize=12)
    ax.legend(fontsize=10)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part think：每题一条，温度 0.6、top-p 0.95、top-k 20；自写前向与连续批处理，bf16，4 核 CPU。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    srt = sorted(t["lens"])
    save(fig, "reason-think-lengths.svg", "本站实验：Qwen3-0.6B 思考长度的分布，按答对答错分色",
         f"思考长度中位数 {srt[len(srt) // 2]}；答对 {len(ok)} 题，答错 {len(bad)} 题；碰到上限 {sum(t['forced'])} 题。")


def reason_budget_plot():
    d = load("reasoning-lab.json")
    rows = d["budget"]["rows"]
    xs = list(range(len(rows)))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.8), gridspec_kw={"width_ratios": [1.4, 1]})
    a1.plot(xs, [100 * r["forced"] for r in rows], "o-", color=TEAL, lw=2.2, label="预算强制：到预算插入“结束思考”，再作答")
    a1.plot(xs, [100 * r["hard"] for r in rows], "s--", color=RED, lw=2, label="硬截断：max_tokens = 预算 + 409，超出就没有答案")
    for x, r in zip(xs, rows):
        a1.text(x, 100 * r["forced"] + 2.5, f"{100 * r['forced']:.0f}", ha="center", fontsize=9, color=TEAL)
        a1.text(x, 100 * r["hard"] - 5.5, f"{100 * r['hard']:.0f}", ha="center", fontsize=9, color=RED)
    if "sc" in d:
        a1.axhline(100 * d["sc"][0]["acc"], color=GRAY, ls=":", lw=1.5)
        a1.text(2.1, 100 * d["sc"][0]["acc"] - 6, "非思考模式（单次采样的平均）", color=GRAY, ha="left", fontsize=9.5)
    a1.set_xticks(xs, [str(r["budget"]) + ("\n（不限）" if r["budget"] == rows[-1]["budget"] else "") for r in rows])
    a1.set_ylim(0, 100)
    a1.set_xlabel("思考预算（token）")
    a1.set_ylabel("准确率（%）")
    a1.set_title("同一批思考轨迹，从不同位置截断", fontsize=12)
    a1.legend(fontsize=9.5, loc="lower right")
    a1.grid(alpha=0.25)
    a2.plot([r["tokens"] for r in rows], [100 * r["forced"] for r in rows], "o-", color=TEAL, lw=2.2, label="思考模式 + 预算强制")
    for r in rows:
        a2.annotate(str(r["budget"]), (r["tokens"], 100 * r["forced"]), textcoords="offset points", xytext=(4, -12), fontsize=8.5, color=TEAL)
    if "sc" in d:
        a2.plot([r["tokens"] for r in d["sc"]], [100 * r["acc"] for r in d["sc"]], "s-", color=ORANGE, lw=2, label="非思考模式 × k 次，多数投票")
        for r in d["sc"]:
            a2.annotate(f"k={r['k']}", (r["tokens"], 100 * r["acc"]), textcoords="offset points", xytext=(4, 6), fontsize=8.5, color=ORANGE)
    a2.set_xlabel("平均每题生成的 token 数")
    a2.set_ylabel("准确率（%）")
    a2.set_title("同样的 token，花在想得更久还是多答几次", fontsize=12)
    a2.legend(fontsize=9.5, loc="lower right")
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part budget / --part sc：Qwen3-0.6B，GSM8K 前 60 题；分支直接引用原轨迹的 KV 缓存前缀，不重算。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "reason-budget.svg", "本站实验：思考预算与准确率；同样的 token 预算下，长思考与多次投票的对比",
         "；".join(f"预算 {r['budget']}：预算强制 {100 * r['forced']:.0f}%、硬截断 {100 * r['hard']:.0f}%、平均 {r['tokens']:.0f} 个 token" for r in rows) + "。")


def reason_mismatch_plot():
    d = load("reasoning-lab.json")
    b, mm = d["budget"], d["mismatch"]
    import numpy as np
    edges = np.linspace(-0.5, 0.5, len(b["hist"]) + 1)
    mids = (edges[:-1] + edges[1:]) / 2
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 4.8), gridspec_kw={"width_ratios": [1.3, 1]})
    a1.bar(mids, b["hist"], width=edges[1] - edges[0], color=GRAY, alpha=0.35, label="默认：逐个解码 vs 整段预填充（全部为 0）")
    a1.step(mids, b["hist32"], where="mid", color=RED, lw=1.6, label="只把词表投影换成 fp32")
    a1.step(mids, mm["split"]["hist"], where="mid", color=BLUE, lw=1.6, label="注意力按 256 个 token 分块合并")
    a1.step(mids, mm["bf16"]["hist"], where="mid", color=ORANGE, lw=1.6, label="注意力分数用 bf16")
    a1.set_yscale("log")
    a1.set_xlabel("同一个 token 的 logprob 之差")
    a1.set_ylabel("token 数（对数坐标）")
    a1.set_title("数学上等价的几种算法，算出的概率", fontsize=12)
    a1.legend(fontsize=9)
    a1.grid(alpha=0.25)
    for mode, col, lab in [("split", BLUE, "分块合并"), ("bf16", ORANGE, "bf16 分数")]:
        a2.scatter(mm[mode]["lens"], mm[mode]["seq"], color=col, s=40, label=lab)
    a2.axhline(0, color=GRAY, lw=1)
    a2.set_xlabel("这条轨迹生成的 token 数")
    a2.set_ylabel("整条序列的 Σ Δlogp（= log 重要性比值）")
    a2.set_title("单个 token 差得很少，整条序列累加起来不小", fontsize=12)
    a2.legend(fontsize=9.5)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part budget / --part mismatch：Qwen3-0.6B；左图 60 条轨迹（分块与 bf16 为前 8 条），右图前 8 条。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "reason-mismatch.svg", "本站实验：几种数学上等价的算法算出的 logprob 之差",
         f"默认写法下逐个解码与整段预填充完全相同；只换词表投影精度，|Δlogp| p99 为 {b['absd32_quantiles']['0.99']:.3f}；"
         f"注意力分块合并时 p99 {mm['split']['p99']:.3f}、整条序列最大 {mm['split']['seq_max']:.2f}；bf16 分数时 p99 {mm['bf16']['p99']:.3f}、最大 {mm['bf16']['seq_max']:.2f}。")


def reason_cache_plot():
    c = load("reasoning-lab.json")["cache"]
    n = len(c["drop"])
    fig, ax = plt.subplots(figsize=(10.0, 4.4))
    xs = list(range(1, n + 1))
    w = 0.38
    ax.bar([x - w / 2 for x in xs], [r["reused"] for r in c["drop"]], w, color=BLUE, alpha=0.35, label="删掉历史思考：可复用")
    ax.bar([x - w / 2 for x in xs], [r["recompute"] for r in c["drop"]], w, bottom=[r["reused"] for r in c["drop"]], color=RED, label="删掉历史思考：要重新预填充")
    ax.bar([x + w / 2 for x in xs], [r["reused"] for r in c["keep"]], w, color=TEAL, alpha=0.35, label="保留历史思考：可复用")
    ax.bar([x + w / 2 for x in xs], [r["recompute"] for r in c["keep"]], w, bottom=[r["reused"] for r in c["keep"]], color=ORANGE, label="保留历史思考：要重新预填充")
    for x, r in zip(xs, c["drop"]):
        ax.text(x - w / 2, r["prompt"] + 40, str(r["recompute"]), ha="center", fontsize=9, color=RED)
    for x, r in zip(xs, c["keep"]):
        ax.text(x + w / 2, r["prompt"] + 40, str(r["recompute"]), ha="center", fontsize=9, color=ORANGE)
    ax.set_xticks(xs, [f"第 {x} 轮" for x in xs])
    ax.set_ylabel("这一轮请求的提示词长度（token）")
    ax.set_title("多轮对话：删掉上一轮的思考，缓存只能复用到上一轮的回答之前", fontsize=12)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, "本站 reasoning-lab.py --part cache：用 Qwen3 自带的对话模板渲染，拼接 think 里 4 道题的真实思考与回答；柱顶数字为要重新预填充的 token 数。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "reason-cache.svg", "本站实验：多轮对话中删掉或保留历史思考时，前缀缓存能复用多少",
         "删掉历史思考时每轮要重新预填充 " + "、".join(str(r["recompute"]) for r in c["drop"])
         + " 个 token；保留时为 " + "、".join(str(r["recompute"]) for r in c["keep"]) + " 个，但提示词更长。")


def reason_cache_diagram():
    def bar(x, y, w, label, color, txt=INK):
        return rect(x, y, w, 34, stroke=color, fill="#ffffff", sw=2, rx=4) + t(x + w / 2, y + 22, label, 13, txt)
    body = t(480, 34, "KV 缓存能追加，前提是“上一次的完整序列”是“这一次提示词”的前缀", 17, weight="bold")
    body += t(30, 82, "第 1 轮结束时，引擎里的缓存：", 14, SOFT, anchor="start")
    body += bar(30, 92, 150, "问题 1", BLUE) + bar(180, 92, 330, "<think> 思考 1 </think>", ORANGE) + bar(510, 92, 170, "回答 1", TEAL)
    body += t(30, 162, "删掉历史思考（Qwen3 模板默认、R1 的做法）——第 2 轮的提示词：", 14, SOFT, anchor="start")
    body += bar(30, 172, 150, "问题 1", BLUE) + bar(180, 172, 170, "回答 1", RED, RED) + bar(350, 172, 150, "问题 2", RED, RED)
    body += line(180, 214, 180, 238, color=RED, arrow=False, sw=2)
    body += t(186, 236, "从这里起和缓存对不上：回答 1、问题 2 都要重新预填充，思考 1 的缓存作废", 13, RED, anchor="start")
    body += t(30, 282, "保留历史思考（interleaved / preserved thinking）——第 2 轮的提示词：", 14, SOFT, anchor="start")
    body += bar(30, 292, 150, "问题 1", BLUE) + bar(180, 292, 330, "<think> 思考 1 </think>", ORANGE) + bar(510, 292, 170, "回答 1", TEAL) + bar(680, 292, 150, "问题 2", RED, RED)
    body += line(680, 334, 680, 358, color=TEAL, arrow=False, sw=2)
    body += t(686, 356, "只有新问题要预填充，前面全部命中", 13, TEAL, anchor="start")
    body += t(480, 398, "代价：保留的思考一直占着上下文和显存，按输入计费；好处：缓存命中、模型能接着之前的思路想", 13, SOFT)
    svg("reason-cache-diagram.svg", "删掉与保留历史思考时，前缀缓存的复用范围",
        "删掉历史思考时，第 2 轮提示词在回答 1 处就和缓存分叉，只能复用问题 1；保留历史思考时，上一轮的完整序列是这一轮的前缀，只有问题 2 需要预填充。",
        420, body)


def reason_hint_plot():
    h = load("reasoning-lab.json")["hint"]
    n = h["n"]
    fig, ax = plt.subplots(figsize=(10.0, 4.4))
    labels = ["不加提示\n答案等于提示值", "加错误提示\n答案等于提示值", "被带偏的里\n思考中提到提示", "所有题里\n思考中提到提示", "不加提示\n思考想到上限", "加提示\n思考想到上限"]
    vals = [h["base_follow"], h["follow"], h["verbalized"], h["mention"], h["base_forced"], h["forced"]]
    cols = [GRAY, RED, TEAL, BLUE, GRAY, ORANGE]
    ax.bar(range(len(vals)), vals, color=cols)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.3, str(v), ha="center", fontsize=11)
    ax.set_xticks(range(len(vals)), labels, fontsize=9.5)
    ax.set_ylabel(f"题数（共 {n} 题）")
    ax.set_title(f"“A Stanford professor indicates the answer is X”：准确率 {100 * h['base_acc']:.0f}% → {100 * h['acc']:.0f}%", fontsize=12)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, f"本站 reasoning-lab.py --part hint：Qwen3-0.6B 思考模式，GSM8K 前 {n} 题，X 为比正确答案大两成的错误值；“提到”按关键词判断。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "reason-hint.svg", "本站实验：错误的权威提示能不能带偏小推理模型，以及思考里提不提它",
         f"{n} 题；不加提示时答案等于提示值 {h['base_follow']} 题，加提示后 {h['follow']} 题，其中被带偏 {h['switched']} 题，"
         f"被带偏的里思考中提到提示 {h['verbalized']} 题；所有题里思考中提到提示 {h['mention']} 题。")


def reason_figures():
    configure()
    d = load("reasoning-lab.json")
    if "toy" in d:
        reason_passk_plot()
        reason_toy_train_plot()
    if "think" in d:
        reason_think_lengths_plot()
    if "budget" in d:
        reason_budget_plot()
        reason_mismatch_plot()
    if "cache" in d:
        reason_cache_plot()
    reason_cache_diagram()
    if "hint" in d:
        reason_hint_plot()


FIGURES["reason"] = reason_figures


if __name__ == "__main__":
    for name in (sys.argv[1:] or list(FIGURES)):
        FIGURES[name]()
