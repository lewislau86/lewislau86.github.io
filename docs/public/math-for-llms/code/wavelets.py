# %% 在平稳背景上插入一次短闪
# 导读：把闪光从下标 5 移到 4，先猜哪一层的符号会翻转。
from math import sqrt, fsum
from cmath import exp, pi

x = [2.0]*8
x[5] += 4
root = sqrt(2)


def energy(a):
    return fsum(v*v for v in a)


print("记录", x, "能量", energy(x))

# %% 每一对样本都变成一个和、一个差
# 导读：保留每层细节，只有近似系数继续往上走。
# region analysis
def analyze(values):
    a = list(values)
    if not a or len(a) & (len(a)-1):
        raise ValueError("本实验要求长度为 2 的幂")
    details = []
    while len(a) > 1:
        pairs = list(zip(a[::2], a[1::2]))
        details.append([(u-v)/root for u, v in pairs])
        a = [(u+v)/root for u, v in pairs]
    return a[0], details
# endregion analysis


coarse, details = analyze(x)
for j, d in enumerate(details, 1):
    print(f"D{j}", [round(v, 4) for v in d], "能量", round(energy(d), 4))
print(f"A{len(details)} {coarse:.4f}  能量 {coarse**2:.4f}")
assert abs(coarse**2+sum(map(energy, details))-energy(x)) < 1e-9

# %% 逆序拼回原信号
# 导读：从全局平均出发，一次恢复一层细节。被省略的层用零代替。
# region synthesis
def synthesize(coarse, details, keep):
    a = [coarse]
    for layer, d in enumerate(reversed(details)):
        used = d if layer < keep else [0]*len(d)
        a = [v/root for u, w in zip(a, used) for v in (u+w, u-w)]
    return a
# endregion synthesis


frames = []
for keep in range(len(details)+1):
    y = synthesize(coarse, details, keep)
    loss = energy([v-w for v, w in zip(x, y)])
    omitted = sum(energy(d) for d in details[:len(details)-keep])
    assert abs(loss-omitted) < 1e-9
    print(f"恢复 {keep} 层  误差平方和 {loss:.2f}")
    frames.append(dict(cells=[["恢复细节", f"{keep} 层"], ["剩余误差平方和", f"{loss:.2f}"],
                              ["下标 4", f"{y[4]:.2f}"], ["下标 5", f"{y[5]:.2f}"]],
                       caption=f"恢复 {keep} 层后，每 {len(x)//2**keep} 个样本共享一个近似值。",
                       plot=dict(values=[round(v, 5) for v in y], low=0, high=max(x)+0.5,
                                 left="下标 0", right=f"下标 {len(x)-1}", bars=True)))

# %% 把整段记录循环右移一格
# 导读：比较傅里叶幅度和最细一层的 Haar 系数，注意相位信息。
def magnitudes(a):
    n = len(a)
    return [abs(sum(v*exp(-2j*pi*j*k/n) for j, v in enumerate(a))) for k in range(n)]


shifted = x[-1:] + x[:-1]
delta = max(abs(a-b) for a, b in zip(magnitudes(x), magnitudes(shifted)))
print("幅度谱误差低于 1e-10", delta < 1e-10)
print("右移后的 D1", [round(v, 4) for v in analyze(shifted)[1][0]])

# %% 去掉小细节会不会也抹掉闪光
# 导读：已知干净参考时才可以直接计算此处的误差。改变噪声的排列，再试一次。
noisy = [v+e for v, e in zip(x, [0.2, -0.2]*4)]
base, bands = analyze(noisy)
for threshold in (0, 0.5, 2.5, 3):
    kept = [[v if abs(v) >= threshold else 0 for v in d] for d in bands]
    restored = synthesize(base, kept, len(kept))
    error = energy([u-v for u, v in zip(x, restored)])
    print(f"硬阈值 {threshold:.1f}  对干净记录的误差平方和 {error:.2f}")
