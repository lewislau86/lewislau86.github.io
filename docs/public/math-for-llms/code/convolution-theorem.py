# %% 用移位和加法算出参照答案
# 导读：把最后一次闪光改成 8，先猜最早会影响哪个输出。
from cmath import exp
from math import pi

x = [1, 2, 0, 4]
h = [1, 0.5, 0.25]

# region direct
def direct(x, h):
    out = [0.0]*(len(x)+len(h)-1)
    for j, a in enumerate(x):
        for r, b in enumerate(h):
            out[j+r] += a*b
    return out


reference = direct(x, h)
print("线性卷积", reference)
# endregion direct

# %% 用最朴素的 DFT 验证频域乘法
# 导读：正变换与逆变换的缩放不同。这里保留任意长度，便于只补一个零。
def transform(x, sign=-1):
    n = len(x)
    scale = 1/n if sign == 1 else 1
    return [scale*sum(a*exp(sign*2j*pi*k*j/n) for j, a in enumerate(x))
            for k in range(n)]


# region product
def via_spectrum(x, h, length):
    if length < max(len(x), len(h)):
        raise ValueError("不能裁掉输入")
    a = transform(x + [0]*(length-len(x)))
    b = transform(h + [0]*(length-len(h)))
    result = transform([u*v for u, v in zip(a, b)], sign=1)
    assert max(abs(z.imag) for z in result) < 1e-9
    return [round(z.real, 10)+0.0 for z in result]
# endregion product


print("循环卷积", via_spectrum(x, h, len(x)))

# %% 每轮多留一个位置，追踪折回到开头的尾巴
# 导读：先找能容下完整输出的最短长度，再判断继续补零的作用。
frames = []
lengths = range(len(x), len(reference)+3)
for length in lengths:
    y = via_spectrum(x, h, length)
    folded = [sum(reference[j::length]) for j in range(length)]
    assert max(abs(a-b) for a, b in zip(folded, y)) < 1e-9
    tail = max(0, len(reference)-length)
    print(f"L={length}  前两项 {y[:2]}  折回 {tail} 格")
    frames.append(dict(cells=[["变换长度", str(length)], ["折回格数", str(tail)],
                              ["第 0 格", f"{y[0]:g}"], ["第 1 格", f"{y[1]:g}"]],
                       caption=f"长度 {length}，" + (f"尾部 {tail} 格绕回开头。" if tail else "全部响应都能放下。"),
                       plot=dict(values=y, low=0, high=max(reference)*1.2, left="下标 0",
                                 right=f"下标 {length-1}", bars=True)))

# %% 将输入按块处理，叠加相邻的响应
# 导读：块长改成 1 或 3，观察最后一个短块和重叠区。
# region blocks
def overlap_add(x, h, size):
    out = [0.0]*(len(x)+len(h)-1)
    for start in range(0, len(x), size):
        block = x[start:start+size]
        values = via_spectrum(block, h, len(block)+len(h)-1)
        for j, v in enumerate(values):
            out[start+j] += v
    return out
# endregion blocks


print("分块结果", overlap_add(x, h, 2))
assert all(overlap_add(x, h, b) == reference for b in (1, 2, 3, 4))

# %% 单独考察一个有零点的滤波器
# 导读：改动正则强度，比较接近零的响应和恰好为零的响应。
alternating = [1, -1, 1, -1]
print("平均滤波后", via_spectrum(alternating, [0.5, 0.5], 4))
lam = 0.01
print("正则逆增益", [round(v/(v*v+lam), 4) for v in (1, 0.01, 0)])
