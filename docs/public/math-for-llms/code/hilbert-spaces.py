# %% 从三个采样点构造两个正交方向
# 导读：将直线的截距和斜率看成两个向量。换一组不对称的横坐标，观察正交化的作用。
from math import sqrt, isclose

x = [-1, 0, 1]
y = [1, 0, 1]
ones = [1] * len(x)


def dot(a, b):
    return sum(u*v for u, v in zip(a, b, strict=True))


def remove(a, u):
    coef = dot(a, u) / dot(u, u)
    return [v - coef*w for v, w in zip(a, u)]


def unit(a):
    length = sqrt(dot(a, a))
    return [v/length for v in a]


u, v = unit(ones), unit(remove(x, ones))
print(f"长度平方 {dot(u,u):.4f} 和 {dot(v,v):.4f}，内积 {abs(dot(u,v)):.4f}")

# %% 分解观测与残差
# 导读：先预测倾斜直线会不会比水平线更好，再看第二个投影系数。
# region fit
def project(a, basis):
    weights = [dot(a, b) for b in basis]
    return [sum(c*b[i] for c, b in zip(weights, basis)) for i in range(len(a))]


fit = project(y, [u, v])
r = [a-b for a, b in zip(y, fit)]
assert isclose(dot(y, y), dot(fit, fit) + dot(r, r))
print("拟合", [round(t, 4) for t in fit])
print("残差", [round(t, 4) for t in r])
print(f"与常数、横坐标的内积绝对值 {abs(dot(r,ones)):.5f} 和 {abs(dot(r,x)):.5f}")
# endregion fit

# %% 在最佳直线两侧调斜率
# 导读：保持拟合值的平均数不变，增加一个沿中心化横坐标的分量，看看误差怎样累加。
centered = remove(x, ones)
frames = []
for delta in (-1, -0.5, 0.5, 1, 0):
    move = [delta*t for t in centered]
    err = [a-b for a, b in zip(r, move)]
    loss, extra = dot(err, err), dot(move, move)
    assert isclose(loss, dot(r, r) + extra, abs_tol=1e-12)
    print(f"斜率改变量 {delta:+.1f}  误差平方和 {loss:.4f}")
    frames.append(dict(cells=[["斜率改变量", f"{delta:+.1f}"], ["原残差平方和", f"{dot(r,r):.4f}"],
                              ["新增平方和", f"{extra:.4f}"], ["总平方和", f"{loss:.4f}"]],
                       caption=f"斜率改变 {delta:+.1f}，残差和移动方向正交，交叉项为零。"))

# %% 加入一个正交方向
# 导读：把残差归一化，用三个坐标重建观测。若数据已落在直线上，两个方向就够了。
basis = [u, v]
if dot(r, r) > 1e-20:
    basis.append(unit(r))
energy = [dot(y, b)**2 for b in basis]
assert isclose(sum(energy), dot(y, y))
print("各方向能量", [round(t, 4) for t in energy])
print("重建", [round(t, 4) for t in project(y, basis)])

# %% 在加权内积下表示同一个读数
# 导读：第二个坐标的权重加大四倍。要继续读出第二项，代表向量该如何调整？
# region riesz
weights = [1, 4, 1]
reader = [0, 1, 0]
h = [a/w for a, w in zip(reader, weights)]
z = [3, 2, -1]
readout = dot(z, [w*t for w, t in zip(weights, h)])
assert isclose(readout, dot(z, reader))
print("代表向量", h)
print(f"加权内积读数 {readout:.2f}")
# endregion riesz
