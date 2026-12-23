# %% 用两种方式计算同一张表
# 导读：在三个点上分别做特征点积和核计算。试着去掉根号 2，检查哪一项变了。
# region gram
from math import exp, sqrt, isclose

x = [-1, 0, 1]
y = [1, 0, 1]


def phi(t):
    return [1, sqrt(2)*t, t*t]


def kernel(a, b):
    return (1 + a*b)**2


def dot(a, b):
    return sum(u*v for u, v in zip(a, b, strict=True))


K = [[kernel(a, b) for b in x] for a in x]
for a, row in zip(x, K):
    assert all(isclose(k, dot(phi(a), phi(b)), abs_tol=1e-12) for k, b in zip(row, x))
    print(row)
# endregion gram

# %% 用三角分解解核岭方程
# 导读：只给对角线加正则项。下面的求解器要求输入为实对称正定矩阵。
def solve_spd(A, b):
    n = len(b)
    L = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            t = A[i][j] - dot(L[i][:j], L[j][:j])
            L[i][j] = sqrt(t) if i == j else t/L[j][j]
    u = []
    for i in range(n):
        u.append((b[i] - dot(L[i][:i], u))/L[i][i])
    a = [0.0]*n
    for i in reversed(range(n)):
        a[i] = (u[i] - sum(L[j][i]*a[j] for j in range(i+1, n)))/L[i][i]
    return a


# region ridge
def ridge(lam):
    A = [[k + (lam if i == j else 0) for j, k in enumerate(row)]
         for i, row in enumerate(K)]
    alpha = solve_spd(A, y)
    assert all(isclose(dot(row, alpha), t, abs_tol=1e-12) for row, t in zip(A, y))
    return alpha


def predict(alpha, t):
    return dot(alpha, [kernel(a, t) for a in x])


lam = 1.0
alpha = ridge(lam)
print("核系数", [round(a, 5) for a in alpha])
print("训练点预测", [round(predict(alpha, t), 5) for t in x])
# endregion ridge

# %% 沿正则化路径读出新点
# 导读：固定核和三个训练点。先看正则很强时的预测，再逐步减小惩罚。
probe = 0.5
frames = []
for strength in (10, 3, 1, 0.1, 0.01, 0):
    a = ridge(strength)
    preds = [predict(a, t) for t in x]
    sse = sum((p-t)**2 for p, t in zip(preds, y))
    penalty = dot(a, preds)
    estimate = predict(a, probe)
    print(f"λ={strength:g}  预测 {estimate:.5f}  训练平方和 {sse:.5f}  范数平方 {penalty:.5f}")
    frames.append(dict(cells=[["正则系数", f"{strength:g}"], [f"在 {probe:g} 处", f"{estimate:.5f}"],
                              ["训练平方和", f"{sse:.5f}"], ["函数范数平方", f"{penalty:.5f}"]],
                       caption=f"λ = {strength:g} 时，中间训练点的预测为 {preds[1]:.5f}。"))

# %% 在核矩阵上做中心化
# 导读：减去行均值和列均值，再补回总均值。核对线性方向和弯曲方向的特征值。
means = [sum(row)/len(row) for row in K]
grand = sum(means)/len(means)
Kc = [[k - m - n + grand for k, n in zip(row, means)] for row, m in zip(K, means)]
assert all(abs(sum(row)) < 1e-12 for row in Kc)
for name, v in [("线性", [-1, 0, 1]), ("弯曲", [1, -2, 1])]:
    kv = [dot(row, v) for row in Kc]
    eig = dot(v, kv)/dot(v, v)
    assert all(isclose(a, eig*b, abs_tol=1e-12) for a, b in zip(kv, v))
    print(f"{name}方向特征值 {eig:.5f}")

# %% 用一个地标近似高斯核
# 导读：只保留原点作地标。观察带宽变大时，对左端点自身相似度的估计有何变化。
for sigma in (0.5, 1, 2, 4):
    def rbf(a, b):
        return exp(-(a-b)**2/(2*sigma**2))

    approx = rbf(-1, 0)**2/rbf(0, 0)
    print(f"带宽 {sigma:g}  真实 {rbf(-1,-1):.4f}  单地标近似 {approx:.4f}")
