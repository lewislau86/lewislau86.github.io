# %% 独立重复四次
# 导读：每次都从同一个前缀重新采样。先猜恰好出现两次甲有多少种顺序。
from math import comb, exp, factorial, isclose, log, sqrt

# region binomial
def binomial(n, k, p):
    return comb(n, k)*p**k*(1-p)**(n-k)


p, n = 0.6, 4
counts = [binomial(n, k, p) for k in range(n+1)]
print("甲出现 0 到 4 次", *(f"{x:.4f}" for x in counts))
assert isclose(sum(counts), 1)
# endregion binomial

# %% 对照类别得分与概率
# 导读：从一对得分产生甲乙概率。先把两个得分都加 1000，检验整体平移。
def softmax(scores):
    z = [exp(x-max(scores)) for x in scores]
    return [v/sum(z) for v in z]


for shift in (0, 1000):
    a, b = softmax([log(3)+shift, log(2)+shift])
    print(f"平移 {shift}  甲 {a:.6f}  乙 {b:.6f}")
    assert isclose(a, p)

# %% 固定期望次数，让稀有事件越来越稀有
# 导读：改变试验次数，同时令每次发生概率为 2/n。比较没有发生和恰好两次的概率。
# region poisson
def poisson(k, rate):
    return exp(-rate)*rate**k/factorial(k)


rate = 2
frames, comparisons = [], []
for m in [4, 10, 25, 100, 1000]:
    zero, two = [binomial(m, k, rate/m) for k in (0, 2)]
    target = poisson(2, rate)
    comparisons.append((m, zero, two))
    print(f"n={m}  零次 {zero:.6f}  两次 {two:.6f}")
    frames.append(dict(cells=[["试验次数", str(m)], ["事件概率", f"{rate/m:g}"],
                              ["二项两次", f"{two:.6f}"], ["泊松两次", f"{target:.6f}"]],
                       caption=f"期望次数固定为 {rate}，恰好两次的概率相差 {abs(two-target):.6f}。"))
# endregion poisson
print(f"泊松极限  零次 {poisson(0,rate):.6f}  两次 {target:.6f}")

# %% 用四次观察更新未知概率
# 导读：假设这次并不知道甲的真实概率。从均匀先验开始，依次看到甲甲乙甲。
alpha, beta = 1, 1
for token in "甲甲乙甲":
    alpha += int(token == "甲")
    beta += int(token == "乙")
    print(f"看到{token}  Beta({alpha},{beta})  下次甲 {alpha/(alpha+beta):.6f}")
assert (alpha, beta) == (4, 2)

# %% 从计数分布读均值和标准差
# 导读：用枚举核对二项公式，再看首次出现甲要等超过四次的概率。
mean = sum(k*x for k, x in enumerate(counts))
variance = sum((k-mean)**2*x for k, x in enumerate(counts))
assert isclose(mean, n*p) and isclose(variance, n*p*(1-p))
print(f"均值 {mean:.2f}  标准差 {sqrt(variance):.6f}  等待超过四次 {counts[0]:.4f}")
