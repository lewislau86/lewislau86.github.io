# %% 从空前缀开始：逐项累乘与累加
# 导读：这里给出的是模型对各位置真实词元的条件概率，不是一行候选词的分布。先算前两步。
from math import fsum, isclose, log, log2, prod

# region prefix
probs = [1/2, 1/4, 1/2, 1/8]
bits = [-log2(p) for p in probs]
joint, cost = 1.0, 0.0
frames = []
for t in range(len(probs)+1):
    if t:
        joint *= probs[t-1]
        cost += bits[t-1]
    assert isclose(cost, -log2(joint))
    print(f'{t}  {joint:.7f}  {cost:.0f}')
    frames.append(dict(
        cells=[['前缀长度', str(t)], ['联合概率', f'{joint:g}'],
               ['累计比特', f'{cost:g}'], ['平均比特', f'{cost/t:.3f}' if t else '未定义']],
        caption=(f'第 {t} 步乘以 {probs[t-1]:g}，代价增加 {bits[t-1]:g} 比特。'
                 if t else '还没有读入词元。空积为 1，空和为 0。')))
# endregion prefix

# %% 换序求和：数一数下三角里的配对
# 导读：先按行数可见键，再按列数能看到它的查询，最后用闭式核对。
n = len(probs)
row_counts = [sum(1 for j in range(1, i+1)) for i in range(1, n+1)]
col_counts = [sum(1 for i in range(j, n+1)) for j in range(1, n+1)]
assert sum(row_counts) == sum(col_counts) == n*(n+1)//2
print('按行', row_counts, '按列', col_counts, '合计', sum(row_counts))

# %% 用两种对数底算困惑度
# 导读：分别以比特和奈特记录代价，再用对应的底还原。结果应该相同。
from math import exp

# region ppl
mean_bits = fsum(bits) / n
mean_nats = -fsum(log(p) for p in probs) / n
ppl = 2**mean_bits
assert isclose(ppl, exp(mean_nats))
assert isclose(ppl, prod(probs)**(-1/n))
print(f'平均 {mean_bits:.4f} 比特，{mean_nats:.4f} 奈特，困惑度 {ppl:.4f}')
# endregion ppl

# %% 直接连乘何时下溢
# 导读：这里假设 Python float 是常见的二进制双精度。比较最后一个次正规数和再除以 2 的结果。
for length in (1074, 1075, 2000):
    mass = prod([0.5] * length)
    total = -fsum(log2(0.5) for _ in range(length))
    print(length, mass, int(total), 2**(total/length))

# %% 练习：等权平均句子还是等权平均词元
# 导读：把同一组代价分成长度为 3 和 1 的两组，只改变权重，不重新计算条件概率。
# region batch
groups = [bits[:3], bits[3:]]
means = [fsum(row)/len(row) for row in groups]
by_group = fsum(means) / len(groups)
by_token = fsum(fsum(row) for row in groups) / sum(map(len, groups))
print(f'按组 {by_group:.4f} 比特，按词元 {by_token:.4f} 比特')
assert isclose(by_token, mean_bits)
# endregion batch
