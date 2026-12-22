# %% 同一个洞，三种填法
# 导读：先将分子因式分解，再猜填入哪个数能使函数在 1 处连续。
from math import exp, expm1, log, log1p, sin, isclose


def probe(x, fill):
    return fill if x == 1 else (x*x - 1) / (x - 1)


for fill in (0, 2, 9):
    print("左、中、右", [probe(x, fill) for x in (0.875, 1, 1.125)])

# %% 在零附近，先算指数再减一会怎样
# 导读：将 h 依次缩小。比较两种写法在浮点数里的表现。
# region stable
for h in (1e-4, 1e-12, 1e-17):
    direct = (exp(h) - 1) / h
    stable = expm1(h) / h
    print(f"h={h:g} 直接 {direct:.6f} 稳定 {stable:.6f}")
print("对数", log(1 + h) / h, log1p(h) / h)
# endregion stable
assert isclose(sin(h) / h, 1)

# %% 把三个得分差放在同一温度下
# 导读：先固定得分差，再从高温往低温读。中间一列始终对应并列。
# region temp
def probability(gap, temperature):
    if temperature <= 0:
        raise ValueError("温度必须为正")
    r = exp(-abs(gap) / temperature)
    return 1 / (1 + r) if gap >= 0 else r / (1 + r)


temperatures = (10, 2, 1, 0.5, 0.25, 0.1)
frames = []
for t in temperatures:
    row = [probability(g, t) for g in (-1, 0, 1)]
    print(f"T={t:g}", [round(v, 6) for v in row])
    assert isclose(row[0] + row[2], 1) and row[1] == 0.5
# endregion temp
    frames.append(dict(cells=[["温度 T", f"{t:g}"]] +
                       [[f"得分差 {g}", f"{v:.6f}"] for g, v in zip((-1, 0, 1), row)],
                       caption=f"甲领先 1 分时，乙仍分到 {row[0]:.6f} 的概率。"))

# %% 同时缩小温度和得分差
# 导读：让分差也等于温度。和上一格的固定分差对比，哪一个比值变了？
for t in (1, 0.1, 0.01):
    print("同速缩小", t, round(probability(t, t), 6))

# %% 用二分法找一个给定概率
# 导读：固定温度为 1。把目标概率改成 0.9 前，先检查右端点是否够远。
# region bisect
lo, hi, target = 0.0, 2.0, 0.8
assert probability(lo, 1) <= target <= probability(hi, 1)
for _ in range(32):
    mid = (lo + hi) / 2
    if probability(mid, 1) < target:
        lo = mid
    else:
        hi = mid
print("得分差", round((lo + hi) / 2, 6), "区间宽度", f"{hi-lo:.2e}")
# endregion bisect
assert lo <= log(target / (1 - target)) <= hi
