# %% 准备输入与记录表
import math
batch, micro = 64, 2
gradient_bytes = 2 * 1_000_000_000
chart = "固定全局批量，改变数据并行度"
columns = ['副本数', '累积次数', '每步序列', '每卡通信GB']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定全局批量，改变数据并行度
# region model
for replicas in (1,2,4,8,16):
    accum, remainder = divmod(batch, micro*replicas)
    assert remainder == 0
    sent = 2*(replicas-1)/replicas * gradient_bytes
    record([replicas, accum, micro*replicas*accum, f"{sent/1e9:.2f}"],
           f"每个副本先累积 {accum} 次，只在更新前做一次环形全归约。")
# endregion model

# %% 用独立条件复核
assert sent == 3_750_000_000
assert math.isclose(sent*replicas,2*(replicas-1)*gradient_bytes)
