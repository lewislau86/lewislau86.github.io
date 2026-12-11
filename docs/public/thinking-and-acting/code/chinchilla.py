# 第 2.4 章：Chinchilla——算力最优与过度训练（标准库小计算）
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/chinchilla
#
# 只用 Python 标准库，`python chinchilla.py` 一秒内跑完，输出固定。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。
# 这里不训练模型：只把论文的拟合结果代进去重算，再和后来的复核、后来的模型对照。
# 训练小模型的对照实验在同目录的 scaling-law-lab.py。

# region approach3
# 论文式 (10)：L(N, D) = E + A/N^α + B/D^β。N 是全部参数（含嵌入），D 是训练 token 数，L 是 MassiveText 上的损失。
# 在 C = 6ND 的约束下求最小值，得到式 (4)：N_opt = G·(C/6)^a，D_opt = (C/6)^b / G，
# 其中 G = (αA/(βB))^(1/(α+β))，a = β/(α+β)，b = α/(α+β)。
FITS = {
    "论文式 (10)，四舍五入": dict(E=1.69, A=406.4, B=410.7, alpha=0.34, beta=0.28),
    "论文 TeX 源码里的精确值": dict(E=1.6934, A=406.4, B=410.7, alpha=0.3392, beta=0.2849),
    "Besiroglu 等 2024 重新拟合": dict(E=1.8172, A=482.01, B=2085.43, alpha=0.3478, beta=0.3658),
}

def loss(p, N, D):
    return p["E"] + p["A"] / N ** p["alpha"] + p["B"] / D ** p["beta"]

def optimum(p, C):
    G = (p["alpha"] * p["A"] / (p["beta"] * p["B"])) ** (1 / (p["alpha"] + p["beta"]))
    a = p["beta"] / (p["alpha"] + p["beta"])
    N = G * (C / 6) ** a
    return N, C / (6 * N), a

C_GOPHER = 5.76e23                                                    # 论文图 2、表 3 用的 Gopher 算力
for name, p in FITS.items():
    N, D, a = optimum(p, C_GOPHER)
    print(f"{name:<22} a = {a:.3f}   Gopher 的算力下：N ≈ {N / 1e9:5.1f}B，D ≈ {D / 1e12:4.2f}T，每个参数 {D / N:5.1f} 个 token")
# endregion approach3

# region same-compute
# 同一份算力的两种花法：Gopher（280B 参数、300B token）和 Chinchilla（70B 参数、1.4T token）。
for name, N, D in [("Gopher", 280e9, 300e9), ("Chinchilla", 70e9, 1.4e12)]:
    print(f"{name:<10} 6ND = {6 * N * D:.2e}   每个参数 {D / N:4.1f} 个 token   预测损失："
          + "   ".join(f"{loss(p, N, D):.3f}" for p in FITS.values()))
print("（预测损失三列依次对应上面三组拟合）")
# endregion same-compute

# region table3
# 论文表 3（第一种做法的投影）：参数量、算力、token 数。看两件事：每个参数分到几个 token，6ND 和表里的算力是否一致。
table3 = [(400e6, 1.92e19, 8.0e9), (1e9, 1.21e20, 20.2e9), (10e9, 1.23e22, 205.1e9), (67e9, 5.76e23, 1.5e12),
          (175e9, 3.85e24, 3.7e12), (280e9, 9.90e24, 5.9e12), (520e9, 3.43e25, 11.0e12), (1e12, 1.27e26, 21.2e12),
          (10e12, 1.30e28, 216.2e12)]
for N, C, D in table3:
    print(f"N = {N / 1e9:7,.1f}B   D/N = {D / N:4.1f}   6ND / 表中算力 = {6 * N * D / C:.3f}")
# endregion table3

# region tokens-per-param
# 后来的模型每个参数分到多少 token（D/N）。MoE 模型分别按全部参数和每个 token 激活的参数算。
models = [  # （名字，全部参数，激活参数，训练 token，出处）
    ("Chinchilla", 70e9, None, 1.4e12, "论文表 1"),
    ("LLaMA 7B", 6.7e9, None, 1.0e12, "LLaMA 论文表 2"),
    ("LLaMA 65B", 65.2e9, None, 1.4e12, "LLaMA 论文表 2"),
    ("Llama 2 7B", 7e9, None, 2.0e12, "Llama 2 论文 §2.1"),
    ("Llama 3 8B", 8e9, None, 15e12, "Llama 3 模型卡，“15T+”"),
    ("Llama 3 405B", 405e9, None, 15.6e12, "Llama 3 论文 §3.2.1"),
    ("Gemma 3 1B", 1e9, None, 2e12, "Gemma 3 报告 §2.2"),
    ("DeepSeek-V3", 671e9, 37e9, 14.8e12, "DeepSeek-V3 报告"),
    ("Kimi K2", 1.04e12, 32e9, 15.5e12, "Kimi K2 报告"),
]
for name, total, active, D, src in models:
    act = f"，按激活参数 {D / active:6,.0f}" if active else ""
    print(f"{name:<13} D/N = {D / total:6,.0f}{act}   （{src}）")
# endregion tokens-per-param
