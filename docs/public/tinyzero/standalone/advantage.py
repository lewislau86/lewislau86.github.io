# %% 项目源码 · metrics.py
# 项目源码
"""同一组初始种子，分别报告均值及最小最大值。"""

from statistics import mean

SEEDS = (7, 17, 27)


def span(values):
    values = list(map(float, values))
    return f"{mean(values):.3f} [{min(values):.3f}, {max(values):.3f}]"

# %% 1. 同一盘和棋，两个预期
# 两位棋手都以为自己知道和棋值多少。先算差值再决定符号。
import torch

for estimate in (-0.6, 0.6):
    advantage = 0 - estimate
    print("和棋，估值 %+.1f，优势 %+.1f" % (estimate, advantage))

# %% 2. 逐项算出梯度
# 策略以四分之一概率选胜点。只跟踪胜点分数的上升方向。
p = 0.25
prob = torch.tensor([p, 1-p])
reward = torch.tensor([1., -1.])
score = torch.tensor([1-p, -p])
value = float(prob @ reward)
baselines = (0., value, 0.5)
variances = []
for b in baselines:
    g = (reward - b) * score
    avg = prob @ g
    var = prob @ (g - avg).square()
    variances.append(float(var))
    print("基线 %+.1f 均值 %.5f 方差 %.5f" % (b, avg, var))

# %% 3. 在同一串抽签上验证
# 这一格的种子只控制抽签。每个基线复用完全相同的动作。
draws = torch.multinomial(prob, 4096, replacement=True,
                          generator=torch.Generator().manual_seed(99))
for b in baselines:
    observed = ((reward - b) * score)[draws]
    print("抽样 %+.1f 均值 %.5f 方差 %.5f" %
          (b, observed.mean(), observed.var(unbiased=False)))
chart = ("两动作题 · 胜点分数的精确梯度方差", list(zip(["无基线", "状态价值", "常数 0.5"], variances)))
