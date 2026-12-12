# 第 1.2 章：FlashAttention——把注意力当成一道搬运题
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/flashattention
#
# 依赖：torch（pip install torch）。4 核 CPU 约 20 秒跑完，输出固定。
#   python flashattention.py                      # 打印正文里的全部结果
#   python flashattention.py --export out.json    # 另存配图用的数据
#
# 这里不测速度：CPU 没有 GPU 的 HBM/SRAM 两级结构，计时说明不了论文的论点。
# 我们做的是论文第 3 节的“纸面推理”的可运行版本：
#   1) 把算法 1（前向）和算法 4（反向）按论文的分块方式逐块写出来，用 float64 核对结果与梯度完全一致；
#   2) 每次在“HBM”和“SRAM”之间搬数据都记账（单位：元素个数），检验定理 2 的 Θ(N²d²/M)；
#   3) 同时数矩阵乘的 FLOPs，看“重算让 FLOPs 变多、搬运变少”到底差多少。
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
DT = torch.float64


# region ledger
class HBM:
    """记账本：只记“片外显存 ↔ 片上 SRAM”之间搬了多少个元素，不管在 SRAM 里算了多少次。"""

    def __init__(self):
        self.reads = 0
        self.writes = 0
        self.flops = 0          # 只数矩阵乘：(m×k)·(k×n) 记 2mkn

    def read(self, t):
        self.reads += t.numel()
        return t.clone()        # 拷到“SRAM”里，之后对它的修改不影响 HBM 里的原件

    def write(self, dst, idx, t):
        self.writes += t.numel()
        dst[idx] = t

    def mm(self, a, b):
        self.flops += 2 * a.shape[0] * a.shape[1] * b.shape[1]
        return a @ b

    @property
    def total(self):
        return self.reads + self.writes
# endregion ledger


# region standard
def standard_forward(Q, K, V, hbm):
    """论文算法 0：S、P 两张 N×N 的表都写回 HBM。"""
    N, d = Q.shape
    S = hbm.mm(hbm.read(Q), hbm.read(K).T) / math.sqrt(d)
    hbm.writes += S.numel()                       # 写 S
    S = hbm.read(S)                               # 读 S，算 softmax
    P = torch.softmax(S, dim=-1)
    hbm.writes += P.numel()                       # 写 P
    O = hbm.mm(hbm.read(P), hbm.read(V))          # 读 P、V
    hbm.writes += O.numel()                       # 写 O
    return O, P


def standard_backward(Q, K, V, O, dO, P, hbm):
    """论文算法 3：前向存下的 P 从 HBM 读回来，dP、dS 也各写一遍 N×N。"""
    d = Q.shape[1]
    dV = hbm.mm(hbm.read(P).T, hbm.read(dO)); hbm.writes += dV.numel()
    dP = hbm.mm(hbm.read(dO), hbm.read(V).T); hbm.writes += dP.numel()
    D = (hbm.read(dO) * hbm.read(O)).sum(-1, keepdim=True)    # D_i = dO_i · O_i
    dS = hbm.read(P) * (hbm.read(dP) - D); hbm.writes += dS.numel()
    dQ = hbm.mm(hbm.read(dS), hbm.read(K)) / math.sqrt(d); hbm.writes += dQ.numel()
    dK = hbm.mm(hbm.read(dS).T, hbm.read(Q)) / math.sqrt(d); hbm.writes += dK.numel()
    return dQ, dK, dV
# endregion standard


# region algorithm1
def block_sizes(M, d):
    """算法 1 第 1 行：SRAM 能放 M 个元素时的块大小。"""
    Bc = math.ceil(M / (4 * d))
    Br = min(math.ceil(M / (4 * d)), d)
    return Br, Bc


def flash_forward(Q, K, V, M, hbm):
    """论文算法 1：外层按 K、V 的块走，内层按 Q 的块走；O、ℓ、m 每走一步都读回、写回 HBM。"""
    N, d = Q.shape
    Br, Bc = block_sizes(M, d)
    scale = 1 / math.sqrt(d)
    O = torch.zeros(N, d, dtype=Q.dtype)
    l = torch.zeros(N, 1, dtype=Q.dtype)
    m = torch.full((N, 1), -math.inf, dtype=Q.dtype)
    hbm.writes += O.numel() + l.numel() + m.numel()            # 第 2 行：在 HBM 里初始化
    for j in range(0, N, Bc):
        Kj, Vj = hbm.read(K[j:j + Bc]), hbm.read(V[j:j + Bc])  # 第 6 行
        for i in range(0, N, Br):
            Qi, Oi = hbm.read(Q[i:i + Br]), hbm.read(O[i:i + Br])  # 第 8 行
            li, mi = hbm.read(l[i:i + Br]), hbm.read(m[i:i + Br])
            S = hbm.mm(Qi, Kj.T) * scale                       # 第 9 行，只在 SRAM 里
            m_blk = S.max(-1, keepdim=True).values             # 第 10 行
            P = torch.exp(S - m_blk)
            l_blk = P.sum(-1, keepdim=True)
            m_new = torch.maximum(mi, m_blk)                   # 第 11 行
            l_new = torch.exp(mi - m_new) * li + torch.exp(m_blk - m_new) * l_blk
            Oi = (li * torch.exp(mi - m_new) * Oi + torch.exp(m_blk - m_new) * hbm.mm(P, Vj)) / l_new
            hbm.write(O, slice(i, i + Br), Oi)                 # 第 12、13 行
            hbm.write(l, slice(i, i + Br), l_new)
            hbm.write(m, slice(i, i + Br), m_new)
    return O, l, m
# endregion algorithm1


# region algorithm4
def flash_backward(Q, K, V, O, dO, l, m, M, hbm):
    """论文算法 4（去掉 dropout）：不读 P，用 ℓ、m 在 SRAM 里把 S、P 重算一遍。"""
    N, d = Q.shape
    Br, Bc = block_sizes(M, d)
    scale = 1 / math.sqrt(d)
    dQ, dK, dV = (torch.zeros(N, d, dtype=Q.dtype) for _ in range(3))
    hbm.writes += 3 * N * d
    for j in range(0, N, Bc):
        Kj, Vj = hbm.read(K[j:j + Bc]), hbm.read(V[j:j + Bc])
        dKj, dVj = torch.zeros_like(Kj), torch.zeros_like(Vj)     # 在 SRAM 里累加
        for i in range(0, N, Br):
            Qi, Oi, dOi, dQi = (hbm.read(t[i:i + Br]) for t in (Q, O, dO, dQ))
            li, mi = hbm.read(l[i:i + Br]), hbm.read(m[i:i + Br])
            S = hbm.mm(Qi, Kj.T) * scale                      # 重算：多一次 QKᵀ
            P = torch.exp(S - mi) / li
            dVj += hbm.mm(P.T, dOi)
            dP = hbm.mm(dOi, Vj.T)
            D = (dOi * Oi).sum(-1, keepdim=True)              # 附录 B.2：D_i = dO_i·O_i，不用整行 P
            dS = P * (dP - D)
            hbm.write(dQ, slice(i, i + Br), dQi + hbm.mm(dS, Kj) * scale)
            dKj += hbm.mm(dS.T, Qi) * scale
        hbm.write(dK, slice(j, j + Bc), dKj)
        hbm.write(dV, slice(j, j + Bc), dVj)
    return dQ, dK, dV
# endregion algorithm4


# region exact
N, d = 256, 32
Q, K, V, dO = (torch.randn(N, d, dtype=DT) for _ in range(4))
Qr, Kr, Vr = (t.clone().requires_grad_() for t in (Q, K, V))
ref = torch.softmax(Qr @ Kr.T / math.sqrt(d), dim=-1) @ Vr
ref.backward(dO)
for M in (512, 2048, 8192):
    O, l, m = flash_forward(Q, K, V, M, HBM())
    grads = flash_backward(Q, K, V, O, dO, l, m, M, HBM())
    err_o = (O - ref).abs().max().item()
    err_g = max((g - r.grad).abs().max().item() for g, r in zip(grads, (Qr, Kr, Vr)))
    print(f"SRAM 放 {M:>5} 个元素（块 {block_sizes(M, d)}）：输出最大误差 {err_o:.1e}，梯度最大误差 {err_g:.1e}")
# endregion exact


def count(N, d, M, backward=True):
    """在随机数据上真跑一遍，返回两种做法的读写元素数和 FLOPs。"""
    Q, K, V, dO = (torch.randn(N, d, dtype=torch.float32) for _ in range(4))
    std, fl = HBM(), HBM()
    O, P = standard_forward(Q, K, V, std)
    if backward:
        standard_backward(Q, K, V, O, dO, P, std)
    O2, l, m = flash_forward(Q, K, V, M, fl)
    if backward:
        flash_backward(Q, K, V, O2, dO, l, m, M, fl)
    return std, fl


print()
# region theorem2
# 定理 2：标准做法 Θ(Nd + N²)，FlashAttention Θ(N²d²/M)。固定 N=1024、d=64，只改 SRAM 大小 M。
N, d = 1024, 64
sweep = []
for M in (1024, 2048, 4096, 8192, 16384, 32768, 65536):
    std, fl = count(N, d, M, backward=False)
    sweep.append((M, std.total, fl.total))
    print(f"M = {M:>6}（块 {str(block_sizes(M, d)):>9}）  标准 {std.total / 1e6:5.2f}M  "
          f"Flash {fl.total / 1e6:5.2f}M  Flash ÷ (N²d²/M) = {fl.total / (N * N * d * d / M):.2f}")
# endregion theorem2

print()
# region n-sweep
# 两种做法的读写都随 N 平方增长：FlashAttention 没有改变复杂度的阶，只改了 N² 前面的系数。
M = 51200
for N in (512, 1024, 2048, 4096):
    std, fl = count(N, 64, M, backward=False)
    print(f"N = {N:>4}：标准 {std.total / N ** 2:4.2f} 个 N²，Flash {fl.total / N ** 2:4.2f} 个 N²，"
          f"标准 ÷ Flash = {std.total / fl.total:.1f}")
# endregion n-sweep

print()
# region fig2
# 论文图 2 左：GPT-2 medium，N=1024，d=64，前向+反向。论文实测 HBM 读写 40.3 GB 对 4.4 GB，FLOPs 66.6 对 75.2 G。
# 按“约 100KB 的 SRAM”、16 位数据算，M ≈ 51200 个元素。
std, fl = count(1024, 64, 51200)
fig2 = {"std_total": std.total, "flash_total": fl.total, "std_flops": std.flops, "flash_flops": fl.flops}
print(f"HBM 读写：标准 {std.total / 1e6:.2f}M 个元素，Flash {fl.total / 1e6:.2f}M，少 {std.total / fl.total:.1f} 倍"
      f"（论文实测 40.3/4.4 = {40.3 / 4.4:.1f} 倍）")
print(f"矩阵乘 FLOPs：标准 {std.flops / 1e9:.3f}G，Flash {fl.flops / 1e9:.3f}G，多 {fl.flops / std.flops - 1:.1%}"
      f"（论文 75.2/66.6 多 {75.2 / 66.6 - 1:.1%}）")
per_head = 40.3e9 / 2 / (64 * 16)            # 论文的 GB 按 16 位、batch 64 × 16 个头摊到每个头
print(f"论文的 40.3 GB 摊到每个头约 {per_head / 1e6:.1f}M 个元素 = {per_head / 1024 ** 2:.1f} 个 N²；"
      f"我们的标准做法只数到 {std.total / 1024 ** 2:.1f} 个 N²")
# endregion fig2

print()
# region head-dim
# 定理 2 的前提：d² 远小于 M。固定 M（约 100KB 的 SRAM，16 位），把头维度从 64 加到 256。
head_dim = []
for d in (32, 64, 128, 256):
    std, fl = count(4096, d, 51200, backward=False)
    head_dim.append((d, std.total, fl.total))
    print(f"N=4096，d={d:>3}：d²/M = {d * d / 51200:5.2f}  块 {str(block_sizes(51200, d)):>10}  "
          f"Flash 读写是标准做法的 {fl.total / std.total:5.1%}")
# endregion head-dim

if args.export:
    args.export.parent.mkdir(parents=True, exist_ok=True)
    args.export.write_text(json.dumps({
        "N": 1024, "d": 64, "sweep": sweep, "head_dim": head_dim,
        "fig2": fig2,
    }, indent=1), encoding="utf-8")
    print("wrote", args.export)
