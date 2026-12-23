# %% 同一批输入上列出四类预测
# 导读：用正负一编码，阈值左负右正。相同输入只能得到相同预测。
from itertools import product
from math import sqrt, log
from statistics import mean
from random import Random

xs = [1, 2, 3, 4]


def families(xs):
    grid = sorted(set(xs))
    ranks = [grid.index(x) for x in xs]
    m = len(grid)
    const = [(-1,)*len(xs), (1,)*len(xs)]
    threshold = [tuple(1 if j >= t else -1 for j in ranks) for t in range(m+1)]
    interval = sorted({tuple(1 if a <= j < b else -1 for j in ranks)
                       for a in range(m+1) for b in range(a, m+1)})
    free = [tuple(row[j] for j in ranks) for row in product((-1, 1), repeat=m)]
    return const, threshold, interval, free


classes = families(xs)
print("四类预测向量数", list(map(len, classes)))

# %% 固定一次随机符号，先让规则争取最高分
# 导读：每对上一个位置得一分，相反扣一分，最后除以样本数。
# region score
def score(h, signs):
    return sum(v*s for v, s in zip(h, signs))/len(signs)


def best(hypotheses, signs):
    return max(score(h, signs) for h in hypotheses)


example = (1, -1, 1, -1)
print("交替符号下五个阈值的得分", [score(h, example) for h in classes[1]])
print("各类最高分", [best(hs, example) for hs in classes])
# endregion score

# %% 精确平均所有符号排列
# 导读：先对规则取最大，再平均符号。交换顺序时每个固定向量的期望都是零。
# region exact
def complexity(hypotheses):
    n = len(hypotheses[0])
    return mean(best(hypotheses, s) for s in product((-1, 1), repeat=n))


samples = [xs, [1, 1, 3, 3], [2, 2, 2, 2]]
table = [[complexity(hs) for hs in families(sample)] for sample in samples]
for sample, row in zip(samples, table):
    print("读数", sample, "复杂度", row)
# endregion exact

# %% 重放全部十六种符号
# 导读：逐帧改变符号，观察哪个阈值获胜。中间的累计均值依赖遍历顺序。
frames, maxima = [], []
for signs in product((-1, 1), repeat=len(xs)):
    scores = [score(h, signs) for h in classes[1]]
    maxima.append(max(scores))
    label = "".join("+" if s == 1 else "−" for s in signs)
    frames.append(dict(cells=[["随机符号", label], ["最左获胜切点", str(scores.index(max(scores)))],
                              ["最高分", f"{max(scores):.2f}"], ["累计均值", f"{mean(maxima):.4f}"]],
                       caption=f"第 {len(maxima)} 组符号 {label}，每向右移一次切点，就多判一项为负。",
                       plot=dict(values=scores, low=-1, high=1, bars=True,
                                 left="全为正", right="全为负")))
assert mean(maxima) == table[0][1]
print("最高分频数", [(v, maxima.count(v)) for v in sorted(set(maxima))])
print("有限类上界", round(sqrt(2*log(len(classes[1]))/len(xs)), 5))

# %% 与有限次随机估计对照
# 导读：这里种子只控制随机符号。每轮用同一张符号表比较四类规则。
def estimate(seed, trials):
    rng = Random(seed)
    draws = [tuple(rng.choice((-1, 1)) for _ in xs) for _ in range(trials)]
    return [mean(best(hs, s) for s in draws) for hs in classes]


trials = 512
runs = [estimate(seed, trials) for seed in (7, 17, 27)]
for name, values in zip(("常数", "阈值", "区间", "自由"), zip(*runs)):
    print(f"{name}  均值 {mean(values):.5f}  范围 {min(values):.5f} 至 {max(values):.5f}")
