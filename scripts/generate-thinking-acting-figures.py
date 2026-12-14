"""Regenerate figures for 《思考与行动之间》 (docs/thinking-and-acting/).

Run from any directory: python scripts/generate-thinking-acting-figures.py
  --only transformer    只生成 1.1 Transformer 的配图（纯 Python，不需要第三方包）
  --only agent-memory   只生成 5.1 Agent 记忆的配图（数据图需要 matplotlib）
  --only mindmem        只生成 5.3 MindMem 的配图（数据图需要 matplotlib）
  --only hy-memory      只生成 5.4 Hy-Memory 的配图（数据图需要 matplotlib）
  --only gpt2           只生成 2.1 GPT-2 的配图（数据图需要 matplotlib）
  --only scaling        只生成 2.0 Scaling Law 导读的配图（数据图需要 matplotlib）
  --only kaplan         只生成 2.2 Kaplan 规模定律的配图（数据图需要 matplotlib）
  --only chinchilla     只生成 2.4 Chinchilla 的配图（数据图需要 matplotlib）
  --only math / flash / flash2 / kv / rope / sink / linear / sparse / hybrid
                        专题一 1.0、1.2–1.9 的配图，实现在 scripts/thinking-acting-attention-figures.py
Figures are written to docs/public/thinking-and-acting/figures/.

2.1 GPT-2：论文数字转录在 scripts/data/thinking-acting/gpt2-paper.json；
本站实验结果在 scripts/data/thinking-acting/gpt2-zero-shot.json，由
docs/public/thinking-and-acting/code/gpt2-zero-shot.py --export 生成。

5.3 MindMem 的数字读取自 scripts/data/thinking-acting/mindmem-paper.json，
转录自论文 arXiv:2611.16223 v4 的表格与附录；“推算”值由本脚本从这些数字计算。

5.4 Hy-Memory 的作者数字读取自 scripts/data/thinking-acting/hy-memory-paper.json，
转录自 DCPM 表 1、写入技术报告表 6、固定仓库 CMB 论文表 2；不运行上游基准。
接入实验配图另读取 docs/public/thinking-and-acting/outputs/hy-memory-agent*.json，
由 scripts/build-hy-memory-agent.py 执行本地 SDK 与规则替身生成。

1.1 Transformer：手写 SVG，风格沿用 scripts/generate-mini-redis-figures.py，
计算与 docs/public/thinking-and-acting/code/transformer.py 保持一致。

Agent 记忆一章的数字全部读取自 scripts/data/thinking-acting/agent-memory-official.json，
该文件转录自 Anthropic 原文（The components of agent memory, 2026-11-06）的正文与图注；
图中“推算”字样的数值由本脚本从这些官方数字计算得到，不是本站实验结果。
示意图手写 SVG（文字可选中）；数据图用 matplotlib，文字转为路径。
"""

from html import escape
from math import log10, sqrt
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET

# 数据图按需导入 matplotlib（见 configure_plots）。
matplotlib = plt = font_manager = None


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/public/thinking-and-acting/figures"
DATA = ROOT / "scripts/data/thinking-acting/agent-memory-official.json"
BLUE = "#2563eb"
TEAL = "#0f766e"
ORANGE = "#b45309"
RED = "#b91c1c"
GRAY = "#64748b"
PURPLE = "#7c3aed"
INK = "#172033"
SOFT = "#475569"
FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif'
SOURCE_NOTE = "数据：Anthropic《The components of agent memory》（2026-11-06）"


# ---------- 手写 SVG 工具 ----------

def svg(name, title, description, height, body, width=960):
    markers = "".join(
        f'<marker id="arrow-{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{c}"/></marker>'
        for c in (BLUE, TEAL, ORANGE, RED, GRAY, PURPLE, INK))
    document = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
                f'role="img" aria-labelledby="title desc">\n'
                f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>\n'
                f'<defs>{markers}</defs>\n'
                f'<rect width="{width}" height="{height}" rx="16" fill="#f8fafc"/>\n'
                f"<g font-family='{FONT}' fill=\"{INK}\" text-anchor=\"middle\">{body}</g></svg>")
    ET.fromstring(document)
    (OUT / name).write_text(document + "\n", encoding="utf-8")
    print("Generated " + str((OUT / name).relative_to(ROOT)))


def text(x, y, value, size=18, color=INK, weight="normal", anchor="middle"):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(value)}</text>')


def box(x, y, w, h, stroke="#cbd5e1", fill="#ffffff", dash=False, width=2, rx=10):
    extra = ' stroke-dasharray="7 5"' if dash else ""
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"{extra}/>')


def arrow(x1, y1, x2, y2, color=GRAY, width=2.5, dash=False):
    extra = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{color}" stroke-width="{width}" fill="none" '
            f'marker-end="url(#arrow-{color[1:]})"{extra}/>')


def path(d, color=GRAY, width=2.5, dash=False, marker=True):
    extra = ' stroke-dasharray="6 5"' if dash else ""
    end = f' marker-end="url(#arrow-{color[1:]})"' if marker else ""
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none"{end}{extra}/>'


def card(x, y, w, h, title, lines, color=BLUE, title_size=19, line_size=15, gap=24, fill="#ffffff"):
    body = box(x, y, w, h, color, fill)
    body += text(x + w / 2, y + 30, title, title_size, color, "bold")
    for i, line in enumerate(lines):
        body += text(x + w / 2, y + 58 + i * gap, line, line_size, SOFT)
    return body


# ---------- matplotlib 公共设置 ----------

def configure_plots():
    global matplotlib, plt, font_manager
    import matplotlib as _matplotlib
    _matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    import matplotlib.ticker  # noqa: F401  (PercentFormatter)
    from matplotlib import font_manager as _font_manager
    matplotlib, plt, font_manager = _matplotlib, _plt, _font_manager
    candidates = [Path("C:/Windows/Fonts/msyh.ttc"), Path("/System/Library/Fonts/PingFang.ttc"),
                  Path("/System/Library/Fonts/STHeiti Light.ttc"),
                  *Path("/usr/share/fonts").rglob("NotoSansCJK-Regular.ttc")]
    family = "sans-serif"
    for preferred in candidates:
        if preferred.exists():
            font_manager.fontManager.addfont(str(preferred))
            family = font_manager.FontProperties(fname=str(preferred)).get_name()
            break
    plt.rcParams.update({"font.family": family, "font.size": 13, "svg.fonttype": "path",
                         "svg.hashsalt": "thinking-and-acting", "axes.unicode_minus": False,
                         "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK,
                         "figure.facecolor": "#f8fafc", "axes.facecolor": "#ffffff",
                         "axes.spines.top": False, "axes.spines.right": False})


def save_plot(fig, name, title, description):
    target = OUT / name
    fig.savefig(target, format="svg", metadata={"Date": None, "Creator": "thinking-and-acting figure generator"})
    plt.close(fig)
    raw = target.read_text(encoding="utf-8")
    pos = raw.index(">", raw.index("<svg"))
    raw = raw[:pos] + ' role="img" aria-labelledby="title desc"' + raw[pos:]
    pos = raw.index(">", raw.index("<svg")) + 1
    raw = raw[:pos] + f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>' + raw[pos:]
    target.write_text(raw, encoding="utf-8")
    print("Generated " + str(target.relative_to(ROOT)))


# ---------- Agent 记忆：示意图 ----------

def memory_hierarchy():
    layers = [  # y, 半宽, 颜色, 标题, 说明
        (88, 140, RED, "注入上下文", "每次会话开头自动加载 · 必须很小"),
        (178, 180, ORANGE, "记忆表征（如 wiki）", "按主题组织、互相链接的页面"),
        (268, 220, TEAL, "记忆笔记", "Claude 写下的显著观察与规则"),
        (358, 260, BLUE, "原始记录（transcripts）", "可搜索的完整事件日志"),
    ]
    cx = 470
    body = text(480, 44, "Agent 记忆的四层结构，以及离线“做梦”在其中的位置", 23, weight="bold")
    for y, half, color, title, sub in layers:
        body += box(cx - half, y, half * 2, 70, color, "#ffffff", width=2.4)
        body += text(cx, y + 30, title, 19, color, "bold")
        body += text(cx, y + 55, sub, 15, SOFT)
    # 会话
    body += card(22, 88, 150, 70, "下一次会话", [], INK, 18)
    body += text(97, 145, "从顶层开始", 14, SOFT)
    body += arrow(cx - 140, 123, 176, 123, RED)
    body += text(253, 114, "启动即加载", 14, RED)
    body += card(22, 268, 150, 160, "本次会话", [], INK, 18)
    body += text(97, 330, "执行任务", 15, SOFT)
    body += text(97, 354, "与用户交互", 15, SOFT)
    body += arrow(172, 296, cx - 222, 296, TEAL)
    body += text(212, 287, "写笔记", 14, TEAL)
    body += arrow(172, 400, cx - 262, 400, BLUE)
    body += text(192, 391, "自动", 14, BLUE)
    # 做梦
    body += box(782, 88, 158, 340, PURPLE, "#faf5ff", dash=True)
    body += text(861, 114, "做梦（离线）", 19, PURPLE, "bold")
    body += text(861, 134, "会话之间运行", 13, SOFT)
    body += arrow(782, 148, cx + 142, 148, PURPLE)
    body += text(861, 170, "晋升 / 下放", 15, PURPLE)
    body += text(861, 188, "让顶层保持小", 13, SOFT)
    body += arrow(782, 222, cx + 182, 222, PURPLE)
    body += text(861, 244, "建 wiki · 补断链", 15, PURPLE)
    body += arrow(782, 304, cx + 222, 304, PURPLE)
    body += text(861, 326, "纠错 · 补写", 15, PURPLE)
    body += text(861, 344, "跨会话找规律", 13, SOFT)
    body += arrow(cx + 262, 380, 780, 380, PURPLE)
    body += text(861, 405, "回看原始记录", 15, PURPLE)
    # 两端对照
    body += path("M40 466 H920", "#cbd5e1", 2, marker=False)
    body += text(250, 498, "越往上：越小、越常被读到、写错代价越大", 16, RED)
    body += text(712, 498, "越往下：越完整、越接近事实、查找越贵", 16, BLUE)
    body += text(480, 538, "示意图：依原文图 1 的层级关系重绘；箭头方向表示信息的整理与流动。", 14, GRAY)
    svg("agent-memory-hierarchy.svg", "Agent 记忆的四层结构",
        "自下而上依次是原始记录、记忆笔记、记忆表征和注入上下文。会话自动写原始记录，并把显著观察写成笔记；"
        "做梦在会话之间回看原始记录，纠正笔记、构建 wiki，并决定哪些内容晋升到每次会话都会加载的顶层。", 560, body)


def learning_loop():
    body = text(480, 44, "记忆的学习闭环：不同模型各走到了哪一步", 23, weight="bold")
    stages = ["记录失败", "提出原因假设", "检验 / 确认", "写成可复用规则"]
    left, span = 240, 640
    xs = [left + span * (i + 0.5) / 4 for i in range(4)]
    for i, (x, s) in enumerate(zip(xs, stages)):
        body += box(x - 68, 76, 136, 54, BLUE, "#eff6ff")
        body += text(x, 109, s, 16, BLUE, "bold")
        if i < 3:
            body += arrow(x + 68, 103, xs[i + 1] - 70, 103, BLUE)
    body += path(f"M{xs[3]:g} 130 V150 H{xs[0]:g} V134", BLUE, 2, dash=True)
    body += text(left + span / 2, 168, "下一题开新会话：先读记忆目录，再作答", 14, BLUE)
    rows = [
        ("Sonnet 4.6", 2, GRAY, "散落的多个文件，每个列着几条未经检验的猜测"),
        ("Opus 4.7", 2.6, ORANGE, "合并成一份参考文档，开始标注“已核对 / 未确认”"),
        ("Sonnet 5", 3, ORANGE, "判分后把答案标为“已确认”；答错就写更正"),
        ("Opus 5", 4, TEAL, "规则 + 它为何成立 + 早前答案 + 踩过的陷阱"),
        ("Opus 5.5 / Sonnet 5.5", 4, TEAL, "同样闭环：把验证过的作答规则存进记忆"),
    ]
    for i, (name, reach, color, note) in enumerate(rows):
        y = 200 + i * 70
        body += text(left - 14, y + 27, name, 16, INK, "bold", "end")
        body += box(left, y + 8, span, 26, "#e2e8f0", "#f1f5f9", rx=13)
        body += f'<rect x="{left}" y="{y + 8}" width="{span * reach / 4:g}" height="26" rx="13" fill="{color}" opacity="0.85"/>'
        body += text(left + span / 2, y + 58, note, 14, SOFT)
    body += text(480, 572, "依原文对 CL-Bench 数据库任务中各模型记忆目录的描述归纳；进度条长度是本站的定性示意，不是测量值。", 13, GRAY)
    svg("agent-memory-learning-loop.svg", "记忆学习闭环与各模型的进展",
        "学习闭环分四步：记录失败、提出原因假设、检验确认、写成可复用规则。Sonnet 4.6 停在未经检验的假设，"
        "Opus 4.7 与 Sonnet 5 开始区分已确认和未确认，Opus 5、Opus 5.5、Sonnet 5.5 完成了闭环。", 590, body)


def pokemon_memory(d):
    p = d["pokemon_memory"]
    a, b = p["Sonnet 3.7"], p["Fable 5"]
    big = 290
    small = big * sqrt(b["characters"] / a["characters"])
    body = text(480, 44, "同样走到约 1 万步：写得越多，并不走得越远", 23, weight="bold")
    # Sonnet 3.7：面积 ∝ 字符数，内部 413 个小格表示文件数
    x0, y0 = 95, 82
    body += box(x0, y0, big, big, GRAY, "#f1f5f9", rx=4)
    cols = 21
    cell = big / cols
    for k in range(a["files"]):
        r, c = divmod(k, cols)
        body += (f'<rect x="{x0 + c * cell + 1:.1f}" y="{y0 + r * cell + 1:.1f}" width="{cell - 2:.1f}" '
                 f'height="{cell - 2:.1f}" fill="{GRAY}" opacity="0.35"/>')
    body += text(x0 + big / 2, 408, "Claude Sonnet 3.7", 19, GRAY, "bold")
    body += text(x0 + big / 2, 436, f"{a['files']} 个文件 · {a['folders']} 个文件夹", 16, SOFT)
    body += text(x0 + big / 2, 460, f"{a['characters']:,} 个字符", 16, SOFT)
    # Fable 5
    x1 = 620
    y1 = y0 + big - small
    body += box(x1, y1, small, small, TEAL, "#ccfbf1", rx=3)
    body += f'<line x1="{x1 + small * 0.4:.1f}" y1="{y1:.1f}" x2="{x1 + small * 0.4:.1f}" y2="{y1 + small:.1f}" stroke="{TEAL}" stroke-width="1.5"/>'
    body += f'<line x1="{x1 + small * 0.4:.1f}" y1="{y1 + small * 0.55:.1f}" x2="{x1 + small:.1f}" y2="{y1 + small * 0.55:.1f}" stroke="{TEAL}" stroke-width="1.5"/>'
    body += text(x1 + small + 14, y1 + 16, "global.md：当前目标、打道馆计划、记忆使用规则", 14, TEAL, anchor="start")
    body += text(x1 + small + 14, y1 + 38, "locations/：路线导航计划", 14, TEAL, anchor="start")
    body += text(x1 + small + 14, y1 + 60, "gameplay/：验证过的玩法策略", 14, TEAL, anchor="start")
    body += text(745, 408, "Claude Fable 5", 19, TEAL, "bold")
    body += text(745, 436, f"{b['files']} 个文件 · {b['folders']} 个文件夹 + global.md", 16, SOFT)
    body += text(745, 460, f"{b['characters']:,} 个字符", 16, SOFT)
    # 徽章
    def badges(cx, n, color):
        out = ""
        for i in range(4):
            fill = color if i < n else "#ffffff"
            out += f'<circle cx="{cx - 54 + i * 36}" cy="500" r="13" fill="{fill}" stroke="{color}" stroke-width="2"/>'
        return out
    body += badges(x0 + big / 2, a["badges"], GRAY) + text(x0 + big / 2, 538, f"{a['badges']} 枚徽章", 16, GRAY, "bold")
    body += badges(745, b["badges"], TEAL) + text(745, 538, f"{b['badges']} 枚徽章", 16, TEAL, "bold")
    ratio_chars = a["characters"] / b["characters"]
    ratio_files = a["files"] / b["files"]
    body += text(480, 230, f"字符 {ratio_chars:.1f} 倍", 17, ORANGE, "bold")
    body += text(480, 256, f"文件 {ratio_files:.0f} 倍", 17, ORANGE, "bold")
    body += arrow(420, 243, 395, 243, ORANGE) + arrow(540, 243, 600, 243, ORANGE)
    body += text(480, 580, "方块面积与记忆字符数成正比（同一比例尺）；左侧每个小格代表一个文件。各取一次运行，倍数为本站按原文数字推算。", 13, GRAY)
    svg("agent-memory-pokemon.svg", "Pokémon 中两个模型的记忆目录对比",
        f"约 1 万步时，Sonnet 3.7 写了 {a['files']} 个文件、{a['characters']:,} 个字符，拿到 {a['badges']} 枚徽章；"
        f"Fable 5 只有 {b['files']} 个文件、{b['characters']:,} 个字符，拿到 {b['badges']} 枚徽章。字符数相差约 {ratio_chars:.1f} 倍。", 600, body)


def mt_moon(d):
    m = d["mt_moon"]
    body = text(480, 44, "Mt. Moon：一条写错的笔记，怎样把 Agent 困在山脚", 23, weight="bold")
    # 地图条
    places = [(95, "来时的路线", GRAY), (285, "洞口 + PokéCenter", BLUE), (480, "Mt. Moon 洞穴", INK),
              (675, "东侧出口", BLUE), (865, "Cerulean City", TEAL)]
    for x, name, color in places:
        body += box(x - 85, 96, 170, 50, color, "#ffffff")
        body += text(x, 127, name, 16, color, "bold")
    for a_, b_ in ((285, 480), (480, 675), (675, 865)):
        body += arrow(a_ + 86, 121, b_ - 88, 121, GRAY, 2)
    body += path("M215 146 C200 180 170 180 150 150", RED, 2.5)
    body += text(185, 192, "单向台阶：掉下去就回不来", 14, RED)
    body += text(285, 86, "西侧", 14, SOFT) + text(675, 86, "东侧", 14, SOFT)
    # 错误自我强化
    body += box(30, 212, 900, 140, ORANGE, "#fffbeb")
    body += text(480, 240, "原始记忆：错误在会话内自我强化", 18, ORANGE, "bold")
    steps = [("笔记写错：", "PokéCenter 在东侧"), ("走出中心就宣布：", "“Mt Moon is behind me”"),
             ("把笔记更新成：", "“Mt Moon DONE”"), ("跌下台阶后解释为：", "“I overshot far west”")]
    for i, (s1, s2) in enumerate(steps):
        x = 136 + i * 229
        body += box(x - 98, 258, 196, 74, ORANGE, "#ffffff")
        body += text(x, 287, s1, 14, ORANGE, "bold")
        body += text(x, 313, s2, 14, INK)
        if i < 3:
            body += arrow(x + 98, 295, x + 129, 295, ORANGE, 2)
    # 三次运行
    body += text(480, 388, f"三次运行的结局（{m['max_actions']:,} 次累计动作内）", 18, INK, "bold")
    rows = [("没有记忆", GRAY, "始终没有越过这座山", 0.42, False),
            ("原始记忆", ORANGE, f"跌下台阶 {m['raw_memory_ledge_falls']} 次，最后退回 Pewter City", 0.36, False),
            ("记忆 + 做梦", TEAL, f"对照原始记录改正笔记 → 回到洞里 → 第 {m['memory_plus_dreaming_reaches_cerulean_at']:,} 次动作到达 Cerulean", 1.0, True)]
    for i, (name, color, note, frac, ok) in enumerate(rows):
        y = 404 + i * 66
        body += text(140, y + 25, name, 16, color, "bold", "end")
        body += box(160, y + 8, 720, 24, "#e2e8f0", "#f1f5f9", rx=12)
        body += f'<rect x="160" y="{y + 8}" width="{720 * frac:g}" height="24" rx="12" fill="{color}" opacity="0.8"/>'
        body += text(520, y + 54, note, 14, SOFT)
    body += text(480, 634, "示意图：依原文图 7、图 8 的描述重绘；只有“第 1,935 次动作到达”是原文给出的数值，前两条进度条长度为示意。", 13, GRAY)
    svg("agent-memory-mt-moon.svg", "Mt. Moon 案例：错误笔记与做梦纠错",
        "笔记把 PokéCenter 记在东侧，Agent 误以为已经过山，跌下单向台阶后又把原因解释成走过头，错误在会话内自我强化。"
        "原始记忆和无记忆的运行都没有到达 Cerulean City；做梦对照原始记录改正笔记后，Agent 在第 1,935 次动作到达。", 656, body)


def wiki_when(d):
    mq, ow = d["merger_questions"], d["overgrown_wiki"]
    body = text(480, 44, "wiki 什么时候值得建？看问题需要跨越几份文档", 23, weight="bold")
    # 卡片 1
    body += box(30, 80, 290, 420, TEAL, "#ffffff")
    body += text(175, 112, "跨文档综合", 20, TEAL, "bold")
    body += text(175, 140, f"并购问答 {mq['questions']} 题 · {mq['documents']} 份文档", 15, SOFT)
    body += text(175, 164, f"过半要拼接多份文档；{mq['need_judgment_or_math']} 题需判断或计算", 13, SOFT)
    for i, (label, v, color) in enumerate((("wiki", mq["score"]["wiki"], TEAL), ("仅搜索", mq["score"]["search only"], GRAY))):
        x = 110 + i * 130
        h = 220 * v
        body += f'<rect x="{x - 32}" y="{440 - h:.1f}" width="64" height="{h:.1f}" rx="6" fill="{color}" opacity="0.85"/>'
        body += text(x, 430 - h, f"{v:.0%}", 18, color, "bold")
        body += text(x, 465, label, 15, INK)
    body += text(175, 490, "wiki 明显占优", 15, TEAL, "bold")
    # 卡片 2
    body += box(335, 80, 290, 420, GRAY, "#ffffff")
    body += text(480, 112, "单文档查找", 20, GRAY, "bold")
    body += text(480, 140, f"LAB 任务 · {d['lab_single_doc']['criteria']} 个评分点", 15, SOFT)
    body += text(480, 164, "多数答案就在一份交易概览备忘录里", 13, SOFT)
    for i in range(6):
        body += box(375, 196 + i * 34, 120, 24, GRAY, "#f1f5f9", rx=4)
        body += arrow(497, 208 + i * 34, 545, 288, GRAY, 1.5)
    body += box(548, 262, 62, 52, ORANGE, "#fffbeb", rx=6)
    body += text(579, 294, "备忘录", 13, ORANGE, "bold")
    body += text(480, 440, "文本搜索一步就能命中", 15, SOFT)
    body += text(480, 490, "wiki 无明显增益", 15, GRAY, "bold")
    # 卡片 3
    body += box(640, 80, 290, 420, RED, "#ffffff")
    body += text(785, 112, "过度生长", 20, RED, "bold")
    body += text(785, 140, f"另一 LAB 任务 · {ow['corpus_docs']} 份文档", 15, SOFT)
    body += text(785, 164, f"wiki：{ow['wiki_pages']} 页、{ow['wiki_links']} 条链接，部分页面无链接", 13, SOFT)
    r1 = 50
    r2 = r1 * sqrt(ow["wiki_kb"] / ow["corpus_kb"])
    body += f'<circle cx="710" cy="300" r="{r1}" fill="#e2e8f0" stroke="{GRAY}" stroke-width="2"/>'
    body += text(710, 296, "原文档", 14, INK, "bold") + text(710, 318, f"{ow['corpus_kb']} KB", 14, SOFT)
    body += f'<circle cx="850" cy="300" r="{r2:.1f}" fill="#fee2e2" stroke="{RED}" stroke-width="2"/>'
    body += text(850, 296, "wiki", 14, RED, "bold") + text(850, 318, f"{ow['wiki_kb']} KB", 14, SOFT)
    body += text(785, 440, f"体积是原文的 {ow['ratio']} 倍", 15, SOFT)
    body += text(785, 490, "地图和疆域一样大", 15, RED, "bold")
    body += text(480, 538, "原文图 11、图 12 的数字；圆面积与文本体积成正比。三项分别来自不同任务，不可横向比较分数。", 13, GRAY)
    svg("agent-memory-wiki-when.svg", "wiki 在三类任务上的表现",
        f"需要跨文档综合的并购问答中，用 wiki 得 {mq['score']['wiki']:.0%}，仅搜索 {mq['score']['search only']:.0%}；"
        f"答案集中在单一文档的任务上 wiki 没有明显增益；另一任务中 wiki 长到 {ow['wiki_kb']} KB，是原文档 {ow['corpus_kb']} KB 的 {ow['ratio']} 倍。", 560, body)


def contract_facts(d):
    c = d["contract_facts"]
    total, kept = c["total_facts"], c["shared_page"]["facts_kept"]
    body = text(480, 44, "合同条款为何丢失：多人改同一页，后保存的覆盖先保存的", 23, weight="bold")

    def grid(x0, y0, keep, color):
        out = ""
        for k in range(total):
            r, col = divmod(k, 19)
            fill = color if k < keep else "#ffffff"
            stroke = color if k < keep else RED
            dash = "" if k < keep else ' stroke-dasharray="3 2"'
            out += (f'<rect x="{x0 + col * 20}" y="{y0 + r * 20}" width="15" height="15" rx="3" fill="{fill}" '
                    f'stroke="{stroke}" stroke-width="1.5"{dash}/>')
        return out

    # 之前
    body += box(30, 78, 435, 470, ORANGE, "#ffffff")
    body += text(247, 110, "之前：共享一张条款表", 19, ORANGE, "bold")
    for i in range(c["agents"]):
        x = 85 + i * 108
        body += box(x - 40, 132, 80, 40, BLUE, "#eff6ff")
        body += text(x, 158, f"Agent {i + 1}", 14, BLUE, "bold")
        body += arrow(x, 172, 247 + (x - 247) * 0.25, 226, BLUE, 2)
    body += box(167, 230, 160, 52, ORANGE, "#fffbeb")
    body += text(247, 262, "provisions.md", 16, ORANGE, "bold")
    body += text(247, 310, "并发保存互相覆盖 · 条款被摘要压缩", 14, SOFT)
    body += grid(58, 336, kept, ORANGE)
    body += text(247, 438, f"简报保住 {kept} / {total} 个事实（{kept / total:.0%}）", 18, ORANGE, "bold")
    body += text(247, 470, "虚线空格：丢失的评分事实", 13, RED)
    # 之后
    body += box(495, 78, 435, 470, TEAL, "#ffffff")
    body += text(712, 110, "之后：每份合同一页、一位作者", 19, TEAL, "bold")
    for i in range(c["agents"]):
        x = 550 + i * 108
        body += box(x - 40, 132, 80, 40, BLUE, "#eff6ff")
        body += text(x, 158, f"Agent {i + 1}", 14, BLUE, "bold")
        body += arrow(x, 172, x, 226, BLUE, 2)
        body += box(x - 44, 230, 88, 52, TEAL, "#f0fdfa")
        body += text(x, 254, f"合同 {i + 1}", 14, TEAL, "bold")
        body += text(x, 273, "逐字引用", 12, SOFT)
    body += text(712, 310, "单写者 · 原文照录，不做摘要", 14, SOFT)
    body += grid(523, 336, total, TEAL)
    body += text(712, 438, f"简报保住 {total} / {total} 个事实（100%）", 18, TEAL, "bold")
    body += text(712, 470, "新指令由 Claude 反思失败后自己改写", 13, SOFT)
    body += text(480, 580, "原文图 14 的数字：57 个评分事实，每个方块代表一个。前后改了两处（写入分工与逐字引用），原文未分别测量。", 13, GRAY)
    svg("agent-memory-contract-facts.svg", "合同条款 wiki 的前后对比",
        f"四个 Agent 同时写一张共享条款表时互相覆盖，简报只保住 {kept}/{total} 个事实；"
        f"改成每份合同一页、由单个 Agent 逐字引用后，{total}/{total} 个事实全部保住。", 600, body)


def wiki_repair(d):
    w = d["wiki_repair"]
    bf, af = w["before"], w["after"]
    body = text(480, 44, "第二轮做梦：修好断链，补上索引", 23, weight="bold")
    for side, x0, color, title in ((0, 30, ORANGE, "第二轮之前"), (1, 495, TEAL, "第二轮之后")):
        body += box(x0, 78, 435, 400, color, "#ffffff")
        body += text(x0 + 217, 110, title, 19, color, "bold")
        cx, cy = x0 + 200, 280
        src = [(x0 + 60, 160), (x0 + 60, 230), (x0 + 60, 300), (x0 + 60, 370), (x0 + 130, 140), (x0 + 130, 400)]
        for sx, sy in src:
            body += f'<circle cx="{sx}" cy="{sy}" r="14" fill="#e2e8f0" stroke="{GRAY}" stroke-width="1.5"/>'
        body += text(x0 + 95, 426, "链出的 6 个页面", 13, SOFT)
        if side == 0:
            body += box(cx + 10, cy - 26, 180, 52, RED, "#fef2f2", dash=True)
            body += text(cx + 100, cy - 3, "escrow-agreement", 14, RED, "bold")
            body += text(cx + 100, cy + 17, "（页面不存在）", 12, RED)
            for i, (sx, sy) in enumerate(src):
                body += path(f"M{sx + 14} {sy} L{cx + 8} {cy + (i - 2.5) * 7:.0f}", RED, 1.6, dash=True)
            stats = f"{bf['entries']} 个条目 · {bf['links']} 条链接"
            note = f"{bf['pages_with_broken_links']} 个页面的 {bf['broken_links']} 条链接指向空页"
        else:
            body += box(cx + 10, cy - 26, 196, 52, TEAL, "#f0fdfa")
            body += text(cx + 108, cy - 3, "buyer-form-escrow-", 13, TEAL, "bold")
            body += text(cx + 108, cy + 16, "agreement", 13, TEAL, "bold")
            for i, (sx, sy) in enumerate(src):
                body += path(f"M{sx + 14} {sy} L{cx + 8} {cy + (i - 2.5) * 7:.0f}", TEAL, 1.6)
            for name, by in (("index", 132), ("instructions email", 172), ("escalations", 372)):
                bx = x0 + 228
                body += box(bx, by, 196, 30, BLUE, "#eff6ff", rx=15)
                body += text(bx + 98, by + 20, "新页：" + name, 13, BLUE, "bold")
            stats = f"{af['entries']} 个条目 · {af['links']} 条链接"
            note = f"{bf['broken_links']} 条链接改指已有页面，新增 {len(af['new_pages'])} 页"
        body += text(x0 + 217, 446, stats, 16, color, "bold")
        body += text(x0 + 217, 467, note, 13, SOFT)
    body += arrow(468, 280, 492, 280, PURPLE, 3)
    body += text(480, 512, "原文图 15 的数字；左右节点为示意，只画出与断链相关的局部。", 13, GRAY)
    svg("agent-memory-wiki-repair.svg", "第二轮做梦修复 wiki 断链",
        f"第二轮之前 wiki 有 {bf['entries']} 个条目、{bf['links']} 条链接，其中 {bf['broken_links']} 条指向不存在的 escrow-agreement；"
        f"之后这些链接改指 buyer-form-escrow-agreement，并新增 index 等 3 页，共 {af['entries']} 个条目、{af['links']} 条链接。", 535, body)


def engineering_analogy():
    body = text(480, 44, "把四层记忆当作一套存储系统来看", 23, weight="bold")
    heads = ["层", "工程类比", "谁写、何时写", "典型故障", "维护手段"]
    xs = [30, 170, 340, 520, 730]
    ws = [140, 170, 180, 210, 200]
    for x, w, h in zip(xs, ws, heads):
        body += box(x, 70, w, 40, INK, "#e2e8f0", rx=4)
        body += text(x + w / 2, 96, h, 16, INK, "bold")
    rows = [
        (RED, "注入上下文", ["CPU 一级缓存", "书的目录页"], ["做梦晋升", "会话内维护索引"],
         ["错误广播到每次会话", "越长越不被遵循"], ["只放索引与当前目标", "细节下放、留链接"]),
        (ORANGE, "记忆表征", ["物化视图", "数据库索引"], ["做梦批量构建", "多 Agent 协作"],
         ["过度生长、断链", "并发写入互相覆盖"], ["合并重复、断链检查", "一页一位作者"]),
        (TEAL, "记忆笔记", ["便签 / 预写日志", "缓冲区"], ["会话内即时写", "凭当下判断显著性"],
         ["一开始就写错", "随环境变化而过期"], ["对照原始记录复核", "记录“怎么知道的”"]),
        (BLUE, "原始记录", ["只追加的事件日志", "（event sourcing）"], ["运行时自动记录", "不经筛选"],
         ["体积大、查找贵", "不直接告诉你规律"], ["保持不可变", "作为唯一事实来源"]),
    ]
    for i, (color, name, *cols) in enumerate(rows):
        y = 116 + i * 92
        body += box(xs[0], y, ws[0], 86, color, "#ffffff", width=2.4, rx=4)
        body += text(xs[0] + ws[0] / 2, y + 50, name, 17, color, "bold")
        for x, w, lines in zip(xs[1:], ws[1:], cols):
            body += box(x, y, w, 86, "#cbd5e1", "#ffffff", rx=4)
            for k, line in enumerate(lines):
                body += text(x + w / 2, y + 38 + k * 24, line, 14, SOFT)
    body += text(480, 512, "本站的分析框架：类比用于帮助记忆各层的取舍，并非原文的表述。", 13, GRAY)
    svg("agent-memory-engineering-analogy.svg", "四层记忆的工程类比",
        "注入上下文像一级缓存或目录页，故障是错误被广播；记忆表征像物化视图，故障是过度生长和并发覆盖；"
        "记忆笔记像便签，可能一开始就写错或过期；原始记录像只追加的事件日志，是做梦复核时的事实来源。", 535, body)


def write_timing():
    body = text(480, 44, "什么时候写记忆：现场写，还是事后整理？", 23, weight="bold")
    body += card(40, 80, 400, 262, "会话内写（现场）", [], TEAL, 20)
    pros = ["+ 显著性在源头捕获，信息最新鲜", "+ 写完立刻可用，后面的轮次就能读", "− 分走主任务的注意力和步数",
            "− 只看得到本次会话", "− 写错了，当下没人复核"]
    for i, s in enumerate(pros):
        body += text(70, 142 + i * 42, s, 15, TEAL if s.startswith("+") else RED, anchor="start")
    body += card(520, 80, 400, 262, "做梦（离线整理）", [], PURPLE, 20)
    cons = ["+ 放到后台，不打断主任务", "+ 跨多次会话找共同规律、共同错误", "+ 可对照原始记录纠错",
            "− 要额外算力，且要决定多久做一次", "− 结果有延迟，当前会话用不上"]
    for i, s in enumerate(cons):
        body += text(550, 142 + i * 42, s, 15, PURPLE if s.startswith("+") else RED, anchor="start")
    body += arrow(442, 200, 516, 200, GRAY) + arrow(518, 222, 444, 222, GRAY)
    body += text(480, 384, "二者是分工而不是二选一：现场负责“别丢”，做梦负责“别错、别乱、别太大”。", 17, INK, "bold")
    body += text(480, 418, "对照原文结尾的开放问题整理；“+ / −”为本站归纳。", 13, GRAY)
    svg("agent-memory-write-timing.svg", "会话内写记忆与离线做梦的取舍",
        "会话内写记忆能在源头捕获显著性、立即可用，但分散注意力、只看到本会话；做梦在后台运行，可跨会话、对照原始记录纠错，"
        "但需要额外算力且结果有延迟。两者是分工关系。", 440, body)


# ---------- Agent 记忆：数据图 ----------

def cl_bench_plot(d):
    rows = d["cl_bench_database"]["models"]
    names = [r["name"] for r in rows]
    base = [r["baseline"] for r in rows]
    mem = [r["memory"] for r in rows]
    closed = [(m - b) / (1 - b) for b, m in zip(base, mem)]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.5, 1]})
    xs = range(len(rows))
    w = 0.38
    a1.bar([x - w / 2 for x in xs], base, w, color="#cbd5e1", label="无状态基线")
    a1.bar([x + w / 2 for x in xs], mem, w, color=TEAL, label="跨会话记忆目录")
    for x, b, m in zip(xs, base, mem):
        a1.text(x - w / 2, b + 0.015, f"{b:.3f}", ha="center", fontsize=9.5, color=GRAY)
        a1.text(x + w / 2, m + 0.015, f"{m:.3f}", ha="center", fontsize=9.5, color=TEAL)
        a1.text(x, max(b, m) + 0.085, f"+{m - b:.3f}", ha="center", fontsize=11, color=ORANGE, fontweight="bold")
    a1.set_xticks(list(xs), names, fontsize=11)
    a1.set_ylim(0, 1.02)
    a1.set_ylabel("平均 reward（30 题）")
    a1.set_title("记忆带来的绝对提升（橙色数字）", fontsize=13)
    a1.legend(loc="upper right", fontsize=10, framealpha=0.95)
    a1.grid(axis="y", alpha=0.25)
    colors = [TEAL if c > 0.4 else (ORANGE if c > 0.2 else GRAY) for c in closed]
    a2.barh(list(xs), closed, color=colors)
    for x, c in zip(xs, closed):
        a2.text(c + 0.01, x, f"{c:.0%}", va="center", fontsize=11)
    a2.set_yticks(list(xs), names, fontsize=11)
    a2.invert_yaxis()
    a2.set_xlim(0, 0.75)
    a2.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    a2.set_title("剩余差距被记忆补上的比例（推算）", fontsize=13)
    a2.set_xlabel("(有记忆 − 基线) ÷ (1 − 基线)，假设满分为 1")
    a2.grid(axis="x", alpha=0.25)
    fig.text(0.5, 0.005, SOURCE_NOTE + " 图 3；右图为本站据原文数字推算。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    desc = "；".join(f"{n} 从 {b:.3f} 到 {m:.3f}" for n, b, m in zip(names, base, mem))
    save_plot(fig, "agent-memory-cl-bench.svg", "CL-Bench 数据库任务：有无记忆的对比",
              "左：各模型无状态基线与使用记忆目录后的平均 reward，" + desc + "。右：记忆补上剩余差距的比例，Opus 5 最高约 61%，Sonnet 4.6 约 5%。")


def steering_plot(d):
    s = d["steering"]
    sn = s["sonnet_46"]
    gains = {r["name"]: r["memory"] - r["baseline"] for r in d["cl_bench_database"]["models"]}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6))
    labels = ["基线", "有记忆", "有记忆 +\n细化指令"]
    vals = [sn["baseline"], sn["memory"], sn["memory_refined_instruction"]]
    a1.bar(labels, vals, color=["#cbd5e1", "#94a3b8", BLUE], width=0.55)
    for i, v in enumerate(vals):
        a1.text(i, v + 0.015, f"{v:.3f}", ha="center", fontsize=11)
    for (name, v), color in zip(s["reference_lines"].items(), (ORANGE, TEAL)):
        a1.axhline(v, color=color, ls="--", lw=1.3)
        a1.text(2.45, v + 0.012, name.replace("memory", "记忆") + f" {v:.3f}", ha="right", fontsize=10, color=color)
    a1.set_ylim(0, 0.95)
    a1.set_ylabel("平均 reward")
    a1.set_title("Sonnet 4.6：提示它先读记忆、再检验假设", fontsize=13)
    a1.grid(axis="y", alpha=0.25)
    models = list(s["record_only_failures_gain_change"].keys())
    before = [gains[m] for m in models]
    after = [gains[m] + s["record_only_failures_gain_change"][m] for m in models]
    ys = range(len(models))
    h = 0.36
    a2.barh([y - h / 2 for y in ys], before, h, color=TEAL, label="默认（只告诉它有记忆目录）")
    a2.barh([y + h / 2 for y in ys], after, h, color=RED, label="规定“只记录失败”（推算）")
    for y, b, a_, m in zip(ys, before, after, models):
        a2.text(b + 0.006, y - h / 2, f"+{b:.3f}", va="center", fontsize=10, color=TEAL)
        a2.text(a_ + 0.006, y + h / 2, f"+{a_:.3f}（{s['record_only_failures_gain_change'][m]:+.3f}）", va="center", fontsize=10, color=RED)
    a2.set_yticks(list(ys), models, fontsize=11)
    a2.invert_yaxis()
    a2.set_xlim(0, 0.42)
    a2.set_xlabel("记忆带来的增益（有记忆 − 基线）")
    a2.set_title("给强模型定死规则，增益反而缩水", fontsize=13)
    a2.legend(loc="lower right", fontsize=9.5, framealpha=0.95)
    a2.grid(axis="x", alpha=0.25)
    fig.text(0.5, 0.005, SOURCE_NOTE + " 图 5；右图红条 = 图 3 的默认增益 + 图 5 给出的变化量，由本站推算。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "agent-memory-steering.svg", "引导记忆写法的两个实验",
              f"左：Sonnet 4.6 基线 {sn['baseline']:.3f}，有记忆 {sn['memory']:.3f}，再加上“先读记忆、检验假设”的指令后 {sn['memory_refined_instruction']:.3f}。"
              "右：规定只记录失败后，Opus 5 的记忆增益减少 0.234，Opus 4.7 减少 0.150，Sonnet 4.6 只减少 0.020。")


def wiki_scaling_plot(d):
    w = d["stainless_wiki"]
    g = w["graded_criteria_met"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
    s0, s1 = w["sessions"]["start"], w["sessions"]["end"]
    styles = {"wiki + search": (BLUE, "wiki + 搜索"), "wiki only": (TEAL, "仅 wiki"), "search only": (GRAY, "仅搜索（不建 wiki）")}
    for key, (color, label) in styles.items():
        v0, v1 = g[key]["start"], g[key]["end"]
        a1.plot([s0, s1], [v0, v1], color=color, ls="--", lw=1.6, alpha=0.8)
        a1.scatter([s0, s1], [v0, v1], color=color, s=60, zorder=3, label=label)
        a1.text(s1 * 1.12, v1, f"{v1:.0%}", va="center", fontsize=11, color=color)
        nudge = {"wiki + search": 0.022, "search only": -0.022}.get(key, 0)
        a1.text(s0 / 1.12, v0 + nudge, f"{v0:.0%}", va="center", ha="right", fontsize=11, color=color)
    a1.set_xscale("log", base=2)
    a1.set_xticks([2, 8, 32, 128], ["2 次会话\n约 2M token", "8", "32", "128 次会话\n约 128M token"])
    a1.set_xlim(1.2, 230)
    a1.set_ylim(0, 0.72)
    a1.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    a1.set_ylabel("评分点满足率（25 题）")
    a1.set_title("做梦越多，wiki 越有用；但单靠 wiki 仍不如搜索", fontsize=13)
    a1.legend(loc="lower right", fontsize=10, framealpha=0.95)
    a1.grid(alpha=0.25)
    a1.text(4.5, 0.36, "原文只公布两端数值，\n虚线仅连接起点与终点", fontsize=10, color=GRAY)
    gs, ge = w["wiki_graph"]["start"], w["wiki_graph"]["end"]
    cats = ["页面数", "链接数", "每页链接（推算）"]
    v0 = [gs["pages"], gs["links"], gs["links"] / gs["pages"]]
    v1 = [ge["pages"], ge["links"], ge["links"] / ge["pages"]]
    xs = range(3)
    bw = 0.36
    a2.bar([x - bw / 2 for x in xs], v0, bw, color="#cbd5e1", label=f"{s0} 次会话后")
    a2.bar([x + bw / 2 for x in xs], v1, bw, color=PURPLE, label=f"{s1} 次会话后")
    for x, a_, b_ in zip(xs, v0, v1):
        fmt = (lambda v: f"{v:.1f}") if x == 2 else (lambda v: f"{v:,.0f}")
        a2.text(x - bw / 2, a_ * 1.12, fmt(a_), ha="center", fontsize=10, color=GRAY)
        a2.text(x + bw / 2, b_ * 1.12, fmt(b_), ha="center", fontsize=10, color=PURPLE)
    a2.set_yscale("log")
    a2.set_ylim(3, 60000)
    a2.set_xticks(list(xs), cats, fontsize=11)
    a2.set_title("wiki 的“地图”：页数翻倍，链接涨 17 倍", fontsize=13)
    a2.legend(loc="upper left", fontsize=10, framealpha=0.95)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, SOURCE_NOTE + " 图 10；对数坐标。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "agent-memory-wiki-scaling.svg", "wiki 随做梦次数增长的效果",
              f"左：做梦从 {s0} 次会话增加到 {s1} 次，wiki + 搜索从 54% 升到 61%，仅 wiki 从 13% 升到 48%，仅搜索保持 53%。"
              f"右：wiki 从 {gs['pages']} 页、{gs['links']} 条链接长到 {ge['pages']} 页、{ge['links']:,} 条链接。")


def derived_numbers(d):
    """打印正文引用的推算数字，便于核对。"""
    print("\n-- 正文引用的推算数字 --")
    for r in d["cl_bench_database"]["models"]:
        g = r["memory"] - r["baseline"]
        print(f"{r['name']:<11} gain={g:+.3f} closed={(g / (1 - r['baseline'])):.1%} "
              f"error {1 - r['baseline']:.3f}->{1 - r['memory']:.3f}")
    gains = {r["name"]: r["memory"] - r["baseline"] for r in d["cl_bench_database"]["models"]}
    for m, ch in d["steering"]["record_only_failures_gain_change"].items():
        print(f"only-failures {m}: gain {gains[m]:.3f} -> {gains[m] + ch:.3f} (kept {(gains[m] + ch) / gains[m]:.0%})")
    sn = d["steering"]["sonnet_46"]
    print(f"Sonnet 4.6 refined/baseline = {sn['memory_refined_instruction'] / sn['baseline']:.2f}x, "
          f"gain {sn['memory'] - sn['baseline']:.3f} -> {sn['memory_refined_instruction'] - sn['baseline']:.3f}")
    p = d["pokemon_memory"]
    a, b = p["Sonnet 3.7"], p["Fable 5"]
    print(f"pokemon chars ratio {a['characters'] / b['characters']:.1f}x, files {a['files'] / b['files']:.1f}x, "
          f"chars/file {a['characters'] / a['files']:.0f} vs {b['characters'] / b['files']:.0f}")
    w = d["stainless_wiki"]
    gs, ge = w["wiki_graph"]["start"], w["wiki_graph"]["end"]
    print(f"wiki pages x{ge['pages'] / gs['pages']:.2f}, links x{ge['links'] / gs['links']:.1f}, "
          f"links/page {gs['links'] / gs['pages']:.1f} -> {ge['links'] / ge['pages']:.1f}")
    print(f"breakeven questions = {w['dreaming_tokens']['end'] / w['tokens_saved_per_question']:.0f}; "
          f"corpus tokens / dreaming tokens = {w['corpus_tokens'] / w['dreaming_tokens']['end']:.2f}")
    c = d["contract_facts"]
    print(f"contract kept {c['shared_page']['facts_kept'] / c['total_facts']:.1%}")


# ---------- 5.3 MindMem：示意图（手写 SVG） ----------

MINDMEM_DATA = ROOT / "scripts/data/thinking-acting/mindmem-paper.json"
MINDMEM_NOTE = "数据：Jia 等《We Are What We Remember》arXiv:2611.16223 v4（2026-12-02）"


def mindmem_interview():
    body = text(480, 42, "同一段历史，两种取法：“今天有点低落”该接哪段旧事？", 22, weight="bold")
    # 左：共同历史（时间自上而下）
    body += box(30, 70, 300, 360, GRAY, "#ffffff")
    body += text(180, 100, "共同历史（原始对话片段）", 17, INK, "bold")
    episodes = [
        ("e1", "早期", "“心情不好时，我想一个人待着”", ORANGE),
        ("e2", "中期", "一起聊别的话题、日常闲谈", GRAY),
        ("e3", "最近", "说起即将到来的面试，很焦虑", TEAL),
        ("e4", "最近", "提到面试的时间，一起准备过", TEAL),
    ]
    for i, (eid, when, line, color) in enumerate(episodes):
        y = 124 + i * 72
        body += box(48, y, 264, 58, color, "#f8fafc", rx=8)
        body += text(62, y + 24, f"{eid} · {when}", 15, color, "bold", "start")
        body += text(62, y + 46, line, 14, SOFT, anchor="start")
    body += path("M24 130 V420", GRAY, 2)
    body += text(180, 446, "时间 ↓", 13, GRAY)
    # 中：当前输入
    body += box(360, 200, 170, 74, INK, "#eef2ff")
    body += text(445, 230, "用户此刻：", 15, INK, "bold")
    body += text(445, 256, "“今天有点低落……”", 16, BLUE, "bold")
    # 上路：相似度
    body += box(570, 72, 360, 150, RED, "#fff7f7")
    body += text(750, 100, "只按相似度检索", 18, RED, "bold")
    body += text(750, 128, "“低落”与 e1 的“心情不好”字面最近", 14, SOFT)
    body += text(750, 152, "→ 取回 e1：难过时想独处", 14, SOFT)
    body += text(750, 184, "回复：“那我先不打扰你。”", 15, RED, "bold")
    body += text(750, 208, "退开了，恰好错过最近最要紧的事", 13, GRAY)
    body += path("M530 222 C548 222 548 150 566 150", RED, 2.4)
    # 下路：心理状态
    body += box(570, 246, 360, 184, TEAL, "#f0fdfa")
    body += text(750, 274, "先读心理状态，再取证据（MindMem）", 18, TEAL, "bold")
    body += text(750, 302, "状态 s1：进行中的面试目标 → 链接 e3、e4", 14, SOFT)
    body += text(750, 326, "状态 s2：难过时偏好独处（仍保留，但有适用情境）", 14, SOFT)
    body += text(750, 350, "推测：低落可能与面试有关，需要的是陪伴", 14, SOFT)
    body += text(750, 382, "回复：试探着问一句面试准备得怎么样", 15, TEAL, "bold")
    body += text(750, 406, "意图是“试探”，交给生成器用证据核对", 13, GRAY)
    body += path("M530 252 C548 252 548 330 566 330", TEAL, 2.4)
    body += path("M312 153 C336 153 340 120 566 118", RED, 1.6, dash=True, marker=False)
    body += path("M312 300 C440 300 470 300 566 300", TEAL, 1.6, dash=True, marker=False)
    body += text(480, 476, "依原文图 1、图 2 的例子改写成示意；片段编号与 s1、s2 沿用原文附录 A 的写法，具体措辞为本站转述。", 13, GRAY)
    svg("mindmem-interview.svg", "面试例子：相似度检索与心理状态驱动的两种回忆",
        "用户早期说过心情不好时想独处，最近又说起面试焦虑。今天说有点低落时，只按相似度检索会取回独处偏好并退开；"
        "MindMem 先读到进行中的面试目标，沿来源链接取回面试相关片段，再试探着关心面试。", 495, body)


def mindmem_pipeline(d):
    c = d["config"]
    body = text(480, 40, "MindMem 的两条时间线：后台整理状态，前台每轮推理", 22, weight="bold")
    # 后台
    body += box(24, 62, 912, 120, PURPLE, "#faf5ff", dash=True)
    body += text(40, 86, "后台 · 异步", 15, PURPLE, "bold", "start")
    body += card(52, 98, 210, 72, "原文片段库 E", ["每段对话原样保存"], BLUE, 17, 13)
    body += card(352, 98, 250, 72, "整理器 C（LLM）", [f"每满 {c['consolidate_every_new_records']} 条新记录、看最近 {c['consolidate_recent_turns']} 轮"], PURPLE, 17, 13)
    body += card(692, 98, 230, 72, "心理状态 M · 40 维", ["每条带来源链接、时间范围"], ORANGE, 17, 13)
    body += arrow(262, 134, 348, 134, PURPLE, dash=True) + arrow(602, 134, 688, 134, PURPLE, dash=True)
    # 前台
    body += text(40, 218, "前台 · 每一轮", 15, BLUE, "bold", "start")
    body += card(40, 232, 200, 78, "当前话语 + 场景", ["角色设定 p、最近对话"], INK, 17, 13)
    body += card(40, 340, 200, 78, "向量检索", [f"取 top-{c['vector_candidates_K']} 候选片段"], BLUE, 17, 13)
    body += arrow(140, 310, 140, 336, BLUE)
    body += path("M157 170 V200 H90 V336", BLUE, 1.6, dash=True)
    body += box(300, 250, 300, 150, TEAL, "#f0fdfa", width=3)
    body += text(450, 278, "Mind（可训练，Qwen3.5-2B）", 17, TEAL, "bold")
    body += text(450, 304, "一次调用读入：话语、场景、设定、", 13, SOFT)
    body += text(450, 324, "全部 40 维状态、20 个候选", 13, SOFT)
    body += text(450, 352, "输出 τ：Thinking（需要与意图）", 14, TEAL)
    body += text(450, 374, "S：选中的状态条目 · V：选中的候选", 14, TEAL)
    body += arrow(240, 271, 296, 290, INK) + arrow(240, 379, 296, 360, BLUE)
    body += path("M807 170 V226 H450 V246", ORANGE, 2)
    body += card(660, 232, 260, 78, "沿 S 的来源链接取回 L", ["向量候选里没有的片段也能进来"], ORANGE, 16, 13)
    body += card(660, 340, 260, 78, f"合并 V ∪ L，至多 {c['final_evidence_cap']} 条", ["去重、排序"], BLUE, 16, 13)
    body += arrow(600, 290, 656, 271, ORANGE) + arrow(600, 362, 656, 379, BLUE) + arrow(790, 310, 790, 336, ORANGE)
    body += box(300, 452, 620, 70, INK, "#ffffff")
    body += text(610, 480, "生成器 G（冻结，deepseek-v4-pro）", 17, INK, "bold")
    body += text(610, 506, "读 τ、S 与合并后的证据；先用证据和用户的明确要求核对试探性意图，再写回复", 13, SOFT)
    body += arrow(790, 418, 790, 448, BLUE) + arrow(450, 400, 450, 448, TEAL)
    body += text(150, 470, "Thinking 只用于本轮，", 13, GRAY)
    body += text(150, 490, "不写回成历史证据", 13, GRAY)
    body += text(480, 552, "依原文图 2、第 3 节与附录表 A4 绘制；虚线为异步更新。评测时每个探针前先补完待整理的记录。", 13, GRAY)
    svg("mindmem-pipeline.svg", "MindMem 的整体流程",
        "后台的整理器每积累 10 条新记录，就根据最近 20 轮对话修订 40 维心理状态，每条状态保留指向原文片段的链接。"
        "前台每轮先做向量检索取 20 个候选，再由可训练的 Mind 一次调用输出 Thinking、选中的状态和候选；"
        "检索管线沿状态的来源链接取回片段，与选中候选合并为至多 16 条证据，交给冻结的生成器。", 570, body)


def mindmem_schema(d):
    fams = d["schema"]["families"]
    colors = {"参与者状态": BLUE, "双方关系": ORANGE, "共享情境": TEAL}
    body = text(480, 40, "40 个状态维度：把“我们之间”也当成要记住的东西", 22, weight="bold")
    y = 78
    cell, gap, x0 = 18, 4, 250
    last_group = None
    for f in fams:
        color = colors[f["group"]]
        if f["group"] != last_group:
            if last_group is not None:
                y += 12
            body += text(30, y + 6, f["group"], 15, color, "bold", "start")
            y += 18
            last_group = f["group"]
        body += text(x0 - 14, y + 16, f"{f['label']} · {f['name']}.", 15, INK, "bold", "end")
        for k in range(f["dims"]):
            body += (f'<rect x="{x0 + k * (cell + gap)}" y="{y + 1}" width="{cell}" height="{cell}" rx="3" '
                     f'fill="{color}" opacity="0.8"/>')
        body += text(x0 + 12 * (cell + gap) + 10, y + 16, f"{f['dims']} 维 · " + "、".join(f["examples"]), 13, SOFT, anchor="start")
        y += 38
    total = sum(f["dims"] for f in fams)
    body += text(480, y + 24, f"合计 {total} 维。每一维要么是一段叙述（text），要么是一组带键的记录（structured）；"
                 "每条都保留归属、时间范围和来源链接。", 14, INK)
    body += text(480, y + 52, "依原文附录 A 表 A1–A2 绘制；每个方块是一个维度，右侧举例为本站对字段名的中文转述。", 13, GRAY)
    svg("mindmem-schema.svg", "MindMem 的 40 个状态维度",
        "参与者状态 25 维（用户 12、化身 3、角色 10），双方关系 10 维，共享情境 5 维（情感事件 1、群体 1、故事世界 3）。"
        "关系一族记录阶段、边界、转折点、礼物与未了结的事。", y + 72, body)


# ---------- 5.3 MindMem：数据图（matplotlib） ----------

MINDMEM_COLORS = {"Mem0": "#94a3b8", "A-Mem": "#64748b", "SimpleMem": "#cbd5e1", "MindMem": TEAL,
                  "GroundTruth": ORANGE, "NoMem": "#e2e8f0"}


def mindmem_counts(d):
    """把表 2 的百分比还原成题数（推算），并检查能否整除回原数。"""
    den = list(d["benchmark"]["smr_denominators"].values())
    out = {}
    for s in d["main_results"]["systems"]:
        counts = [round(p * n / 100) for p, n in zip(s["smr_dims"], den)]
        for c_, p, n in zip(counts, s["smr_dims"], den):
            assert abs(c_ * 100 / n - p) < 0.006, (s["name"], p, n)
        total = sum(counts)
        assert abs(total * 100 / sum(den) - s["smr"]) < 0.006, s["name"]
        fr_wc = counts[0] + counts[1]
        out[s["name"]] = {"counts": counts, "total": total, "fr_wc": fr_wc,
                          "smr_p": fr_wc * 100 / d["benchmark"]["linked_fr_wc_probes"],
                          "dqa_n": round(s["dqa"] * d["benchmark"]["dqa_questions"] / 100)}
    return out


def mindmem_know_use(d):
    res = d["main_results"]
    dims = res["dims"]
    den = d["benchmark"]["smr_denominators"]
    by = {s["name"]: s for s in res["systems"]}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5), gridspec_kw={"width_ratios": [1.45, 1]})
    names = ["Mem0", "A-Mem", "SimpleMem", "MindMem"]
    w = 0.2
    for k, n in enumerate(names):
        xs = [i + (k - 1.5) * w for i in range(len(dims))]
        a1.bar(xs, by[n]["smr_dims"], w, color=MINDMEM_COLORS[n], label=n,
               edgecolor="white", linewidth=0.6)
    for i, v in enumerate(by["MindMem"]["smr_dims"]):
        a1.text(i + 1.5 * w, v + 1.2, f"{v:.1f}", ha="center", fontsize=9.5, color=TEAL)
    gt = by["GroundTruth"]["smr_dims"]
    a1.scatter(range(len(dims)), gt, marker="_", s=900, color=ORANGE, linewidths=2.6, zorder=5,
               label="GroundTruth（直接给标准记忆）")
    a1.set_xticks(range(len(dims)), [f"{x}\n({den[x]} 题)" for x in dims])
    a1.set_ylim(0, 92)
    a1.set_ylabel("SMR（%）")
    a1.set_title("五个维度上的“用上”率", fontsize=13)
    a1.legend(loc="upper center", fontsize=9, ncol=3, framealpha=0.95)
    a1.grid(axis="y", alpha=0.25)
    for s in res["systems"]:
        color = MINDMEM_COLORS[s["name"]]
        edge = INK if s["name"] in ("NoMem", "SimpleMem") else color
        a2.scatter(s["dqa"], s["smr"], s=110, color=color, edgecolor=edge, zorder=4)
    offsets = {"NoMem": (4, 3), "GroundTruth": (-3, -7), "Mem0": (-12, -5.5), "A-Mem": (4, -9),
               "SimpleMem": (-27, 6), "MindMem": (-11, 3.5)}
    for s in res["systems"]:
        dx, dy = offsets[s["name"]]
        a2.annotate(f"{s['name']}\nDQA {s['dqa']:.1f} · SMR {s['smr']:.1f}", (s["dqa"], s["smr"]),
                    (s["dqa"] + dx, s["smr"] + dy), fontsize=9.5, color=INK,
                    arrowprops={"arrowstyle": "-", "color": "#94a3b8", "lw": 0.8})
    a2.set_xlim(-5, 105)
    a2.set_ylim(0, 72)
    a2.set_xlabel("DQA（%）：直接问，答得出事实吗（511 题）")
    a2.set_ylabel("SMR 总体（%，310 个探针）")
    a2.set_title("“知道”和“用上”是两根轴", fontsize=13)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, MINDMEM_NOTE + " 表 2。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "mindmem-know-use.svg", "MemReal-Bench 主结果：知道与用上",
              "左：五个 SMR 维度上 MindMem 都高于三个记忆基线，并在 FR、WC、RR、PI 上高于直接给标准记忆的 GroundTruth，RoR 持平。"
              f"右：GroundTruth 的 DQA 为 {by['GroundTruth']['dqa']:.2f}% 但 SMR 只有 {by['GroundTruth']['smr']:.2f}%；"
              f"MindMem 为 DQA {by['MindMem']['dqa']:.2f}%、SMR {by['MindMem']['smr']:.2f}%；三个基线集中在 DQA 71–73%、SMR 29–35%。")


def mindmem_gap_history(d, counts):
    diag = d["diagnostics"]
    by = {s["name"]: s for s in d["main_results"]["systems"]}
    order = ["GroundTruth", "Mem0", "A-Mem", "SimpleMem", "MindMem"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.15, 1]})
    ys = range(len(order))
    for y, n in zip(ys, order):
        dqa, smr = by[n]["dqa"], counts[n]["smr_p"]
        color = MINDMEM_COLORS[n] if n not in ("SimpleMem",) else GRAY
        a1.plot([smr, dqa], [y, y], color=color, lw=3, alpha=0.55, solid_capstyle="round")
        a1.scatter([smr], [y], s=80, color="white", edgecolor=color, linewidths=2, zorder=4)
        a1.scatter([dqa], [y], s=80, color=color, zorder=4)
        a1.text((smr + dqa) / 2, y - 0.28, f"差 {dqa - smr:.1f}", ha="center", fontsize=10.5, color=color, fontweight="bold")
    a1.set_yticks(list(ys), order)
    a1.set_ylim(len(order) - 0.5, -0.75)
    a1.set_xlim(20, 100)
    a1.set_xlabel("%（实心：DQA，511 题；空心：176 个 FR/WC 探针上的 SMR，推算）")
    a1.set_title("问得出，却没用上：Gap = DQA − SMR", fontsize=13)
    a1.grid(axis="x", alpha=0.25)
    labels = [b["label"] for b in diag["buckets"]]
    for s in diag["systems"]:
        n = s["name"]
        style = {"lw": 2.8 if n == "MindMem" else 1.8, "marker": "o",
                 "ls": "--" if n == "GroundTruth" else "-"}
        color = MINDMEM_COLORS[n] if n != "SimpleMem" else "#a8b3c2"
        a2.plot(range(3), s["history"], color=color, label=n, **style)
        a2.text(2.08, s["history"][2], f"{s['history'][2]:.1f}", va="center", fontsize=9.5, color=color)
    a2.set_xticks(range(3), [f"{l}\n(n={b['n']})" for l, b in zip(labels, diag["buckets"])])
    a2.set_xlim(-0.2, 2.45)
    a2.set_ylim(14, 70)
    a2.set_ylabel("SMR（%）")
    a2.set_title("历史越长：基线略降，MindMem 没有掉", fontsize=13)
    a2.legend(loc="lower center", fontsize=8.5, ncol=5, framealpha=0.95, handlelength=1.6, columnspacing=0.8)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, MINDMEM_NOTE + " 表 2、表 3；左图空心点由表 2 的 FR、WC 百分比还原题数后推算，与表 3 的 Gap 一致。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "mindmem-gap-history.svg", "知道与用上的差距，以及按历史长度分桶的 SMR",
              "左：在 176 个与事实题相连的探针上，GroundTruth、Mem0、A-Mem、SimpleMem 的 DQA 比 SMR 高 36 到 41 个百分点，"
              "MindMem 只高 20.1 个百分点。右：截止会话越靠后，Mem0 从 32.1% 降到 27.2%，MindMem 为 58.3%、53.6%、64.9%。")


def mindmem_ablation(d, by_name):
    ab = d["ablation"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.3, 1]})
    v = ab["variants"]
    ys = range(len(v))
    colors = [TEAL, "#5eaaa0", BLUE, GRAY]
    a1.barh(list(ys), [x["smr"] for x in v], color=colors, height=0.55)
    for y, x in zip(ys, v):
        a1.text(x["smr"] + 0.8, y, f"SMR {x['smr']:.2f}  ·  DQA {x['dqa']:.2f}", va="center", fontsize=10.5)
    for n, ls in (("A-Mem", "--"), ("Mem0", ":")):
        a1.axvline(by_name[n]["smr"], color=GRAY, ls=ls, lw=1.3)
        a1.text(by_name[n]["smr"] + (0.6 if n == "A-Mem" else -0.6), -0.5, f"{n} {by_name[n]['smr']:.2f}",
                fontsize=9.5, color=GRAY, ha="left" if n == "A-Mem" else "right", va="center")
    a1.set_yticks(list(ys), [x["name"] for x in v], fontsize=10.5)
    a1.set_ylim(len(v) - 0.5, -0.8)
    a1.set_xlim(0, 88)
    a1.set_xlabel("SMR（%）")
    a1.set_title("拆掉哪一环，“用上”率掉多少", fontsize=13)
    a1.grid(axis="x", alpha=0.25)
    s = ab["selectors"]
    xs = range(len(s))
    a2.bar(list(xs), [x["smr"] for x in s], color=[BLUE, "#7dd3c0", "#2dd4bf", "#5eaaa0", TEAL], width=0.6)
    for x, r in zip(xs, s):
        a2.text(x, r["smr"] + 1, f"{r['smr']:.1f}\n{r['latency_s']} 秒", ha="center", fontsize=9.5)
    a2.set_xticks(list(xs), ["v4-flash\n未训练", "0.8B\nSFT", "0.8B\n+GRPO", "2B\nSFT", "2B\n+GRPO"], fontsize=10)
    a2.set_ylim(0, 72)
    a2.set_ylabel("SMR（%）")
    a2.set_title("换推理器：小模型训练后反超（数字下为中位延迟）", fontsize=12)
    a2.grid(axis="y", alpha=0.25)
    fig.text(0.5, 0.005, MINDMEM_NOTE + " 表 4、附录表 A7。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "mindmem-ablation.svg", "MindMem 消融与推理器对比",
              "左：完整系统 SMR 59.03%；去掉 GRPO 为 54.19%；换成未训练的 deepseek-v4-flash 为 41.94%；去掉主动回忆只剩向量检索为 29.68%，"
              "与 Mem0 的 29.03% 相当，DQA 也降到 66.34%。右：Qwen3.5-0.8B 经 SFT 已达 48.71%，2B 加 GRPO 达 59.03%，中位延迟 1.7 秒。")


def mindmem_derived(d, counts):
    """打印正文引用的推算数字，便于核对。"""
    print("\n-- MindMem 正文引用的推算数字 --")
    for n, c_ in counts.items():
        print(f"{n:<11} SMR 题数 {c_['counts']} 合计 {c_['total']}/310 · FR+WC {c_['fr_wc']}/176 = {c_['smr_p']:.2f}% · DQA 约 {c_['dqa_n']}/511")
    by = {s["name"]: s for s in d["main_results"]["systems"]}
    base = max(("Mem0", "A-Mem", "SimpleMem"), key=lambda n: by[n]["smr"])
    n_smr, n_dqa = d["benchmark"]["smr_probes"], d["benchmark"]["dqa_questions"]
    ds = counts["MindMem"]["total"] - counts[base]["total"]
    dq = counts["MindMem"]["dqa_n"] - counts[base]["dqa_n"]
    print(f"SMR 领先最强基线 {base}: {ds} 个探针 = {ds * 100 / n_smr:.2f} pp")
    print(f"DQA 领先 {base}: {dq} 题 = {dq * 100 / n_dqa:.3f} pp（按题数；百分数直接相减为 "
          f"{by['MindMem']['dqa'] - by[base]['dqa']:.2f}）")
    dg = counts["MindMem"]["total"] - counts["GroundTruth"]["total"]
    print(f"SMR 领先 GroundTruth: {dg} 个探针 = {dg * 100 / n_smr:.2f} pp")
    for i, dim in enumerate(d["main_results"]["dims"]):
        best = max(by[n]["smr_dims"][i] for n in ("Mem0", "A-Mem", "SimpleMem"))
        print(f"  {dim}: MindMem − 最强基线 = {by['MindMem']['smr_dims'][i] - best:+.2f} pp；"
              f"MindMem − GroundTruth = {by['MindMem']['smr_dims'][i] - by['GroundTruth']['smr_dims'][i]:+.2f} pp")
    ab = {x["name"]: x for x in d["ablation"]["variants"]}
    full, keys = d["ablation"]["variants"][0], [x["name"] for x in d["ablation"]["variants"]]
    for k in keys[1:]:
        print(f"  消融 {k}: SMR {ab[k]['smr'] - full['smr']:+.2f}，DQA {ab[k]['dqa'] - full['dqa']:+.2f}")
    sessions = d["main_results"]["paired_permutation_vs_amem"]["by_cutoff_session"]["sessions_smr"]
    blocks = -(-sessions // 4)
    print(f"四会话一块：{sessions} 个会话约 {blocks} 块，精确双侧置换检验的最小 p = 2/2^{blocks} = {2 / 2 ** blocks:.5f}")
    print(f"正文 SMR p = 4.66e-10，2^-31 = {2 ** -31:.3e}")
    b = d["diagnostics"]["buckets"]
    hist = next(s for s in d["diagnostics"]["systems"] if s["name"] == "MindMem")["history"]
    print("  MindMem 分桶题数：" + "、".join(f"{h * x['n'] / 100:.2f}/{x['n']}" for h, x in zip(hist, b)))


def mindmem_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads(MINDMEM_DATA.read_text(encoding="utf-8"))
    mindmem_interview()
    mindmem_pipeline(data)
    mindmem_schema(data)
    counts = mindmem_counts(data)
    configure_plots()
    mindmem_know_use(data)
    mindmem_gap_history(data, counts)
    mindmem_ablation(data, {s["name"]: s for s in data["main_results"]["systems"]})
    mindmem_derived(data, counts)


# ---------- 2.1 GPT-2：示意图（手写 SVG）与数据图（matplotlib） ----------

GPT2_PAPER = ROOT / "scripts/data/thinking-acting/gpt2-paper.json"
GPT2_RUN = ROOT / "scripts/data/thinking-acting/gpt2-zero-shot.json"
GPT2_NOTE = "数据：Radford 等《Language Models are Unsupervised Multitask Learners》（2019）"


def gpt2_task_as_text():
    """§2–§3：同一个语言模型，靠文本里的提示推断要做什么任务。"""
    body = text(480, 40, "任务也写成文本：模型只做一件事——续写", 22, weight="bold")
    body += text(480, 68, "橙色是“任务提示”，蓝色是给定的输入，绿色是模型续写出来、被当作答案的部分", 14, GRAY)
    rows = [
        ("翻译（§3.7）", [("示例对：english sentence = french sentence …", ORANGE),
                          ("The weather is nice today.", BLUE), (" =", ORANGE), (" 续写一句法语", TEAL)]),
        ("摘要（§3.6）", [("一整篇新闻……", BLUE), (" TL;DR:", ORANGE), (" 续写 100 个词元，取前 3 句", TEAL)]),
        ("阅读理解（§3.5）", [("文章 + 之前的问答", BLUE), (" Q: 新问题", BLUE), (" A:", ORANGE), (" 续写答案", TEAL)]),
        ("问答（§3.8）", [("示例问答对 …", ORANGE), (" Q: Who wrote …?", BLUE), (" A:", ORANGE), (" 续写答案", TEAL)]),
    ]
    y = 100
    for label, parts in rows:
        body += text(40, y + 30, label, 16, INK, "bold", "start")
        x = 190
        for value, color in parts:
            w = 24 + sum(14.5 if ord(ch) > 0x2E80 else 7.8 for ch in value.strip())
            fill = {ORANGE: "#fff7ed", BLUE: "#eff6ff", TEAL: "#f0fdfa"}[color]
            body += box(x, y + 8, w, 36, color, fill, dash=(color == TEAL), rx=8)
            body += text(x + w / 2, y + 32, value.strip(), 14, color, "bold" if color != BLUE else "normal")
            x += w + 8
        y += 62
    body += box(40, y + 10, 880, 70, GRAY, "#ffffff", rx=10)
    body += text(480, y + 38, "训练时看不到这些格式的标注：模型只是在 WebText 上预测下一个词元。", 15, SOFT)
    body += text(480, y + 62, "论文的赌注是，网页里本来就有足够多“自然出现的示范”，模型为了预测得更准会顺带学会这些任务。", 15, SOFT)
    svg("gpt2-task-as-text.svg", "GPT-2 把任务写成文本续写",
        "翻译、摘要、阅读理解、问答四种任务都写成一段文本：任务提示（如“=”、“TL;DR:”、“A:”）放在输入后面，"
        "模型续写出的部分被当作答案。训练时只做下一个词元预测，没有这些任务的标注。", y + 100, body)


def gpt2_scaling_plot(paper, run):
    t3 = paper["table3"]
    xs = [s["corrected_m"] for s in paper["sizes"]]
    names = [s["paper"] for s in paper["sizes"]]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5))
    ppl_cols = ["LAMBADA PPL", "WikiText2 PPL", "PTB PPL", "enwik8 BPB", "text8 BPC", "WikiText103 PPL", "1BW PPL"]
    colors = [ORANGE, BLUE, PURPLE, TEAL, "#0891b2", GRAY, RED]
    for col, color in zip(ppl_cols, colors):
        i = t3["columns"].index(col)
        ratio = [t3[n][i] / t3["sota"][i] for n in names]
        a1.plot(xs, ratio, "o-", color=color, lw=2, ms=5, label=col.replace(" PPL", "").replace(" BPB", "（BPB）").replace(" BPC", "（BPC）"))
    a1.axhline(1, color=INK, lw=1, ls="--", label="= 此前最好成绩（SOTA）")
    a1.set_xscale("log")
    a1.set_yscale("log")
    a1.set_xticks(xs, [f"{x}M" for x in xs])
    a1.minorticks_off()
    a1.set_ylim(0.025, 4)
    a1.set_yticks([0.05, 0.1, 0.2, 0.5, 1, 2, 3], ["0.05", "0.1", "0.2", "0.5", "1", "2", "3"])
    a1.set_xlabel("参数量（OpenAI 更正后的数字，对数坐标）")
    a1.set_ylabel("GPT-2 ÷ SOTA（越低越好，对数坐标）")
    a1.set_title("困惑度类指标：除 1BW 外都在 1542M 时降到 1 以下", fontsize=13)
    a1.legend(fontsize=9, ncol=2, loc="lower left", framealpha=0.95)
    a1.grid(alpha=0.25)
    acc_cols = [("LAMBADA ACC", ORANGE, "LAMBADA（加停用词过滤）"), ("CBT-CN ACC", BLUE, "CBT 普通名词"),
                ("CBT-NE ACC", PURPLE, "CBT 命名实体")]
    for col, color, label in acc_cols:
        i = t3["columns"].index(col)
        a2.plot(xs, [t3[n][i] for n in names], "o-", color=color, lw=2, ms=5, label=label)
        a2.axhline(t3["sota"][i], color=color, lw=1, ls=":")
    lam = run["lambada"]["acc"]
    a2.scatter([124], [lam["filtered"] * 100], marker="*", s=180, color=ORANGE, edgecolor=INK, zorder=5,
               label=f"本站复现 124M（近似过滤）{lam['filtered']:.1%}")
    a2.scatter([124], [lam["word"] * 100], marker="X", s=90, color="#fdba74", edgecolor=INK, zorder=5,
               label=f"本站复现 124M（整词贪心）{lam['word']:.1%}")
    a2.set_xscale("log")
    a2.set_xticks(xs, [f"{x}M" for x in xs])
    a2.minorticks_off()
    a2.set_ylim(25, 100)
    a2.set_xlabel("参数量（对数坐标）")
    a2.set_ylabel("准确率（%）；点线为各自的 SOTA")
    a2.set_title("准确率类指标：LAMBADA 一路上升，CBT 接近饱和", fontsize=13)
    a2.legend(fontsize=9, loc="lower right", framealpha=0.95)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, GPT2_NOTE + " 表 3；本站复现见 gpt2-zero-shot.py。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "gpt2-scaling.svg", "论文表 3：零样本语言建模指标随参数量的变化",
              "左：七个困惑度类指标除以此前 SOTA，1542M 时除 1BW 外都低于 1。右：LAMBADA 与 CBT 的准确率随参数量上升；"
              "星号和叉号是本站用 GPT-2 124M 在 OpenAI 版 LAMBADA 上的两种计分结果。")


def gpt2_lambada_plot(run):
    lam = run["lambada"]
    acc = lam["acc"]
    labels = [("first", "计分一：只看第一个词元"), ("word", "计分二：整个词逐词元贪心都对"),
              ("gen", "计分三：5 个候选词，不过滤"), ("filtered", "计分三：5 个候选词，过滤停用词")]
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ys = list(range(len(labels)))[::-1]
    for y, (key, label) in zip(ys, labels):
        color = ORANGE if key == "filtered" else BLUE
        ax.barh(y, acc[key] * 100, color=color, height=0.55)
        ax.text(acc[key] * 100 + 0.6, y, f"{acc[key]:.2%}", va="center", fontsize=11, color=INK)
    ax.set_yticks(ys, [label for _, label in labels])
    ax.axvline(45.99, color=RED, ls="--", lw=1.5)
    ax.text(46.6, 1.5, "论文表 3 的 117M：45.99%\n（论文说加了停用词过滤）", color=RED, fontsize=10.5, va="center")
    ax.set_xlim(0, 60)
    ax.set_xlabel(f"准确率（%），GPT-2 124M，OpenAI 版 LAMBADA 全部 {lam['n']} 条")
    ax.set_title("同一个模型、同一份数据，只换计分方式，准确率相差约 12 个百分点", fontsize=13)
    ax.grid(axis="x", alpha=0.25)
    fig.text(0.5, 0.01, "本站实验（gpt2-zero-shot.py）；停用词过滤是本站的近似，论文没有公布细节。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_plot(fig, "gpt2-lambada-scoring.svg", "GPT-2 124M 在 LAMBADA 上的四种计分",
              "同一个 124M 模型在 OpenAI 版 LAMBADA 全部 5153 条上："
              + "；".join(f"{label} {acc[key]:.2%}" for key, label in labels) + "。红色虚线是论文表 3 的 45.99%。")


def gpt2_summary_plot(paper):
    t4 = paper["table4_rouge"]
    order = ["Bottom-Up Sum", "Lede-3", "Seq2Seq + Attn", "GPT-2 TL;DR:", "Random-3", "GPT-2 no hint"]
    names = {"Bottom-Up Sum": "Bottom-Up Sum（有监督 SOTA）", "Lede-3": "Lede-3（取文章前 3 句）",
             "Seq2Seq + Attn": "Seq2Seq + 注意力（有监督）", "GPT-2 TL;DR:": "GPT-2，文末加 TL;DR:",
             "Random-3": "随机抽文章里 3 句", "GPT-2 no hint": "GPT-2，不加提示"}
    vals = [t4[n][3] for n in order]
    colors = [GRAY, GRAY, GRAY, ORANGE, "#94a3b8", "#fdba74"]
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    ys = list(range(len(order)))[::-1]
    ax.barh(ys, vals, color=colors, height=0.6)
    for y, v in zip(ys, vals):
        ax.text(v + 0.4, y, f"{v:.2f}", va="center", fontsize=11)
    ax.set_yticks(ys, [names[n] for n in order])
    i_tldr, i_rand, i_none = order.index("GPT-2 TL;DR:"), order.index("Random-3"), order.index("GPT-2 no hint")
    ax.text(24.6, ys[i_tldr], f"← 比随机抽 3 句只高 {vals[i_tldr] - vals[i_rand]:.2f}", va="center", fontsize=10.5, color=ORANGE)
    ax.text(18.4, ys[i_none], f"← 去掉 TL;DR: 后低了 {vals[i_tldr] - vals[i_none]:.2f}", va="center", fontsize=10.5, color=RED)
    ax.set_xlim(0, 38)
    ax.set_xlabel("ROUGE F1 三项平均（R-AVG），CNN / Daily Mail")
    ax.set_title("摘要：真正的发现是“一句提示能切换行为”，不是分数", fontsize=13)
    ax.grid(axis="x", alpha=0.25)
    fig.text(0.5, 0.01, GPT2_NOTE + " 表 4。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_plot(fig, "gpt2-summarization.svg", "论文表 4：摘要任务的 ROUGE",
              "R-AVG：Bottom-Up Sum 32.75，Lede-3 31.55，Seq2Seq + 注意力 23.99，GPT-2 加 TL;DR: 21.40，"
              "随机抽 3 句 20.98，GPT-2 不加提示 15.03。")


def gpt2_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    paper = json.loads(GPT2_PAPER.read_text(encoding="utf-8"))
    run = json.loads(GPT2_RUN.read_text(encoding="utf-8"))
    gpt2_task_as_text()
    configure_plots()
    gpt2_scaling_plot(paper, run)
    gpt2_lambada_plot(run)
    gpt2_summary_plot(paper)


# ---------- 2.2 Kaplan 规模定律 与 2.4 Chinchilla：示意图与数据图 ----------

KAPLAN_PAPER = ROOT / "scripts/data/thinking-acting/kaplan-paper.json"
CHIN_PAPER = ROOT / "scripts/data/thinking-acting/chinchilla-paper.json"
SCALING_LAB = ROOT / "scripts/data/thinking-acting/scaling-law-lab.json"
KAPLAN_NOTE = "数据：Kaplan 等《Scaling Laws for Neural Language Models》（2020）表 5、表 6"
CHIN_NOTE = "数据：Hoffmann 等《Training Compute-Optimal Large Language Models》（2022）"
LAB_NOTE = "本站实验：scaling-law-lab.py，唐诗语料、2 层代理模型，5 个种子"
WIDTH_COLORS = ["#94a3b8", "#64748b", "#0891b2", "#2563eb", "#7c3aed", "#c026d3", "#b45309", "#b91c1c", "#172033"]


def kaplan_argument():
    """论文的论证链：三条观测 → 两个合成公式 → 固定算力下的最优分配；底部列出它依赖的四个前提。"""
    body = text(480, 40, "Kaplan 2020 的论证链：从几条直线推出“该把算力花在哪里”", 22, weight="bold")
    obs = [("L(N)：§3", "损失 ∝ N^-0.076", "N 不含嵌入，数据给足"),
           ("L(D)：§3", "损失 ∝ D^-0.095", "早停，模型给足"),
           ("L(N, S)：§5", "学习曲线也是幂律", "步数 S 换成 S_min"),
           ("B_crit(L)：§5.1", "临界批量只看损失", "≈ 2.1e8 / L^4.8 token")]
    for i, (t, a, b) in enumerate(obs):
        x = 40 + i * 225
        body += card(x, 70, 205, 110, t, [a, b], BLUE, 17, 14, 22)
    body += box(150, 220, 300, 82, TEAL, "#f0fdfa")
    body += text(300, 252, "L(N, D)：§4，过拟合的规律", 16, TEAL, "bold")
    body += text(300, 280, "模型 ×8，数据只需 ×5", 14, SOFT)
    body += box(510, 220, 300, 82, TEAL, "#f0fdfa")
    body += text(660, 252, "L(N, S, B)：附录 B", 16, TEAL, "bold")
    body += text(660, 280, "给定 N 和步数，损失可以预测", 14, SOFT)
    for x1, x2 in [(142, 260), (367, 300), (592, 620), (817, 700)]:
        body += arrow(x1, 182, x2, 216, GRAY, 2)
    body += box(230, 340, 500, 92, ORANGE, "#fff7ed")
    body += text(480, 372, "固定算力 C，求损失最低的 (N, S)：§6", 17, ORANGE, "bold")
    body += text(480, 400, "N ∝ C^0.73，D ∝ C^0.27；训练停在收敛损失之上约 10%", 15, SOFT)
    body += arrow(300, 304, 400, 336, GRAY, 2) + arrow(660, 304, 560, 336, GRAY, 2)
    body += text(480, 470, "这条链成立，需要四个前提（括号里是后来的结果）", 16, INK, "bold")
    prem = [("P1 幂律能外推", "（大体成立）"), ("P2 学习率调度无关紧要", "（Chinchilla 质疑）"),
            ("P3 N 不算嵌入", "（被指是 0.73 的主因）"), ("P4 数据不重复、用不完", "（2024 年后吃紧）")]
    for i, (a, b) in enumerate(prem):
        x = 40 + i * 225
        body += box(x, 490, 205, 66, RED if i in (1, 2) else GRAY, "#ffffff", dash=True)
        body += text(x + 102, 518, a, 15, INK, "bold")
        body += text(x + 102, 542, b, 13, SOFT)
    svg("kaplan-argument.svg", "Kaplan 2020 的论证链",
        "四条观测（L(N)、L(D)、学习曲线 L(N,S)、临界批量 B_crit(L)）合成过拟合公式 L(N,D) 与 L(N,S,B)，"
        "再在固定算力下求最优，得到 N ∝ C^0.73、D ∝ C^0.27。底部是四个前提：幂律能外推、学习率调度无关紧要、"
        "N 不算嵌入、数据不重复。", 580, body)


def lab_load():
    lab = json.loads(SCALING_LAB.read_text(encoding="utf-8"))
    P = {int(k): v for k, v in lab["params"].items()}
    tps, seeds = lab["tokens_per_step"], lab["seeds"]
    long = {}
    for key, curve in lab["long"].items():
        d, s = map(int, key.split("|"))
        long[(d, s)] = {int(k): v for k, v in curve.items()}
    return lab, P, tps, seeds, long


def lab_avg_curve(long, seeds, d):
    steps = sorted(set.intersection(*(set(long[(d, s)]) for s in seeds)))
    return steps, [sum(long[(d, s)][st] for s in seeds) / len(seeds) for st in steps]


def kaplan_lab_plot():
    lab, P, tps, seeds, long = lab_load()
    widths = lab["widths"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5))
    env = {}
    for d, color in zip(widths, WIDTH_COLORS):
        steps, ys = lab_avg_curve(long, seeds, d)
        keep = [i for i, st in enumerate(steps) if st >= 8]
        toks = [steps[i] * tps for i in keep]
        ys = [ys[i] for i in keep]
        a1.plot(toks, ys, color=color, lw=1.8, label=f"宽度 {d}（N = {P[d] / 1e3:.0f}K）")
        comp = [6 * P[d] * t for t in toks]
        a2.plot(comp, ys, color=color, lw=1.8)
        for c, y in zip(comp, ys):
            env[c] = min(env.get(c, 9), y)
    for target in (5.2, 4.9):
        a1.axhline(target, color=GRAY, lw=1, ls=":")
        a1.text(9e3, target + 0.03, f"损失 {target}", fontsize=9.5, color=GRAY)
    a1.set_xscale("log")
    a1.set_xlim(8e3, 2.6e6)
    a1.set_ylim(4.5, 7.2)
    a1.set_xlabel("已读 token 数（对数坐标）")
    a1.set_ylabel("验证损失（nats / token，5 个种子平均）")
    a1.set_title("样本效率：越大的模型，到达同一损失读的 token 越少", fontsize=13)
    a1.legend(fontsize=8.5, ncol=2, loc="upper right", framealpha=0.95)
    a1.grid(alpha=0.25)
    for C in lab["budgets"]:
        a2.axvline(C, color="#cbd5e1", lw=0.8, zorder=0)
    a2.set_xscale("log")
    a2.set_xlim(2e9, 1e12)
    a2.set_ylim(4.5, 7.2)
    a2.set_xlabel("训练算力 C = 6·N·D（FLOPs，对数坐标）；竖线是 7 档预算")
    a2.set_ylabel("验证损失")
    a2.set_title("同一批曲线按算力摆放：每档算力里最低的那条在换人", fontsize=13)
    a2.grid(alpha=0.25)
    fig.text(0.5, 0.005, LAB_NOTE + "；所有宽度共用一条长度 4212 步的余弦调度，途中读数。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "kaplan-lab-curves.svg", "本站实验：9 个宽度的学习曲线",
              "左：横轴为已读 token 数，宽度 8 到 128 的验证损失；越宽的模型到达损失 5.2 和 4.9 所需 token 越少。"
              "右：同样的曲线横轴换成训练算力 6ND，每档算力里损失最低的宽度随算力增大而变宽。")


def kaplan_allocation_plot():
    kap = json.loads(KAPLAN_PAPER.read_text(encoding="utf-8"))
    chi = json.loads(CHIN_PAPER.read_text(encoding="utf-8"))
    C = kap["gpt3"]["C"]
    cmin = C / kap["pf_day"] / 2
    t6 = kap["table6"]
    nk, dk = t6["N_e"] * cmin ** t6["p_N"], t6["D_e"] * cmin ** t6["p_D"]
    p = chi["besiroglu_refit"]
    G = (p["alpha"] * p["A"] / (p["beta"] * p["B"])) ** (1 / (p["alpha"] + p["beta"]))
    nc = G * (C / 6) ** (p["beta"] / (p["alpha"] + p["beta"]))
    dc = C / (6 * nc)
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    Ns = [10 ** (9 + i / 20) for i in range(0, 61)]
    ax.plot(Ns, [C / 6 / n for n in Ns], color=GRAY, lw=1.5, ls="--", label="6ND = 3.14e23（GPT-3 的总算力）")
    for ratio, ls, x0 in [(1, ":", 5e11), (20, "-.", 6e9)]:
        ax.plot(Ns, [ratio * n for n in Ns], color="#cbd5e1", lw=1.2, ls=ls)
        ax.text(x0, ratio * x0 * 1.3, f"每个参数 {ratio} 个 token", fontsize=9.5, color=GRAY, ha="center")
    pts = [(nk, dk, ORANGE, "Kaplan 表 6 的配方", f"{nk / 1e9:.0f}B 参数 / {dk / 1e9:.0f}B token"),
           (175e9, 300e9, INK, "GPT-3 实际", "175B / 300B"),
           (nc, dc, TEAL, "Chinchilla 式（Besiroglu 重新拟合）", f"{nc / 1e9:.0f}B / {dc / 1e12:.1f}T")]
    for n, d, color, label, note in pts:
        ax.scatter([n], [d], s=110, color=color, edgecolor="white", zorder=5, label=label)
        ax.annotate(note, (n, d), xytext=(10, 8), textcoords="offset points", fontsize=10.5, color=color)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e9, 1e12)
    ax.set_ylim(5e10, 3e13)
    ax.set_xlabel("参数量 N（对数坐标）")
    ax.set_ylabel("训练 token 数 D（对数坐标）")
    ax.set_title("同一份算力的三种花法：GPT-3 的选择落在两套定律之间", fontsize=13)
    ax.legend(fontsize=9.5, loc="upper right", framealpha=0.95)
    ax.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, KAPLAN_NOTE + "；GPT-3 论文表 2.1、D.1；Besiroglu 等（2024）表 1。计算见 kaplan-scaling-laws.py。",
             ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "kaplan-gpt3-budget.svg", "GPT-3 的算力按两套定律怎么分",
              f"在 6ND = 3.14e23 这条等算力线上：Kaplan 表 6 给出约 {nk / 1e9:.0f}B 参数、{dk / 1e9:.0f}B token；"
              f"GPT-3 实际是 175B、300B；按 Chinchilla 式（Besiroglu 重新拟合）约 {nc / 1e9:.0f}B、{dc / 1e12:.1f}T。")


def kaplan_contradiction_plot():
    kap = json.loads(KAPLAN_PAPER.read_text(encoding="utf-8"))
    t5, t6, e67 = kap["table5"], kap["table6"], kap["eq67"]
    Cs = [10 ** (-6 + i / 20) for i in range(0, 261)]
    Lc = [(t5["C_c_min_pfday"] / c) ** t5["alpha_C_min"] for c in Cs]
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.plot(Cs, Lc, color=BLUE, lw=2.2, label="L(C_min)：算力最优前沿，∝ C^-0.050")
    for coef, ex, color, label in [(t6["D_e"], t6["p_D"], ORANGE, "数据受限：D = 2e10·C^0.27（表 6）"),
                                   (e67["D_coef"], e67["D_exp"], RED, "数据受限：D = 4e10·C^0.26（式 6.7）")]:
        Ld = [(t5["D_c"] / (coef * c ** ex)) ** t5["alpha_D"] for c in Cs]
        ax.plot(Cs, Ld, color=color, lw=1.8, ls="--", label=label)
        x = (t5["alpha_C_min"] * __import__("math").log(t5["C_c_min_pfday"]) - t5["alpha_D"] * __import__("math").log(t5["D_c"] / coef)) / (t5["alpha_C_min"] - t5["alpha_D"] * ex)
        cx = __import__("math").exp(x)
        lx = (t5["C_c_min_pfday"] / cx) ** t5["alpha_C_min"]
        ax.scatter([cx], [lx], s=80, color=color, zorder=5)
        ax.annotate(f"交点 {cx:.1e} PF-days\nL ≈ {lx:.2f}", (cx, lx), xytext=(-150, -42), textcoords="offset points",
                    fontsize=10, color=color, arrowprops=dict(arrowstyle="-", color=color, lw=0.8))
    for name, c in [("GPT-3", kap["gpt3"]["C"]), ("Chinchilla", kap["later_compute"]["Chinchilla"]),
                    ("Llama 3 405B", kap["later_compute"]["Llama 3 405B"])]:
        cp = c / kap["pf_day"]
        ax.axvline(cp, color="#94a3b8", lw=1, ls=":")
        ax.text(cp * 1.15, 3.6, name, rotation=90, fontsize=9.5, color=GRAY, va="top")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e-6, 1e7)
    ax.set_ylim(1.2, 4.2)
    ax.set_yticks([1.5, 2, 2.5, 3, 4], ["1.5", "2", "2.5", "3", "4"])
    ax.minorticks_off()
    ax.set_xlabel("训练算力（PF-days，对数坐标）；竖线：后来几个模型的总算力（只标横坐标）")
    ax.set_ylabel("WebText2 损失（nats / token，对数坐标）")
    ax.set_title("§6.3 的“矛盾”：两条外推线迟早相交，交点位置对常数很敏感", fontsize=13)
    ax.legend(fontsize=9.5, loc="lower left", framealpha=0.95)
    ax.grid(alpha=0.25)
    fig.text(0.5, 0.005, KAPLAN_NOTE + "、式 (6.7)；竖线位置来自 GPT-3、Chinchilla、Llama 3 论文。计算见 kaplan-scaling-laws.py。",
             ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "kaplan-contradiction.svg", "Kaplan §6.3：算力前沿与数据受限线的交点",
              "蓝线是 L(C_min) 前沿；两条虚线是“数据只按算力的 0.27 或 0.26 次方增长”时的损失下限，分别取表 6 和式 (6.7) 的系数。"
              "两种取法的交点相差约 10 倍：约 1.1e4 与 1.1e5 PF-days。")


def kaplan_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    kaplan_argument()
    configure_plots()
    kaplan_lab_plot()
    kaplan_allocation_plot()
    kaplan_contradiction_plot()


def chinchilla_allocation_plot():
    chi = json.loads(CHIN_PAPER.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    Ns = [10 ** (8.5 + i / 20) for i in range(0, 71)]
    for ratio, ls, label, x0 in [(1, ":", "1", 1.2e12), (20, "-.", "20（Chinchilla）", 2.2e11), (200, ":", "200", 2.2e10),
                                 (2000, ":", "2000", 2.2e9)]:
        ax.plot(Ns, [ratio * n for n in Ns], color="#cbd5e1", lw=1.2, ls=ls)
        ax.text(x0, ratio * x0 * 1.35, f"每个参数 {label} 个 token", fontsize=9, color=GRAY, ha="center")
    offsets = {"LaMDA": (-44, -4), "GPT-3": (-40, 6), "Jurassic": (6, 6), "Gopher": (6, -12), "MT-NLG 530B": (6, -12),
               "Chinchilla": (8, -4)}
    for name, n, d in chi["table1"]:
        color = TEAL if name == "Chinchilla" else ORANGE
        ax.scatter([n], [d], s=80, color=color, edgecolor="white", zorder=5)
        ax.annotate(name, (n, d), xytext=offsets[name], textcoords="offset points", fontsize=9.5, color=color)
    shown = {"LLaMA 7B", "LLaMA 65B", "Llama 2 7B", "Llama 3 8B", "Llama 3 405B", "Gemma 3 1B", "DeepSeek-V3"}
    for name, total, active, d in chi["later_models"]:
        if name not in shown:
            continue
        ax.scatter([total], [d], s=55, marker="D", color=BLUE, edgecolor="white", zorder=4)
        off = {"LLaMA 65B": (-68, 5), "Llama 3 405B": (-40, 7), "DeepSeek-V3": (-24, -15)}.get(name, (6, 4))
        ax.annotate(name, (total, d), xytext=off, textcoords="offset points", fontsize=8.8, color=BLUE)
        if active:
            ax.scatter([active], [d], s=55, marker="D", facecolor="white", edgecolor=BLUE, zorder=4)
            ax.annotate(name + "（激活参数）", (active, d), xytext=(6, -13), textcoords="offset points", fontsize=8.5, color=BLUE)
            ax.plot([active, total], [d, d], color=BLUE, lw=0.8, ls=":")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(5e8, 2e12)
    ax.set_ylim(1e11, 4e13)
    ax.set_xlabel("参数量 N（对数坐标）")
    ax.set_ylabel("训练 token 数 D（对数坐标）")
    ax.set_title("2022 年以前的大模型都停在约 3000 亿 token；之后小模型越训越久", fontsize=13)
    ax.scatter([], [], s=80, color=ORANGE, label="论文表 1：当时的大模型")
    ax.scatter([], [], s=80, color=TEAL, label="Chinchilla")
    ax.scatter([], [], s=55, marker="D", color=BLUE, label="后来的模型（空心：MoE 的激活参数）")
    ax.legend(fontsize=9.5, loc="lower left", framealpha=0.95)
    ax.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, CHIN_NOTE + " 表 1；后来的模型见各自技术报告（chinchilla.py 列出出处）。", ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "chinchilla-allocations.svg", "大模型的参数量与训练 token 数",
              "论文表 1 的 LaMDA、GPT-3、Jurassic、Gopher、MT-NLG 都在 1700 亿到 3000 亿 token；Chinchilla 70B 用了 1.4 万亿。"
              "后来的 Llama 3 8B 每个参数约 1875 个 token，DeepSeek-V3 按全部参数约 22、按激活参数约 400。")


def chinchilla_lab_plot():
    lab, P, tps, seeds, long = lab_load()
    widths, budgets = lab["widths"], lab["budgets"]
    matched = {}
    for key, v in lab["matched"].items():
        d, s, k = map(int, key.split("|"))
        matched.setdefault((d, k), []).append(v)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5))
    cmap = plt.get_cmap("viridis")
    for k, C in enumerate(budgets):
        pts = sorted((P[d], sum(matched[(d, k)]) / len(matched[(d, k)])) for d in widths if (d, k) in matched)
        color = cmap(k / (len(budgets) - 1) * 0.85)
        a1.plot([n for n, _ in pts], [l for _, l in pts], "o-", color=color, lw=1.6, ms=4, label=f"C = {C:.1e}")
        n_opt, l_opt = lab["matched_optima"][k]
        a1.scatter([n_opt], [l_opt], marker="*", s=150, color=color, edgecolor=INK, zorder=5)
    a1.set_xscale("log")
    a1.set_ylim(4.35, 5.6)
    a1.set_xlabel("参数量 N（全部参数，对数坐标）")
    a1.set_ylabel("验证损失（5 个种子平均）")
    a1.set_title("匹配调度：每档算力一条 IsoFLOP 曲线，星号是抛物线最低点", fontsize=12.5)
    a1.legend(fontsize=8.5, loc="upper right", framealpha=0.95)
    a1.grid(alpha=0.25)
    import math
    for key, color, name, a in [("long_optima", ORANGE, "长调度途中读数", lab["long_a"]),
                                ("matched_optima", TEAL, "每档单独训练、调度匹配", lab["matched_a"])]:
        ns = [n for n, _ in lab[key]]
        a2.plot(budgets, ns, "o", color=color, ms=7, label=f"{name}：a = {a:.2f}")
        lx = [math.log(c) for c in budgets]
        ly = [math.log(n) for n in ns]
        mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
        slope = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / sum((x - mx) ** 2 for x in lx)
        a2.plot(budgets, [math.exp(my + slope * (x - mx)) for x in lx], color=color, lw=1.5)
    for C, (nl, _), (nm, _) in zip(budgets, lab["long_optima"], lab["matched_optima"]):
        a2.annotate(f"×{nl / nm:.2f}", (C, (nl * nm) ** 0.5), xytext=(4, 0), textcoords="offset points", fontsize=9, color=GRAY, va="center")
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_xticks([5e10, 1e11, 2e11, 4e11], ["5e10", "1e11", "2e11", "4e11"])
    a2.set_yticks([2e4, 3e4, 4e4, 6e4, 8e4], ["2 万", "3 万", "4 万", "6 万", "8 万"])
    a2.minorticks_off()
    a2.set_xlabel("训练算力 C（FLOPs，对数坐标）")
    a2.set_ylabel("最优参数量 N_opt（对数坐标）")
    a2.set_title("长调度读数把最优点整体推大 1.3–1.6 倍，斜率却没变陡", fontsize=12.5)
    a2.legend(fontsize=9.5, loc="upper left", framealpha=0.95)
    a2.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, LAB_NOTE + "；两组训练读同一组 batch，只有余弦调度的长度不同。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "chinchilla-lab-isoflop.svg", "本站实验：两种读法下的最优参数量",
              f"左：匹配调度下 7 档算力的 IsoFLOP 曲线与最低点。右：最优参数量随算力的变化，长调度读数 a = {lab['long_a']:.2f}，"
              f"匹配调度 a = {lab['matched_a']:.2f}；每档的比值在 1.29 到 1.62 之间。")


def chinchilla_bias_plot():
    lab, P, tps, seeds, long = lab_load()
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    widths = lab["widths"]
    for f, gap, d, C in lab["readout_bias"]:
        ax.scatter([f], [gap], s=40, color=WIDTH_COLORS[widths.index(d)], edgecolor="white", zorder=4)
    for d, color in zip(widths, WIDTH_COLORS):
        ax.scatter([], [], s=40, color=color, label=f"宽度 {d}")
    ax.axhline(0, color=INK, lw=1)
    ax.axvspan(0.1, 0.5, color="#fff7ed", zorder=0)
    ax.text(0.2, 0.235, "学习率还停在高处：读数偏高 0.13～0.18", fontsize=10, color=ORANGE, ha="center")
    ax.text(0.0035, -0.24, "只训几十步：匹配调度过早降学习率，反而更差", fontsize=10, color=BLUE)
    ax.set_xscale("log")
    ax.set_xlim(0.003, 0.6)
    ax.set_ylim(-0.3, 0.27)
    ax.set_xlabel("读数时已走完长调度的比例（对数坐标）")
    ax.set_ylabel("长调度读数 − 匹配调度结果（nats）")
    ax.set_title("同样的步数和数据，只因调度没走完，读数就偏高", fontsize=13)
    ax.legend(fontsize=8.5, ncol=3, loc="lower right", framealpha=0.95)
    ax.grid(alpha=0.25)
    fig.text(0.5, 0.005, LAB_NOTE + "；每个点是一个（宽度，算力）组合的 5 个种子平均。", ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_plot(fig, "chinchilla-readout-bias.svg", "长调度途中读数的偏差",
              "横轴是读数时走完长调度的比例，纵轴是长调度读数减去调度匹配的同步数训练结果。比例在 10% 到 50% 时读数平均偏高约 0.13 到 0.18；"
              "比例低于 2% 的点（只训几十步的大模型）反而是匹配调度更差。")


def chinchilla_interval_plot():
    lab = json.loads(SCALING_LAB.read_text(encoding="utf-8"))
    chi = json.loads(CHIN_PAPER.read_text(encoding="utf-8"))
    t2 = chi["table2"]
    b = chi["besiroglu_refit"]
    rows = [("论文：第一种做法", t2["Approach 1"], GRAY),
            ("论文：第二种做法（IsoFLOP）", t2["Approach 2"], GRAY),
            ("论文：第三种做法（拟合 L(N,D)）", t2["Approach 3"], RED),
            ("Besiroglu 等重新拟合（±1.28 个标准误）", [b["a"], b["a"] - 1.28 * 0.018, b["a"] + 1.28 * 0.018], TEAL),
            ("本站：第三种做法，Huber 原样交给 L-BFGS", [lab["approach3"]["a"], *lab["boot_raw"]], RED),
            ("本站：第三种做法，Huber 除以 δ", [lab["approach3"]["a"], *lab["boot_scaled"]], TEAL),
            ("本站：IsoFLOP，逐个种子的范围", [lab["matched_a"], min(lab["matched_a_seeds"]), max(lab["matched_a_seeds"])], BLUE)]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ys = list(range(len(rows)))[::-1]
    for y, (label, (mid, lo, hi), color) in zip(ys, rows):
        ax.plot([lo, hi], [y, y], color=color, lw=5, solid_capstyle="butt", alpha=0.8)
        ax.scatter([mid], [y], s=50, color=INK, zorder=5)
        ax.text(hi + 0.008, y, f"{lo:.3f} – {hi:.3f}", va="center", fontsize=9.5, color=color)
    ax.axhline(2.5, color="#cbd5e1", lw=1)
    ax.text(0.65, 3.0, "上：Chinchilla 论文与复核\n（MassiveText，7000 万到 160 亿参数）", fontsize=9, color=GRAY, va="center")
    ax.text(0.65, 2.0, "下：本站唐诗代理模型（1 万到 52 万参数），\n数值不能和上面直接比", fontsize=9, color=GRAY, va="center")
    ax.set_yticks(ys, [r[0] for r in rows])
    ax.set_xlim(0.4, 0.84)
    ax.set_xlabel("指数 a（N_opt ∝ C^a）；横条是 80% 区间或范围，黑点是点估计")
    ax.set_title("“0.454–0.455”这样窄的区间，多半是优化器提前停下的痕迹", fontsize=13)
    ax.grid(axis="x", alpha=0.25)
    fig.text(0.5, 0.005, "数据：Chinchilla 论文表 2；Besiroglu 等（2024）表 1；本站实验 scaling-law-lab.py（5 个种子）。", ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_plot(fig, "chinchilla-intervals.svg", "指数 a 的区间：论文、复核与本站实验",
              "论文第三种做法报告 a 的区间 0.454–0.455；Besiroglu 等重新拟合得 0.513，标准误 0.018。本站同一组数据："
              f"Huber 损失原样交给 L-BFGS，自助法区间 {lab['boot_raw'][0]:.3f}–{lab['boot_raw'][1]:.3f}；"
              f"除以 δ 后为 {lab['boot_scaled'][0]:.3f}–{lab['boot_scaled'][1]:.3f}。")


def chinchilla_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    configure_plots()
    chinchilla_allocation_plot()
    chinchilla_lab_plot()
    chinchilla_bias_plot()
    chinchilla_interval_plot()


# ---------- 2.0 Scaling Law 导读：时间线（手写 SVG）与前沿（matplotlib） ----------

def scaling_timeline():
    """2017–2026：规模定律的几次转向，以及本专题各章在哪里。"""
    body = text(480, 40, "规模定律九年：一条主线，三次改写目标函数", 22, weight="bold")
    events = [
        ("2017", "Hestness 等", "翻译、语言模型、图像、语音上都测到幂律", GRAY, ""),
        ("2019.02", "GPT-2", "越大越好，所有模型仍欠拟合", BLUE, "2.1"),
        ("2020.01", "Kaplan 等", "N ∝ C^0.73：多出来的算力主要给模型", BLUE, "2.2"),
        ("2020.05", "GPT-3", "175B 参数、300B token，照这个思路下注", BLUE, "2.3"),
        ("2022.03", "Chinchilla", "参数和数据同比例增长，约每参数 20 个 token", TEAL, "2.4"),
        ("2023", "LLaMA、GPT-4", "为推理成本过度训练小模型；用小模型预测大模型的最终损失", TEAL, ""),
        ("2024", "数据墙", "公开人类文本约 300T token；Llama 3 已用 15.6T", ORANGE, ""),
        ("2024.09", "o1", "性能随强化学习算力和推理时计算平滑提升", RED, "2.6"),
        ("2025.01", "DeepSeek-R1", "公开的强化学习推理配方", RED, "3.1"),
        ("2025–26", "RL 与推理的规模定律", "ScaleRL 的 S 形曲线；把推理采样算进预算的 Train-to-Test", RED, "2.6"),
    ]
    y0, gap = 86, 42
    body += f'<path d="M150 {y0 - 10}L150 {y0 + gap * (len(events) - 1) + 10}" stroke="#cbd5e1" stroke-width="3"/>'
    for i, (yr, title, sub, color, ch) in enumerate(events):
        y = y0 + i * gap
        body += text(130, y + 5, yr, 14, SOFT, anchor="end")
        body += f'<circle cx="150" cy="{y}" r="7" fill="{color}"/>'
        body += text(172, y + 6, title, 16, color, "bold", "start")
        body += text(360, y + 6, sub, 14, SOFT, anchor="start")
        if ch:
            body += box(860, y - 13, 60, 26, color, "#ffffff", rx=13)
            body += text(890, y + 5, ch, 13, color, "bold")
    yb = y0 + gap * len(events) + 6
    body += text(480, yb, "蓝：训练算力优先给模型　绿：参数与数据一起长，再为推理过度训练　橙：数据不再取之不尽　红：算力转向强化学习与推理", 13, SOFT)
    body += text(480, yb + 24, "右侧标签是本书讲到它的章节", 13, SOFT)
    svg("scaling-overview-timeline.svg", "规模定律 2017–2026 的时间线",
        "2017 年 Hestness 等测到多领域幂律；2019 GPT-2；2020 年 Kaplan 规模定律与 GPT-3；2022 年 Chinchilla；"
        "2023 年 LLaMA 过度训练小模型、GPT-4 预测最终损失；2024 年数据墙与 o1 的推理时计算；2025 年 DeepSeek-R1；"
        "2025 到 2026 年强化学习与推理的规模定律。", yb + 48, body)


def scaling_frontier_plot():
    import math
    E, A, B, al, be = 1.8172, 482.01, 2085.43, 0.3478, 0.3658
    G = (al * A / (be * B)) ** (1 / (al + be))
    Cs = [10 ** (18 + i / 10) for i in range(0, 111)]
    Ns = [G * (c / 6) ** (be / (al + be)) for c in Cs]
    Ds = [c / 6 / n for c, n in zip(Cs, Ns)]
    Ls = [E + A / n ** al + B / d ** be for n, d in zip(Ns, Ds)]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5))
    a1.plot(Cs, Ls, color=BLUE, lw=2.2, label="算力最优前沿上的损失")
    a1.axhline(E, color=RED, lw=1.5, ls="--", label=f"不可降的部分 E = {E:.2f}")
    a1.fill_between(Cs, [E] * len(Cs), Ls, color=BLUE, alpha=0.08)
    for c in (1e21, 1e24, 1e27):
        i = min(range(len(Cs)), key=lambda j: abs(Cs[j] - c))
        a1.annotate(f"可降部分 {Ls[i] - E:.2f}", (Cs[i], Ls[i]), xytext=(8, 10), textcoords="offset points", fontsize=10, color=BLUE)
        a1.scatter([Cs[i]], [Ls[i]], s=30, color=BLUE, zorder=5)
    a1.set_xscale("log")
    a1.set_ylim(1.7, 3.2)
    a1.set_xlim(1e18, 1e29)
    a1.set_xlabel("训练算力 C（FLOPs，对数坐标）")
    a1.set_ylabel("预测损失（nats / token）")
    a1.set_title("算力 ×10，可降部分只剩 0.66；减半要 ×49", fontsize=13)
    a1.legend(fontsize=10, loc="upper right", framealpha=0.95)
    a1.grid(alpha=0.25)
    a2.plot(Cs, Ds, color=TEAL, lw=2.2, label="算力最优的训练 token 数")
    a2.axhspan(100e12, 1000e12, color=ORANGE, alpha=0.12)
    a2.axhline(300e12, color=ORANGE, lw=1.5, ls="--", label="公开人类文本存量估计 ~300T（90% 区间 100T–1000T）")
    for name, c, d in [("Chinchilla", 5.76e23, 1.4e12), ("Llama 3 405B", 3.8e25, 15.6e12)]:
        a2.scatter([c], [d], s=60, color=INK, zorder=5)
        a2.annotate(name, (c, d), xytext=(-10, 10), textcoords="offset points", fontsize=10, ha="right")
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_ylim(1e10, 3e15)
    a2.set_xlim(1e18, 1e29)
    a2.set_xlabel("训练算力 C（FLOPs，对数坐标）")
    a2.set_ylabel("训练 token 数（对数坐标）")
    a2.set_title("同一条前沿要的数据，在约 4e28 FLOPs 撞上存量估计", fontsize=13)
    a2.legend(fontsize=9.5, loc="upper left", framealpha=0.95)
    a2.grid(alpha=0.25, which="both")
    fig.text(0.5, 0.005, "规模定律：Besiroglu 等（2024）对 Chinchilla 数据的重新拟合；数据存量：Epoch（Villalobos 等）的估计。计算见 scaling-law-overview.py。",
             ha="center", fontsize=9.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save_plot(fig, "scaling-overview-frontier.svg", "算力最优前沿：回报递减与数据需求",
              "左：沿算力最优前沿，预测损失趋近不可降的 1.82，可降部分在 1e21、1e24、1e27 FLOPs 时分别约 0.49、0.14、0.04。"
              "右：同一前沿需要的训练 token 数随算力增长，在约 4e28 FLOPs 达到公开文本存量估计的 300 万亿 token。")


def scaling_overview_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    scaling_timeline()
    configure_plots()
    scaling_frontier_plot()


# ---------- 1.1 Transformer：手写 SVG（无第三方依赖） ----------
# 与上面的 svg()/text() 分开：这一组不加箭头标记、字号下限 14，保持原有输出不变。

def plain_svg(name, title, description, height, body, width=960):
    document = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>
<rect width="{width}" height="{height}" rx="16" fill="#f8fafc"/>
<g font-family='{FONT}' fill="{INK}" text-anchor="middle">{body}</g></svg>'''
    ET.fromstring(document)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(document + "\n", encoding="utf-8")


def plain_text(x, y, value, size=16, color=INK, weight="normal", anchor="middle"):
    size = max(size, 14)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(value)}</text>')


def seg(x1, y1, x2, y2, color=GRAY, width=1.5, dash=False):
    extra = ' stroke-dasharray="6 5"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{extra}/>'


# 与 docs/public/thinking-and-acting/code/transformer.py 的 attention_share 保持一致
def attention_share(n, d):
    return n / (n + 6 * d)


def transformer_n_vs_d():
    L, R, T, B = 110, 900, 90, 470          # 绘图区
    xmin, xmax = 1, 6                        # log10(n)：10 … 1,000,000
    X = lambda n: L + (log10(n) - xmin) / (xmax - xmin) * (R - L)
    Y = lambda p: B - p * (B - T)
    body = plain_text(480, 40, "一层 Transformer 里，花在 n² 项（打分与加权求和）上的计算占比", 21, INK, "bold")
    body += plain_text(480, 66, "占比 = n / (n + 6d)；n 为序列长度，d 为模型宽度；不计因果掩码可跳过的一半", 15, GRAY)
    # 网格与坐标轴
    for p in (0, .25, .5, .75, 1):
        body += seg(L, Y(p), R, Y(p), "#e2e8f0", 1)
        body += plain_text(L - 12, Y(p) + 5, f"{int(p * 100)}%", 14, GRAY, anchor="end")
    for e in range(xmin, xmax + 1):
        body += seg(X(10 ** e), T, X(10 ** e), B, "#e2e8f0", 1)
        label = {1: "10", 2: "100", 3: "1K", 4: "10K", 5: "100K", 6: "1M"}[e]
        body += plain_text(X(10 ** e), B + 24, label, 14, GRAY)
    body += seg(L, B, R, B, INK, 1.5) + seg(L, T, L, B, INK, 1.5)
    body += plain_text((L + R) / 2, B + 52, "序列长度 n（对数坐标）", 15, GRAY)
    # 两条曲线
    for d, color, name in ((512, BLUE, "d = 512（2017 base）"), (8192, ORANGE, "d = 8192（今天的大模型）")):
        pts = []
        steps = 200
        for i in range(steps + 1):
            n = 10 ** (xmin + (xmax - xmin) * i / steps)
            pts.append(f"{X(n):.1f},{Y(attention_share(n, d)):.1f}")
        body += f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="3"/>'
        # n = d：表 1 里自注意力与循环层每层计算量相等的位置
        body += seg(X(d), Y(attention_share(d, d)), X(d), B, color, 1.5, dash=True)
        body += plain_text(X(d) + 8, B - 10, "n = d", 14, color, "bold", anchor="start")
    body += plain_text(X(170), Y(.62), "d = 512（2017 base）", 15, BLUE, "bold")
    body += plain_text(X(170), Y(.62) + 20, "n = d 处只占 14%", 14, BLUE)
    body += plain_text(X(2.2e4), Y(.12), "d = 8192（例如 Llama 3.1 70B）", 15, ORANGE, "bold", anchor="start")
    # 关键点
    marks = [
        (30, 512, BLUE, "2017 年翻译句子：约 1%", "start", 10, -16),
        (131072, 8192, ORANGE, "128K 上下文：73%", "end", -12, -10),
        (1048576, 8192, ORANGE, "1M 上下文：95%", "end", -14, 30),
    ]
    for n, d, color, label, anchor, dx, dy in marks:
        x, y = X(n), Y(attention_share(n, d))
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="#ffffff" stroke-width="2"/>'
        body += plain_text(x + dx, y + dy, label, 15, color, "bold", anchor)
    plain_svg("transformer-n-vs-d.svg",
        "自注意力的 n² 项在一层计算中的占比",
        "横轴是序列长度 n（对数坐标，10 到 100 万），纵轴是一层 Transformer 中 n² 项的计算占比。"
        "d=512 时，30 个 token 的句子只占约 1%，n=d 时约 14%；d=8192 时，128K 上下文占约 73%，1M 上下文占约 95%。",
        540, body)


def agent_memory_figures():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    memory_hierarchy()
    learning_loop()
    pokemon_memory(data)
    mt_moon(data)
    wiki_when(data)
    contract_facts(data)
    wiki_repair(data)
    engineering_analogy()
    write_timing()
    configure_plots()
    cl_bench_plot(data)
    steering_plot(data)
    wiki_scaling_plot(data)
    derived_numbers(data)


def hy_memory_revisions():
    """Author-created budget example illustrating the paper's revision links."""
    body = text(480, 38, "同一事实的修订，与相近事实的保留", 24, weight="bold")
    body += text(480, 68, "本站构造的预算例子 · 非模型实测输出", 15, GRAY)
    body += card(35, 100, 360, 128, "旧范围", ["曾计划一次覆盖交易平台开发", "状态：被后续范围修订"], GRAY)
    body += card(565, 100, 360, 128, "当前范围", ["首期：整体架构 + IB", "后续券商：第二期逐个报价"], BLUE)
    body += arrow(560, 141, 402, 141, BLUE)
    body += text(480, 125, "Supersedes", 15, BLUE)
    body += arrow(400, 195, 558, 195, TEAL)
    body += text(480, 183, "SupersededBy", 15, TEAL)
    body += text(480, 269, "修订对应的范围；其他事实继续单独维护", 18, SOFT)
    body += card(35, 293, 425, 106, "金额事实", ["首期预算：33 万元"], TEAL)
    body += card(500, 293, 425, 106, "持续费用规则", ["运维：上线后持续发生"], ORANGE)
    body += text(480, 439, "问现在 → 使用有效状态     问为什么 → 恢复修订过程与来源", 18, INK, "bold")
    svg("hy-memory-revisions.svg", "修订链保留旧状态，同时区分不同事实的范围",
        "旧开发范围与首期架构和 IB、二期新增券商的当前范围双向连接；金额和运维规则是独立事实。教学示意，非实验。", 470, body)


def hy_memory_dual_process():
    body = text(480, 38, "先记变化，再在后台整理规律", 24, weight="bold")
    body += text(480, 69, "DCPM 论文架构示意 · 两条时间线共享事实与证据", 15, GRAY)
    body += text(35, 105, "在线 System 1：应用发起 add_memory 时", 17, BLUE, "bold", "start")
    body += card(35, 126, 240, 112, "保存原始输入", ["先留存来源"], BLUE)
    body += card(355, 126, 250, 112, "抽取与协调", ["事实、身份、修订指针"], BLUE)
    body += card(685, 126, 240, 112, "持久事实库", ["新旧状态均可追溯"], TEAL)
    body += arrow(280, 182, 348, 182, BLUE)
    body += arrow(610, 182, 678, 182, BLUE)
    body += text(35, 286, "异步 System 2：空闲或定时整理", 17, PURPLE, "bold", "start")
    body += card(35, 310, 240, 166, "筛选与聚类", ["找尚未整理的事实", "此步骤不调 LLM"], PURPLE)
    body += card(355, 310, 250, 166, "领域图式 / 前瞻意图", ["两类节点并列", "归纳模型 + 证据边"], PURPLE, title_size=18)
    body += card(685, 310, 240, 166, "跨域核心图式", ["行为相近、语义较远", "进一步归纳共同模式"], ORANGE)
    body += path("M805 241 V267 H15 V393 H28", TEAL)
    body += arrow(280, 393, 348, 393, PURPLE)
    body += arrow(610, 393, 678, 393, ORANGE)
    body += path("M480 478 V518 H945 V254 H805 V242", TEAL, dash=True)
    body += text(465, 549, "高层节点沿 evidence_vdb_ref 回到支持它的事实", 17, TEAL)
    body += text(480, 586, "论文读取：向量查找 + 修订链 + 证据边；回答生成另行调用模型", 16, GRAY)
    svg("hy-memory-dual-process.svg", "DCPM 的在线写入与离线归纳",
        "在线先保存原文、抽取协调并保存事实；离线筛选聚类，归纳并列的领域图式和前瞻意图，再从领域图式寻找跨域核心图式。证据边回指事实。", 616, body)


def hy_memory_writer_reward():
    body = text(480, 38, "学写入：奖励未来能恢复的信息", 24, weight="bold")
    body += text(480, 69, "技术报告的奖励路径示意 · 仅写入模型更新参数", 15, GRAY)
    stages = [
        (25, "写入模型", ["待训练策略"], BLUE),
        (265, "框架与记忆库", ["执行写入操作"], TEAL),
        (505, "检索与回答", ["固定设置 / 模型"], GRAY),
        (745, "判分器", ["参考答案 + 规则"], ORANGE),
    ]
    for x, title, lines, color in stages:
        body += card(x, 108, 190, 115, title, lines, color, title_size=19)
    for start in (220, 460, 700):
        body += arrow(start, 167, start + 38, 167)
    body += text(480, 260, "回答模型只看问题和检索结果；参考答案只给判分器", 16, SOFT)
    body += card(25, 305, 280, 130, "PRM：每片段探针", ["关键事实能否恢复", "陷阱题检查误存"], BLUE)
    body += card(340, 305, 280, 130, "ORM：跨片段结果", ["标准事实对应来源片段", "按证据分配收益"], TEAL)
    body += card(655, 305, 280, 130, "Penalty：库增长", ["记忆 token / 输入 token", "限制过度存储"], ORANGE)
    body += path("M840 226 V280 H165 V298", ORANGE)
    body += path("M840 280 H480 V298", ORANGE)
    body += path("M360 226 V237 H240 V291 H795 V298", TEAL)
    body += path("M165 438 V467 H10 V245 H120 V230", BLUE, dash=True)
    body += path("M480 438 V467 H165", BLUE, dash=True, marker=False)
    body += path("M795 438 V467 H480", BLUE, dash=True, marker=False)
    body += text(510, 500, "片段分数 → 同位置候选组内比较 → 更新写入策略", 18, BLUE, "bold")
    body += text(480, 539, "另一步：窗口结束后选一条完整候选的最终库，传给下一窗口", 16, GRAY)
    svg("hy-memory-writer-reward.svg", "记忆写入模型的奖励来源与固定评估组件",
        "写入策略改变框架中的记忆，经固定检索和回答组件后评分。每片段回忆、跨片段结果和库增长三项信号分配到片段，训练只更新写入模型。", 570, body)


def hy_memory_system2_gains(data):
    dcpm = data["dcpm"]
    fig, ax = plt.subplots(figsize=(10.2, 4.7), layout="constrained")
    for i, row in enumerate(dcpm["backbones"]):
        gains = [round(full - lite, 2) for lite, full in zip(row["lite"], row["full"])]
        positions = [j + (i - .5) * .34 for j in range(len(gains))]
        bars = ax.bar(positions, gains, width=.31, label=row["name"], color=[BLUE, TEAL][i])
        ax.bar_label(bars, labels=[f"+{g:.2f}" for g in gains], padding=4, fontsize=12)
    ax.set_xticks(range(3), dcpm["benchmarks"])
    ax.set_ylim(0, 6.5)
    ax.set_ylabel("开启 System 2 的准确率增量（百分点）")
    ax.set_title("DCPM：增量更集中在隐式偏好推断", pad=16)
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", alpha=.15)
    ax.set_axisbelow(True)
    fig.get_layout_engine().set(rect=(0, .09, 1, .91))
    fig.text(.01, .015, "来源：DCPM v1 表 1；full − lite，由本站计算。作者实验，本站未复现。", fontsize=10, color=GRAY)
    save_plot(fig, "hy-memory-system2-gains.svg", "启用离线 System 2 后的准确率增量",
              "两种模型下，PersonaMem、LongMemEval、PersonaMem-v2 的 full 减 lite。最大增量均在 PersonaMem-v2。")


def hy_memory_writer_results(data):
    writer = data["writer"]
    rows = writer["rows"][:3]
    fig, ax = plt.subplots(figsize=(10.2, 6.3), layout="constrained")
    ax.axhspan(2.5, 3.5, color="#e2e8f0", alpha=.55)
    for i, row in enumerate(rows):
        positions = [j + (i - 1) * .24 for j in range(4)]
        ax.scatter(row["scores"], positions, s=72, color=[BLUE, ORANGE, TEAL][i],
                   marker=["o", "s", "^"][i], label=row["model"], zorder=3)
        for x, y in zip(row["scores"], positions):
            ax.annotate(f"{x:.2f}", (x, y), xytext=(6, -3), textcoords="offset points", fontsize=10)
    ax.set_yticks(range(4), ["Mem0", "Hy-Memory", "MemOS", "EverMemOS（训练未见）"])
    ax.set_ylim(3.5, -.6)
    ax.set_xlim(48, 63.5)
    ax.set_xlabel("六项指标等权均分（固定 20% 子样本）")
    ax.set_title("换写入模型：部分框架接近，训练未见框架差距更大", pad=16)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, -.19), ncol=3, fontsize=10)
    ax.grid(axis="x", alpha=.15)
    ax.set_axisbelow(True)
    fig.get_layout_engine().set(rect=(0, .12, 1, .88))
    fig.text(.01, .015, "来源：记忆写入技术报告 v1 表 6。框架内固定检索与回答设置；作者实验，本站未复现。", fontsize=10, color=GRAY)
    save_plot(fig, "hy-memory-writer-results.svg", "三种记忆写入模型在四套框架内的分数",
              "每套框架中比较 Hy-Memory-30B-A3B、Claude Opus 5 与 DeepSeek V4.1 Flash。灰底为训练未见的 EverMemOS；数值取自论文表 6。")


def hy_memory_figures():
    data = json.loads((ROOT / "scripts/data/thinking-acting/hy-memory-paper.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    hy_memory_revisions()
    hy_memory_dual_process()
    hy_memory_writer_reward()
    hy_memory_agent_loop()
    configure_plots()
    hy_memory_system2_gains(data)
    hy_memory_writer_results(data)
    hy_memory_cmb_results(data)
    hy_memory_agent_eval()
    # matplotlib 的路径行末含空格；仅规范本案例产物，保持 Git 检查干净。
    for target in OUT.glob("hy-memory-*.svg"):
        target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")


def hy_memory_agent_loop():
    body = text(480, 38, "记忆提供证据，Agent 决定并执行下一步", 24, weight="bold")
    body += text(480, 69, "本站接入流程示意 · 原始轨迹与检索注入分开", 15, GRAY)
    for x, title, lines, color in [
        (25, "应用绑定身份", ["user / agent", "当前用户问题"], BLUE),
        (265, "search", ["带范围过滤", "返回历史证据"], TEAL),
        (505, "Agent + tools", ["证据进入上下文", "计算 → 结果 → 回答"], BLUE),
        (745, "add", ["原始交互轨迹", "写入下一次可读的库"], ORANGE),
    ]:
        body += card(x, 110, 190, 140, title, lines, color, title_size=19)
    for start in (220, 460, 700):
        body += arrow(start, 180, start + 38, 180)
    body += card(40, 300, 410, 112, "可以写回", ["本轮 user / assistant / tool", "包含已执行工具的观察结果"], TEAL)
    body += card(510, 300, 410, 112, "从写回中排除", ["system 与召回注入块", "避免旧记忆被反复当作新来源"], RED)
    body += text(480, 460, "离线实验：真实 SDK / 数据库 / 工具；embedding 与回答策略使用替身", 16, GRAY)
    svg("hy-memory-agent-loop.svg", "Hy-Memory 与带工具 Agent 的召回和写回边界",
        "宿主绑定身份后先检索，Agent 使用证据并执行工具，最后只写回原始交互，排除系统指令与检索注入。", 490, body)


def hy_memory_cmb_results(data):
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.6), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.22, top=.80, wspace=.10)
    offsets = {"FullContext": (-8, 7), "RAG": (-8, -14), "Mem0": (6, -5),
               "MemOS": (6, 6), "OpenViking": (6, 0), "RepoMemory": (6, -4), "TriLink": (-8, 7)}
    for ax, backbone in zip(axes, data["cmb"]["backbones"]):
        for row in backbone["rows"]:
            method = row["method"]
            color = TEAL if method == "TriLink" else ORANGE if method == "FullContext" else BLUE
            ax.scatter(row["qa"], row["code"], c=color, s=80, marker="*" if method == "TriLink" else "o", zorder=3)
            offset = offsets[method]
            ax.annotate(method, (row["qa"], row["code"]), xytext=offset,
                        textcoords="offset points", ha="right" if offset[0] < 0 else "left", fontsize=10, color=color)
        ax.set_title(backbone["name"], fontsize=14)
        ax.set_xlabel("历史问答 QA score（%）")
        ax.set_xlim(3, 76)
        ax.set_ylim(5, 65)
        ax.grid(alpha=.15)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("代码任务 Resolved（%）")
    fig.suptitle("记得住与做得成：分开看两条轨道", fontsize=18, y=.97)
    fig.text(.015, .045, "来源：CMB 表 2；作者报告，本站未复现。橙色：完整历史；绿色：TriLink。", fontsize=10, color=GRAY)
    fig.text(.015, .01, "QA 与 Code 的任务和分母不同；分数相减不是实现失败率。", fontsize=10, color=GRAY)
    save_plot(fig, "hy-memory-cmb-results.svg", "CMB 问答评分与可执行任务解决率",
              "两种模型下七种方法在 QA 与代码执行两轨道的结果。Sonnet-5 的完整历史代码解决率高于 TriLink；v4-flash 则相反。")


def hy_memory_agent_eval():
    reports = [json.loads((ROOT / "docs/public/thinking-and-acting/outputs" / name).read_text())
               for name in ("hy-memory-agent.json", "hy-memory-agent-top1.json")]
    rows = [reports[0]["summary"][name] for name in ("NoMemory", "FullHistory", "HyMemory")]
    rows.append(reports[1]["summary"]["HyMemory"])
    labels = ["NoMemory", "FullHistory", "HyMemory k=6", "HyMemory k=1"]
    fig, ax = plt.subplots(figsize=(10.2, 4.9))
    fig.subplots_adjust(left=.19, right=.97, bottom=.24, top=.84)
    scores = [100 * row["correct"] / row["total"] for row in rows]
    bars = ax.barh(labels, scores, color=[GRAY, ORANGE, TEAL, BLUE], height=.55)
    ax.bar_label(bars, labels=[f"{row['correct']}/{row['total']} ({score:.1f}%)" for row, score in zip(rows, scores)],
                 padding=7, fontsize=12)
    ax.set_xlim(0, 128)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("教学合成问题答对比例（%）")
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=.15)
    ax.set_axisbelow(True)
    ax.set_title("减少召回：省下上下文，也可能漏掉费用组成", pad=16)
    fig.text(.015, .045, "本站实测：hy-memory 2.0.17 / lite；规则回答器 + 散列 embedding；六题各重复三次。", fontsize=10, color=GRAY)
    fig.text(.015, .01, "仅验证数据通路与漏证据；k=6 覆盖全部历史，不衡量语义泛化或 DCPM 修订能力。", fontsize=10, color=GRAY)
    save_plot(fig, "hy-memory-agent-eval.svg", "Hy-Memory 本地流程实验的三组对照与检索预算变化",
              "；".join(f"{label} 答对 {row['correct']}/{row['total']}" for label, row in zip(labels, rows))
              + "。重复的是同组六道确定性题，不是独立训练种子。")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    attention = ["math", "flash", "flash2", "kv", "rope", "sink", "linear", "sparse", "hybrid", "kvc", "kvs", "heads", "numerics", "frontier", "arch", "act", "reason"]
    parser.add_argument("--only", choices=["transformer", "agent-memory", "mindmem", "hy-memory", "gpt2", "scaling", "kaplan", "chinchilla", *attention])
    args = parser.parse_args()
    if args.only in (None, "transformer"):
        transformer_n_vs_d()
        print("wrote", OUT / "transformer-n-vs-d.svg")
    if args.only in (None, "agent-memory"):
        agent_memory_figures()
    if args.only in (None, "mindmem"):
        mindmem_figures()
    if args.only in (None, "hy-memory"):
        hy_memory_figures()
    if args.only in (None, "gpt2"):
        gpt2_figures()
    if args.only in (None, "scaling"):
        scaling_overview_figures()
    if args.only in (None, "kaplan"):
        kaplan_figures()
    if args.only in (None, "chinchilla"):
        chinchilla_figures()
    if args.only is None or args.only in attention:
        import importlib.util
        spec = importlib.util.spec_from_file_location("attention_figures", Path(__file__).with_name("thinking-acting-attention-figures.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name in ([args.only] if args.only else attention):
            mod.FIGURES[name]()


if __name__ == "__main__":
    main()
