# %% 预算放在两个坐标之间
# 导读：两个权重非负且和为 1。消去 y 以后，先检查一元目标的极小点。
from math import hypot, isclose


def loss(x, y):
    return ((x-2)**2+9*(y-1)**2)/2


opt = (0.2, 0.8)
for z in [(0, 1), opt, (0.5, 0.5), (1, 0)]:
    print(f"权重 {z}  损失 {loss(*z):.4f}")

# %% 从任意点回到线段
# 导读：先作正交投影，再限制到两个端点之间。比较直接归一化的结果。
# region project
def project(a, b):
    x = min(1.0, max(0.0, (1+a-b)/2))
    return x, 1-x


for z in [(2, 1), (-1, 2), (0.25, 0.45)]:
    x, y = project(*z)
    print(f"输入 {z}  投影 ({x:g}, {y:g})")
# endregion project

# %% 执行投影梯度下降
# 导读：从右端点开始。打印投影后的可行点，并跟踪沿约束方向的误差。
# region iterate
def update(z, rate):
    x, y = z
    return project(x-rate*(x-2), y-rate*9*(y-1))


path = [(1.0, 0.0)]
for _ in range(6):
    path.append(update(path[-1], 0.1))
# endregion iterate
frames = []
for k, (x, y) in enumerate(path):
    assert isclose(x+y, 1) and min(x, y) >= 0
    assert isclose(x-opt[0], 0.8*0.5**k)
    print(f"步 {k}  x={x:.4f}  y={y:.4f}  损失 {loss(x,y):.6f}")
    frames.append(dict(cells=[["步数", str(k)], ["权重 x", f"{x:.4f}"],
                              ["权重 y", f"{y:.4f}"], ["损失", f"{loss(x,y):.5f}"]],
                       caption=f"第 {k} 步，两权重之和为 {x+y:g}，横向误差为 {x-opt[0]:.4f}。"))

# %% 梯度不为零时怎样判断最优
# 导读：在解析解检查拉格朗日乘子和投影梯度映射，两种残差都应接近零。
x, y = opt
lam = 2-x
gx, gy = x-2, 9*(y-1)
a, b = update(opt, 0.1)
residual = hypot(a-x, b-y)/0.1
assert hypot(gx+lam, gy+lam) < 1e-12 and residual < 1e-12
print(f"乘子 {lam:.2f}  梯度范数 {hypot(gx,gy):.6f}  投影残差 {residual:.6f}")

# %% 只投影一次会怎样
# 导读：把无约束最优点投影回来，再和约束最优点比较。思考哪种距离与损失一致。
once = project(2, 1)
print(f"投影一次 {loss(*once):.4f}  约束最优 {loss(*opt):.4f}")
assert loss(*once) > loss(*opt)
