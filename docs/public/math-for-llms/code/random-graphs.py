# %% 固定文档数和边数
# 导读：事先指定 ABC 和 DEF 两组，数出组内边与跨组边。七条边能否全部留在组内？
from itertools import combinations
from math import comb, isclose
from collections import Counter

# region sample
nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
possible = ["".join(pair) for pair in combinations(nodes, 2)]
inside = {e for e in possible if (e[0] in "ABC") == (e[1] in "ABC")}
m = len(edges)
total = comb(len(possible), m)
observed = len(inside.intersection(edges))
print(f"候选边 {len(possible)}，组内 {len(inside)}，观测组内边 {observed}")
print(f"固定 {m} 条边，共 {total} 张图")
# endregion sample

# %% 事先分组和事后挑组
# 导读：固定 A 在左边以去掉左右对调的重复。为每张图寻找最有利的三三划分。
# region search
def internal(group):
    return {a+b for a, b in possible if (a in group) == (b in group)}

splits = [internal("A"+u+v) for u, v in combinations(nodes[1:], 2)]
fixed, chosen = Counter(), Counter()
for links in combinations(possible, m):
    scores = [len(part.intersection(links)) for part in splits]
    fixed[scores[0]] += 1
    chosen[max(scores)] += 1

def tail(hist, k):
    return sum(count for j, count in hist.items() if j >= k)

assert sum(fixed.values()) == sum(chosen.values()) == total
for label, counts in [("事先指定", fixed), ("事后择优", chosen)]:
    hits = tail(counts, observed)
    print(f"{label}：{hits}/{total} = {hits/total:.6%}")
# endregion search

# %% 用组合数验证整条分布
# 导读：把阈值从一条逐次加到六条。观察挑选分组带来的差别。
frames = []
for k in range(0, len(inside)+1):
    count = comb(6, k)*comb(9, m-k)
    assert count == fixed[k]
    a, b = tail(fixed, k), tail(chosen, k)
    frames.append(dict(cells=[["至少几条", str(k)], ["事先指定", str(a)],
                              ["事后择优", str(b)], ["总图数", str(total)]],
                       caption=f"要求至少 {k} 条组内边，固定分组占 {a/total:.3%}，允许挑组占 {b/total:.3%}。"))
    print(f"组内 {k} 条：恰好 {count}，累计至少 {a}，挑组至少 {b}")

# %% 换成独立抛硬币
# 导读：保持期望边数为七。用二项分布计算恰好七条边和六条组内边都在的概率。
# region independent
p = m/len(possible)
exact_m = comb(15, m)*p**m*(1-p)**(15-m)
all_inside = p**len(inside)
both = 9*p**7*(1-p)**8
assert isclose(both/exact_m, fixed[6]/total)
print(f"独立连边：恰好七条 {exact_m:.6f}，组内全齐 {all_inside:.6f}")
print(f"单点期望度 {5*p:.6f}，期望孤立点 {6*(1-p)**5:.6f}")
# endregion independent

# %% 换成两块不同概率
# 导读：组内概率越高，组间概率越低。令两种模型的期望总边数相同，比较两组完全隔开的概率。
pin = 0.9
pout = (m-6*pin)/9
assert 0 <= pout <= 1
print(f"块模型：组内 {pin:.6f}，组间 {pout:.6f}")
print(f"无跨组边：独立同概率 {(1-p)**9:.6f}，块模型 {(1-pout)**9:.6f}")
print(f"组内全齐：块模型 {pin**6:.6f}")

# 独立同概率模型下计算连通概率。递推时固定 A 所属分量。
def connected(n, p):
    prob = [0.0, 1.0]
    for size in range(2, n+1):
        split = sum(comb(size-1, k-1)*prob[k]*(1-p)**(k*(size-k))
                    for k in range(1, size))
        prob.append(1-split)
    return prob[n]

print(f"六点全连通：独立同概率 {connected(6, p):.6f}")
