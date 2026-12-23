# %% 准备输入与记录表
layers, width, size = 32, 128, 2
length, batch, query_heads = 8192, 8, 32
chart = "相同上下文下改变键值头数"
columns = ['键值头', '每词元KiB', '单请求GiB', '八请求GiB']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 相同上下文下改变键值头数
# region model
def kv_bytes(heads, tokens):
    return 2*layers*heads*width*size*tokens


for heads in (32,16,8,4,1):
    single = kv_bytes(heads,length)
    record([heads,kv_bytes(heads,1)//1024,f"{single/2**30:.3f}",f"{single*batch/2**30:.2f}"],
           f"每 {query_heads//heads} 个查询头共用一组键和值，保留全部 {length} 个位置。")
# endregion model

# %% 用独立条件复核
assert kv_bytes(8,length) == 2**30
assert kv_bytes(32,length) == 4*kv_bytes(8,length)
print("多生成一步，八路新增字节", batch*kv_bytes(8,1))
