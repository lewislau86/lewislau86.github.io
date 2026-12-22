# %% 用更新编号生成学习率
# 导读：从第 1 次更新开始编号。预热结束恰好到达峰值，末次恰好到达下限。
from math import cos, pi, prod, isclose

# region schedule
def schedule(k, total=12, warm=3, peak=0.2, floor=0.02):
    if not (1 <= k <= total and 1 <= warm < total and 0 <= floor <= peak):
        raise ValueError("检查编号、预热长度和上下限")
    if k <= warm:
        return peak*k/warm
    progress = (k-warm)/(total-warm)
    return floor+(peak-floor)*(1+cos(pi*progress))/2


rates = [schedule(k) for k in range(1, 13)]
print("逐步学习率", *(f"{r:.4f}" for r in rates))
# endregion schedule
assert isclose(rates[2], 0.2) and isclose(rates[-1], 0.02)

# %% 把调度放回二维目标
# 导读：横向和纵向的曲率相差九倍。观察同一个调度何时让纵向误差翻转。
# region train
def train(rates, start=(0, 0)):
    x, y = start
    path = []
    for rate in rates:
        x -= rate*(x-2)
        y -= 9*rate*(y-1)
        path.append((x, y, ((x-2)**2+9*(y-1)**2)/2))
    return path


path = train(rates)
# endregion train
frames = []
for k, (rate, (x, y, val)) in enumerate(zip(rates, path), 1):
    print(f"步 {k:2}  学习率 {rate:.5f}  纵向因子 {1-9*rate:+.5f}  损失 {val:.6f}")
    frames.append(dict(cells=[["更新编号", str(k)], ["学习率", f"{rate:.5f}"],
                              ["纵向因子", f"{1-9*rate:+.4f}"], ["损失", f"{val:.5f}"]],
                       caption=f"第 {k} 次更新，纵向误差{'反号' if 9*rate>1 else '保持符号'}，横坐标为 {x:.5f}。"))

# %% 核对误差乘积与顺序
# 导读：把学习率顺序倒过来。对固定海森矩阵的二次目标，终点与中途损失分别怎样变化？
reverse = train(rates[::-1])
for i, (h, target) in enumerate([(1, 2), (9, 1)]):
    error = -target*prod(1-h*r for r in rates)
    assert isclose(path[-1][i]-target, error, abs_tol=1e-12)
    assert isclose(path[-1][i], reverse[-1][i], abs_tol=1e-12)
for name, run in [("原顺序", path), ("倒顺序", reverse)]:
    print(f"{name}  第三步 {run[2][2]:.6f}  终点 {run[-1][2]:.6f}")

# %% 恢复训练要记住更新编号
# 导读：在第五步保存模型。分别用原进度和重置进度恢复，核对最终损失。
saved = path[4][:2]
resume = train(rates[5:], saved)[-1]
reset = train(rates[:7], saved)[-1]
assert resume == path[-1]
print(f"恢复进度 {resume[2]:.6f}  重启预热 {reset[2]:.6f}")

# %% 加入一条固定的非平稳目标序列
# 导读：前六步目标为 1，后六步为 3。两次使用同一批次顺序，仅调换学习率。
def changing(sequence):
    x = 0
    for rate, target in zip(sequence, [1]*6+[3]*6, strict=True):
        x -= rate*(x-target)
    return x


print(f"变化目标  原顺序参数 {changing(rates):.6f}  倒顺序参数 {changing(rates[::-1]):.6f}")
