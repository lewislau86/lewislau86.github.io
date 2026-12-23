# %% 从十六张等可能的票到八条路径
# 导读：这次把每一份权重明确设为总体模型的一部分，不能据此断言真实系统没有 111。
from fractions import Fraction as F
from collections import defaultdict

paths = [f"{i:03b}" for i in range(8)]
q = dict(zip(paths, [F(n, 16) for n in (2, 4, 2, 4, 1, 1, 2, 0)]))
assert sum(q.values()) == 1 and min(q.values()) >= 0
print("路径与概率", [(x, str(q[x])) for x in paths])

# %% 把路径上的质量推到成本轴上
# 导读：同一成本可以来自多条路径。改变错误代价时，请同时检查成本类别是否合并。
# region push
def cost(x):
    return int(x[0]) + 4*int(x[2])


def pushforward(law, observe):
    result = defaultdict(F)
    for x, mass in law.items():
        result[observe(x)] += mass
    return dict(result)


def mean(law, f):
    return sum(mass*f(x) for x, mass in law.items())


law = pushforward(q, cost)
print("成本分布", sorted((v, str(p)) for v, p in law.items()))
print("路径上求期望", mean(q, cost), "成本轴上求期望", mean(law, lambda v: v))
# endregion push

# %% 联合概率与两个边缘的乘积
# 导读：只保留检索位和出错位，合并是否引用。再比较两个独立请求各出错一次的概率。
joint = pushforward(q, lambda x: x[0]+x[2])
r = pushforward(q, lambda x: x[0])["1"]
e = pushforward(q, lambda x: x[2])["1"]
print("检索", r, "出错", e, "同次都发生", joint["11"], "边缘乘积", r*e)
print("给定检索的出错概率", joint["11"]/r)
print("两次独立请求都错", e*e)

# %% 依次看见检索、引用和结果
# 导读：把每个前缀组内的平均成本填回各条路径。总质量为零的组暂填零。
# region conditional
def conditional(k, missing=0):
    masses = pushforward(q, lambda x: x[:k])
    sums = defaultdict(F)
    for x in paths:
        sums[x[:k]] += q[x]*cost(x)
    return {a: sums[a]/p if p else F(missing) for a, p in masses.items()}
# endregion conditional


frames = []
for k in range(4):
    estimates = conditional(k)
    masses = pushforward(q, lambda x: x[:k])
    preds = [estimates[x[:k]] for x in paths]
    expected = mean(q, lambda x: estimates[x[:k]])
    mse = mean(q, lambda x: (cost(x)-estimates[x[:k]])**2)
    assert expected == mean(q, cost)
    print(f"前 {k} 位  分组预测", [str(v) for v in estimates.values()], "均方误差", mse)
    frames.append(dict(cells=[["已见位数", str(k)], ["预测均值", str(expected)],
                              ["均方误差", str(mse)], ["零质量组", str(sum(p == 0 for p in masses.values()))]],
                       caption=f"可见前 {k} 位，按路径顺序画出各自所在组的条件平均成本。",
                       plot=dict(values=list(map(float, preds)), low=0, high=max(law),
                                 bars=True, left=paths[0], right=paths[-1])))

# %% 改写一个零概率结果上的值
# 导读：比较两种条件期望的版本，核对它们是否在每一个正质量的点上一致。
for fill in (0, 5, 99):
    full = conditional(3, fill)
    assert all(full[x] == cost(x) for x in paths if q[x])
    print("111 填", fill, "期望", mean(q, full.get), "均方误差", mean(q, lambda x: (cost(x)-full[x])**2))
