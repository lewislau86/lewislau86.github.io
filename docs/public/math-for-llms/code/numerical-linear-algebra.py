# %% 只换两行的顺序
# 导读：这段消元只处理二阶方阵。用同一组数据比较有无部分选主元的差别。
from math import hypot, isclose, sqrt
from struct import pack, unpack

# region pivot
def solve(A, b, pivot=True):
    (a, c), (d, e) = A
    u, v = b
    if pivot and abs(d) > abs(a):
        a, c, d, e, u, v = d, e, a, c, v, u
    if a == 0:
        raise ValueError("首主元为零")
    factor = d/a
    tail = e-factor*c
    if tail == 0:
        raise ValueError("第二个主元为零")
    y = (v-factor*u)/tail
    return (u-c*y)/a, y


A = ((2**-60, 1), (1, 1))
for pivot in (False, True):
    x, y = solve(A, (1, 2), pivot)
    print(f"换行 {pivot}  解 ({x:g}, {y:g})  第二行残差 {2-x-y:g}")
# endregion pivot

# %% 两行读数越来越相似
# 导读：固定第二个读数的扰动，只缩小两行之差。与未扰动系统的解比较。
# region condition
delta = 2**-20
rows, frames = [], []
for k in range(4, 25, 2):
    d = 2**-k
    A = ((1, 1), (1, 1+d))
    b = (2, 2+d)
    x, y = solve(A, (b[0], b[1]+delta))
    residual = max(abs(2-x-y), abs(2+d-x-(1+d)*y))
    error = max(abs(x-1), abs(y-1))
    cond = (2+d)**2/d
    assert isclose(error, delta/d) and isclose(residual, delta)
    rows.append((k, cond, residual, error))
# endregion condition
    frames.append(dict(cells=[["行差指数 k", str(k)], ["原方程残差", f"{residual:.3g}"],
                              ["第一项 x", f"{x:.6g}"], ["第二项 y", f"{y:.6g}"]],
                       caption=f"行差为 2 的负 {k} 次方，解的最大绝对误差为 {error:.6g}。"))
    if k % 4 == 0:
        print(f"k={k:2}  条件数 {cond:.4g}  残差 {residual:.5g}  解误差 {error:.6g}")

# %% 正规方程丢掉了哪一项
# 导读：三行两列，第二列有两个微小分量。用正交变换把它们合到一个位置。
# region qr
d = 2**-28
gram = ((1, 1), (1, 1+2*d*d))
r22 = hypot(d, d)
y = ((d+d)/sqrt(2))/r22
x = 2-y
print(f"正规方程末主元 {gram[1][1]-1:g}  QR 末主元 {r22:.6g}")
print(f"正交消元解 ({x:.6f}, {y:.6f})")
assert isclose(x, 1) and isclose(y, 1)
# endregion qr

# %% 复用低精度因子修正解
# 导读：模拟以单精度保存下三角乘子和上三角主元，高精度算残差、更新解。
def single(value):
    return unpack(">f", pack(">f", value))[0]


m = single(1/3)
u22 = single(2-m)


def low_solve(a, b):
    y = single((b-m*a)/u22)
    return single((a-y)/3), y


x, y = low_solve(1, 1)
for i in range(3):
    r1, r2 = 1-(3*x+y), 1-(x+2*y)
    print(f"修正 {i} 次  最大残差 {max(abs(r1),abs(r2)):.4g}")
    dx, dy = low_solve(r1, r2)
    x, y = x+dx, y+dy
assert isclose(x, 0.2) and isclose(y, 0.4)

# %% 幂迭代估计最大特征值
# 导读：矩阵只有两个对角元。固定起点与轮数，改变非主特征值，观察剩余方向。
for second in (1, 3.9):
    x = y = 1.0
    for _ in range(8):
        a, b = 4*x, second*y
        norm = hypot(a, b)
        x, y = a/norm, b/norm
    assert isclose(y/x, (second/4)**8)
    print(f"次特征值 {second:g}  分量比 {y/x:.6f}  瑞利商 {4*x*x+second*y*y:.6f}")
