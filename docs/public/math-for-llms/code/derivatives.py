# %% 只动一个权重
# 导读：甲是正确词元。先猜权重增大一小步，损失应当上升还是下降。
# region forward
from math import exp, log1p, isclose


def loss(w):
    g = 2*w - 1
    return max(-g, 0) + log1p(exp(-abs(g)))


w = 1.0
g = 2*w - 1
p = 1 / (1 + exp(-g))
print(f"分差 {g:g} 概率 {p:.6f} 损失 {loss(w):.6f}")
# endregion forward

# %% 顺着计算图往回走
# 导读：逐项写出损失对概率、概率对分差、分差对权重的导数。漏掉最后一项会差几倍？
# region chain
dL_dp = -1 / p
dp_dg = p * (1 - p)
dg_dw = 2
slope = dL_dp * dp_dg * dg_dw
curvature = dg_dw**2 * dp_dg
print(f"斜率 {slope:.6f} 二阶导数 {curvature:.6f}")
assert isclose(slope, 2 * (p - 1))
# endregion chain

# %% 用割线检查斜率
# 导读：每次把步长减半，比较前向差分和中心差分的绝对误差。
# region check
def differences(f, x, h):
    forward = (f(x + h) - f(x)) / h
    center = (f(x + h) - f(x - h)) / (2*h)
    return forward, center


steps = [0.5 / 2**i for i in range(6)]
frames = []
for h in steps:
    a, b = differences(loss, w, h)
    ea, eb = abs(a - slope), abs(b - slope)
    print(f"h={h:g} 前向误差 {ea:.7f} 中心误差 {eb:.7f}")
# endregion check
    frames.append(dict(cells=[["步长 h", f"{h:g}"], ["中心斜率", f"{b:.7f}"],
                              ["前向误差", f"{ea:.7f}"], ["中心误差", f"{eb:.7f}"]],
                       caption=f"在权重左右各走 {h:g}，用两端的损失计算中心斜率。"))
assert isclose(differences(loss, w, 1e-5)[1], slope, abs_tol=1e-8)

# %% 步长太小与函数有尖角
# 导读：分别检查浮点数能否移动，以及左右两边是否同意中心差分的答案。
print("极小步长", w + 1e-18 == w, differences(loss, w, 1e-18))
relu = lambda x: max(x, 0.0)
right, center = differences(relu, 0, 0.25)
left = (relu(0) - relu(-0.25)) / 0.25
print("ReLU 左、中心、右", left, center, right)

# %% 用微分预估一次更新
# 导读：若步长减半，线性预测的误差会缩小多少？试着再加上二阶项。
for dw in (0.2, 0.1, 0.05):
    actual = loss(w + dw) - loss(w)
    linear = slope * dw
    quadratic = linear + curvature * dw**2 / 2
    print(f"步长 {dw:g} 实际变化 {actual:.6f} 一阶 {linear:.6f} 二阶 {quadratic:.6f}")
