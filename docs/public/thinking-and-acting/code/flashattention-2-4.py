# 第 1.3 章：FlashAttention 2–4——瓶颈搬家的四年
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/flashattention-2-4
#
# 依赖：torch（pip install torch）。4 核 CPU 约 1 分钟跑完，输出固定。
#   python flashattention-2-4.py                     # 打印正文里的全部结果
#   python flashattention-2-4.py --export out.json   # 另存配图用的数据
#
# 不测 GPU 速度。四段实验各对应一篇论文里一个能在 CPU 上核对的论点：
#   loop-order   FlashAttention-2 §3.1–3.2：换循环顺序、推迟除法，HBM 读写和非矩阵乘运算各少多少
#   roofline     FA3 §3.1、FA4 表 1：按各代 GPU 的公开参数，一块注意力里矩阵乘和 exp 各要多少周期
#   fp16 / fp8   FA3 §4.3 表 3：按论文的数据分布，复现 FP16 与 FP8（含 Hadamard 旋转）的误差
#   lazy-rescale FA4 §3.1.4：只在最大值涨过阈值时才重新缩放，结果是否仍然精确、能省多少次
#   exp2-poly    FA4 §3.1.3 表 2：用多项式在乘加单元上算 2^x，精度够不够 BF16
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
from pathlib import Path

import torch

parser = argparse.ArgumentParser()
parser.add_argument("--export", type=Path, default=None, help="把配图用的数据另存为 JSON")
args = parser.parse_args()
torch.manual_seed(0)
out = {}


# region loop-order
class Ledger:
    """记账：HBM 读写的元素数；SRAM 里的非矩阵乘运算（exp、乘、加、除、比较）次数。"""

    def __init__(self):
        self.hbm = 0
        self.nonmatmul = 0
        self.matmul = 0

    def load(self, t):
        self.hbm += t.numel()
        return t.clone()

    def store(self, t):
        self.hbm += t.numel()

    def mm(self, a, b):
        self.matmul += 2 * a.shape[0] * a.shape[1] * b.shape[1]
        return a @ b

    def ew(self, n, t):
        """t 上做了 n 次逐元素运算。"""
        self.nonmatmul += n * t.numel()
        return t


def fa1_forward(Q, K, V, Br, Bc, led):
    """FlashAttention（2022）：外层 K/V 块，内层 Q 块；每一步都把 O 读回来、除以 ℓ 再写回去。"""
    N, d = Q.shape
    O = torch.zeros(N, d, dtype=Q.dtype); l = torch.zeros(N, 1, dtype=Q.dtype)
    m = torch.full((N, 1), -math.inf, dtype=Q.dtype)
    for j in range(0, N, Bc):
        Kj, Vj = led.load(K[j:j + Bc]), led.load(V[j:j + Bc])
        for i in range(0, N, Br):
            Qi, Oi, li, mi = (led.load(t[i:i + Br]) for t in (Q, O, l, m))
            S = led.ew(1, led.mm(Qi, Kj.T) / math.sqrt(d))            # 缩放
            mb = led.ew(1, S.max(-1, keepdim=True).values)            # 行最大值
            P = led.ew(2, torch.exp(S - mb))                          # 减、exp
            lb = led.ew(1, P.sum(-1, keepdim=True))
            mn = torch.maximum(mi, mb)
            a, b = torch.exp(mi - mn), torch.exp(mb - mn)
            ln = a * li + b * lb
            Oi = led.ew(4, (li * a * Oi + b * led.mm(P, Vj)) / ln)    # O 上：乘、乘、加、除
            for t, dst in ((Oi, O), (ln, l), (mn, m)):
                led.store(t); dst[i:i + Br] = t
    return O


def fa2_forward(Q, K, V, Br, Bc, led):
    """FlashAttention-2（2023）：外层 Q 块、内层 K/V 块；O 留在片上不除，最后除一次。"""
    N, d = Q.shape
    O = torch.empty(N, d, dtype=Q.dtype)
    for i in range(0, N, Br):
        Qi = led.load(Q[i:i + Br])
        Oi = torch.zeros(Qi.shape[0], d, dtype=Q.dtype)
        li = torch.zeros(Qi.shape[0], 1, dtype=Q.dtype)
        mi = torch.full((Qi.shape[0], 1), -math.inf, dtype=Q.dtype)
        for j in range(0, N, Bc):
            Kj, Vj = led.load(K[j:j + Bc]), led.load(V[j:j + Bc])
            S = led.ew(1, led.mm(Qi, Kj.T) / math.sqrt(d))
            mn = torch.maximum(mi, led.ew(1, S.max(-1, keepdim=True).values))
            P = led.ew(2, torch.exp(S - mn))
            a = torch.exp(mi - mn)
            li = a * li + led.ew(1, P.sum(-1, keepdim=True))
            Oi = led.ew(2, a * Oi + led.mm(P, Vj))                     # O 上：乘、加（不除）
            mi = mn
        Oi = led.ew(1, Oi / li)                                        # 整行只除一次
        led.store(Oi); led.store(mi + torch.log(li))                   # 只存 logsumexp
        O[i:i + Br] = Oi
    return O


N, d, B = 4096, 128, 128
Q, K, V = (torch.randn(N, d, dtype=torch.float64) for _ in range(3))
ref = torch.softmax(Q @ K.T / math.sqrt(d), -1) @ V
rows = {}
for name, fn in (("FlashAttention", fa1_forward), ("FlashAttention-2", fa2_forward)):
    led = Ledger()
    err = (fn(Q, K, V, B, B, led) - ref).abs().max().item()
    rows[name] = led
    share = led.nonmatmul * 16 / (led.nonmatmul * 16 + led.matmul)
    print(f"{name:<17} 误差 {err:.0e}  HBM 读写 {led.hbm / N / d:5.1f} 个 N·d  "
          f"非矩阵乘运算 {led.nonmatmul / N / N:4.2f} 个 N²  按 A100 折算占时 {share:.0%}")
out["loop_order"] = {k: {"hbm": v.hbm, "nonmatmul": v.nonmatmul, "matmul": v.matmul} for k, v in rows.items()}
# endregion loop-order

print()
# region roofline
# 一块 128×128 的注意力（d=128）：两次矩阵乘 4·128·128·128 FLOPs，exp 128·128 次。
# 每 SM 每周期能做多少：矩阵乘 = 峰值 ÷（SM 数 × 频率）；exp 单元（MUFU）三代都是 16 次/周期/SM。
gpus = [  # 名称，16 位矩阵乘峰值（FLOPs），SM 数，频率（Hz），exp 次/周期/SM
    ("A100（2020）", 312e12, 108, 1.41e9, 16),
    ("H100 SXM5（2022）", 989e12, 132, 1.83e9, 16),
    ("B200（2024）", 2.25e15, 148, 1.85e9, 16),
]
Br = Bc = dh = 128
roof = []
for name, peak, sms, clk, mufu in gpus:
    mma_per_clk = peak / (sms * clk)
    mma = 4 * Br * Bc * dh / mma_per_clk
    exp = Br * Bc / mufu
    roof.append((name, round(mma_per_clk), mma, exp))
    print(f"{name:<18} 矩阵乘 {mma_per_clk:5.0f} FLOPs/周期/SM  一块要 {mma:5.0f} 周期，exp 要 {exp:5.0f} 周期"
          f"（exp ÷ 矩阵乘 = {exp / mma:4.0%}）")
out["roofline"] = roof
# endregion roofline

print()
# region fp16
# FA3 表 3 的数据分布：N(0,1) 加上 0.1% 的元素再叠加 N(0, 10²)，模拟离群值。参照答案用 float64。
def outlier_data(n, d, gen):
    base = torch.randn(n, d, generator=gen, dtype=torch.float64)
    spikes = torch.randn(n, d, generator=gen, dtype=torch.float64) * 10
    return base + spikes * (torch.rand(n, d, generator=gen, dtype=torch.float64) < 0.001)


def rnd(x, dtype):
    """把 x 舍入到 dtype 再转回 float64，模拟“这一步的结果存成 dtype”。"""
    return x.to(dtype).to(torch.float64)


def attn_ref(Q, K, V):
    return torch.softmax(Q @ K.T / math.sqrt(Q.shape[1]), -1) @ V


def standard_fp16(Q, K, V):
    """标准实现：S、P 两张表都以 FP16 写回显存。"""
    Q, K, V = (rnd(t, torch.float16) for t in (Q, K, V))
    S = rnd(Q @ K.T / math.sqrt(Q.shape[1]), torch.float16)
    P = rnd(torch.softmax(S, -1), torch.float16)
    return rnd(P @ V, torch.float16)


def flash_fp16(Q, K, V):
    """FlashAttention：S 和 softmax 的统计量留在 FP32 寄存器里，只有喂给第二次矩阵乘的 P 是 FP16。"""
    Q, K, V = (rnd(t, torch.float16) for t in (Q, K, V))
    S = rnd(Q @ K.T / math.sqrt(Q.shape[1]), torch.float32)
    m = S.max(-1, keepdim=True).values
    P = torch.exp(S - m)
    l = P.sum(-1, keepdim=True)
    return rnd(rnd(rnd(P, torch.float16) @ V, torch.float32) / l, torch.float16)


def rmse(a, b):
    return (a - b).pow(2).mean().sqrt().item()


gen = torch.Generator().manual_seed(1)
cases = [tuple(outlier_data(2048, 128, gen) for _ in range(3)) for _ in range(4)]
refs = [attn_ref(*c) for c in cases]
fp16 = {}
for name, fn in (("标准实现 FP16", standard_fp16), ("FlashAttention FP16", flash_fp16)):
    fp16[name] = sum(rmse(fn(*c), r) for c, r in zip(cases, refs)) / len(cases)
    print(f"{name:<20} RMSE {fp16[name]:.1e}")
print(f"两者之比 {fp16['标准实现 FP16'] / fp16['FlashAttention FP16']:.1f}（论文 3.2e-4 对 1.9e-4，1.7 倍）")
out["fp16"] = fp16
# endregion fp16

print()
# region fp8
E4M3 = torch.float8_e4m3fn


def q8(x, block=None):
    """FP8（e4m3）量化：block=None 整个张量一个缩放系数；否则每 block 行一个。"""
    if block is None:
        s = x.abs().max() / 448
        return rnd(x / s, E4M3) * s
    parts = []
    for r in range(0, x.shape[0], block):
        xb = x[r:r + block]
        s = xb.abs().max() / 448
        parts.append(rnd(xb / s, E4M3) * s)
    return torch.cat(parts)


def hadamard(d, gen):
    """随机正交矩阵：±1 对角阵乘归一化的 Hadamard 矩阵（FA3 §3.3，沿用 QuIP 的做法）。"""
    H = torch.ones(1, 1, dtype=torch.float64)
    while H.shape[0] < d:
        H = torch.cat([torch.cat([H, H], 1), torch.cat([H, -H], 1)])
    signs = torch.randint(0, 2, (d,), generator=gen).to(torch.float64) * 2 - 1
    return (signs[:, None] * H) / math.sqrt(d)


def fp8_attention(Q, K, V, block=None, rotate=None):
    if rotate is not None:                     # (QM)(KM)ᵀ = QKᵀ：数学上不变，只是把离群值摊到各个维度
        Q, K = Q @ rotate, K @ rotate
    Q, K, V = q8(Q, block), q8(K, block), q8(V, block)
    S = rnd(Q @ K.T / math.sqrt(Q.shape[1]), torch.float32)
    m = S.max(-1, keepdim=True).values
    P = torch.exp(S - m)
    l = P.sum(-1, keepdim=True)
    return rnd(rnd(rnd(P, E4M3) @ V, torch.float32) / l, torch.float16)   # P 也以 FP8 进入第二次矩阵乘


Hm = hadamard(128, torch.Generator().manual_seed(2))
fp8 = {}
for name, kw in (("FP8，整张量一个缩放（基线）", {}),
                 ("FP8，分块缩放", {"block": 128}),
                 ("FP8，Hadamard 旋转", {"rotate": Hm}),
                 ("FP8，分块缩放 + Hadamard 旋转", {"block": 128, "rotate": Hm})):
    fp8[name] = sum(rmse(fp8_attention(*c, **kw), r) for c, r in zip(cases, refs)) / len(cases)
    print(f"{name:<24} RMSE {fp8[name]:.1e}")
base, best = fp8["FP8，整张量一个缩放（基线）"], fp8["FP8，分块缩放 + Hadamard 旋转"]
print(f"基线 ÷ 最好 = {base / best:.1f}（论文 2.4e-2 对 9.1e-3，2.6 倍）")
out["fp8"] = fp8
# endregion fp8

print()
# region fp8-why
# 旋转为什么有用：看 Q 的一行里最大值与均方根之比。FP8 的缩放由最大值决定，比值越大，普通元素分到的有效位越少。
c = cases[0][0]
crest = lambda x: (x.abs().max(-1).values / x.pow(2).mean(-1).sqrt())
print(f"旋转前：每行 最大值/均方根 的最大值 {crest(c).max():.1f}，中位数 {crest(c).median():.1f}")
print(f"旋转后：每行 最大值/均方根 的最大值 {crest(c @ Hm).max():.1f}，中位数 {crest(c @ Hm).median():.1f}")
# endregion fp8-why

print()
# region lazy-rescale
# FA4 §3.1.4：只有当新最大值比当前用的最大值大 τ 以上（以 2 为底，τ = 8 即 256 倍）才重新缩放。
# 不缩放时 exp2(S - m_stale) 最多到 2^τ，FP32 放得下；最后除以 ℓ 时两边用的是同一个 m，所以结果仍然精确。
def lazy_attention(S, V, Bc, tau):
    """S 为以 2 为底的分数（已乘 log2 e）；返回输出和“重新缩放”的次数（按行、按块计）。"""
    n = S.shape[0]
    m = torch.full((n, 1), -math.inf, dtype=S.dtype)
    l = torch.zeros(n, 1, dtype=S.dtype)
    O = torch.zeros(n, V.shape[1], dtype=S.dtype)
    rescales = 0
    for j in range(0, S.shape[1], Bc):
        Sj = S[:, j:j + Bc]
        mb = Sj.max(-1, keepdim=True).values
        need = (mb - m) > tau                       # 第一块时 m = -inf，必然需要
        rescales += int(need[m > -math.inf].sum())  # 第一块的“初始化”不算重新缩放
        mn = torch.where(need, mb, m)
        a = torch.exp2(m - mn)
        P = torch.exp2(Sj - mn)
        l = a * l + P.sum(-1, keepdim=True)
        O = a * O + P @ V[j:j + Bc]
        m = mn
        assert P.max() <= 2 ** tau + 1e-9           # 没缩放时最大也只到 2^τ
    return O / l, rescales


n, dh, Bc = 1024, 128, 128
blocks = n // Bc
lazy = []
for name, scale, trend in (("分数 ~ N(0,1)", 1.0, 0.0), ("分数随位置升高（越靠后越大）", 1.0, 12.0)):
    g = torch.Generator().manual_seed(3)
    S = torch.randn(n, n, generator=g, dtype=torch.float64) * scale
    S = S + trend * torch.linspace(0, 1, n, dtype=torch.float64)[None, :]
    S2 = S * math.log2(math.e)
    V2 = torch.randn(n, dh, generator=g, dtype=torch.float64)
    exact = torch.softmax(S, -1) @ V2
    res = {}
    for tau in (0.0, 8.0):
        O, r = lazy_attention(S2, V2, Bc, tau)
        res[tau] = (r, (O - exact).abs().max().item())
    possible = n * (blocks - 1)
    lazy.append((name, res[0.0][0] / possible, res[8.0][0] / possible))
    print(f"{name:<16} 最大值变大（τ=0 就得缩放）的（行，块）{res[0.0][0] / possible:5.1%}  "
          f"τ=8 时真正缩放 {res[8.0][0] / possible:5.1%}  τ=8 的误差 {res[8.0][1]:.0e}")
out["lazy"] = lazy
# endregion lazy-rescale

print()
# region exp2-poly
# FA4 §3.1.3：2^x = 2^⌊x⌋ · 2^f，f ∈ [0,1)。2^⌊x⌋ 直接拼进浮点数的指数位，2^f 用多项式在乘加单元上算。
# 下面用 Remez 交换算法求相对误差最小的多项式（论文用 Sollya 求同一类多项式）。
def remez(deg, iters=30):
    f = lambda x: 2.0 ** x
    pts = [0.5 - 0.5 * math.cos(math.pi * k / (deg + 1)) for k in range(deg + 2)]
    for _ in range(iters):
        # 解 p(x_k) - 2^x_k = (-1)^k E 2^x_k（相对误差交替）
        A = torch.tensor([[x ** j for j in range(deg + 1)] + [(-1) ** k * f(x)] for k, x in enumerate(pts)], dtype=torch.float64)
        rhs = torch.tensor([f(x) for x in pts], dtype=torch.float64)
        sol = torch.linalg.solve(A, rhs)
        c = sol[:-1].tolist()
        xs = torch.linspace(0, 1, 20001, dtype=torch.float64)
        err = (sum(cj * xs ** j for j, cj in enumerate(c)) - 2 ** xs) / 2 ** xs
        # 在每个符号区间里找极值点，作为新的交错点
        sign = torch.sign(err)
        cuts = [0] + [k for k in range(1, len(xs)) if sign[k] != sign[k - 1]] + [len(xs)]
        new = [xs[a + int(err[a:b].abs().argmax())].item() for a, b in zip(cuts, cuts[1:])]
        if len(new) == deg + 2:
            pts = new
    return c


def exp2_poly(x, c):
    """FP32 里的“软件 exp2”：Cody–Waite 拆成整数部分和小数部分，小数部分用 Horner 乘加。"""
    x = x.to(torch.float32)
    k = torch.floor(x)
    f = x - k
    p = torch.full_like(f, c[-1])
    for cj in reversed(c[:-1]):
        p = p * f + cj                       # 每一步一次乘加（GPU 上是一条 FMA）
    return torch.ldexp(p, k.to(torch.int32))


xs = torch.linspace(-20, 0, 2_000_001, dtype=torch.float32).double()   # softmax 里 S - m ≤ 0；输入本身是 FP32
exact = 2 ** xs
hw32 = torch.exp2(xs.to(torch.float32)).double()
exp2_rows = []
bf = lambda t: t.to(torch.bfloat16).double()
for deg in (3, 5):
    c = remez(deg)
    soft = exp2_poly(xs, c).double()
    rel = ((soft - exact) / exact).abs().max().item()
    same = (bf(soft) == bf(exact)).double().mean().item()
    ulp = (bf(soft) - bf(exact)).abs() / (bf(exact) * 2 ** -7)       # BF16 有 7 位尾数
    within1 = (ulp <= 1.0 + 1e-12).double().mean().item()
    exp2_rows.append((deg, rel, same, within1))
    print(f"{deg} 次多项式：FP32 最大相对误差 {rel:.1e}；舍入成 BF16 后与精确值相同 {same:.1%}，相差不超过 1 个 ULP {within1:.2%}")
rel_hw = ((hw32 - exact) / exact).abs().max().item()
same_hw = (bf(hw32) == bf(exact)).double().mean().item()
print(f"torch.exp2（FP32）：最大相对误差 {rel_hw:.1e}；舍入成 BF16 后与精确值相同 {same_hw:.1%}")
print(f"BF16 本身的舍入误差上限：2^-8 = {2 ** -8:.1e}")
out["exp2"] = exp2_rows
# endregion exp2-poly

if args.export:
    args.export.parent.mkdir(parents=True, exist_ok=True)
    args.export.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
