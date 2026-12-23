# %% 准备输入与记录表
from math import isclose
# 仅用于演示抽样组成的作用。每层观察到的错误比例保持不变。
high_total, normal_total = 100, 900
chart = "把分层抽检结果还原到全量"
columns = ['高风险抽检', '常规抽检', '直接合并', '分层加权']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 把分层抽检结果还原到全量
# region model
def weighted(high, normal):
    return (high_total*high + normal_total*normal)/(high_total+normal_total)


for high_n in (5,10,25,50,100):
    normal_n = 100
    high_errors, normal_errors = high_n//5, 2
    pooled = (high_errors+normal_errors)/(high_n+normal_n)
    estimate = weighted(high_errors/high_n,normal_errors/normal_n)
    record([high_n,normal_n,f"{pooled:.2%}",f"{estimate:.2%}"],
           f"高风险样本发现 {high_errors} 个错误，常规样本发现 {normal_errors} 个。")
    assert isclose(estimate,0.038)
# endregion model

# %% 用独立条件复核
assert isclose(pooled,0.11)
assert isclose(estimate*(high_total+normal_total), 20+18)
print(f"估计错误总数 {estimate*(high_total+normal_total):.0f}")
