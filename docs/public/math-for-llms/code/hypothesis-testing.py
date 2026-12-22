# %% 固定方向，计算一次右尾概率
# 导读：旧规则给甲的概率为 0.6。事先约定只检测上升，且固定观察 20 次。
from math import comb, isclose


# region tail
n, observed, p0, alpha = 20, 16, 0.6, 0.05


def mass(n, j, p):
    return comb(n,j)*p**j*(1-p)**(n-j)


def tail(n, k, p):
    return sum(mass(n,j,p) for j in range(k,n+1))


pvalue = tail(n, observed, p0)
print(f"恰好 {observed} 次 {mass(n,observed,p0):.6f}  至少 {observed} 次 {pvalue:.6f}")
# endregion tail

# %% 逐个移动拒绝门槛
# 导读：把门槛向右推一次，比较误报和检出率。备择情形暂取真实概率 0.8。
# region critical
def critical(size, level):
    return next(k for k in range(size+2) if tail(size,k,p0) <= level)


cut = critical(n, alpha)
size = tail(n, cut, p0)
power = tail(n, cut, 0.8)
# endregion critical
frames = []
for k in range(14,19):
    false_alarm, detect = tail(n,k,p0), tail(n,k,0.8)
    print(f"门槛 {k}  误报 {false_alarm:.6f}  检出 {detect:.6f}")
    frames.append(dict(cells=[["至少出现", f"{k} 次"], ["误报率", f"{false_alarm:.2%}"],
                              ["检出率", f"{detect:.2%}"], ["漏报率", f"{1-detect:.2%}"]],
                       caption=f"把门槛定为 {k}，观测到 {observed} 次时会{'拒绝' if observed>=k else '不拒绝'}原假设。"))
assert size <= alpha < tail(n,cut-1,p0)

# %% 事先规划样本量
# 导读：固定两种概率和显著性水平，枚举第一次达到八成检出率的样本量。
def plan(m):
    k = critical(m, alpha)
    return m, k, tail(m,k,p0), tail(m,k,0.8)


first = next(m for m in range(1,151) if plan(m)[3] >= 0.8)
for m in [first-1, first, first+1]:
    m, k, a, b = plan(m)
    print(f"样本 {m}  门槛 {k}  误报 {a:.6f}  检出 {b:.6f}")

# %% 同时查看二十个独立前缀
# 导读：全部前缀都符合原假设时，比较用实际误报率和标称上限计算的结果。
m = 20
adjusted = critical(n, alpha/m)
print(f"至少一次误报 {1-(1-size)**m:.6f}  若单项恰为 5% 则为 {1-(1-alpha)**m:.6f}")
print(f"校正后门槛 {adjusted}  联合上界 {m*tail(n,adjusted,p0):.6f}")

# %% 两个模型在同一组题上作答
# 导读：只数一方答对的题目。在零假设下，十道有分歧的题里每一方等可能获胜。
both, only_new, only_old, neither = 8, 8, 2, 2
pairs = both+only_new+only_old+neither
different = only_new+only_old
paired = tail(different,only_new,0.5)
print(f"新旧差值 {(only_new-only_old)/pairs:.1%}  分歧 {different}  单侧概率 {paired:.6f}")
assert isclose(paired,56/1024)
