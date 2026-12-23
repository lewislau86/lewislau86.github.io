# %% 准备输入与记录表
d_in, d_out = 512, 768
dense = d_in*d_out
chart = "固定输入，逐步增加适配器秩"
columns = ['秩', '可训练参数', '稠密参数', '占比']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定输入，逐步增加适配器秩
# region model
for rank in (1,4,8,16,32):
    trainable = rank*(d_in+d_out)
    record([rank,trainable,dense,f"{trainable/dense:.2%}"],
           f"先把 {d_in} 维压到 {rank} 维，再映射到 {d_out} 维。")
# endregion model

# %% 用独立条件复核
def mv(matrix, vector):
    return [sum(a*b for a,b in zip(row,vector)) for row in matrix]


x, a, b = [2,1], [[1,-1]], [[3],[2]]
delta = [[row[0]*v for v in a[0]] for row in b]
assert mv(b,mv(a,x)) == mv(delta,x) == [3,2]
print("低秩增量", mv(delta,x))
