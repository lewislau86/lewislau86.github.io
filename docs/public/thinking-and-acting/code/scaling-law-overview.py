# 第 2.0 章：Scaling Law 导读（标准库小计算）
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/scaling-law-overview
#
# 只用 Python 标准库，`python scaling-law-overview.py` 一秒内跑完，输出固定。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。
# 用的是一条已经发表的规模定律：Besiroglu 等（2024）对 Chinchilla 数据重新拟合的
# L(N, D) = E + A/N^α + B/D^β（N 是全部参数，D 是训练 token 数，L 是 MassiveText 上的损失，单位 nats）。

import math

# region law
E, A, B, alpha, beta = 1.8172, 482.01, 2085.43, 0.3478, 0.3658


def loss(N, D):
    return E + A / N ** alpha + B / D ** beta


def optimal(C):
    """算力 C = 6ND 固定时，让损失最低的 N 和 D（Chinchilla 式 4）。"""
    G = (alpha * A / (beta * B)) ** (1 / (alpha + beta))
    N = G * (C / 6) ** (beta / (alpha + beta))
    return N, C / (6 * N)
# endregion law

# region frontier
# 沿着算力最优前沿走：每多 10 倍算力，模型多大、数据多少、损失降到哪里。
print(f"{'算力 C (FLOPs)':>14} {'最优 N':>9} {'最优 D':>9} {'D/N':>5} {'损失':>6} {'可降部分 L−E':>12}")
for k in range(21, 28):
    C = 10.0 ** k
    N, D = optimal(C)
    L = loss(N, D)
    print(f"{C:14.0e} {N / 1e9:8.1f}B {D / 1e12:8.2f}T {D / N:5.0f} {L:6.3f} {L - E:12.3f}")
# endregion frontier

# region diminishing
# 前沿上的“可降部分”按幂律缩小：L − E ∝ C^(−αβ/(α+β))。
k = alpha * beta / (alpha + beta)
print(f"可降部分 ∝ C^-{k:.3f}：算力 ×10，可降部分 ×{10 ** -k:.2f}；可降部分减半，算力要 ×{2 ** (1 / k):.0f}")
# endregion diminishing
