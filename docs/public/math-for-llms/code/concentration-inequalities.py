# %% 用二项分布精确计算尾概率
# 导读：从相同前缀独立重采样 100 次。把恰好 75 次也算入右尾，使用整数权重避免阈值舍入。
from math import ceil, comb, exp, log

# region exact
def tail(n, k):
    return sum(comb(n, j)*3**j*2**(n-j) for j in range(k, n+1))/5**n


p, threshold = 0.6, 0.75
eps = threshold-p
print(f"至少 75 次 {tail(100,75):.8f}  超过 75 次 {tail(100,76):.8f}")
# endregion exact

# %% 只用均值和方差
# 导读：用非负的样本频率做马尔可夫界，再对偏离均值的平方应用同一个不等式。
n = 100
sigma2 = p*(1-p)
markov = p/threshold
cheb = sigma2/(n*eps**2)
print(f"马尔可夫 {markov:.8f}  切比雪夫 {cheb:.8f}")

# %% 比较三个指数上界
# 导读：固定同一个单侧事件。切比雪夫给出的双侧界也能覆盖这条右尾。
# region bounds
def divergence(q, p):
    return q*log(q/p)+(1-q)*log((1-q)/(1-p))


def bounds(n):
    hoeffding = exp(-2*n*eps**2)
    bernstein = exp(-n*eps**2/(2*sigma2+2*eps/3))
    chernoff = exp(-n*divergence(threshold, p))
    return hoeffding, bernstein, chernoff


hoeff, bern, chern = bounds(n)
print(f"霍夫丁 {hoeff:.8f}  伯恩斯坦 {bern:.8f}  切尔诺夫 {chern:.8f}")
# endregion bounds

# %% 增加独立抽样次数
# 导读：只用 4 的倍数，确保 75% 对应整数。先猜样本翻倍后精确尾概率是否也只缩小一半。
frames, rows = [], []
for m in (20, 40, 80, 100, 200):
    k = 3*m//4
    true = tail(m, k)
    h, b, c = bounds(m)
    assert 0 < true <= min(h, b, c, sigma2/(m*eps**2))
    rows.append((m, true, h, c))
    print(f"n={m}  精确 {true:.8f}  霍夫丁 {h:.8f}")
    frames.append(dict(cells=[["抽样数", str(m)], ["精确概率", f"{true:.3g}"],
                              ["霍夫丁界", f"{h:.3g}"], ["切尔诺夫界", f"{c:.3g}"]],
                       caption=f"独立抽样 {m} 次，右尾从 {k} 次甲开始，霍夫丁界约为真值的 {h/true:.2f} 倍。"))

# %% 同时检查多个预先固定的前缀
# 导读：改成双侧误差不超过 0.05，所有前缀的总失败概率预算为 0.05。输出每个前缀的充分样本数。
tol, delta = 0.05, 0.05
for size in [1, 10, 100]:
    minimum = ceil(log(2*size/delta)/(2*tol**2))
    assert 2*size*exp(-2*minimum*tol**2) <= delta
    print(f"前缀数 {size}  每个前缀至少取 {minimum} 次可满足该界")
