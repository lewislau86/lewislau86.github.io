# %% 一条长路和一条短路
# 导读：黑在第一行能赢，在第三行也能造四。白方只看自己的第四行。
# region step1
from statistics import mean
import torch
from tinyzero import Board, parse_move
from tinyzero.metrics import SEEDS, span

start = "A1 A4 B1 B4 C1 C4 D1 I9 A3 H9 B3 F8 C3 I7"
routes = ("E1", "D3 D4 E1", "D3 D4 I2 E4")


def potential(board):
    if board.result is not None:
        return 0.
    return 0.1 * (len(board.winning_moves(1)) - len(board.winning_moves(-1)))


def grade(record):
    pos = Board.from_record(start)
    shaped, bonus = 0., 0.
    for coord in record.split():
        old = potential(pos)
        pos.play(parse_move(coord))
        if pos.turn == -1 and pos.result is None and len(pos.winning_moves(1)) >= 2:
            bonus += 1.2
        shaped += potential(pos) - old
    assert pos.result is not None
    assert abs(shaped + potential(Board.from_record(start))) < 1e-6
    return pos.result, pos.result + bonus, pos.result + shaped


table = torch.tensor([grade(r) for r in routes])
for record, rewards in zip(routes, table):
    print(record, *[round(float(v), 2) for v in rewards])
# endregion step1

# %% 给三种计划分配概率
# 导读：把每条黑方续弈计划当一个动作。固定白方应对，直接优化精确期望。
# region step2
def optimize(seed, returns):
    u = torch.randn(3, generator=torch.Generator().manual_seed(seed), requires_grad=True)
    opt = torch.optim.SGD([u], lr=0.3)
    for _ in range(80):
        opt.zero_grad()
        loss = -(u.softmax(0) * returns).sum()
        loss.backward()
        opt.step()
    return u.detach().softmax(0)


print("三条计划，训练 80 步")
# endregion step2

# %% 把奖励还原成胜负和手数
# 导读：计算精确的策略加权均值。胜局长度包含白方落子，败局排除。
# region step3
report = []
for i, name in enumerate(("胜负", "四连奖", "势函数")):
    policies = torch.stack([optimize(s, table[:, i]) for s in SEEDS])
    win = policies[:, :2].sum(1)
    miss = 1 - policies[:, 0]
    length = (policies[:, 0] + 3*policies[:, 1]) / win
    print(name, "训练分", span(policies @ table[:, i]), "胜率", span(win))
    print(name, "漏胜", span(miss), "胜局手数", span(length))
    report.append((name, float(miss.mean())))
chart = ("三计划实验 · 放弃立即取胜的概率", report)
# endregion step3
