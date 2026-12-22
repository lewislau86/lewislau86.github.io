# %% 让偏置也能移动
# 导读：甲是正确词元。把权重增加 0.1，再试着只改偏置，让分差回到起点。
from math import exp, hypot, isclose, log1p


# region loss
def loss(w, b):
    g = 2*w + b
    return max(-g, 0) + log1p(exp(-abs(g)))


w, b = 1.0, -1.0
base = loss(w, b)
for dw, db in [(0, 0), (0.1, 0), (0, 0.1), (0.1, -0.2)]:
    print(f"改动 ({dw:g}, {db:g})  损失 {loss(w+dw, b+db):.6f}")
# endregion loss

# %% 用两条坐标线算偏导数
# 导读：改变 h 看差分与手算何时开始偏离。每次只动一个坐标。
# region partials
def gradient(w, b):
    g = 2*w + b
    r = -exp(-max(g, 0)) / (1 + exp(-abs(g)))
    return 2*r, r


def diff(u, v, h=1e-5):
    return (loss(w+h*u, b+h*v) - loss(w-h*u, b-h*v)) / (2*h)


gw, gb = gradient(w, b)
print(f"解析梯度 ({gw:.6f}, {gb:.6f})")
for h in [0.1, 0.01, 1e-5]:
    print(f"h={h:g}  差分 ({diff(1,0,h):.6f}, {diff(0,1,h):.6f})")
# endregion partials
assert isclose(gw, diff(1, 0)) and isclose(gb, diff(0, 1))

# %% 固定预算，比较五个单位方向
# 导读：先预测哪一步损失下降最多。把沿等高线的方向反过来，会发生什么？
# region directions
directions = []
frames = []
for name, a, c in [("只动偏置", 0, 1), ("只动权重", 1, 0), ("沿等高线", 1, -2),
                   ("最陡上升", -2, -1), ("最陡下降", 2, 1)]:
    u, v = a/hypot(a, c), c/hypot(a, c)
    slope = gw*u + gb*v
    value = loss(w+0.1*u, b+0.1*v)
    assert abs(slope-diff(u, v)) < 1e-9
    print(f"{name}  方向导数 {slope:.6f}  新损失 {value:.6f}")
    directions.append((name, u, v, slope, value))
    frames.append(dict(cells=[["方向", name], ["分差变化", f"{0.1*(2*u+v):+.4f}"],
                              ["方向导数", f"{slope:.4f}"], ["新损失", f"{value:.4f}"]],
                       caption=f"{name}，走 0.1 后损失相对起点变化 {value-base:+.5f}。"))
# endregion directions

# %% 缩小步长看一阶误差
# 导读：沿最陡下降方向走半步，误差大约缩小到几分之一？
_, u, v, slope, _ = directions[-1]
for h in [0.1, 0.05, 0.025]:
    error = loss(w+h*u, b+h*v) - (base+h*slope)
    print(f"步长 {h:g}  一阶误差 {error:.7f}")
    assert 0 < error <= 5*h*h/8

# %% 两条坐标轴会漏掉什么
# 导读：原点处单独定义值为零。比较沿两条坐标轴和对角线靠近原点的结果。
def example(x, y):
    return x*y/(x*x+y*y) if x or y else 0.0


for t in [1, 0.1, 0.001]:
    print(f"t={t:g}  横轴 {example(t,0):g}  纵轴 {example(0,t):g}  对角 {example(t,t):g}")
