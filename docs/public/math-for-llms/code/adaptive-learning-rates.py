# %% 同一个学习率下的两个坐标
# 导读：起点是原点，目标为 (2,1)。对照普通梯度下降和按历史平方缩放的第一步。
from math import sqrt, isclose

eta, eps = 0.1, 1e-8
g0 = (-2, -9)
for g in g0:
    print(f"梯度 {g}  普通位移 {-eta*g:.6f}  归一化位移 {-eta*g/(abs(g)+eps):.6f}")

# %% 固定梯度流，比较两种分母
# 导读：前三步是小梯度，第四步出现一次尖峰。观察过去的尖峰在两种算法里保留多久。
stream = [1, 1, 1, 8, 1, 1, 1, 1]
# region scale
acc = rms = 0
scales = []
for k, g in enumerate(stream, 1):
    acc += g*g
    rms = 0.5*rms+0.5*g*g
    a = eta/(sqrt(acc)+eps)
    r = eta/(sqrt(rms)+eps)
    scales.append((k, a, r))
    print(f"步 {k}  AdaGrad 系数 {a:.6f}  RMSProp 系数 {r:.6f}")
# endregion scale

# %% 在一条换向的梯度序列上计算 Adam
# 导读：故意使用较短的记忆时间，方便观察方向翻转。每次返回下一步需要的原始状态。
# region adam
def adam(g, m, v, k, b1=0.8, b2=0.9):
    m = b1*m+(1-b1)*g
    v = b2*v+(1-b2)*g*g
    mh, vh = m/(1-b1**k), v/(1-b2**k)
    return m, v, -eta*mh/(sqrt(vh)+eps)


m = v = 0.0
frames, changes = [], []
for k, g in enumerate([2, 2, 2, -2, -2, -2, -2], 1):
    m, v, dx = adam(g, m, v, k)
    changes.append((k, g, m, dx))
    print(f"步 {k}  梯度 {g:2}  一阶矩 {m:.5f}  位移 {dx:+.6f}")
    frames.append(dict(cells=[["更新次数", str(k)], ["当前梯度", str(g)],
                              ["一阶矩", f"{m:.4f}"], ["实际位移", f"{dx:+.5f}"]],
                       caption=f"第 {k} 步，参数向{'正' if dx>0 else '负'}方向移动，当前梯度为 {g}。"))
# endregion adam

# %% 常量梯度下核对偏差修正
# 导读：若梯度始终为 2，修正后的均值应为 2，二阶原点矩应为 4。
m = v = 0.0
for k in range(1, 9):
    m, v, dx = adam(2, m, v, k)
    assert isclose(m/(1-0.8**k), 2) and isclose(v/(1-0.9**k), 4)
print(f"第八步  原始一阶矩 {m:.6f}  修正后 {m/(1-0.8**8):.6f}")

# %% 回到二维目标
# 导读：两个坐标各自维护一对状态。检查纵坐标越过目标后，动量还会把它带多远。
for target, factor in [(2, 1), (1, 9)]:
    x = m = v = 0.0
    for k in range(1, 17):
        m, v, dx = adam(factor*(x-target), m, v, k)
        x += dx
    print(f"目标 {target}  第十六步坐标 {x:.6f}  末次位移 {dx:+.6f}")
