# %% 从一个样本到两个样本
# 导读：比较单条负对数损失与两条相反记录的均值。把分差推大能让谁持续受益？
from math import exp, log1p, log, isclose


def softplus(x):
    return max(x, 0) + log1p(exp(-abs(x)))


def mean(g):
    return (softplus(g) + softplus(-g))/2


for g in [-2, 0, 1, 2, 10]:
    print(f"分差 {g:3}  只看甲 {softplus(-g):.6f}  均值 {mean(g):.6f}")

# %% 沿着一条谷底走
# 导读：固定分差为零，依次改变权重。给两个参数都加上二次代价，再看最低点。
# region ridge
def cost(w, b):
    return mean(2*w+b) + (w*w+b*b)/2


for w in [-1, 0, 0.5, 1]:
    b = -2*w
    print(f"参数 ({w:g}, {b+0:g})  均值 {mean(2*w+b):.6f}  加罚后 {cost(w,b):.6f}")
# endregion ridge

# %% 把分差限制在下界以上
# 导读：先解出固定分差下范数最小的一对参数，再判断下界是否挡住了原点。
# region solution
def solve(c):
    g = max(c, 0)
    w, b = 2*g/5, g/5
    multiplier = 1/(1+exp(-g)) - 0.5 + g/5
    return w, b, multiplier


cases, frames = [], []
for c in [-1, 0, 0.5, 1, 1.5]:
    w, b, mu = solve(c)
    val = cost(w, b)
    cases.append((c, w, b, mu, val))
    print(f"下界 {c:g}  解 ({w:g}, {b:g})  乘子 {mu:.6f}  目标 {val:.6f}")
    frames.append(dict(cells=[["分差下界", f"{c:g}"], ["最优参数", f"({w:g}, {b:g})"],
                              ["乘子", f"{mu:.5f}"], ["最小值", f"{val:.5f}"]],
                       caption=f"下界为 {c:g}，最优分差为 {2*w+b:g}，约束余量为 {2*w+b-c:g}。"))
# endregion solution

# %% 分别验算四条 KKT 条件
# 导读：约束写成 c−2w−b≤0。试着反转拉格朗日项的符号，哪一步会报错？
# region kkt
for c, w, b, mu, val in cases:
    g = 2*w+b
    r = exp(-softplus(-g))-0.5
    assert c-g <= 1e-12 and mu >= 0
    assert abs(mu*(c-g)) < 1e-12
    assert abs(2*r+w-2*mu) < 1e-12 and abs(r+b-mu) < 1e-12
print(f"{len(cases)} 组解全部通过 KKT 检查")
# endregion kkt

# %% 乘子等于收紧下界的边际代价吗
# 导读：在下界 1 附近重新求解两次，用最优值的差商验证乘子。
def optimum(c):
    w, b, _ = solve(c)
    return cost(w, b)


h = 1e-5
slope = (optimum(1+h)-optimum(1-h))/(2*h)
print(f"最优值斜率 {slope:.6f}  乘子 {solve(1)[2]:.6f}")
assert isclose(slope, solve(1)[2])
assert isclose(optimum(-1), log(2))
