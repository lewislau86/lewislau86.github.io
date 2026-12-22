# %% 确定哪些输出可以到达
# 导读：取上一节矩阵的前两列。用第三项等于前两项之和这条规则判断向量能否到达。
from math import hypot, isclose

# region plane
a, b = (1, 0, 1), (0, 1, 1)
normal = (-1, -1, 1)
target = (3, 1, 7)


def dot(x, y):
    return sum(u*v for u, v in zip(x, y, strict=True))


def combine(c, x, d, y):
    return tuple(c*u+d*v for u, v in zip(x, y, strict=True))


for z in (a, b, combine(3, a, 1, b), target):
    print(z, '法向分量的点积', dot(z, normal))
# endregion plane

# %% 沿法向移回平面
# 导读：从目标中减去法向分量。对照线性方程组一节，检查最近点与残差能否同时对上。
# region project
def project(z):
    scale = dot(z, normal)/dot(normal, normal)
    return combine(1, z, -scale, normal)


p = project(target)
residual = combine(1, target, -1, p)
print('投影', p, '残差', residual)
assert project(p) == p and dot(p, normal) == 0
assert dot(a, residual) == dot(b, residual) == 0
# endregion project

# %% 用两条正交基再次计算
# 导读：从第二条基向量中去掉第一条的分量，再把两条向量都缩成单位长度。
# region orthogonal
def unit(v):
    length = hypot(*v)
    if not length:
        raise ValueError('零向量无法归一化')
    return tuple(x/length for x in v)


v = combine(1, b, -dot(a, b)/dot(a, a), a)
q1, q2 = unit(a), unit(v)
recovered = combine(dot(target, q1), q1, dot(target, q2), q2)
assert all(isclose(x, y) for x, y in zip(recovered, p))
print('正交化后', v, '两基点积', dot(q1, q2))
print('重建', [round(x, 6) for x in recovered])
# endregion orthogonal

# %% 沿不可见的方向移动输入
# 导读：给二列矩阵加上第三列 a+b。输入加上零空间向量的倍数，跟踪输出是否变化。
# region null
def forward(x):
    u, v, w = x
    return (u+w, v+w, u+v+2*w)


x0 = (4, 2, 0)
frames = []
for t in (-2, -1, 0, 1, 2, 3):
    x = combine(1, x0, t, normal)
    y = forward(x)
    assert y == p
    print(t, x, y, dot(x, x))
    frames.append(dict(cells=[['自由参数', str(t)], ['输入', str(x)], ['输出', str(y)],
                              ['输入长度平方', str(dot(x, x))]],
                       caption=f'在同一组解中走到 t = {t}。输出不变，输入与零空间方向的点积为 {dot(x, normal)}。'))
# endregion null

# %% 练习：在所有解里挑长度最短的一个
# 导读：把任意解沿零空间方向的分量去掉。对这个对称矩阵，输入侧与输出侧恰好用同一法向。
shortest = project(x0)
assert forward(shortest) == p
assert dot(shortest, normal) == 0
print('最短解', shortest, '长度平方', dot(shortest, shortest))
