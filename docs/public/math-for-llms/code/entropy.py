# %% 先看一次，再看平均
# 导读：甲乙概率不等，先猜哪一个出现时提供的信息更多。把 p 改成 0.5 后重新运行。
from math import log2, isclose
from heapq import heapify, heappop, heappush

# region entropy
def entropy(probs):
    assert all(x >= 0 for x in probs) and isclose(sum(probs), 1)
    return -sum(x * log2(x) for x in probs if x > 0)

p = 0.6
marginal = [p, 1-p]
h = entropy(marginal)
for name, x in zip("甲乙", marginal):
    print(f"{name}：信息量 {-log2(x):.6f}，加权贡献 {-x*log2(x):.6f}")
print(f"单个词元的熵 {h:.6f} bit")
# endregion entropy

# %% 看见前一个词元
# 导读：转移矩阵保持边缘分布不变。把 stay 改成 p，看看上下文还值多少比特。
# region chain
stay = 0.8
back = p * (1-stay) / (1-p)
rows = [[stay, 1-stay], [back, 1-back]]
joint = [w*x for w, row in zip(marginal, rows) for x in row]
rate = sum(w*entropy(row) for w, row in zip(marginal, rows))
assert isclose(joint[0]+joint[2], p)
assert isclose(entropy(joint), h+rate)
print(f"甲后 {entropy(rows[0]):.6f}，乙后 {entropy(rows[1]):.6f}")
print(f"条件熵 {rate:.6f}，联合熵 {entropy(joint):.6f}")
# endregion chain

# %% 延长平稳序列
# 导读：序列第一位没有上文。把总熵除以长度，观察第一位的影响怎样被摊薄。
lengths = [1, 2, 4, 8, 16, 64]
frames = []
for n in lengths:
    total = h+(n-1)*rate
    frames.append(dict(cells=[["词元数", str(n)], ["总熵", f"{total:.4f}"],
                              ["平均每位", f"{total/n:.4f}"], ["熵率", f"{rate:.4f}"]],
                       caption=f"首位用边缘分布，接下来 {n-1} 位用转移概率。每位比熵率多 {total/n-rate:.5f} bit。"))
    print(f"{n:2d} 位：每位 {total/n:.6f} bit")

# %% 合并最小的两个权重
# 导读：把两位当成一个符号。每次合并都给两个子树的每个叶子增加一位。
# region huffman
def huffman_cost(probs):
    heap = [x for x in probs if x > 0]
    heapify(heap)
    cost = 0
    while len(heap) > 1:
        merged = heappop(heap) + heappop(heap)
        cost += merged
        heappush(heap, merged)
    return cost

cost = huffman_cost(joint)
assert h+rate-1e-12 <= cost < h+rate+1
print(f"每对平均码长 {cost:.6f}，每位 {cost/2:.6f} bit")
# endregion huffman

# %% 同一个分布的三种摘要
# 导读：同时算碰撞概率和最大概率。均匀分布下，这三个熵会重合。
collision = -log2(sum(x*x for x in marginal))
minimum = -log2(max(marginal))
assert minimum <= collision+1e-12 and collision <= h+1e-12
print(f"最小熵 {minimum:.6f}，碰撞熵 {collision:.6f}，香农熵 {h:.6f}")
