# %% 先把十次请求从小到大排好
# 导读：这是一组合成的首词元延迟，单位为毫秒。先猜第十条记录对均值和中位数各有多大影响。
from math import ceil, sqrt
from statistics import mean, median, variance, pvariance


# region sample
times = [41, 43, 42, 45, 44, 46, 48, 47, 49, 120]
n = len(times)
ordered = sorted(times)
print("排序", *ordered)
for data in [times[:-1], times]:
    print(f"{len(data)} 条  均值 {mean(data):.2f}  中位数 {median(data):.2f}")
# endregion sample

# %% 经验分布和两种分位数约定
# 导读：用第一次达到目标比例的读数定义经验分位数，再和相邻次序统计量之间的线性插值比较。
# region quantile
def ecdf(x):
    return sum(t <= x for t in ordered)/n


def quantile(q):
    assert 0 < q <= 1
    return ordered[ceil(n*q)-1]


def interpolated(q):
    pos = (n-1)*q
    i = int(pos)
    return ordered[i] + (pos-i)*(ordered[min(i+1, n-1)]-ordered[i])


for q in [0.25, 0.5, 0.75, 0.9, 0.95]:
    print(f"p{100*q:g}  经验 {quantile(q)}  插值 {interpolated(q):.2f}")
# endregion quantile
assert ecdf(ordered[-1]) == 1 and ecdf(quantile(0.95)) >= 0.95

# %% 三把尺子看同一条慢请求
# 导读：先固定四分位数的算法。样本标准差、四分位距和绝对中位差会把最后一点放在哪里？
q1, q3 = quantile(0.25), quantile(0.75)
iqr = q3-q1
upper = q3+1.5*iqr
mad = median(abs(x-median(times)) for x in times)
z = (times[-1]-mean(times))/sqrt(variance(times))
print(f"总体口径方差 {pvariance(times):.3f}  校正方差 {variance(times):.3f}")
print(f"上围栏 {upper:g}  MAD {mad:g}  样本标准分 {z:.3f}")
assert abs(z) <= (n-1)/sqrt(n)+1e-12

# %% 改动最后一条，检查统计量的敏感性
# 导读：保留前九条，最后一条越来越慢。哪几项会停在原地？
frames = []
for last in [50, 60, 80, 120, 200]:
    xs = times[:-1]+[last]
    trimmed = mean(sorted(xs)[1:-1])
    print(f"末次 {last}  均值 {mean(xs):.1f}  中位数 {median(xs):.1f}  截尾均值 {trimmed:.1f}")
    frames.append(dict(cells=[["末次延迟", f"{last} ms"], ["均值", f"{mean(xs):.1f}"],
                              ["中位数", f"{median(xs):.1f}"], ["截尾均值", f"{trimmed:.1f}"]],
                       caption=f"末次为 {last} 毫秒，均值比中位数高 {mean(xs)-median(xs):.1f} 毫秒。"))

# %% 顺序接近与直线拟合是两个问题
# 导读：请求的输入长度依次为 1 到 10 个单位。用原值和秩分别计算相关，再数一数逆序对。
def corr(x, y):
    a, b = mean(x), mean(y)
    cross = sum((u-a)*(v-b) for u, v in zip(x, y, strict=True))
    return cross/sqrt(sum((u-a)**2 for u in x)*sum((v-b)**2 for v in y))


lengths = list(range(1, n+1))
assert len(set(times)) == n
ranks = [ordered.index(t)+1 for t in times]
discordant = sum(a > b for i, a in enumerate(times) for b in times[i+1:])
tau = 1-2*discordant/(n*(n-1)/2)
print(f"Pearson {corr(lengths,times):.4f}  Spearman {corr(lengths,ranks):.4f}  Kendall {tau:.4f}")
