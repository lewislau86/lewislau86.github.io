# 第 2.2 章：Kaplan 2020——神经语言模型的规模定律（标准库小计算）
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/kaplan-scaling-laws
#
# 只用 Python 标准库，`python kaplan-scaling-laws.py` 一秒内跑完，输出固定。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。
# 这里不训练模型：只把论文里的公式和常数代进去重算一遍，再拿后来的模型核对。
# 训练小模型的对照实验在同目录的 scaling-law-lab.py。

import math

PF_DAY = 1e15 * 24 * 3600                                             # 论文 §1.3：1 PF-day = 8.64e19 次浮点运算

# region params
# 论文式 (2.1)：不含嵌入的参数量 N ≈ 2·d_model·n_layer·(2·d_attn + d_ff) = 12·n_layer·d_model²
# （取 d_attn = d_model、d_ff = 4·d_model，忽略偏置和 LayerNorm）。词嵌入 n_vocab·d_model、位置嵌入 n_ctx·d_model 不算。
def non_embedding(n_layer, d_model):
    return 12 * n_layer * d_model ** 2

def embedding(d_model, n_vocab=50_257, n_ctx=1_024):
    return (n_vocab + n_ctx) * d_model

# （名字，层数，宽度，上下文）：论文最小的形状、GPT-2 的最小和最大一档、GPT-3 175B
shapes = [("论文最小 (2, 128)", 2, 128, 1024), ("GPT-2 124M", 12, 768, 1024),
          ("GPT-2 1.5B", 48, 1600, 1024), ("GPT-3 175B", 96, 12288, 2048)]
for name, L, d, ctx in shapes:
    n, e = non_embedding(L, d), embedding(d, n_ctx=ctx)
    print(f"{name:<18} 不含嵌入 N = {n / 1e6:12,.2f}M   嵌入 {e / 1e6:9,.2f}M   嵌入占全部参数的 {e / (n + e):6.1%}")
# endregion params

# region laws
# 论文表 5 的拟合常数（尺度常数随分词方式变化，没有绝对意义）
alpha_N, N_c = 0.076, 8.8e13           # L(N) = (N_c/N)^α_N，N 不含嵌入
alpha_D, D_c = 0.095, 5.4e13           # L(D) = (D_c/D)^α_D，D 是 token 数，早停
alpha_C, C_c = 0.050, 3.1e8            # L(C_min) = (C_c/C_min)^α_C，C 以 PF-day 计
print(f"参数翻倍，损失乘以 2^-α_N = {2 ** -alpha_N:.3f}")
print(f"模型放大 8 倍，为避免过拟合数据只需放大 8^0.74 = {8 ** 0.74:.1f} 倍")
for name, p in [("最优参数量", 0.73), ("最优 token 数", 0.27)]:
    print(f"算力 ×10：{name} ×{10 ** p:.1f}")
# endregion laws

# region gpt3-budget
# 用表 6 的“算力最优”公式，给 GPT-3 的算力配一个模型：N = 1.3e9·C_min^0.73，D = 2e10·C_min^0.27（C_min 以 PF-day 计）。
# C_min 是“批量远小于临界批量时”需要的算力；在临界批量附近训练要多花一倍，所以取 C_min = C/2。
C_gpt3 = 3.14e23                                                      # GPT-3 论文表 D.1：3,640 PF-days
C_min = C_gpt3 / PF_DAY / 2
N_k, D_k = 1.3e9 * C_min ** 0.73, 2e10 * C_min ** 0.27
print(f"GPT-3 的算力 = {C_gpt3 / PF_DAY:,.0f} PF-days；按表 6：N ≈ {N_k / 1e9:.0f}B，D ≈ {D_k / 1e9:.0f}B token，"
      f"每个参数 {D_k / N_k:.2f} 个 token，6ND = {6 * N_k * D_k:.2e}")
print(f"GPT-3 实际：N = 175B，D = 300B token，每个参数 {300 / 175:.2f} 个 token，6ND = {6 * 175e9 * 300e9:.2e}")
# endregion gpt3-budget

# region contradiction
# §6.3：算力最优的训练里，数据只按 C^0.27 增长；可要不过拟合，数据得按 N^0.74 ∝ C^0.54 增长。
# 两条线迟早相交。交点 = L(C_min) 与 L(D(C_min)) 相等的地方：(C_c/C)^α_C = (D_c / D(C))^α_D。
def crossing(D_coef, D_exp, aC=alpha_C, aD=alpha_D, Dc=D_c):
    x = (aC * math.log(C_c) - aD * math.log(Dc / D_coef)) / (aC - aD * D_exp)
    C = math.exp(x)
    return C, (C_c / C) ** aC, D_coef * C ** D_exp

for label, coef, exp_ in [("表 6：D = 2e10·C^0.27", 2e10, 0.27), ("式 (6.7)：D = 4e10·C^0.26", 4e10, 0.26)]:
    C, L, D = crossing(coef, exp_)
    N = 1.3e9 * C ** 0.73                                             # 同一算力下表 6 的最优参数量
    print(f"{label:<24} 交点 C* ≈ {C:9.3g} PF-days（{C * PF_DAY:.1e} FLOPs），N* ≈ {N:.1e}，D* ≈ {D:.1e} token，L* ≈ {L:.2f} nats")
print("论文 (6.8)：C* ~ 1e4 PF-days，N* ~ 1e12，D* ~ 1e12 token，L* ~ 1.7 nats，“数值高度不确定，可差一个数量级”")
# endregion contradiction

# region critical-batch
# 式 (5.3)：临界批量只取决于损失，B_crit(L) = B_*/L^(1/α_B)，B_* = 2.1e8 token，α_B = 0.21。
for L in (3.0, 2.5, 2.0):
    print(f"损失 {L} nats 时，临界批量 ≈ {2.1e8 / L ** (1 / 0.21) / 1e6:.1f}M token")
# endregion critical-batch
