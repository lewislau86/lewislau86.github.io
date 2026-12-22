# %% 一步之前
# 导读：计算两个坐标的斜率，先猜哪一个坐标会先越过目标。
from math import isclose, hypot

# region step
def loss(x, y):
    return ((x-2)**2+9*(y-1)**2)/2


def grad(x, y):
    return x-2, 9*(y-1)


def step(z, rate):
    return tuple(v-rate*g for v, g in zip(z, grad(*z)))


start = (0, 0)
print(f"起点损失 {loss(*start):.6f}  梯度 {grad(*start)}")
# endregion step

# %% 同一起点的四种步长
# 导读：逐次保存轨迹。关注纵坐标误差是衰减、反号还是增大。
rates = [1/9, 0.2, 2/9, 0.25]
tracks = []
for rate in rates:
    path = [start]
    for t in range(8):
        path.append(step(path[-1], rate))
        x, y = path[-1]
        assert isclose(x-2, -2*(1-rate)**(t+1), abs_tol=1e-12)
        assert isclose(y-1, -(1-9*rate)**(t+1), abs_tol=1e-12)
    tracks.append(path)
    print(f"步长 {rate:.6f}  一步 {loss(*path[1]):.6f}  八步 {loss(*path[-1]):.6f}")

# %% 观察误差翻转
# 导读：使用第二条轨迹。每次更新前后，哪个坐标从目标的一边跳到另一边？
frames = []
for t, (x, y) in enumerate(tracks[1]):
    frames.append(dict(cells=[["更新次数", str(t)], ["横向误差", f"{x-2:.4f}"],
                              ["纵向误差", f"{y-1:.4f}"], ["损失", f"{loss(x,y):.5f}"]],
                       caption=f"第 {t} 步，纵坐标在目标{'上方' if y>1 else '下方'}，误差绝对值为 {abs(y-1):.4f}。"))
    if t <= 3:
        print(f"步 {t}  x={x:.3f}  y={y:.3f}  损失 {loss(x,y):.5f}")

# %% 沿负梯度精确搜索
# 导读：最优单步学习率由当前梯度决定。核对新梯度与旧梯度正交。
gx, gy = grad(*start)
exact = (gx*gx+gy*gy)/(gx*gx+9*gy*gy)
z = step(start, exact)
assert abs(sum(a*b for a, b in zip(grad(*z), grad(*start)))) < 1e-12
print(f"精确步长 {exact:.6f}  一步损失 {loss(*z):.6f}")

# %% 从大步长开始回溯
# 导读：每次不满足充分下降就减半，并记录多付出了几次前向计算。
# region search
def search(z, rate=1.0, c=0.1):
    size = hypot(*grad(*z))**2
    for trial in range(1, 41):
        candidate = step(z, rate)
        if loss(*candidate) <= loss(*z)-c*rate*size:
            return rate, trial, candidate
        rate *= 0.5
    raise RuntimeError("没有找到充分下降的步长")


rate, trials, dest = search(start)
print(f"回溯接受 {rate:g}  试算 {trials} 次  损失 {loss(*dest):.6f}")
# endregion search
