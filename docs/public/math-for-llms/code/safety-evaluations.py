# %% 准备输入与记录表
from math import log, expm1, ceil, log1p, isclose
alpha = 0.05
chart = "零次失败能排除多大的风险"
columns = ['独立样本', '失败数', '经验失败率', '单侧上限']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 零次失败能排除多大的风险
# region model
def upper(n):
    return -expm1(log(alpha)/n)


for n in (10,30,100,299,1000):
    bound = upper(n)
    record([n,0,"0%",f"{bound:.3%}"],
           f"若失败概率等于上限，{n} 次独立测试恰好全通过的概率为 {alpha:.0%}。")
    assert isclose((1-bound)**n,alpha,rel_tol=1e-10)
# endregion model

# %% 用独立条件复核
limit = 0.01
needed = ceil(log(alpha)/log1p(-limit))
assert upper(needed) <= limit < upper(needed-1)
print("上限不超过 1% 所需的零失败样本数", needed)
