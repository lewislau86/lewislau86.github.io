# %% 准备输入与记录表
from fractions import Fraction as F
# 假定只有一种差错，复核正确类别就能将损失降至零。
cost_a, cost_b = 4, 2
frequency_a = F(4,5)
chart = "同一份复核预算下的平均与最坏损失"
columns = ['复核A概率', 'A类损失', 'B类损失', '最坏损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一份复核预算下的平均与最坏损失
# region model
worst, average = {}, {}
for p in (F(0),F(1,3),F(1,2),F(2,3),F(5,6),F(1)):
    a, b = cost_a*(1-p), cost_b*p
    worst[p] = max(a,b)
    average[p] = frequency_a*a + (1-frequency_a)*b
    record([p,a,b,worst[p]],
           f"按固定频率加权的平均损失为 {average[p]}，较坏情形的期望损失为 {worst[p]}。")
# endregion model

# %% 用独立条件复核
p_star = F(cost_a,cost_a+cost_b)
assert min(worst,key=worst.get) == p_star
assert min(average,key=average.get) == 1
assert worst[p_star] == F(4,3)
print("平均目标最优", min(average.values()), "稳健方案的平均损失", average[p_star])
