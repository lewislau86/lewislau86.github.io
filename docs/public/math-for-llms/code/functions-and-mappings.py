# %% 从词元到向量：区分陪域、像和原像
# 导读：这张玩具表故意让两个词元共用一行数值。换成不同的向量，再观察原像。
# region embedding
table = {'猫': (1, 0), '狗': (1, 0), '鱼': (0, 1)}
image = set(table.values())
fiber = [t for t in table if table[t] == (1, 0)]
print('输入数', len(table), '像的大小', len(image), '原像', fiber)
# endregion embedding
print('单射', len(image) == len(table))

# %% 交换仿射层和激活函数
# 导读：把输入从 −1 调到 2。先猜两条路径从哪里开始相等，再看中间值。
# region compose
def f(x):
    return 2*x - 1


def g(x):
    return max(0, x)


xs = [i/2 for i in range(-2, 5)]
for x in xs:
    print(f'{x:4.1f}  {f(x):4.1f}  {g(f(x)):4.1f}  {f(g(x)):4.1f}')
# endregion compose
frames = [dict(cells=[['仿射后', f'{f(x):g}'], ['再激活', f'{g(f(x)):g}'],
                     ['激活后', f'{g(x):g}'], ['再仿射', f'{f(g(x)):g}']],
               caption=f'输入 x = {x:g}。上排先做仿射，下排先激活。'
                       + ('两条路径输出相同。' if g(f(x)) == f(g(x)) else '两条路径输出不同。'))
          for x in xs]

# %% 恢复输入：在有限集合上试左逆与右逆
# 导读：选择一个原像充当解码结果。先编码再解码，与先解码再编码，哪边能回到起点？
decode = {(1, 0): '猫', (0, 1): '鱼'}
assert set(decode) == image
print('能恢复的词元', [t for t in table if decode[table[t]] == t])
print('能恢复所有像中的向量', all(table[decode[y]] == y for y in image))
print('复合后输出为零的采样点', [x for x in xs if g(f(x)) == 0])

# %% 对照局部斜率和全局变化上界
# 导读：相邻两点的输出差除以输入差，得到割线斜率。采样能提示上界，但一般不能证明上界。
# region slopes
def h(x):
    return g(f(x))


slopes = [(h(b)-h(a))/(b-a) for a, b in zip(xs, xs[1:])]
print('割线斜率', slopes)
assert all(abs(h(a)-h(b)) <= 2*abs(a-b) for a in xs for b in xs)
# endregion slopes

# %% 练习：旁路能否挽回丢失的信息
# 导读：把原始输入加回输出，检查采样点是否还有碰撞。试把加号换成减号，找反例。
residual = [x + h(x) for x in xs]
print('加回输入', residual)
print('改为相减', [x - h(x) for x in xs])
assert all(a < b for a, b in zip(residual, residual[1:]))
