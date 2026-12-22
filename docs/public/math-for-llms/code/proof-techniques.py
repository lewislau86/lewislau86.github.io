# %% 写一个可以逐次对照的定义
# 导读：用以 2 为底的指数让权重便于手算。分数乘以 ln(2) 后，就是普通 softmax 的输入。
from itertools import product
from math import isclose

pairs = [(1, 2), (3, 6), (2, 0), (5, 10)]


def reference(items):
    weights = [2.0**s for s, v in items]
    return sum(w*v for w, (_, v) in zip(weights, items)) / sum(weights)


print('整行结果', reference(pairs))
assert isclose(reference(pairs), reference([(s-3, v) for s, v in pairs]))

# %% 分类讨论：最大值不变或增大
# 导读：每个前缀保存最大分数、分母和分子。对照第二步和第三步，哪一步必须缩小旧贡献？
# region update
def update(state, item):
    m, den, num = state
    s, v = item
    new_m = max(m, s)
    scale = 2.0**(m-new_m)
    weight = 2.0**(s-new_m)
    return new_m, scale*den + weight, scale*num + weight*v
# endregion update


first, value = pairs[0]
state = (first, 1.0, float(value))
frames, states = [], []
for t, item in enumerate(pairs, 1):
    before = state[0]
    if t > 1:
        state = update(state, item)
    m, den, num = state
    states.append(state)
    print(f'{t}  {m}  {den:g}  {num:g}  {num/den:.6f}')
    assert isclose(num/den, reference(pairs[:t]))
    frames.append(dict(cells=[['最大分数', str(m)], ['分母', f'{den:g}'],
                              ['分子', f'{num:g}'], ['输出', f'{num/den:.6f}']],
                       caption=f'第 {t} 项：分数 {item[0]}，值 {item[1]}。'
                               + (f'旧分子和旧分母同时乘以 {2.0**(before-m):g}。'
                                  if t > 1 else '只有一项，权重为 1。')))

# %% 反例：最大值变了却不换算旧贡献
# 导读：有意写错一步。用最短的非平凡输入检验它，并说明为什么单项输入无法发现错误。
# region counter
def broken_two(a, b):
    s, v = a
    t, w = b
    r = 2.0**(t-max(s, t))
    return (v + r*w) / (1 + r)


print('漏换算', broken_two(*pairs[:2]), '正确', reference(pairs[:2]))
# endregion counter
assert broken_two(*pairs[:2]) != reference(pairs[:2])

# %% 有限穷举：错误递推能通过多少个测试
# 导读：只枚举两个位置，每个位置的分数与值各取 0 或 1。尝试找出所有失败样例的共同点。
options = list(product(range(2), repeat=2))
tests = list(product(options, repeat=2))
failures = []
for a, b in tests:
    _, den, num = update((a[0], 1.0, a[1]), b)
    assert isclose(num/den, reference([a, b]))
    if not isclose(broken_two(a, b), reference([a, b])):
        failures.append((a, b))
print('枚举', len(tests), '错误实现的失败数', len(failures))
print('反例', failures)

# %% 练习：把单项追加改成两段合并
# 导读：比较所有非空切分。先写下左右两段各自的缩放系数，再运行检查。
# region merge
def merge(left, right):
    a, d, u = left
    b, e, v = right
    m = max(a, b)
    r, t = 2.0**(a-m), 2.0**(b-m)
    return m, r*d + t*e, r*u + t*v
# endregion merge


for cut in range(1, len(pairs)):
    s, v = pairs[cut]
    right = (s, 1.0, v)
    for item in pairs[cut+1:]:
        right = update(right, item)
    joined = merge(states[cut-1], right)
    assert all(isclose(x, y) for x, y in zip(joined, states[-1]))
    print('切在', cut, '合并后', joined)
