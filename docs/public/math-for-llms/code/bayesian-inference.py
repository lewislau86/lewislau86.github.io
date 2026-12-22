# %% 把先验和计数合并
# 导读：甲乙起初各加一份。先合并两个小批次，再与一次更新比较。
from math import comb, prod, isclose


# region update
def update(a, b, k, n):
    assert 0 <= k <= n and min(a,b) > 0
    return a+k, b+n-k


n, k = 20, 16
a, b = update(1,1,k,n)
assert update(*update(1,1,7,10),9,10) == (a,b)
mu = a/(a+b)
mode = (a-1)/(a+b-2)
print(f"后验 Beta({a}, {b})  均值 {mu:.6f}  众数 {mode:.6f}")
# endregion update

# %% 不改观测，改变先验的分量
# 导读：从均匀先验切换到均值固定为 0.6 的一组先验，观察后验平均怎样向先验靠拢。
frames = []
for x, y in [(1,1), (3,2), (6,4), (12,8), (60,40)]:
    u, v = update(x,y,k,n)
    center = u/(u+v)
    weight = n/(n+x+y)
    assert isclose(center,weight*k/n+(1-weight)*x/(x+y))
    print(f"先验 ({x}, {y})  数据权重 {weight:.4f}  后验均值 {center:.6f}")
    frames.append(dict(cells=[["先验参数", f"({x}, {y})"], ["先验均值", f"{x/(x+y):.2f}"],
                              ["数据权重", f"{weight:.2%}"], ["后验均值", f"{center:.5f}"]],
                       caption=f"先验总量 {x+y}，观测总量 {n}，下次为甲的预测概率是 {center:.2%}。"))

# %% 用二项尾和算后验区间
# 导读：这里的形状参数都是正整数。用累积分布的单调性做二分查找。
# region cdf
def cdf(t):
    m = a+b-1
    return sum(comb(m,j)*t**j*(1-t)**(m-j) for j in range(a,m+1))


def quantile(q):
    lo, hi = 0.0, 1.0
    for _ in range(55):
        mid = (lo+hi)/2
        if cdf(mid) < q:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2
# endregion cdf


left, right = quantile(0.025), quantile(0.975)
print(f"等尾区间 [{left:.6f}, {right:.6f}]  高于 0.6 的概率 {1-cdf(0.6):.6f}")
assert isclose(cdf(right)-cdf(left),0.95)

# %% 未来四次的预测
# 导读：四次抽样共享同一个未知概率。比较积分预测和直接代入后验均值的预测。
def rising(x, m):
    return prod(range(x,x+m))


def predict(m, j):
    return comb(m,j)*rising(a,j)*rising(b,m-j)/rising(a+b,m)


pred = [predict(4,j) for j in range(5)]
plug = [comb(4,j)*mu**j*(1-mu)**(4-j) for j in range(5)]
assert isclose(sum(pred),1) and isclose(sum(plug),1)
for j in range(5):
    print(f"甲 {j} 次  积分 {pred[j]:.6f}  代入 {plug[j]:.6f}")

# %% 固定概率模型和均匀先验模型
# 导读：两边都计算恰好十六次的计数概率，贝叶斯因子的分子取均匀先验模型。
fixed = comb(n,k)*0.6**k*0.4**(n-k)
evidence = 1/(n+1)
print(f"固定模型 {fixed:.6f}  均匀先验模型 {evidence:.6f}  贝叶斯因子 {evidence/fixed:.6f}")
