# %% 从两条训练记录中抽取一条
# 导读：只研究横坐标。两条记录的目标分别为 1 和 3，损失为平方误差的一半。
from itertools import product
from statistics import mean, pvariance
from math import isclose

data = (1, 3)


def risk(x):
    return mean((x-a)**2/2 for a in data)


for x in (0, 2, 3):
    print(f"x={x}  风险 {risk(x):.2f}  单条梯度 {[x-a for a in data]}  均值 {x-2}")

# %% 精确枚举有放回的小批量
# 导读：在同一个参数点比较不同批量的梯度方差。每一条有序抽样路径都等可能。
# region batch
def gradients(x, size):
    return [x-mean(batch) for batch in product(data, repeat=size)]


batch_rows = []
for size in [1, 2, 4, 8]:
    samples = gradients(2, size)
    v = pvariance(samples)
    batch_rows.append((size, v))
    assert mean(samples) == 0 and isclose(v, 1/size)
    print(f"批量 {size}  路径 {len(samples)}  梯度方差 {v:.3f}")
# endregion batch

# %% 有放回和不放回
# 导读：把两条记录各看一次，再与独立抽两次比较。
without = [2-mean(batch) for batch in [(1, 3), (3, 1)]]
print(f"不放回方差 {pvariance(without):g}  有放回方差 {pvariance(gradients(2,2)):g}")

# %% 枚举八步随机更新
# 导读：每一轮都把当前路径扩成两条。看期望参数与平均超额风险为何同时需要记录。
# region paths
rate = 0.5
positions = [0.0]
rows, frames = [], []
for k in range(9):
    error = mean((x-2)**2 for x in positions)
    avg = mean(positions)
    rows.append((k, avg, error/2))
    assert isclose(error, 4*0.25**k+(1-0.25**k)/3)
    print(f"步 {k}  平均参数 {avg:.5f}  平均超额风险 {error/2:.6f}")
    frames.append(dict(cells=[["步数", str(k)], ["路径数", str(len(positions))],
                              ["平均参数", f"{avg:.4f}"], ["超额风险", f"{error/2:.5f}"]],
                       caption=f"第 {k} 步，参数的总体方差为 {pvariance(positions):.5f}。"))
    positions = [x-rate*(x-a) for x in positions for a in data]
# endregion paths

# %% 同一组八步路径换成递减步长
# 导读：比较相同抽样预算下的精确平均，不引入随机种子。递减步长取 1/k。
plans = list(product(data, repeat=8))
for name in ["常数", "递减"]:
    values = []
    for plan in plans:
        x = 0
        for k, a in enumerate(plan, 1):
            eta = rate if name == "常数" else 1/k
            x -= eta*(x-a)
        values.append(risk(x)-risk(2))
    print(f"{name}  平均 {mean(values):.6f}  范围 [{min(values):.6f}, {max(values):.6f}]")
assert isclose(mean(values), 1/16)
