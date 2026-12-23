# %% 固定第一行，只改第三行
# 导读：三篇文档各有四个特征。沿列做训练态 BatchNorm，沿行做 LayerNorm。
from math import sqrt, fsum, isclose
from statistics import mean


# region axes
def norm(x, eps=1e-5, center=True):
    shift = mean(x) if center else 0
    v = [t-shift for t in x]
    scale = sqrt(mean(t*t for t in v)+eps)
    return [t/scale for t in v]


def batch(x):
    columns = [norm(col) for col in zip(*x)]
    return [list(row) for row in zip(*columns)]


a = [1, 2, 3, 6]
b = [3, 4, 5, 8]
frames, rows = [], []
for c in range(-9, 12):
    x = [a, b, [c, 6, 7, 10]]
    bn, ln = batch(x)[0][0], norm(a)[0]
    rows.append((c, bn, ln))
    frames.append(dict(cells=[["丙的首项", str(c)], ["第一列均值", f"{(4+c)/3:.3f}"],
                              ["甲的 BN 首项", f"{bn:.4f}"], ["甲的 LN 首项", f"{ln:.4f}"]],
                       caption=f"丙的首项改成 {c}，甲的原始首项一直是 {a[0]}。"))
    if c in (-9, -1, 5, 11):
        print(f"丙 {c:2}  甲的 BN {bn:.5f}  甲的 LN {ln:.5f}")
# endregion axes

# %% 冻结统计量，再更换批次
# 导读：用第一批的总体方差模拟一次校准，比较另一批的首个坐标。
ref = [1, 3, 5]
mu = mean(ref)
var = mean((t-mu)**2 for t in ref)
frozen = (1-mu)/sqrt(var+1e-5)
print(f"冻结均值 {mu}  方差 {var:.5f}  甲的输出 {frozen:.5f}")
print(f"换批重算 {norm([1, 3, -9])[0]:.5f}")

# %% 给每个坐标加上常数
# 导读：比较平移前后的均值、均方根，再把同一行切成两个组。
# region rms
def rms(x):
    return sqrt(mean(t*t for t in x))


for shift in (0, 10):
    x = [t+shift for t in a]
    for name, center in (("LN", True), ("RMS", False)):
        y = norm(x, center=center)
        mu_out = 0.0 if abs(mean(y)) < 1e-12 else mean(y)
        print(f"平移 {shift:2}  {name}  首项 {y[0]:.4f}  均值 {mu_out:.4f}  均方根 {rms(y):.6f}")
# endregion rms
grouped = norm(a[:2])+norm(a[2:])
print("分组后", *(f"{v:.5f}" for v in grouped))

# %% 几乎相同的四个坐标
# 导读：改变根号内的稳定项。用解析公式检查归一化后保留了多少方差。
for eps in (1e-8, 1e-6, 1e-4):
    y = norm([0.999, 0.999, 1.001, 1.001], eps)
    ratio = rms(y)**2
    assert isclose(ratio, 1e-6/(1e-6+eps))
    print(f"稳定项 {eps:g}  输出方差 {ratio:.6f}")

# %% 把梯度传过一条残差支路
# 导读：残差分支固定为乘二。比较两个放置位置对整体平移的响应。
# region residual
def block(x, pre):
    if pre:
        return [t+2*z for t, z in zip(x, norm(x))]
    return norm([3*t for t in x])


h = 1e-4
for pre in (True, False):
    plus = block([t+h for t in a], pre)
    minus = block([t-h for t in a], pre)
    slope = (fsum(plus)-fsum(minus))/(2*h)
    assert isclose(slope, 4 if pre else 0, abs_tol=1e-8)
    print("前置" if pre else "后置", f"输出和沿平移方向的导数 {round(slope, 5)+0.0:.5f}")
# endregion residual
