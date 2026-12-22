# %% 同一批窗口，改变时间顺序
# 导读：每分钟取首词元延迟的中位数。排序不改变直方图，但会改变相邻两项的关系。
from statistics import mean
from math import sqrt, isclose


# region acf
series = [42, 43, 46, 48, 47, 44, 42, 41, 43, 46, 49, 48, 45, 43, 42, 44]


def acf(xs, lag):
    m = mean(xs)
    dev = [x-m for x in xs]
    return sum(x*y for x,y in zip(dev,dev[lag:]))/sum(x*x for x in dev)
# endregion acf


for label, xs in [("原序", series), ("排序", sorted(series))]:
    print(f"{label}  平均 {mean(xs):.4f}  一阶相关 {acf(xs,1):.4f}  二阶相关 {acf(xs,2):.4f}")

# %% 从相关里扣掉中间一项
# 导读：用同一套自相关估计计算二阶偏自相关，再沿时间做一次差分。
r1, r2 = acf(series,1), acf(series,2)
pacf2 = (r2-r1*r1)/(1-r1*r1)
differences = [y-x for x,y in zip(series,series[1:])]
assert sum(differences) == series[-1]-series[0]
print(f"二阶偏自相关 {pacf2:.6f}  差分均值 {mean(differences):.6f}")

# %% 从最后一个观测出发预测多步
# 导读：另设一个参数已知的平稳 AR(1) 模型。计算预测均值和误差标准差，比较它们的长期极限。
level, phi, sigma = 45, 0.75, 2


# region forecast
def forecast(last, h):
    center = level + phi**h*(last-level)
    sd = sigma*sqrt(sum(phi**(2*j) for j in range(h)))
    return center, sd
# endregion forecast


frames, path = [], []
for h in [1, 2, 4, 8, 16]:
    y, sd = forecast(series[-1],h)
    path.append((h,y,sd))
    print(f"步数 {h:2}  预测 {y:.5f}  误差标准差 {sd:.5f}")
    frames.append(dict(cells=[["步数", str(h)], ["预测均值", f"{y:.4f}"],
                              ["起点权重", f"{phi**h:.4f}"], ["误差标准差", f"{sd:.4f}"]],
                       caption=f"向前预测 {h} 步，最后一次观测的偏差还剩 {phi**h:.2%}。"))

# %% 只用过去的窗口拟合一条直线
# 导读：每次将前一项当作输入、后一项当作响应。只把截至当前时刻已知的数送进拟合函数。
# region rolling
def fit_one(xs):
    x, y = xs[:-1], xs[1:]
    mx, my = mean(x), mean(y)
    slope = sum((u-mx)*(v-my) for u,v in zip(x,y))/sum((u-mx)**2 for u in x)
    return my+slope*(xs[-1]-mx)


rows = []
for t in range(8,len(series)):
    past = series[:t]
    rows.append((t+1,series[t],past[-1],fit_one(past)))
# endregion rolling
for t, actual, naive, pred in rows:
    print(f"窗口 {t:2}  真值 {actual}  沿用 {naive}  拟合 {pred:.3f}")

# %% 在完全相同的八个时点上比较
# 导读：用平均绝对误差比较一步预测，和上面的已知参数模型分开解读。
for col, label in [(2,"沿用上一项"), (3,"滚动拟合")]:
    errors = [row[1]-row[col] for row in rows]
    print(f"{label}  MAE {mean(map(abs,errors)):.5f}  平均误差 {mean(errors):.5f}")
assert isclose(acf(series,0),1)
