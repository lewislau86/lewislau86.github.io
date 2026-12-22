# %% 从两个分量读出三种长度
# 导读：把两个特征看成平面上的坐标。沿网格走、沿直线走、只数最大的偏移，分别会得到多长？
from math import dist, hypot, isclose

x = (3, 1)
u = (1, 1)


def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))


print('三种范数', sum(map(abs, x)), round(hypot(*x), 5), max(map(abs, x)))
assert isclose(hypot(*x)**2, dot(x, x))

# %% 同一个查询，用点积和余弦排两次序
# 导读：一个键与查询完全同向，另一个键更长。预测两个指标分别选谁。
# region scores
def cosine(a, b):
    if not hypot(*a) or not hypot(*b):
        raise ValueError('零向量没有方向')
    return dot(a, b) / (hypot(*a)*hypot(*b))


keys = [x, (4, 4), (-3, -1)]
for k in keys:
    print(k, '点积', dot(x, k), '余弦', round(cosine(x, k), 5))
# endregion scores
assert max(keys, key=lambda k: dot(x, k)) != max(keys, key=lambda k: cosine(x, k))

# %% 把输入分成平行和垂直两部分
# 导读：先猜投影落在直线 y = x 的哪一点。用点积和勾股关系检查结果。
# region projection
alpha = dot(x, u) / dot(u, u)
p = tuple(alpha*i for i in u)
r = tuple(a-b for a, b in zip(x, p))
print('投影', p, '残差', r, '正交检查', dot(r, u))
assert isclose(dot(r, u), 0, abs_tol=1e-12)
assert isclose(dot(x, x), dot(p, p) + dot(r, r))
# endregion projection

# %% 沿直线滑动，找最短距离
# 导读：仔细看残差与方向的点积如何变号。在最短距离处它应该等于多少？
frames = []
for t in (0, 1, 1.5, 2, 2.5, 3, 4):
    y = tuple(t*i for i in u)
    err = tuple(a-b for a, b in zip(x, y))
    sq = dot(err, err)
    assert isclose(sq, dist(x, y)**2)
    print(t, sq, dot(err, u))
    frames.append(dict(cells=[['系数 t', str(t)], ['候选点', str(y)],
                              ['距离平方', f'{sq:g}'], ['残差点积', f'{dot(err, u):g}']],
                       caption=f'沿 (1, 1) 走到 t = {t}。' +
                       ('残差垂直于直线。' if t == alpha else '向投影点靠近还能缩短距离。')))

# %% 练习：把方向向量放大，检查投影是否移动
# 导读：将方向改成两倍或反向。比较系数和投影点，解释哪个量依赖于基向量的选择。
for scale in (2, -1, 0.5):
    v = tuple(scale*i for i in u)
    k = dot(x, v)/dot(v, v)
    projected = tuple(k*i for i in v)
    assert projected == p
    print('方向', v, '系数', k, '投影', projected)
