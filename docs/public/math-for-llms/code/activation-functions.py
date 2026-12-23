# %% 用同一条直线拟合三个点
# 导读：第二层接收两条分支，检查中间有无整流时的二阶差分。
from math import exp, erf, sqrt, pi, fsum, isclose


def relu(x):
    return max(0, x)


for name, fn in [("恒等", lambda x: x), ("整流", relu)]:
    y = [fn(x)+fn(-x) for x in (-1, 0, 1)]
    print(f"{name}  三点 {y}  二阶差分 {y[0]-2*y[1]+y[2]}")

# %% 同时读取数值和局部斜率
# 导读：GELU 使用高斯分布函数，SiLU 使用逻辑函数。在负半轴寻找斜率的变号位置。
# region curves
def sigmoid(x):
    t = exp(-abs(x))
    return 1/(1+t) if x >= 0 else t/(1+t)


def gate(x, kind):
    if kind == "GELU":
        p = (1+erf(x/sqrt(2)))/2
        dp = exp(-x*x/2)/sqrt(2*pi)
    elif kind == "SiLU":
        p = sigmoid(x)
        dp = p*(1-p)
    else:
        raise ValueError(kind)
    return x*p, p+x*dp
# endregion curves


frames = []
for i in range(-16, 17):
    x = i/4
    g, dg = gate(x, "GELU")
    s, ds = gate(x, "SiLU")
    frames.append(dict(cells=[["输入", f"{x:g}"], ["SiLU 输出", f"{s:.4f}"],
                              ["SiLU 斜率", f"{ds:.4f}"], ["GELU 斜率", f"{dg:.4f}"]],
                       caption=f"输入为 {x:g} 时，GELU 输出为 {g:.4f}，ReLU 输出为 {relu(x):g}。"))
    if i in (-8, -4, 0, 4, 8):
        print(f"x={x:2g}  SiLU {s:.4f}  斜率 {ds:.4f}  GELU {g:.4f}  斜率 {dg:.4f}")
    for kind in ("GELU", "SiLU"):
        h = 1e-5
        slope = (gate(x+h, kind)[0]-gate(x-h, kind)[0])/(2*h)
        assert isclose(slope, gate(x, kind)[1], abs_tol=1e-8)

# %% 拆开 SwiGLU 的两条支路
# 导读：固定内容和上游梯度，只改门的输入。注意门输入为零时哪个偏导仍然存在。
# region swiglu
def swiglu(a, b, upstream):
    value, slope = gate(b, "SiLU")
    return a*value, upstream*value, upstream*a*slope


for b in (-2, 0, 2):
    y, da, db = swiglu(3, b, 1)
    print(f"门 {b:2}  输出 {y:.4f}  内容梯度 {da:.4f}  门梯度 {db:.4f}")
# endregion swiglu

# %% 只提高乙的分数
# 导读：沿用三个候选的相对权重，计算概率向量对第二个分数的偏导。
# region column
def column(p, j):
    return [v*((i == j)-p[j]) for i, v in enumerate(p)]


p = [0.6, 0.3, 0.1]
direction = column(p, 1)
assert abs(fsum(direction)) < 1e-12
print("乙的分数增加时  三个斜率", *(f"{v:.3f}" for v in direction))
print(f"乙的负对数概率斜率 {-direction[1]/p[1]:.3f}")
# endregion column

# %% 穷举一层中的所有权重符号
# 导读：两维输入固定。四种等可能的符号组合给出精确的总体二阶矩。
from itertools import product
from statistics import mean


for variance in (0.5, 1.0):
    activations = [relu(sqrt(variance)*(a+b)) for a, b in product([-1, 1], repeat=2)]
    second = mean(x*x for x in activations)
    print(f"权重方差 {variance}  二阶矩 {second:.3f}  方差 {second-mean(activations)**2:.3f}")
print(f"八层零点 sigmoid 导数乘积 {0.25**8:.7g}")
