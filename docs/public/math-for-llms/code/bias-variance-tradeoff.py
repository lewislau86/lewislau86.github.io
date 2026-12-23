# %% 两档亮度各测一次
# 导读：每一档的噪声独立，以相同概率取正负一。训练与测试分别枚举。
from itertools import product
from statistics import mean
from math import isclose

truth = (2, 4)
amplitude = 1


def records(scale):
    return [(truth[0]+a, truth[1]+b) for a, b in product((-scale, scale), repeat=2)]


train = records(amplitude)
test = records(amplitude)
print("四种等概率训练集", train)

# %% 调节两档之间的差异保留多少
# 导读：比例取零，两档都报同一个均值。比例取一，两档分别照抄自己的读数。
# region shrink
def predict(pair, ratio):
    center = mean(pair)
    return tuple(center + ratio*(v-center) for v in pair)


for r in (0, 0.5, 1):
    print(f"保留 {r:g}  第一档预测", [predict(pair, r)[0] for pair in train])
# endregion shrink

# %% 对每个亮度分解误差
# 导读：用四种训练集的总体方差，分母是四。独立测试读数与每种训练集交叉配对。
# region decompose
def decompose(ratio, index, training, testing):
    preds = [predict(pair, ratio)[index] for pair in training]
    average = mean(preds)
    bias2 = (average-truth[index])**2
    variance = mean((p-average)**2 for p in preds)
    noise = mean((y[index]-truth[index])**2 for y in testing)
    test_mse = mean((p-y[index])**2 for p in preds for y in testing)
    train_mse = mean((p-y[index])**2 for p, y in zip(preds, training))
    assert isclose(bias2+variance+noise, test_mse, abs_tol=1e-12)
    return bias2, variance, noise, test_mse, train_mse
# endregion decompose


for i in (0, 1):
    print(f"档位 {i+1}  偏差平方、方差、噪声、测试、训练", decompose(0.5, i, train, test))

# %% 在同一批训练集上走过七种比例
# 导读：三根柱子依次表示偏差平方、预测方差、噪声方差。两档等权。
def report(ratio, scale):
    data = records(scale)
    parts = [decompose(ratio, i, data, data) for i in (0, 1)]
    return tuple(map(mean, zip(*parts)))


rows, frames = [], []
for j in range(7):
    r = j/6
    b, v, noise, risk, fit = report(r, amplitude)
    rows.append((r, b, v, noise, risk, fit))
    print(f"比例 {r:.3f}  训练 {fit:.4f}  新读数 {risk:.4f}")
    frames.append(dict(cells=[["保留比例", f"{r:.3f}"], ["偏差平方", f"{b:.4f}"],
                              ["预测方差", f"{v:.4f}"], ["新读数均方误差", f"{risk:.4f}"]],
                       caption=f"保留 {r:.1%} 的档位差异，训练误差为 {fit:.4f}，噪声方差为 {noise:g}。",
                       plot=dict(values=[b, v, noise], low=0, high=max(1, noise, (truth[1]-truth[0])**2/4),
                                 bars=True, left="偏差平方", right="噪声方差")))

# %% 只变动测量噪声
# 导读：按解析式求连续最优比例，再独立枚举它的测试误差。
gap = (truth[1]-truth[0])/2
for scale in (0.5, 1, 2):
    best = gap**2/(gap**2+scale**2/2)
    print(f"噪声幅度 {scale:g}  最优比例 {best:.4f}  新读数 {report(best, scale)[3]:.4f}")
