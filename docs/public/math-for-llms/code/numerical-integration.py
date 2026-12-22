# %% 从两个端点估计峰下面积
# 导读：先用原函数得到参考值，再只看两端，看看会漏掉多少面积。
from math import atan, fsum, isclose, sqrt
from random import Random
from statistics import mean


def f(x):
    return 1/(1+25*x*x)


exact = 2*atan(5)/5
print(f"参考面积 {exact:.10f}  单段梯形 {f(-1)+f(1):.10f}")

# %% 同一批节点，两种求积公式
# 导读：从两个小区间开始加倍。比较实际误差，并用相邻两层梯形值重建辛普森结果。
# region rules
def rules(func, n):
    if n < 2 or n % 2:
        raise ValueError("需要正偶数个小区间")
    h = 2/n
    ys = [func(-1+i*h) for i in range(n+1)]
    ends = ys[0]+ys[-1]
    odd = fsum(ys[1:-1:2])
    even = fsum(ys[2:-1:2])
    return h*(ends/2+odd+even), h*(ends+4*odd+2*even)/3
# endregion rules


rows, frames = [], []
previous = f(-1)+f(1)
for k in range(1, 11):
    n = 2**k
    trap, simp = rules(f, n)
    assert isclose(simp, (4*trap-previous)/3, abs_tol=1e-14)
    previous = trap
    a, b = abs(trap-exact), abs(simp-exact)
    rows.append((n, a, b))
    print(f"区间 {n:4}  梯形误差 {a:.5g}  辛普森误差 {b:.5g}")
    frames.append(dict(cells=[["小区间数", str(n)], ["不同节点", str(n+1)],
                              ["梯形误差", f"{a:.4g}"], ["辛普森误差", f"{b:.4g}"]],
                       caption=f"划为 {n} 段时，辛普森公式给出的面积为 {simp:.10f}。"))

# %% 两点高斯求积的能力与边界
# 导读：检验从常数到四次单项式的积分，再看两个内部节点是否能捕捉中央窄峰。
def gauss2(func):
    a = 1/sqrt(3)
    return func(-a)+func(a)


for degree in range(5):
    value = gauss2(lambda x: x**degree)
    truth = 0 if degree % 2 else 2/(degree+1)
    print(f"次数 {degree}  高斯 {value:.6f}  真值 {truth:.6f}")
    assert isclose(value, truth, abs_tol=1e-14) == (degree < 4)
print(f"两点高斯  窄峰面积 {gauss2(f):.8f}")

# %% 把节点留给弯曲得厉害的区间
# 导读：用两层辛普森的差估计误差。复用三个已有读数，每次二分只增加两次求值。
# region adaptive
def adaptive(func, tol, depth=24):
    def split(a, b, left, mid, right, budget, level):
        m = (a+b)/2
        p, q = func((a+m)/2), func((m+b)/2)
        coarse = (b-a)*(left+4*mid+right)/6
        fine = (b-a)*(left+4*p+2*mid+4*q+right)/12
        correction = (fine-coarse)/15
        if abs(correction) <= budget:
            return fine+correction, 2
        if level == 0:
            raise ArithmeticError("达到最大深度，误差估计仍未达标")
        u, i = split(a, m, left, p, mid, budget/2, level-1)
        v, j = split(m, b, mid, q, right, budget/2, level-1)
        return u+v, 2+i+j

    value, calls = split(-1, 1, func(-1), func(0), func(1), tol, depth)
    return value, calls+3
# endregion adaptive


for tol in (1e-3, 1e-5, 1e-7, 1e-9):
    value, calls = adaptive(f, tol)
    print(f"容差 {tol:g}  求值 {calls} 次  实际误差 {abs(value-exact):.4g}")

# %% 用对称样本消掉奇函数分量
# 导读：积分对象换成 f(x)+x，真值不变。两法共享同一张随机表，各用 1024 次函数求值。
def tilted(x):
    return f(x)+x


estimates = [[], []]
for seed in range(32):
    rng = Random(seed)
    xs = [rng.uniform(-1, 1) for _ in range(1024)]
    estimates[0].append(2*mean(tilted(x) for x in xs))
    estimates[1].append(mean(tilted(x)+tilted(-x) for x in xs[:512]))
for name, values in zip(("独立", "对偶"), estimates):
    errors = [abs(v-exact) for v in values]
    print(f"{name}  平均绝对误差 {mean(errors):.6f}  范围 [{min(errors):.6f}, {max(errors):.6f}]")
