# %% 原点处的二次模型
# 导读：把损失变化拆成线性收益和弯曲代价。试着把两个方向调换。
from math import hypot, isclose


def dot(u, v):
    return sum(x*y for x, y in zip(u, v, strict=True))


def hv(v):
    return v[0], 9*v[1]


def loss(x, y):
    return ((x-2)**2+9*(y-1)**2)/2


g = (-2, -9)
for d in [(1, 0), (0, 1), (2, 1)]:
    quadratic = dot(d, hv(d))/2
    assert loss(*d) == loss(0, 0)+dot(g, d)+quadratic
    print(f"位移 {d}  线性项 {dot(g,d)}  二次项 {quadratic:g}")

# %% 用线性方程决定两个坐标的步长
# 导读：只在对角线上添加阻尼。这里的线性系统可按分量求解。
# region solve
def solve(damping):
    return -g[0]/(1+damping), -g[1]/(9+damping)


frames, rows = [], []
for r in [9, 4, 2, 1, 0.5, 0]:
    x, y = solve(r)
    val = loss(x, y)
    rows.append((r, x, y, val))
    print(f"阻尼 {r:g}  步 ({x:.4f}, {y:.4f})  损失 {val:.6f}")
    frames.append(dict(cells=[["阻尼", f"{r:g}"], ["横向步", f"{x:.4f}"],
                              ["纵向步", f"{y:.4f}"], ["新损失", f"{val:.5f}"]],
                       caption=f"从同一个原点解方程，阻尼为 {r:g} 时步长为 {hypot(x,y):.4f}。"))
# endregion solve
assert solve(0) == (2, 1)

# %% 不展开矩阵，做两次共轭梯度迭代
# 导读：线性方程右侧取负梯度。残差平方足够小时提前退出，避免除以零。
# region cg
def cg(rhs, product):
    d, residual, p = (0, 0), rhs, rhs
    for k in range(2):
        rr = dot(residual, residual)
        if rr < 1e-24:
            break
        hp = product(p)
        if dot(p, hp) <= 0:
            raise ValueError("方向曲率非正")
        alpha = rr/dot(p, hp)
        d = tuple(a+alpha*b for a, b in zip(d, p))
        residual = tuple(a-alpha*b for a, b in zip(residual, hp))
        beta = dot(residual, residual)/rr
        p = tuple(a+beta*b for a, b in zip(residual, p))
        print(f"迭代 {k+1}  残差范数 {hypot(*residual):.6f}")
    return d
# endregion cg


d = cg(tuple(-v for v in g), hv)
assert hypot(d[0]-2, d[1]-1) < 1e-12

# %% 方向相同，缩短整步
# 导读：把完整牛顿步乘上统一系数，对照上面在矩阵里加入阻尼的结果。
for scale in [0.25, 0.5, 1]:
    x, y = solve(0)
    print(f"整步比例 {scale:g}  损失 {loss(scale*x,scale*y):.6f}")

# %% 负曲率反例
# 导读：尝试从 1 最小化负平方。牛顿步找到驻点，却让目标升高。
x = 1
slope, curvature = -2*x, -2
trial = x-slope/curvature
print(f"负平方  原值 {-x*x:g}  牛顿后 {-(trial**2)+0:g}")
assert isclose(trial, 0) and -(trial**2) > -x*x
