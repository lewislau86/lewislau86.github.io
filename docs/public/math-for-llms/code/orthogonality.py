# %% 直接用斜基做点积
# 导读：输入是 (3, 1)。拿到合法读数后，与两列分别做点积能找回原输入吗？
from math import hypot
a, b = (1, 0, 1), (0, 1, 1)
y = (3, 1, 4)
def dot(x, y):
    return sum(i*j for i, j in zip(x, y, strict=True))

def unit(x):
    length = hypot(*x)
    if length == 0:
        raise ValueError("零向量没有单位方向")
    return tuple(i/length for i in x)

print("两列点积", dot(a, b), "读出的数", dot(a, y), dot(b, y))

# %% 逐步扣除重复分量
# 导读：将系数从 0 增至 1，找出残差与 a 正交的那一步。
# region sweep
frames = []
for k in range(5):
    t = k/4
    r = tuple(j-t*i for i, j in zip(a, b))
    overlap = dot(a, r)
    print("系数", t, "点积", overlap, "长度平方", dot(r, r))
    frames.append(dict(cells=[["扣除系数", str(t)], ["剩余长度²", str(dot(r, r))],
                              ["与 a 的点积", str(overlap)], ["是否正交", "是" if overlap == 0 else "否"]],
                       caption=f"从第二列减去 {t} 倍第一列，观察点积何时变号。"))
# endregion sweep

# %% 构造薄 QR
# 导读：R 的第二列记录了 b 沿两根新轴各走多远。
# region qr
q1 = unit(a)
r12 = dot(q1, b)
v = tuple(j-r12*i for i, j in zip(q1, b))
q2 = unit(v)
R = ((hypot(*a), r12), (0, hypot(*v)))
print("新轴点积绝对值", round(abs(dot(q1, q2)), 8))
print("R", [[round(t, 5) for t in row] for row in R])
# endregion qr

# %% 正交投影与能量分解
# 导读：用有冲突的记录算一次投影。对照第 2 章的法向量解法。
z = (3, 1, 7)
c = (dot(q1, z), dot(q2, z))
p = tuple(c[0]*i+c[1]*j for i, j in zip(q1, q2))
err = tuple(t-s for t, s in zip(z, p))
print("投影", tuple(round(i, 5) for i in p))
print("总量", dot(z, z), "投影", round(dot(p, p)), "残差", round(dot(err, err)))

# %% 反射也能把列对准坐标轴
# 导读：观察反射两次后能否回到原位。
u = unit((a[0]+hypot(*a), a[1], a[2]))
def reflect(x):
    return tuple(t-2*dot(u, x)*i for t, i in zip(x, u))

print("反射", tuple(round(i, 5)+0.0 for i in reflect(a)))
print("再反射", tuple(round(i, 5)+0.0 for i in reflect(reflect(a))))
