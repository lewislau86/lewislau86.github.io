"""《大模型的数学底座》推导图。输入是执行完该节所有实验单元后的名称空间。"""

from fractions import Fraction
from math import cos, sin, pi, log2, sqrt, exp, hypot, radians, isclose
from xml.sax.saxutils import escape

INK, GREY, GRID = "#172b42", "#485f77", "#cbd5e1"
BLUE, TEAL, GOLD, RED = "#2459c4", "#0f766e", "#ac510b", "#b91c1c"
PALE = {
    BLUE: "#e1ecff",
    TEAL: "#cff4e9",
    GOLD: "#ffedd5",
    RED: "#fee2e2",
    GREY: "#e8eef5",
}
PENS = BLUE, TEAL, GOLD
DRAW = {}


def lesson(slug):
    def register(func):
        DRAW[slug] = func
        return func

    return register


def rows(d):
    return [[value for _, value in f["cells"]] for f in d["frames"]]


class Fig:
    """标题、图面、读图提示。文字用中心坐标，矩形用左上角。"""

    def __init__(self, title, tip, h=370):
        self.title, self.h = title, h
        self.parts = []
        self.rect(0, 0, 660, h, "#f8fafc", 9)
        self.rect(22, 20, 5, 24, TEAL, 2)
        self.text(40, 32, title, 23, INK, "start")
        for y in [62, h - 52]:
            self.line(22, y, 638, y, GRID, 1)
        self.text(330, h - 26, tip, 17, GREY)

    def svg(self):
        return "\n".join(
            [
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 {self.h}" '
                'font-family="Inter,PingFang SC,Microsoft YaHei,sans-serif" role="img">',
                f"<title>{escape(self.title)}</title>",
                *self.parts,
                "</svg>",
                "",
            ]
        )

    def text(self, x, y, t, size=18, c=INK, anchor="middle"):
        self.parts.append(
            f'<text x="{x:g}" y="{y+.35*size:g}" font-size="{size}" text-anchor="{anchor}" '
            f'fill="{c}" font-weight="{650 if size>=18 else 500}">{escape(str(t))}</text>'
        )

    def rect(self, x, y, w, h, c, r=5):
        self.parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{c}"/>'
        )

    def dot(self, x, y, r=5, c=BLUE, fill=None):
        self.parts.append(
            f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" stroke="{c}" stroke-width="2" fill="{fill or c}"/>'
        )

    def node(self, x, y, t, w=132, c=BLUE, sub=""):
        h = 68 if sub else 44
        self.rect(x - w / 2, y - h / 2, w, h, PALE[c], 8)
        self.text(x, y - 13 if sub else y, t, 19, c)
        if sub:
            self.text(x, y + 14, sub, 16)

    def path(self, points, c=GREY, w=2, dash=False, fill="none", arrow=False):
        pts = " ".join(f"{float(x):.2f},{float(y):.2f}" for x, y in points)
        extra = ' stroke-dasharray="5 5"' if dash else ""
        self.parts.append(
            f'<polyline points="{pts}" fill="{fill}" stroke="{c}" stroke-width="{w}" '
            f'stroke-linejoin="round" stroke-linecap="round"{extra}/>'
        )
        if arrow:
            (a, b), (x, y) = points[-2:]
            r = hypot(x - a, y - b)
            if r == 0:
                return
            u, v = (x - a) / r, (y - b) / r
            self.path(
                [
                    (x - 9 * u + 5 * v, y - 9 * v - 5 * u),
                    (x, y),
                    (x - 9 * u - 5 * v, y - 9 * v + 5 * u),
                ],
                c,
                w,
            )

    def line(self, x, y, u, v, c=GREY, w=2, dash=False):
        self.path([(x, y), (u, v)], c, w, dash)

    def arrow(self, x, y, u, v, c=GREY, w=2.5):
        self.path([(x, y), (u, v)], c, w, arrow=True)

    def axis(self, x, y, w, h):
        self.line(x, y - h, x, y, GRID)
        self.line(x, y, x + w, y, GRID)


@lesson("linear-models")
def regression(d):
    f = Fig("残差怎样抵消？", "橙线从观测值指向拟合值。虚线把趋势延伸一天。")
    slope = d["xy"] / d["xx"]

    def xy(t, v):
        return 70 + 103 * t, 270 - 21 * v

    f.axis(43, 270, 370, 184)
    f.line(*xy(0, 0.5), *xy(2, 5.5), BLUE, 3)
    f.line(*xy(2, 5.5), *xy(3, 8), BLUE, 3, True)
    for i, name in enumerate(("第一天", "第二天", "第三天", "明天")):
        x, y = xy(i, d["bias"] + slope * (i - 1))
        f.text(x, 293, name, 16)
        f.dot(x, y, 4, BLUE)
        if i < 3:
            z = xy(i, d["y"][i])[1]
            f.line(x, z, x, y, GOLD, 4)
            f.dot(x, z, 5, INK)
        else:
            f.text(x + 22, y, 8, 19, BLUE)
    f.node(531, 126, "观测值", 172, GREY, "1     2     6")
    f.node(531, 211, "预测减观测", 172, GOLD, "−0.5   +1   −0.5")
    f.text(531, 278, "残差和为 0", 18, TEAL)
    return f


@lesson("neural-networks")
def xor(d):
    f = Fig(
        "异或的四个点，折叠到一条轴上", "横轴 s = a + b。第二个单元从 s = 1 开始扣分。"
    )
    for y in [115, 250]:
        f.line(86, y, 221, y, GRID)
    for x in [86, 221]:
        f.line(x, 115, x, 250, GRID)
    for i, out in enumerate(d["outputs"]):
        a, b = divmod(i, 2)
        x, y = 86 + a * 135, 250 - b * 135
        f.dot(x, y, 19, TEAL if out else GREY)
        f.text(x, y, out, 19, "white")
        f.text(x, y + 34, f"({a}, {b})", 16)
    f.arrow(263, 184, 320, 184)
    f.axis(360, 250, 255, 150)
    f.path([(365, 250), (480, 126), (595, 250)], TEAL, 4)
    for s in range(3):
        z = d["relu"](s) - 2 * d["relu"](s - 1)
        f.dot(365 + 115 * s, 250 - z * 124, 6, TEAL)
        f.text(365 + 115 * s, 278, f"s = {s}", 16)
    f.text(480, 96, "输出 1", 18, TEAL)
    return f


@lesson("probabilistic-models")
def bayes(d):
    n = round(float(rows(d)[0][0]) * 100)
    a, b = round(n * d["hit_a"]), round((100 - n) * d["hit_b"])
    f = Fig(
        "命中以后，只看深色格", "一格代表一篇文档。先按来源分色，再按命中与否分深浅。"
    )
    for i in range(100):
        c = BLUE if i < n else TEAL
        f.rect(
            47 + 22 * (i % 10),
            80 + 22 * (i // 10),
            19,
            19,
            c if i < a or n <= i < n + b else PALE[c],
            3,
        )
    for i, (name, total, k) in enumerate([("A", n, a), ("B", 100 - n, b)]):
        f.node(
            459, 109 + i * 81, f"{name} 库   {total} 篇", 266, PENS[i], f"命中 {k} 篇"
        )
    f.text(459, 272, f"A 占 {a} / {a+b} ≈ {a/(a+b):.1%}", 21)
    return f


@lesson("rnn-and-lstm")
def memory(d):
    f = Fig(
        "同样跨六步，信号还剩多少？",
        "上图是标量 RNN 导数的绝对值上界。下图只跟踪固定门的直接路径。",
        403,
    )
    for i, (title, r) in enumerate(
        [("RNN · 梯度上界", d["r"]), ("LSTM · 无新写入", d["f"])]
    ):
        y = 132 + i * 140
        f.text(35, y - 42, title, 18, PENS[i], "start")
        f.text(618, y - 42, f"每步乘 {r}", 17, GREY, "end")
        for k in range(7):
            x = 66 + k * 88
            if k:
                f.arrow(x - 58, y, x - 32, y)
            f.dot(x, y, 24, PENS[i], PALE[PENS[i]])
            f.dot(x, y, 21 * sqrt(r**k), PENS[i])
            f.text(x, y + 43, f"{r**k:.3f}", 16)
    return f


@lesson("transformer-architecture")
def decoder(d):
    f = Fig(
        "解码器里，两次相加都要对齐宽度",
        "每行代表一个子层。蓝色主路保持宽度，绿色支路先变换再相加。",
        413,
    )
    for i, (title, sub) in enumerate(
        [("多头拼接与输出投影", "8 × 64 → 512"), ("逐位置前馈层", "512 → 2048 → 512")]
    ):
        y = 105 + i * 147
        f.node(89, y, ["输入 X", "中间量 Y"][i], 124)
        f.arrow(155, y, 456, y, BLUE)
        f.text(316, y - 17, "T × 512", 17, BLUE)
        f.path([(183, y), (183, y + 75), (228, y + 75)], TEAL, 2.5, arrow=True)
        f.text(145, y + 56, "层归一化", 16, TEAL)
        f.node(334, y + 75, title, 198, TEAL, sub)
        f.path([(437, y + 75), (480, y + 75), (480, y + 25)], TEAL, 2.5, arrow=True)
        f.dot(480, y, 19, BLUE, "white")
        f.text(480, y, "+", 24, BLUE)
        f.arrow(505, y, 551, y, BLUE)
        f.node(596, y, "YZ"[i], 74)
    return f


@lesson("reinforcement-learning")
def bellman(d):
    f = Fig(
        "延迟奖励要过几轮才能影响起点？",
        "向右走到终点，向左读上一轮的价值。每往回一站就折扣一次。",
        400,
    )
    f.node(113, 110, "立即结束", 148, GOLD, "奖励 2")
    f.arrow(113, 188, 113, 150, GOLD)
    for i, name in enumerate(("起点", "中间站", "终点前", "结束")):
        x = 113 + 150 * i
        f.node(x, 216, name, 112)
        if i < 3:
            f.arrow(x + 61, 216, x + 89, 216, BLUE)
            f.text(x + 75, 187, "+3" if i == 2 else "0", 16)
    for i, v in enumerate(d["v"]):
        x = 113 + 150 * i
        f.node(x, 295, f"{v:g}", 112, TEAL, f"第 {3-i} 轮")
        if i:
            f.arrow(x - 60, 295, x - 89, 295, TEAL)
    f.text(423, 114, f'继续走    3 × {d["gamma"]}² = {d["v"][0]:g} > 2', 21, TEAL)
    return f


@lesson("generative-models")
def tree(d):
    f = Fig(
        "读到同一个末尾，可以走不同的路",
        "沿一条路径相乘，再把末尾为 A 的两条绿色路径相加。",
        395,
    )
    f.node(66, 197, "起点", 84, GREY)
    for i, (a, p) in enumerate(d["first"].items()):
        y = 133 + 133 * i
        f.arrow(111, 197, 205, y)
        f.text(143, y, p)
        f.node(248, y, a, 74)
        for j, (b, q) in enumerate(d["second"][a].items()):
            z = y - 32 + j * 64
            c = TEAL if j == 0 else GREY
            f.arrow(290, y, 449, z, c)
            f.text(350, z + (-12 if j == 0 else 12), q, 17, c)
            f.node(543, z, f"{a+b}    {p*q:.2f}", 170, c)
    return f


@lesson("convolutional-networks")
def sliding(d):
    f = Fig("四个窗口共用一个核", "窗口向右移一格，核的顺序不变。每行用右端减去左端。")
    for j, v in enumerate(d["x"]):
        f.text(121 + j * 68, 94, v, 21)
    f.text(562, 94, "响应")
    for i, r in enumerate(d["response"]):
        y = 144 + i * 47
        f.text(49, y, f"i = {i}", 16, GREY)
        for j in range(len(d["x"])):
            a = j - i
            c = (GOLD, GREY, TEAL)[a] if 0 <= a < 3 else None
            x = 121 + 68 * j
            f.rect(x - 30, y - 19, 60, 38, PALE[c] if c else "#edf1f6")
            if c:
                f.text(x, y, f'{d["kernel"][a]:+d}' if a != 1 else "0", 18, c)
        f.arrow(508, y, 538, y)
        f.text(569, y, r, 20, TEAL if r > 0 else GOLD)
    return f


@lesson("tokenization")
def tokens(d):
    f = Fig(
        "同一轮里，中间的 a 只能用一次",
        "上沿和下沿标出两次命中。左边先合并，右边就只剩一个 a。",
        325,
    )
    for i in range(3):
        f.node(83 + i * 84, 159, "a", 74, GREY)
    f.path([(48, 125), (48, 110), (202, 110), (202, 125)], BLUE, 3)
    f.path([(132, 193), (132, 208), (286, 208), (286, 193)], GOLD, 3)
    f.text(125, 88, "下标 0、1", 17, BLUE)
    f.text(209, 233, "下标 1、2", 17, GOLD)
    f.arrow(310, 159, 398, 159)
    f.text(354, 133, "从左读", 16)
    for i, t in enumerate(d["merge"](list("aaa"), ("a", "a"))):
        f.node(465 + i * 110, 159, t, 100, PENS[i])
    f.text(520, 212, "3 项变成 2 项", 18, TEAL)
    return f


@lesson("embedding-space")
def embedding(d):
    f = Fig(
        "同一条射线上的候选向量", "从查询端点连向候选端点的虚线是距离，水平投影是点积。"
    )
    for i, k in enumerate([0.2, 1]):
        x, y = 86 + 312 * i, 265
        f.axis(x, y, 195, 175)
        u, v = [t * k for t in d["base"]]
        a, b = x + 40 * u, y - 40 * v
        f.arrow(x, y, a, b, TEAL)
        f.arrow(x, y, x + 40, y, BLUE)
        f.line(x + 40, y, a, b, GOLD, 2, True)
        f.line(a, b, a, y, GRID, 1, True)
        f.text(a + 20, b - 15, "k", 18, TEAL)
        f.text(x + 41, y + 20, "q", 17, BLUE)
        f.text(x + 46, 118, f"× {k:g}", 18)
        f.text(x + 151, 200, f"点积 {u:g}", 17)
        f.text(x + 151, 229, f"余弦 {u/hypot(u,v):g}", 17)
    return f


@lesson("attention")
def blocks(d):
    f = Fig(
        "第三个键带来更大的分数",
        "两个旧量都乘同一个修正倍数。最后只做一次向量除法。",
        413,
    )
    scores = [d["dot"](d["Q"][-1], k) / sqrt(len(k)) for k in d["K"]]
    m = max(scores[:2])
    scale = exp(m - scores[-1])
    a = [exp(t - m) for t in scores[:2]]
    u = [sum(t * v for t, v in zip(a, col)) for col in zip(*d["V"])]
    z = sum(a)
    assert all(
        isclose((x * scale + v) / (z * scale + 1), y)
        for x, v, y in zip(u, d["V"][-1], d["target"])
    )
    for i, (name, den, num) in enumerate(
        [
            (f"键 1、2    m = {m:.3f}", z, u),
            (f"旧块 × {scale:.3f}", z * scale, [x * scale for x in u]),
            (f"键 3    新 m = {scores[-1]:.3f}", 1, d["V"][-1]),
            ("合并两块", z * scale + 1, [x * scale + v for x, v in zip(u, d["V"][-1])]),
        ]
    ):
        y = 101 + i * 62
        if i == 1:
            f.arrow(142, y - 39, 142, y - 22)
        c = [BLUE, TEAL, GOLD, TEAL][i]
        f.node(143, y, name, 226, c)
        f.text(339, y, f"ℓ = {den:.3f}", 18, c)
        f.text(512, y, "u = (" + ", ".join(f"{x:.3f}" for x in num) + ")", 17, c)
    f.line(27, 256, 632, 256, GRID)
    f.text(
        330, 337, "u / ℓ  ≈  (" + ",  ".join(f"{x:.4f}" for x in d["target"]) + ")", 19
    )
    return f


@lesson("positional-encoding")
def rope(d):
    f = Fig(
        "换了位置，夹角为什么没变？",
        "蓝色是查询，绿色是键。两支向量同时转过 150°，相对角度保持不变。",
        417,
    )
    for col, (i, j) in enumerate([(3, 1), (8, 6)]):
        x, y = 174 + 312 * col, 202
        f.dot(x, y, 92, GRID, "white")
        for k in range(12):
            a = k * d["angle"]
            f.line(
                x + 85 * cos(a), y - 85 * sin(a), x + 92 * cos(a), y - 92 * sin(a), GRID
            )
        f.text(x, 83, f"位置  ({i}, {j})", 19)
        for k, c, v in [(i, BLUE, d["q"]), (j, TEAL, d["k"])]:
            u, w = d["rotate"](v, k)
            f.arrow(x, y, x + 88 * u, y - 88 * w, c, 4)
        f.path(
            [
                (x + 36 * cos(a), y - 36 * sin(a))
                for a in [(j + t / 20 * (i - j)) * d["angle"] for t in range(21)]
            ],
            GOLD,
            3,
        )
        f.text(x, 331, f'60°    点积 {d["score"](i,j):.1f}', 19, GOLD)
    return f


@lesson("language-model-probability")
def costs(d):
    f = Fig(
        "每一步要付多少比特？",
        "概率减半，成本增加 1 比特。四步总成本除以四，再用 2 的幂还原。",
        340,
    )
    x = 50
    for i, p in enumerate(d["targets"]):
        w = 80 * (-log2(p))
        c = [BLUE, TEAL, BLUE, GOLD][i]
        f.text(x + w / 2, 108, f"1/{round(1/p)}", 19, c)
        f.rect(x, 138, w - 3, 54, c)
        f.text(x + w / 2, 165, f"{-log2(p):g} bit", 17, "white")
        x += w
    f.text(
        330,
        241,
        f'平均 {d["bits"]/len(d["targets"]):.2f} bit    →    困惑度 {d["ppl"]:.3f}',
        21,
    )
    return f


@lesson("training-at-scale")
def parallel(d):
    f = Fig(
        "同一批序列，分几次算完？",
        "同一列的副本同时计算。梯度先在各卡累积，同步后再走一步。",
        402,
    )
    for i, r in enumerate((4, 8)):
        n = d["batch"] // (d["micro"] * r)
        y = 104 + i * 129
        f.text(39, y, f"{r} 张卡", 18, PENS[i], "start")
        f.text(39, y + 30, f"累积 {n} 次", 17, GREY, "start")
        for k in range(r):
            for j in range(n):
                f.rect(153 + j * 31, y - 8 + k * 11, 27, 8, PENS[i], 2)
        f.arrow(155 + n * 31, y + 14, 426, y + 14, PENS[i])
        f.node(484, y + 14, "同步", 95, GREY)
        f.arrow(536, y + 14, 563, y + 14)
        f.node(601, y + 14, "更新", 68, TEAL)
        f.text(495, y + 73, f'{r} × {n} × {d["micro"]} = {d["batch"]}', 17)
    return f


@lesson("fine-tuning")
def lora(d):
    f = Fig(
        "同一个输入走两条路",
        "上路用冻结权重计算。下路先压缩再展开，只训练两个小矩阵。",
        388,
    )
    a, b = d["d_in"], d["d_out"]
    r = int(rows(d)[2][0])
    f.node(66, 178, "输入 x", 94, GREY, f"{a} 维")
    f.path([(116, 178), (141, 178), (141, 111), (214, 111)], BLUE, 2.5, arrow=True)
    f.node(315, 111, "W   冻结", 191, BLUE, f"{b} × {a}")
    f.path([(415, 111), (514, 111), (514, 153)], BLUE, 2.5, arrow=True)
    f.path([(141, 178), (141, 240), (173, 240)], TEAL, 2.5, arrow=True)
    f.node(230, 240, "A", 104, TEAL, f"{a} → {r}")
    f.arrow(286, 240, 323, 240, TEAL)
    f.node(380, 240, "B", 104, TEAL, f"{r} → {b}")
    f.path([(436, 240), (514, 240), (514, 203)], TEAL, 2.5, arrow=True)
    f.text(477, 218, "× s", 16, TEAL)
    f.dot(514, 178, 20, INK, "white")
    f.text(514, 178, "+", 24)
    f.arrow(540, 178, 567, 178)
    f.text(605, 178, f"{b} 维")
    f.text(
        330,
        307,
        f"B 从零开始    首步 ∇A = 0    ∇B 可能非零    共 {r*(a+b):,} 个可训练参数",
        17,
        TEAL,
    )
    return f


@lesson("scaling-laws")
def scaling(d):
    f = Fig(
        "固定计算预算，两种代价此消彼长",
        "横轴每格翻一倍。总损失还包含固定的下限 1。",
        402,
    )
    f.axis(80, 278, 474, 192)
    for v in range(3):
        f.text(52, 278 - 70 * v, v, 16)
        f.line(80, 278 - 70 * v, 538, 278 - 70 * v, GRID, 1)
    pts = [[], [], []]
    for i, (n, total) in enumerate(d["losses"].items()):
        x = 106 + 102 * i
        f.text(x, 306, n, 17)
        if n == d["optimum"]:
            f.line(x, 96, x, 279, GREY, 1, True)
        for line, z in zip(pts, [total, 2 / sqrt(n), sqrt(n / d["budget"])]):
            line.append((x, 278 - z * 70))
    for i, (line, name) in enumerate(zip(pts, ["总损失", "参数项", "数据项"])):
        f.path(line, PENS[i], 3)
        for x, y in line:
            f.dot(x, y, 4, PENS[i])
        f.text(571, line[-1][1], name, 17, PENS[i])
    f.text(302, 331, "参数单位", 16, GREY)
    return f


@lesson("efficient-inference")
def kv(d):
    f = Fig(
        "32 个查询头要存几组键和值？",
        "蓝色小格代表查询头，绿色连片代表共用一组 KV。右侧为单请求缓存。",
        423,
    )
    n = d["query_heads"]
    for i, (name, h) in enumerate([("MHA", n), ("GQA", 8), ("MQA", 1)]):
        y = 103 + 99 * i
        f.text(67, y + 11, name)
        for k in range(n):
            f.rect(116 + 12 * k, y - 16, 10, 20, BLUE, 2)
        for k in range(h):
            f.rect(116 + k * 384 / h, y + 10, 384 / h - 2, 22, TEAL, 2)
        f.text(572, y - 10, f"{h} 组", 18, TEAL)
        f.text(572, y + 20, f'{d["kv_bytes"](h,d["length"])/2**30:g} GiB', 17)
    return f


@lesson("expert-routing")
def moe(d):
    f = Fig(
        "总容量充足，为什么还有词元溢出？",
        "每位专家两个名额。绿色已接收，灰色空闲，橙色被挡在容量线外。",
        397,
    )
    cap = int(rows(d)[0][1])
    for i in range(d["experts"]):
        y = 117 + 61 * i
        f.text(80, y, f"专家 {i}")
        n = d["loads"][i]
        for j in range(max(n, cap)):
            c = GREY if j >= n else TEAL if j < cap else GOLD
            f.node(
                180 + 78 * j,
                y,
                "空" if j >= n else f'T{1+j+sum(d["loads"][k] for k in range(i))}',
                68,
                c,
            )
        f.text(583, y, f"接收 {min(n,cap)}", 17)
    f.line(141 + 78 * cap, 83, 141 + 78 * cap, 328, GOLD, 2, True)
    return f


@lesson("quantization-and-distillation")
def quant(d):
    f = Fig(
        "同一组权重，换一把刻度尺",
        "两条数轴均放大原点附近。右侧单独跟踪离群值 7。",
        386,
    )
    for i, a in enumerate((7, 0.7)):
        y = 158 + i * 128
        f.text(208, y - 63, f"范围 ±{a}    步长 {a/7:g}", 18, PENS[i])
        f.line(39, y, 407, y, GREY)
        for k in range(-7, 8):
            v = k * a / 7
            if abs(v) > 1:
                continue
            x = 223 + 180 * v
            f.line(x, y - 6, x, y + 7, GREY)
            if not k or abs(k) == (1 if not i else 7):
                f.text(x, y + 23, f"{v:g}", 16)
        for w in d["weights"][:-1]:
            x = 223 + 180 * w
            f.dot(x, y - 37, 4, PENS[i])
            f.arrow(x, y - 31, 223 + 180 * d["quantize"](w, a), y - 3, PENS[i], 2)
        f.node(
            536,
            y - 17,
            f'7 → {d["quantize"](7,a):g}',
            163,
            GOLD if i else GREY,
            "被截断" if i else "保留原值",
        )
    return f


@lesson("retrieval-and-rag")
def retrieval(d):
    f = Fig(
        "同样召回两份证据，最终读到几份？",
        "绿色段是问题所需的 B 和 C，蓝色段占用了预算，灰色是余量。",
        338,
    )
    for i, chosen in enumerate([d["chosen"], d["alternative"][0]]):
        y = 126 + 99 * i
        f.text(45, y - 35, ["原顺序", "重排后"][i], 18, INK, "start")
        f.text(
            616,
            y - 35,
            f'证据覆盖 {len(chosen & d["gold"])/len(d["gold"]):.0%}',
            17,
            TEAL,
            "end",
        )
        x = 45
        f.rect(x, y - 13, 570, 48, GRID)
        for k, n in d["ranked"]:
            if k not in chosen:
                continue
            w = 570 * n / d["budget"]
            f.rect(x, y - 13, w - 2, 48, TEAL if k in d["gold"] else BLUE)
            f.text(x + w / 2, y + 11, f"{k}    {n}", 19, "white")
            x += w
    return f


@lesson("serving-tradeoffs")
def timeline(d):
    f = Fig(
        "在途时间包含等待和执行",
        "橙色表示等待，绿色表示服务。下面的阶梯高度等于同时在途的请求数。",
        475,
    )
    times = []
    for i, ((name, a, t), duration) in enumerate(zip(d["jobs"], d["latencies"])):
        y = 101 + i * 44
        b = a + duration
        times.append((a, b))
        f.text(51, y, name)
        if duration > t:
            f.rect(92 + a * 3.7, y - 12, (duration - t) * 3.7, 24, GOLD, 2)
        f.rect(92 + (b - t) * 3.7, y - 12, t * 3.7, 24, TEAL, 2)
    for t in sorted({z for pair in times for z in pair}):
        x = 92 + 3.7 * t
        f.line(x, 80, x, 370, GRID, 1, True)
        f.text(x, 392, t, 15)
    for v in range(4):
        f.text(53, 368 - 27 * v, v, 16)
    path = []
    for t in range(d["free"]):
        y = 368 - 27 * sum(a <= t < b for a, b in times)
        path.extend([(92 + t * 3.7, y), (92 + (t + 1) * 3.7, y)])
    f.path(path + [(610, 368)], BLUE, 3)
    f.text(351, 263, "在途请求数", 17, BLUE)
    f.text(49, 391, "ms", 15, GREY)
    return f


@lesson("instruction-tuning")
def sft(d):
    f = Fig(
        "两种平均法给每份回答多少权重？",
        "白线隔开有效词元。把同一颜色的宽度加起来，就是整份回答的权重。",
        335,
    )
    counts = [sum(mask) for _, mask in d["examples"]]
    for i, label in enumerate(("按词元", "按回答")):
        y = 119 + i * 96
        f.text(75, y, label)
        x = 147
        for j, n in enumerate(counts):
            w = 474 * (1 / len(counts) if i else n / sum(counts))
            for k in range(n):
                f.rect(x + k * w / n, y - 23, w / n - 2, 46, PENS[j], 3)
            f.text(
                x + w / 2,
                y + 44,
                f'{"甲乙丙"[j]}  {Fraction(1,len(counts)) if i else Fraction(n,sum(counts))}',
                17,
                PENS[j],
            )
            x += w
    return f


@lesson("preference-optimization")
def preference(d):
    f = Fig(
        "同一对偏好样本，怎样进入训练？",
        "按箭头分阶段读：RLHF 先训练奖励模型，再固定它来更新策略。",
        390,
    )
    f.node(79, 187, "偏好对", 110, GOLD, "甲胜乙")
    for i, (name, teacher, sub, goal) in enumerate(
        [
            ("RLHF", "训练奖励模型", "胜答与负答", "采样新回答"),
            ("DPO", "策略与参考评分", "同一对回答", "计算几率比"),
        ]
    ):
        y = 130 + 128 * i
        f.path([(139, 187), (159, 187), (159, y), (190, y)], PENS[i], 2.5, arrow=True)
        f.node(281, y, teacher, 173, TEAL if not i else GREY, sub)
        f.text(281, y - 49, name, 18)
        f.arrow(372, y, 438, y)
        f.node(538, y, "更新策略", 190, TEAL, goal)
        f.text(534, y + 53, ["固定奖励模型与参考策略", "固定参考策略"][i], 16, GREY)
    return f


@lesson("safety-evaluations")
def limits(d):
    f = Fig(
        "没见到失败，风险上限能压到多低？",
        "仅适用于独立同分布抽样且零失败。横纵轴均为对数刻度。",
        376,
    )

    def xy(n, p):
        return 90 + 250 * log2(n / 10) / log2(10), 266 - 89 * log2(p / 0.003) / log2(10)

    for p in (0.003, 0.01, 0.03, 0.1, 0.3):
        _, y = xy(10, p)
        f.line(90, y, 590, y, GOLD if p == 0.01 else GRID, 1.5, p == 0.01)
        f.text(51, y, f"{p*100:g}%", 16)
    f.path([xy(n, d["upper"](n)) for n in range(10, 1001)], BLUE, 3)
    for n in (10, 30, 100, d["needed"], 1000):
        x, y = xy(n, d["upper"](n))
        f.dot(x, y, 5, GOLD if n == d["needed"] else BLUE)
        f.text(x, 297, n, 16)
    f.text(470, 105, "95% 单侧置信上限", 18, BLUE)
    f.text(470, 137, "299 次 → 0.997%", 17, GOLD)
    f.text(625, 297, "次", 16)
    return f


@lesson("policy-and-guardrails")
def thresholds(d):
    f = Fig(
        "阈值左移，哪两份草稿改变了处理方式？",
        "虚线右侧一律拦截。圆内标记正确处理方式，橙色标出判断出错的草稿。",
        386,
    )
    for i, t in enumerate((0.5, 0.3)):
        y = 151 + i * 123
        f.text(49, y - 53, f"阈值 {t}", 18, INK, "start")
        f.text(606, y - 53, f'总代价 {d["costs"][t]}', 18, GOLD, "end")
        x = 52 + 570 * t
        f.rect(x, y - 29, 631 - x, 58, PALE[BLUE])
        f.line(x, y - 39, x, y + 46, BLUE, 2, True)
        for v, truth in d["cases"]:
            xx = 52 + v * 570
            c = GOLD if (v >= t) != truth else GREY
            f.dot(xx, y, 19, c, PALE[c])
            f.text(xx, y, "拦" if truth else "放", 17, c)
            f.text(xx, y + 41, v, 15, c)
    return f


@lesson("human-review-and-monitoring")
def stratify(d):
    f = Fig(
        "抽检时各占一半，回到总体怎样加权？",
        "橙色为高风险，绿色为常规。两组的样本错误率分别为 20% 和 2%。",
        327,
    )
    for i, (a, b, v) in enumerate(
        [
            (d["high_n"], d["normal_n"], d["pooled"]),
            (d["high_total"], d["normal_total"], d["estimate"]),
        ]
    ):
        y = 124 + 99 * i
        f.text(74, y, ["抽检", "总体"][i])
        x = 131
        for k, c in [(a, GOLD), (b, TEAL)]:
            w = 395 * k / (a + b)
            f.rect(x, y - 22, w - 2, 44, c)
            f.text(x + w / 2, y + 41, f"{k/(a+b):.0%}", 16, c)
            x += w
        f.text(582, y, f"{v:.1%}", 20)
    return f


@lesson("nash-equilibria")
def nash(d):
    f = Fig(
        "只让一人改选，哪一格无人愿意离开？",
        "蓝箭头表示甲换行，橙箭头表示乙换列。括号里先写甲的收益。",
        382,
    )
    for i, a in enumerate("AB"):
        f.text(89, 146 + i * 132, "甲选 " + a, 17)
        f.text(228 + i * 248, 91, "乙选 " + a, 17)
        for j, b in enumerate("AB"):
            x, y = 228 + j * 248, 146 + i * 132
            f.node(
                x,
                y,
                f'{a+b}   ({d["pay"][a,b]}, {d["pay"][b,a]})',
                158,
                TEAL if a + b in d["equilibria"] else GREY,
            )
    for i in range(2):
        s = 1 - 2 * i
        x, y = 228 + i * 248, 146 + i * 132
        f.arrow(x, y + s * 28, x, y + s * 104, BLUE)
        f.arrow(x + s * 85, y, x + s * 163, y, GOLD)
    return f


@lesson("minimax-theorem")
@lesson("adversarial-game-theory")
def envelope(d):
    low = "bounds" in d
    values = d["bounds"] if low else d["worst"]
    opt = (max if low else min)(values, key=values.get)
    f = Fig(
        (
            "两列收益的较低者，最高能到哪里？"
            if low
            else "两类损失的较高者，最低能到哪里？"
        ),
        (
            "横轴为选第一行的概率。沿粗线找最高点。"
            if low
            else "横轴为复核 A 的概率。虚线按历史频率加权，粗线取最坏损失。"
        ),
    )

    def xy(p, v):
        return 73 + 421 * float(p), 268 - 44 * float(v)

    for z in range(5):
        _, y = xy(0, z)
        f.line(73, y, 494, y, GRID, 1)
        f.text(46, y, z, 16)
    for j in range(2):
        pts = [
            xy(
                p,
                (
                    d["against_columns"](p)
                    if low
                    else (d["cost_a"] * (1 - p), d["cost_b"] * p)
                )[j],
            )
            for p in values
        ]
        f.path(pts, [BLUE, GOLD][j], 2.5)
    if not low:
        f.path([xy(p, v) for p, v in d["average"].items()], GREY, 2, True)
    f.path([xy(p, v) for p, v in values.items()], TEAL, 5)
    x, y = xy(opt, values[opt])
    f.dot(x, y, 6, TEAL, "white")
    f.line(x, y + 7, x, 269, TEAL, 1, True)
    for p in (0, opt, 1):
        f.text(xy(p, 0)[0], 294, p, 17)
    f.node(572, 151, "保底收益" if low else "最坏损失", 127, TEAL, str(values[opt]))
    if not low:
        f.text(572, 225, "平均损失", 16, GREY)
    return f


@lesson("multi-agent-systems")
def game(d):
    f = Fig(
        "一同改选会错过分工的时机",
        "同步时都读旧动作。轮流时乙能看到甲刚选的 B。绿色表示分工成功。",
        322,
    )
    for j, row in enumerate(rows(d)):
        x = 152 + 88 * j
        f.text(x, 99, f"第 {j} 轮", 16)
        for i, value in enumerate(row[1:3]):
            y = 149 + 74 * i
            if not j:
                f.text(67, y, ["同步", "轮流"][i])
            if j:
                f.arrow(x - 55, y, x - 33, y, GREY, 2)
            f.node(x, y, value, 58, GOLD if value[0] == value[1] else TEAL)
    return f


def globe(f, x, y, r):
    f.dot(x, y, r, GRID, "white")

    def point(phi, lam):
        return x + r * cos(phi) * sin(lam), y - r * (
            0.94 * sin(phi) - 0.34 * cos(phi) * cos(lam)
        )

    for phi in (-pi / 3, -pi / 6, 0, pi / 6, pi / 3):
        f.path([point(phi, k * pi / 90) for k in range(-90, 91)], GRID, 1.3)
    for lon in range(-60, 61, 30):
        f.path([point(radians(k), radians(lon)) for k in range(-90, 91)], GRID, 1.3)
    return point


@lesson("manifolds")
def chart(d):
    f = Fig(
        "同一对平面坐标，能找回球面上的哪一点？",
        "先选北半球，才知道取正根。赤道附近可以改用另外两个分量定位。",
        413,
    )
    p = globe(f, 171, 198, 107)
    a, b = 0.3, 0.4
    c = sqrt(1 - a * a - b * b)
    x = 171 + 107 * b
    y = 198 + 107 * 0.34 * a
    f.line(x, y - 107 * 0.94 * c, x, y + 107 * 0.94 * c, GOLD, 2, True)
    for i, k in enumerate((1, -1)):
        yy = y - 107 * 0.94 * k * c
        f.dot(x, yy, 6, PENS[i])
        f.text(x + 57, yy, "北半球" if k == 1 else "南半球", 16, PENS[i])
    f.arrow(295, 198, 359, 198)
    f.text(327, 173, "投影", 16)
    f.dot(493, 198, 107, BLUE, PALE[BLUE])
    f.line(386, 198, 600, 198, GREY, 1)
    f.line(493, 91, 493, 305, GREY, 1)
    f.dot(493 + 107 * a, 198 - 107 * b, 6, GOLD)
    f.text(521, 129, "(0.3, 0.4)", 16)
    f.text(171, 335, "z = ±√0.75", 18)
    f.text(493, 335, "开圆盘内的同一点", 18)
    return f


@lesson("riemannian-geometry")
def latitude(d):
    f = Fig(
        "经度同样跨过 60°，要走多远？",
        "两段沿纬圈测量。纬度升至 60°，半径和弧长都变成一半。",
        403,
    )
    p = globe(f, 177, 204, 123)
    for s in (-1, 1):
        f.path([p(radians(t), s * pi / 6) for t in range(61)], GREY)
    for i, lat in enumerate([60, 0]):
        c = PENS[i]
        f.path([p(radians(lat), k * d["delta"] / 60) for k in range(-30, 31)], c, 5)
        for k in (-1, 1):
            f.dot(*p(radians(lat), k * d["delta"] / 2), 5, c)
        y = 127 + 117 * i
        f.text(351, y, f'纬度 {lat}°     弧长 {d["lengths"][lat]:.4f}', 18, c, "start")
        f.rect(351, y + 27, 245 * cos(radians(lat)), 13, c)
    return f


@lesson("geodesics")
def arc(d):
    f = Fig(
        "同样六步，从弦走到圆弧上",
        "橙点沿弦等距，蓝点按弦的方向归一化，绿点按等角度插值。",
        419,
    )
    for i, x in enumerate([140, 452]):
        y = 255
        xy = lambda a, r=133: (x + r * cos(a), y - r * sin(a))
        f.path([xy(k * d["theta"] / 60) for k in range(61)], GREY)
        for a in (0, d["theta"]):
            f.line(x, y, *xy(a), GRID)
        f.line(*xy(0), *xy(d["theta"]), GOLD, 2)
        for _, r, a, b in rows(d):
            pt = xy(radians(float(a)), float(r) * 133)
            if not i:
                f.line(*pt, *xy(radians(float(a))), GRID)
            f.dot(*pt, 4, GOLD)
            f.dot(*xy(radians(float((a, b)[i]))), 5, PENS[i])
        f.text(x + 33, 99, ["归一化弦插值", "球面线性插值"][i], 19, PENS[i])
        f.text(x + 33, 305, f"第一步 {float(rows(d)[1][2+i]):g}°", 18)
    return f


@lesson("optimization-on-manifolds")
def retract(d):
    f = Fig(
        "先在切线上走一步，再回到单位圆",
        "右图从第一次更新后的位置出发。去掉橙色法向分量，留下绿色切向分量。",
        400,
    )
    t = d["eta"]
    a, b = t / hypot(1, t), 1 / hypot(1, t)
    for i, x in enumerate((76, 382)):
        y = 285
        f.axis(x, y, 215, 199)
        f.path(
            [
                (x + 166 * cos(k * pi / 180), y - 166 * sin(k * pi / 180))
                for k in range(91)
            ],
            GRID,
            3,
        )
        u, v = x + 166 * a, y - 166 * b
        f.line(x, y, u, v, GRID, 1, True)
        if not i:
            f.arrow(x, y - 166, x + t * 166, y - 166, TEAL)
            f.line(x + t * 166, y - 166, u, v, BLUE, 3)
            f.dot(u, v, 5, BLUE)
            f.text(223, 98, "(0.5, 1)", 16)
            f.text(189, 171, "归一化", 17, BLUE)
        else:
            f.arrow(u, v, u + 132, v, BLUE)
            f.arrow(u, v, u + 132 * b * b, v + 132 * a * b, TEAL)
            f.arrow(u + 132 * b * b, v + 132 * a * b, u + 132, v, GOLD)
            f.text(u + 68, v - 28, "普通下降方向", 17, BLUE)
        f.text(x + 105, 318, ["第一次更新", "分解下一步方向"][i])
    return f


@lesson("number-systems")
def rounding(d):
    f = Fig(
        "在 1 附近，0.001 能跨过半格吗？",
        "第一次写回就落回 1。下一次加法仍从同一个起点出发。",
        314,
    )
    gap = d["gap"]
    f.rect(83, 134, 247, 49, PALE[TEAL])
    f.rect(330, 134, 247, 49, PALE[BLUE])
    f.line(83, 158, 577, 158, INK)
    for i, label in enumerate(("当前刻度", "中点", "下一刻度")):
        x = 83 + 247 * i
        f.line(x, 129, x, 187, GREY)
        f.text(x, 210, f"{1+i*gap/2:g}" if i == 0 else str(1 + i * gap / 2), 17)
        f.text(x, 238, label, 16, GREY)
    x = 83 + 494 * d["delta"] / gap
    assert d["bf16"](1 + d["delta"]) == 1
    f.dot(x, 158, 6, GOLD)
    f.text(x, 91, "1.001", 19, GOLD)
    f.path([(x, 143), (x, 115), (83, 115), (83, 143)], TEAL, 3, arrow=True)
    return f


@lesson("index-notation")
def contract(d):
    f = Fig(
        "两次矩阵乘法各消去哪条轴？",
        "第一次把特征相乘求和，第二次用权重把各个键对应的值加起来。",
        339,
    )
    for i, (name, a, b, out) in enumerate(
        [
            ("特征轴 d", d["Q"], list(zip(*d["K"])), d["scores"]),
            ("键轴 j", d["A"], d["V"], d["Y"]),
        ]
    ):
        y = 123 + 99 * i
        f.text(87, y, name, 18, PENS[i])
        for x, m in zip([218, 375, 558], [a, b, out]):
            f.text(x, y - 26, f"{len(m)} × {len(m[0])}", 16)
            for r, row in enumerate(m):
                for k, _ in enumerate(row):
                    c = (
                        PENS[i]
                        if (x == 218 and not r)
                        or (x == 375 and not k)
                        or (x == 558 and not (r or k))
                        else GRID
                    )
                    f.rect(x + 21 * (k - len(row) / 2), y - 6 + 14 * r, 18, 11, c, 2)
        f.text(293, y + 13, "×", 21)
        f.arrow(445, y + 13, 492, y + 13)
    return f


@lesson("linear-systems")
def projection(d):
    f = Fig(
        "能同时符合三条记录的预测都落在同一平面",
        "记录减去垂足得到残差。改变任一输入，只能让预测沿平面移动。",
        385,
    )
    f.path(
        [(39, 263), (180, 192), (377, 227), (236, 298), (39, 263)],
        BLUE,
        1.5,
        False,
        PALE[BLUE],
    )
    f.line(70, 217, 348, 268, BLUE)
    f.arrow(211, 243, 211, 104, TEAL, 3)
    f.path([(211, 226), (228, 229), (228, 246)], GREY)
    f.dot(211, 243, 5, BLUE)
    f.dot(211, 104, 5, TEAL)
    f.text(240, 106, "记录 b", 18, TEAL, "start")
    f.text(188, 159, "残差", 17, TEAL, "end")
    f.text(213, 273, "垂足", 17, BLUE)
    for i, (name, v) in enumerate(
        [
            ("记录", d["b"]),
            ("预测", [float(x - y) for x, y in zip(d["b"], d["res"])]),
            ("残差", d["res"]),
        ]
    ):
        f.node(
            506,
            114 + 84 * i,
            name,
            204,
            [GREY, BLUE, TEAL][i],
            "( " + ",  ".join(str(int(z)) for z in v) + " )",
        )
    return f


@lesson("svd")
def truncate(d):
    f = Fig(
        "从椭圆压到一条线，哪个方向消失了？",
        "蓝色为完整映射，绿色只保留长轴。橙点跟踪输入 (1, −1)，两轴使用输出平面的坐标。",
        404,
    )
    for i, (title, small) in enumerate([("完整映射", 1), ("秩一近似", 0)]):
        x = 176 + i * 308
        f.text(x, 98, title)
        f.line(x, 123, x, 278, GRID)
        f.line(x - 131, 201, x + 131, 201, GRID)
        f.path(
            [
                (
                    x + 67 * d["sigma"][0] * cos(t * pi / 60),
                    201 + small * 67 * d["sigma"][1] * sin(t * pi / 60),
                )
                for t in range(121)
            ],
            PENS[i],
            4,
        )
        f.dot(x, 201 - 67 * small * sqrt(2), 6, GOLD)
        for j, v in enumerate([(3, 1), (1, -1)]):
            y = d["mv"](d["trunc"](2 - i), v)
            f.text(
                x,
                299 + j * 29,
                f"{v}  →  {tuple(round(k) for k in y)}",
                17,
                GOLD if j else INK,
            )
    return f


@lesson("linear-transformations")
def grid(d):
    f = Fig(
        "矩阵的两列决定两根新轴",
        "蓝色箭头跟随第一列，绿色跟随第二列。网格交点也随两根轴一起移动。",
    )
    for j, m in enumerate([((1, 0), (0, 1)), d["P"]]):
        x = 170 + j * 320

        def pos(u, v):
            a, b = d["mv"](m, (u, v))
            return x + 51 * a, 196 - 51 * b

        for t in [-1, -0.5, 0, 0.5, 1]:
            f.line(*pos(t, -1), *pos(t, 1), GRID)
            f.line(*pos(-1, t), *pos(1, t), GRID)
        for i, v in enumerate([(1, 0), (0, 1)]):
            f.arrow(x, 196, *pos(*v), PENS[i], 4)
        f.text(x, 290 if not j else 86, ["标准基", "矩阵 P"][j])
    f.arrow(278, 196, 360, 196)
    return f


@lesson("partial-derivatives")
def gradient(d):
    f = Fig(
        "走一样远，在哪个方向降得最多？",
        "平行斜线是等高线。箭头长度都代表 0.1，右侧读数为移动后的损失。",
        390,
    )
    for t in (-96, -48, 0, 48, 96):
        f.line(119 + t, 82, 235 + t, 314, GRID, 2)
    f.dot(177, 198, 104, GRID, "none")
    for j, (name, u, v, _, z) in enumerate(d["directions"]):
        c = [GREY, GREY, BLUE, GOLD, TEAL][j]
        f.arrow(177, 198, 177 + 104 * u, 198 - 104 * v, c, 3)
        f.text(442, 105 + 46 * j, name, 18, c)
        f.text(564, 105 + 46 * j, f"{z:.4f}", 18, c)
    f.path([(191, 191), (198, 205), (184, 212)], TEAL)
    return f


@lesson("jacobian-and-hessian")
def curvature(d):
    f = Fig(
        "同一点沿两条单位方向切开",
        "虚线是起点处的切线。左边沿等高线走，右边沿分差增加的方向走。",
        367,
    )
    for j, (a, b) in enumerate([(1, -2), (2, 1)]):
        x = 169 + j * 320
        f.text(x, 98, f"沿 ({a}, {b}) 的单位方向", 18, PENS[j])

        def xy(t, v):
            return x + t * 234, 252 - 128 * v

        f.line(*xy(0, -0.08), *xy(0, 1), GRID)
        f.line(*xy(-0.54, 0), *xy(0.54, 0), GRID)
        u, v = a / sqrt(5), b / sqrt(5)
        f.path(
            [
                xy(k / 100, d["loss"](d["w"] + u * k / 100, d["b"] + v * k / 100))
                for k in range(-50, 51)
            ],
            PENS[j],
            4,
        )
        z = d["loss"](d["w"], d["b"])
        g = sum(i * k for i, k in zip((u, v), d["grad"]))
        f.path([xy(t, z + g * t) for t in (-0.5, 0.5)], INK, 1.5, True)
        f.dot(*xy(0, z), 5, PENS[j])
        f.text(x, 288, f'单位方向曲率   {d["q"]*(2*u+v)**2:.4f}', 17)
    return f


@lesson("markov-chains")
def chain(d):
    f = Fig(
        "从当前词元出发，下一步去哪儿？",
        "离开同一个圆的两条箭头概率相加等于 1。绕回自己的箭头表示重复。",
        314,
    )
    for i, row in enumerate(d["P"]):
        x, y = 208 + 244 * i, 163
        k = 2 * i - 1
        f.dot(x, y, 37, PENS[i], PALE[PENS[i]])
        f.text(x, y, "甲乙"[i], 22, PENS[i])
        f.path(
            [
                (x + 30 * k, y - 22),
                (x + 89 * k, 105),
                (x + 124 * k, 163),
                (x + 89 * k, 221),
                (x + 30 * k, y + 22),
            ],
            PENS[i],
            2.5,
            arrow=True,
        )
        f.arrow(x - 40 * k, y + 20 * k, x - 202 * k, y + 20 * k, PENS[i])
        f.text(x + 86 * k, y, float(row[i]), 17, PENS[i])
        f.text(330, y + 42 * k, float(row[1 - i]), 18, PENS[i])
    return f


@lesson("gradient-descent")
def descent(d):
    f = Fig(
        "一边越过谷底，一边接近目标",
        "两幅图采用相同坐标尺度。橙点是目标，折线记录从原点起的八次更新。",
        367,
    )
    for j, path in enumerate(d["tracks"][:2]):
        x = 218 + 315 * j
        f.text(x - 50, 89, ["学习率 1/9", "学习率 0.2"][j], 19, PENS[j])
        for r in (0.45, 1, 1.6, 2.2):
            segment = []
            for t in range(161):
                u, v = x + 70 * r * cos(t * pi / 80), 196 + 70 * r / 3 * sin(
                    t * pi / 80
                )
                if x - 160 <= u <= x + 95:
                    segment.append((u, v))
                else:
                    if len(segment) > 1:
                        f.path(segment, GRID, 1)
                    segment = []
            if len(segment) > 1:
                f.path(segment, GRID, 1)
        pts = [(x + 70 * (a - 2), 196 - 70 * (b - 1)) for a, b in path]
        f.path(pts, PENS[j], 2.5)
        for pt in pts:
            f.dot(*pt, 3, PENS[j])
        f.dot(x, 196, 5, GOLD)
        f.text(x - 50, 289, f'第八步损失 {d["loss"](*path[-1]):.4f}', 16)
    return f


@lesson("optimization-landscape")
def saddle(d):
    f = Fig(
        "坐标轴上看不到的两条斜线",
        "沿两个坐标轴损失都等于 2。沿蓝线能到零损失，沿橙线向外走损失增大。",
        390,
    )
    x, y = 190, 199
    f.arrow(45, y, 336, y)
    f.arrow(x, 326, x, 78)
    f.text(351, y, "u")
    f.text(210, 86, "v")
    for k, c in [(1, BLUE), (-1, GOLD)]:
        f.line(x - 105, y + 105 * k, x + 105, y - 105 * k, c, 2, True)
        f.path(
            [(x + 46 * k * a / 100, y - 46 * k * 200 / a) for a in range(80, 281)],
            TEAL,
            4,
        )
        f.dot(x + k * 46 * sqrt(2), y - k * 46 * sqrt(2), 5, BLUE)
    for i, (label, pt) in enumerate(
        [("uv = 2", (1, 2)), ("v = u", (1, 1)), ("v = −u", (1, -1))]
    ):
        f.node(
            505,
            119 + 81 * i,
            label,
            206,
            [TEAL, BLUE, GOLD][i],
            f'{pt}    损失 {d["loss"](*pt):g}',
        )
    return f


@lesson("normalization-techniques")
def norm(d):
    f = Fig(
        "同一个左上角，谁和它一起计算统计量？",
        "每行是一篇文档。修改丙的第一项 c，只会进入左图高亮的那组数。",
        324,
    )
    for i, title in enumerate(("训练时的 BatchNorm", "LayerNorm")):
        f.text(171 + i * 317, 99, title, 19, PENS[i])
        for a, row in enumerate([d["a"], d["b"], ["c", 6, 7, 10]]):
            f.text(39 + i * 317, 148 + 46 * a, "甲乙丙"[a], 16)
            for j, v in enumerate(row):
                f.node(
                    83 + i * 317 + 63 * j,
                    148 + 46 * a,
                    v,
                    58,
                    PENS[i] if (a if i else j) == 0 else GREY,
                )
    return f


@lesson("dft-and-fft")
def butterfly(d):
    f = Fig(
        "四点 FFT，一次旋转供两个输出使用",
        "先分偶数和奇数下标。每只蝶形的上路相加，下路相减。",
        393,
    )
    result = d["fft"]([0, 1, 0, 0])
    for k in range(2):
        y = 127 + k * 133
        f.text(47, y, f"k = {k}", 16)
        for j in range(2):
            v = y - 32 + j * 64
            f.node(159, v, ["偶路  0", "奇路  1"][j], 130, PENS[j])
            f.arrow(230, v, 266, v, PENS[j])
            f.node(329, v, ["0", ("× 1", "× (−i)")[k]][j], 110, PENS[j])
            f.line(388, v, 485, v, PENS[j])
            f.line(388, v, 485, 2 * y - v, PENS[j])
            f.text(501, v, "+−"[j], 21)
            n = k + 2 * j
            z = result[n]
            t = (
                str(round(z.real))
                if abs(z.real) > 0.5
                else ("i" if z.imag > 0 else "−i")
            )
            f.node(577, v, f"X[{n}] = {t}", 109, GREY)
    return f
