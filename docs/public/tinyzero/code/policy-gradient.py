# %% 两个候选动作的精确期望
# 导读：把第一个分数看成 H6 的 logit，第二个看成 B7 的 logit。
# region step1
import torch
from tinyzero import Board, RulePlayer, format_move
from tinyzero.network import initialize, encode
from tinyzero.review import turning_point

u = torch.zeros(2, requires_grad=True)
p = u.softmax(0)
returns = torch.tensor([1., -1.])
objective = (p * returns).sum()
exact = torch.autograd.grad(objective, u, retain_graph=True)[0]
print("期望", objective.item(), "上升方向", exact.tolist())
directions = []
for i in (0, 1):
    loss = -returns[i] * p[i].log()
    direction = -torch.autograd.grad(loss, u, retain_graph=True)[0]
    directions.append(direction)
    print("抽中", i, "上升方向", direction.tolist())
assert torch.allclose(p @ torch.stack(directions), exact)
# endregion step1

# %% 在 41 个合法点中自己抽一手
# 导读：关闭树搜索。只在第一步学习，后续双方固定用规则玩家。
# region step2
board, _, _ = turning_point()
model = initialize(7)
x = encode(board)[None]
logits, _ = model(x)
scores = logits.masked_fill(x.sum(1).flatten(1).bool(), -torch.inf)
logp = scores.log_softmax(1)[0]
rng = torch.Generator().manual_seed(12)
action = int(torch.multinomial(logp.exp(), 1, generator=rng))
pos = Board.from_record(board.record())
pos.play(action)
rival = RulePlayer(42)
while pos.result is None:
    pos.play(rival.choose(pos))
print("采样", format_move(action), "黑方回报", pos.result)
# endregion step2

# %% 做一次梯度下降
# 导读：只更新黑方网络。比较更新前后同一动作的概率。
# region step3
opt = torch.optim.SGD(model.parameters(), lr=0.03)
before = model.predict(board)[0][action]
opt.zero_grad()
(-pos.result * logp[action]).backward()
opt.step()
after = model.predict(board)[0][action]
print("采样点概率 %.6f → %.6f" % (before, after))
chart = ("一次 REINFORCE · 所抽落点的概率", [("更新前", before), ("更新后", after)])
# endregion step3
