# %% 准备输入与记录表
from math import log2, prod, isclose
targets = [0.5, 0.25, 0.5, 0.125]
chart = "把目标概率换算成每词元成本"
columns = ['步数', '目标概率', '累计比特', '困惑度']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 把目标概率换算成每词元成本
# region model
bits = 0
for t,p in enumerate(targets,1):
    bits -= log2(p)
    ppl = 2**(bits/t)
    record([t,p,f"{bits:.2f}",f"{ppl:.3f}"],
           f"第 {t} 个目标多花 {-log2(p):g} bit。平均成本为 {bits/t:.3f} bit。")
# endregion model

# %% 用独立条件复核
assert isclose(2**(-bits),prod(targets))
assert isclose(ppl,prod(targets)**(-1/len(targets)))
print(f"联合概率 {prod(targets):.7f}")
