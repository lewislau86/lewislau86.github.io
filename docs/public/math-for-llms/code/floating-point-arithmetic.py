# %% 读出半精度的三个字段
# 导读：先猜 1 和 2 附近的刻度是否一样。只在明确调用 half 的地方舍入。
from math import exp, fsum, isclose, log, log1p, sqrt
from struct import pack, unpack

# region half
def half(x):
    return unpack(">e", pack(">e", x))[0]


def fields(x):
    bits = f"{int.from_bytes(pack('>e', x), 'big'):016b}"
    return bits[0], bits[1:6], bits[6:]


for x in (1, 1+2**-11, 1+2**-10, 2, 2**-24):
    print(f"输入 {x:.10g}  编码 {' '.join(fields(x))}  读回 {half(x):.10g}")
# endregion half
assert half(1+2**-11) == 1 and half(1+3*2**-11) == 1+2**-9

# %% 每次加半个刻度
# 导读：同一批输入，比较逐次舍入、补偿累加与最后才舍入。检查补偿项的符号。
# region sum
delta = 2**-11
plain = compensated = 1.0
carry = 0.0
rows, frames = [], []
for k in range(1, 17):
    plain = half(plain+delta)
    inc = half(delta-carry)
    new = half(compensated+inc)
    carry = half(half(new-compensated)-inc)
    compensated = new
    exact = 1+k*delta
    rows.append((k, plain, compensated, exact))
    assert compensated == half(exact)
# endregion sum
    frames.append(dict(cells=[["加法次数", str(k)], ["逐次舍入", f"{plain:.7f}"],
                              ["补偿累加", f"{compensated:.7f}"], ["精确和", f"{exact:.7f}"]],
                       caption=f"第 {k} 次加法后，下一轮要减去的补偿项为 {carry:+.8f}。"))
    if k <= 4 or k == 16:
        print(f"步 {k:2}  普通 {plain:.7f}  补偿 {compensated:.7f}  精确 {exact:.7f}")

# %% 两个接近的数相减
# 导读：用同一个二进制可精确表示的输入。根号函数使用 Python 浮点精度。
t = 2**-54
direct = sqrt(1+t)-1
rational = t/(sqrt(1+t)+1)
print(f"直接相减 {direct:.6g}  有理化 {rational:.6g}")
print(f"小量取对数 {log(1+t):.6g}  log1p {log1p(t):.6g}")
assert direct == 0 and rational == t/2

# %% 从分数直接算负对数概率
# 导读：最大分数平移到零，先在平移后的坐标系算损失，避免对极小概率再取对数。
# region logits
def evaluate(scores, target):
    peak = max(scores)
    offsets = [v-peak for v in scores]
    weights = [exp(v) for v in offsets]
    total = fsum(weights)
    return [w/total for w in weights], log(total)-offsets[target]


for shift in (0, 1000):
    probs, loss = evaluate([shift, shift-1, shift-1000], 2)
    assert isclose(fsum(probs), 1)
    print(f"平移 {shift}  末项概率 {probs[-1]:g}  损失 {loss:.6f}")
# endregion logits

# %% 梯度先放大，再写入半精度
# 导读：只模拟一次存储。比较先舍入再放大与先放大再舍入，最后在较高精度恢复。
g = 2**-26
for scale in (1, 4, 1024):
    stored = half(g*scale)
    print(f"倍率 {scale:4}  写入 {stored:.7g}  恢复 {stored/scale:.7g}")
assert half(g) == 0 and half(g*1024)/1024 == g
