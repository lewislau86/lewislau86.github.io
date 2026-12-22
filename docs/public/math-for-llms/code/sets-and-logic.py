# %% 一条序列，三种计数方式
# 导读：把两条短句拼在一起。先数位置，再数不同词元，最后找出两句共享的词元。
from collections import Counter
from itertools import product

tokens = ['我', '爱', '猫', '我', '爱', '狗']
docs = ['甲'] * 3 + ['乙'] * 3
U = set(range(1, len(tokens) + 1))
A, B = set(tokens[:3]), set(tokens[3:])
assert len(A | B) == len(A) + len(B) - len(A & B)
print('位置数', len(U), '词表大小', len(A | B), '“我”的次数', Counter(tokens)['我'])
print('共有', sorted(A & B), '只在甲', sorted(A - B))

# %% 逐行建立因果掩码和文档掩码
# 导读：把查询移到第 4 个位置。只看过去和自己，能否挡住上一条短句？
# region mask
def allowed(i):
    past = {j for j in U if j <= i}
    same = {j for j in U if docs[j-1] == docs[i-1]}
    return past, same, past & same


rows = [allowed(i) for i in sorted(U)]
visible = {(i, j) for i, (_, _, keys) in enumerate(rows, 1) for j in keys}
for i, (_, _, keys) in enumerate(rows, 1):
    print('查询', i, '可见', sorted(keys))
# endregion mask
frames = []
for i, (past, same, keys) in enumerate(rows, 1):
    assert U - keys == (U - past) | (U - same)
    frames.append(dict(
        cells=[['键 ' + str(j), '可读' if j in keys else '屏蔽'] for j in sorted(U)],
        caption=f'查询 {i}（{docs[i-1]} · {tokens[i-1]}）：因果条件允许 {sorted(past)}，'
                f'同文档条件允许 {sorted(same)}，取交集后剩 {sorted(keys)}。'))

# %% 枚举真值表，找出把“且”写成“或”的后果
# 导读：用 1 表示真。先看两列条件恰好有一列为真的情况。
print('因果 同文档 且 或 蕴含')
for p, q in product([0, 1], repeat=2):
    print(p, q, p & q, p | q, int(not p or q))
bad = {(i, j) for i, (past, same, _) in enumerate(rows, 1) for j in past | same}
print('正确', len(visible), '误放行', len(bad - visible))
assert (4, 3) in bad - visible and (4, 5) in bad - visible

# %% 交换量词，比较每行非空和公共列非空
# 导读：先让每个查询自己挑键，再要求它们都挑同一个键。
# region quantifiers
each = all(any((i, j) in visible for j in U) for i in U)
shared = any(all((i, j) in visible for i in U) for j in U)
print('每行有键', each, '有公共键', shared)
# endregion quantifiers
assert each and not shared
assert all((i, i) in visible for i in U)
assert all((i, k) in visible for i, j in visible for h, k in visible if h == j)

# %% 练习：限制窗口，并检查是否出现空行
# 导读：窗口宽度包含当前位置。把小于等于换成严格小于后，哪两行需要额外处理？
window = {(i, j) for i, j in visible if i - j < 2}
strict = {(i, j) for i, j in visible if i != j}
empty = sorted(U - {i for i, j in strict})
print('窗口内的配对数', len(window), '严格过去时的空行', empty)
assert empty == [1, 4]
