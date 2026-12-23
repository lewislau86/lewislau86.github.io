# %% 从两个有噪声的通道得到联合计数
# 导读：A 是检索，M 是证据到达，Y 是答对。每个通道在五格里有四格照抄输入。
# region chain
from collections import Counter
from itertools import product, combinations
from fractions import Fraction as F
from math import log

bits = (0, 1)
copies = 4


def channel(x, u):
    return x if u < copies else 1-x


chain = []
for a, u, v in product(bits, range(5), range(5)):
    m = channel(a, u)
    chain.append((a, m, channel(m, v)))
for a in bits:
    print(f"A={a}  按 MY=00,01,10,11", *(chain.count((a, m, y)) for m, y in product(bits, repeat=2)))
# endregion chain

# %% 用二乘二行列式找分离集
# 导读：对三个候选点对先查边际，再分层。只有每个非空层都独立，才记为条件独立。
# region skeleton
def det(rows, i, j):
    c = Counter((r[i], r[j]) for r in rows)
    return c[0, 0]*c[1, 1] - c[0, 1]*c[1, 0]


def skeleton(rows):
    removed = {}
    for i, j in combinations(range(3), 2):
        k = 3-i-j
        if det(rows, i, j) == 0:
            removed[i, j] = ()
        elif all(det([r for r in rows if r[k] == b], i, j) == 0 for b in bits):
            removed[i, j] = (k,)
    return removed


def examine(rows):
    print("两端行列式", det(rows, 0, 2), "按 M 分层",
          *(det([r for r in rows if r[1] == b], 0, 2) for b in bits))
    removed = skeleton(rows)
    assert set(removed) == {(0, 2)}
    print("A 与 Y 的分离集", "{M}" if removed[0, 2] else "空集")
    return "A — M — Y" if removed[0, 2] else "A → M ← Y"


line = examine(chain)
print(line)
# endregion skeleton

# %% 换成两个原因汇入同一标记
# 导读：中间列现在是复核标记。检索和答对由独立硬币决定，至少有一个为真时更容易被标记。
# region collider
review = [(a, int(u < (4 if a or y else 1)), y)
          for a, y, u in product(bits, bits, range(5))]
vee = examine(review)
print(vee.replace("M", "R"))
# endregion collider

# %% 比较三个方向的拟合和复杂度
# 导读：每个二元节点每种父配置需要一个自由参数。这里用越小越好的 BIC。
# region bic
def likelihood(rows, parents):
    ll, params = 0.0, 0
    for i, ps in enumerate(parents):
        params += 2**len(ps)
        table = Counter((tuple(r[j] for j in ps), r[i]) for r in rows)
        for (key, value), n in table.items():
            ll += n*log(n/(table[key, 0]+table[key, 1]))
    return -2*ll + params*log(len(rows))


graphs = {"A → M → Y": ((), (0,), (1,)),
          "A ← M → Y": ((1,), (), (1,)),
          "A ← M ← Y": ((1,), (2,), ()),
          "A → M ← Y": ((), (0, 2), ())}
for graph, parents in graphs.items():
    print(graph, f"BIC {likelihood(chain, parents):.3f}")
# endregion bic

# %% 逐个截断分解，预测强制检索的结果
# 导读：仅对前三个能拟合链数据的图，按各自的父节点表重建分布。把 copies 改为 3 后重跑全本。
# region predict
def predict(parents, action):
    mass = F(0)
    for m, y in product(bits, repeat=2):
        row = (action, m, y)
        prob = F(1)
        for i in (1, 2):  # 已指定 A，略过它的因子
            sample = [r for r in chain if all(r[j] == row[j] for j in parents[i])]
            prob *= F(sum(r[i] == row[i] for r in sample), len(sample))
        mass += y*prob
    return mass


predictions = []
frames = []
for graph, parents in list(graphs.items())[:3]:
    p0, p1 = [predict(parents, a) for a in bits]
    predictions.append((graph, p0, p1))
    print(graph, "关闭", p0, "开启", p1, "差", p1-p0)
    frames.append(dict(cells=[["候选图", graph], ["关闭", str(p0)],
                              ["开启", str(p1)], ["差值", str(p1-p0)]],
                       caption=f"按 {graph} 的分解移去 A 的因子，得到干预差 {p1-p0}。"))
assert predictions[0][2]-predictions[0][1] == F(2*copies-5, 5)**2
# endregion predict
