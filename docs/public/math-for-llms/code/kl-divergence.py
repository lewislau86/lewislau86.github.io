# %% 两本码表
# 导读：先算每个符号多付的比特，再把两本码表交换。哪一项可能为负？
from math import log2, log, exp, inf, isclose

# region divergence
def kl(p, q):
    assert len(p) == len(q)
    for dist in (p, q):
        assert min(dist) >= 0 and isclose(sum(dist), 1)
    total = 0.0
    for a, b in zip(p, q):
        if a == 0:
            continue
        if b == 0:
            return inf
        total += a * (log2(a)-log2(b))
    return total

truth = [0.6, 0.4]
model = [0.8, 0.2]
terms = [a*log2(a/b) for a, b in zip(truth, model)]
print(f"甲 {terms[0]:+.6f}，乙 {terms[1]:+.6f} bit")
print(f"正向 {kl(truth, model):.6f}，反向 {kl(model, truth):.6f} bit")
# endregion divergence

# %% 把乙的概率推到零
# 导读：固定真实分布，只改变模型。最后一帧保留无穷大，避免用一个任意小数掩盖问题。
frames = []
sweep = []
for q in [0.5, 0.6, 0.8, 0.95, 0.99, 1.0]:
    alt = [q, 1-q]
    f, r = kl(truth, alt), kl(alt, truth)
    sweep.append((q, f, r))
    frames.append(dict(cells=[["模型给甲", f"{q:.2f}"], ["模型给乙", f"{1-q:.2f}"],
                              ["正向 / bit", "∞" if f == inf else f"{f:.4f}"], ["反向 / bit", f"{r:.4f}"]],
                       caption=f"模型给甲 {q:.0%}。" + ("乙仍有真实质量，正向发散。" if f == inf else f"正向由真实样本加权，反向中乙的权重是 {1-q:.2f}。")))
    print(f"甲 {q:.2f}：正向 {f:.6f}，反向 {r:.6f}")

# %% 忽略上文的代价
# 导读：真实序列有记忆，模型独立生成两位。把首位和条件分布的损失拆开。
# region chain
rows = [[0.8, 0.2], [0.3, 0.7]]
joint = [w*x for w, row in zip(truth, rows) for x in row]
guess = [x*y for x in model for y in model]
first = kl(truth, model)
second = sum(w*kl(row, model) for w, row in zip(truth, rows))
assert isclose(kl(joint, guess), first+second, abs_tol=1e-12)
print(f"首位 {first:.6f}，次位 {second:.6f}，合计 {first+second:.6f} bit")
# endregion chain

# %% 给方向找一个对称的参照
# 导读：把两边分别与混合分布比较。即使没有公共支撑，这个量仍然有限。
def js(p, q):
    m = [(x+y)/2 for x, y in zip(p, q)]
    return (kl(p, m)+kl(q, m))/2

assert js([1, 0], [0, 1]) == 1
tv = sum(abs(x-y) for x, y in zip(truth, model))/2
assert 2*tv**2 <= log(2)*first+1e-12
print(f"JS {js(truth, model):.6f} bit，总变差 {tv:.6f}")

# %% 让奖励与参考分布竞争
# 导读：目标中的 KL 按自然对数计算。把 beta 增大，观察最优策略向参考分布靠拢。
# region tilt
beta = 0.5
reward = [1.0, 0.0]
weights = [p*exp((r-max(reward))/beta) for p, r in zip(truth, reward)]
policy = [x/sum(weights) for x in weights]

def objective(q):
    return sum(p*r for p, r in zip(q, reward))-beta*log(2)*kl(q, truth)

gap = objective(policy)-objective(model)
assert isclose(gap, beta*log(2)*kl(model, policy), abs_tol=1e-12)
print(f"最优策略给甲 {policy[0]:.6f}，目标差 {gap:.6f}")
# endregion tilt
