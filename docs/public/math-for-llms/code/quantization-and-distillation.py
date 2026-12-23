# %% 准备输入与记录表
from math import isclose
weights = [-0.6, -0.3, 0.3, 0.6, 7.0]
chart = "同一组权重使用不同截断范围"
columns = ['截断值', '量化步长', '小值均方误差', '总均方误差']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一组权重使用不同截断范围
# region model
def quantize(x, limit):
    step = limit/7
    code = max(-7,min(7,round(x/step)))
    return code*step


for limit in (0.7, 2.1, 4.2, 7.0):
    errors = [(quantize(x,limit)-x)**2 for x in weights]
    small = sum(errors[:-1])/(len(weights)-1)
    record([limit,f"{limit/7:.2f}",f"{small:.4f}",f"{sum(errors)/len(errors):.4f}"],
           f"离群值 7 的重建值为 {quantize(7,limit):.1f}。")
# endregion model

# %% 用独立条件复核
assert isclose(sum(errors)/len(errors),0.1)
assert isclose(quantize(7,0.7),0.7)
print("重建结果", [quantize(x,7) for x in weights])
