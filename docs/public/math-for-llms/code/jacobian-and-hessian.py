# %% 两个参数，两个概率
# 导读：先看每一列的和。甲的概率增加时，乙的概率必须减少多少？
from math import exp, log1p, isclose


def loss(w, b):
    g = 2*w+b
    return max(-g, 0) + log1p(exp(-abs(g)))


# region matrices
w, b = 1.0, -1.0
p = exp(-loss(w, b))
q = p*(1-p)
J = ((2*q, q), (-2*q, -q))
H = ((4*q, 2*q), (2*q, q))
for name, matrix in [("J", J), ("H", H)]:
    for x, y in matrix:
        print(f"{name}  {x: .6f}  {y: .6f}")
# endregion matrices

# %% 向前送一个扰动，向后传一组权重
# 导读：用甲的负对数损失给两个概率加权。把方向换成 (1,-2) 再检查内积。
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


# region products
v, u = (1, 0), (-1/p, 0)
jv = tuple(dot(row, v) for row in J)
grad = tuple(dot(col, u) for col in zip(*J))
print("Jv", *(f"{a:.6f}" for a in jv))
print("转置乘 u", *(f"{a:.6f}" for a in grad))
assert isclose(dot(u, jv), dot(grad, v), abs_tol=1e-12)
# endregion products

# %% 只算海森矩阵在一个方向上的作用
# 导读：对照显式矩阵乘法。沿等高线走，返回的两个分量会同时消失吗？
# region hvp
def hvp(v):
    scale = q*(2*v[0]+v[1])
    return 2*scale, scale


for direction in [(1, -2), (2, 1), (1, 0)]:
    hv = hvp(direction)
    assert all(isclose(x, dot(row, direction)) for x, row in zip(hv, H))
    print(f"方向 {direction}  Hv ({hv[0]:.6f}, {hv[1]:.6f})")
# endregion hvp

# %% 将真实损失与两种预测对齐
# 导读：保持偏置不动，把权重增量从 0.4 连续减半。观察两列误差的缩小速度。
frames, rows = [], []
for h in [0.4, 0.2, 0.1, 0.05, 0.025]:
    actual = loss(w+h, b)
    linear = loss(w, b) + grad[0]*h
    quadratic = linear + 0.5*H[0][0]*h*h
    err1, err2 = abs(actual-linear), abs(actual-quadratic)
    rows.append((h, actual, linear, quadratic))
    print(f"h={h:g}  真值 {actual:.6f}  一阶 {linear:.6f}  二阶 {quadratic:.6f}")
    frames.append(dict(cells=[["权重增量", f"{h:g}"], ["真实损失", f"{actual:.6f}"],
                              ["一阶误差", f"{err1:.6f}"], ["二阶误差", f"{err2:.6f}"]],
                       caption=f"权重增加 {h:g}，补上曲率后，绝对误差缩小到原来的 {err2/err1:.2%}。"))

# %% 用损失的四个角核对混合偏导
# 导读：从两行函数值中分别估算权重斜率，再沿偏置方向作差。
h = 1e-4
cross = (loss(w+h, b+h)-loss(w-h, b+h)-loss(w+h, b-h)+loss(w-h, b-h))/(4*h*h)
print(f"混合偏导  差分 {cross:.6f}  解析 {H[0][1]:.6f}")
assert abs(cross-H[0][1]) < 1e-7
