# %% 造三道有确定答案的题
# 导读：同一棋谱中，黑有立即胜点。故意错过后，白也有立即胜点。另取一个无论怎么下都会输的局面。
import torch
from tinyzero import Board, parse_move, format_move
from tinyzero.match import RACE
from tinyzero.network import encode, initialize, losses

# region labels
positions = [Board.from_record(s) for s in
             (RACE, RACE + " I9", "C3 B5 E3 C5 G7 D5 I9 E5")]
x = torch.stack([encode(b) for b in positions])
pi = torch.zeros(3, 81)
pi[0, parse_move("E1")] = 1
pi[1, parse_move("E2")] = 1
for coord in ("A5", "F5"):
    pi[2, parse_move(coord)] = 0.5
z = torch.tensor([1., 1., -1.])
for b, target, outcome in zip(positions, pi, z):
    side = b.turn if outcome > 0 else -b.turn
    assert b.winning_moves(side) == target.nonzero().flatten().tolist()
    if outcome < 0:
        assert not b.winning_moves(b.turn) and len(b.winning_moves(side)) >= 2
print("目标", pi.sum(1).tolist(), z.tolist())
# endregion labels

# %% 用自动求导核对手算
# 导读：只留下 A5、F5 两个点。把 3 改成 1，看看损失和梯度哪个会变成零。
# region gradient
import math
logits = torch.tensor([math.log(3), 0.], dtype=torch.float64, requires_grad=True)
target = torch.tensor([0.5, 0.5], dtype=logits.dtype)
ce = -(target * logits.log_softmax(0)).sum()
ce.backward()
assert torch.allclose(logits.grad, logits.detach().softmax(0) - target)
print("交叉熵 %.4f 梯度" % ce.item(), [round(g, 4) for g in logits.grad.tolist()])
# endregion gradient

# %% 检查两路梯度
# 导读：固定三道题，反复读同一批。把价值损失的系数改为 0，观察梯度变化。
# region fit
model = initialize()
optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
start = model.shared.weight.detach().clone()
for step in range(101):
    p, v = losses(model, x, pi, z)
    if step in (0, 10, 100):
        print("步 %3d 策略 %.4f 价值 %.4f" % (step, p.item(), v.item()))
    if step == 100:
        break
    optimizer.zero_grad()
    (p + v).backward()
    if step == 0:
        print("两头梯度范数 %.4f %.4f" %
              (model.policy.weight.grad.norm(), model.value.weight.grad.norm()))
    optimizer.step()
print("共享层已更新", not torch.equal(start, model.shared.weight))
# endregion fit

# %% 再问一遍原题
# 导读：第三题只看两端合计的概率和价值符号，想想为什么它还会有非零损失。
for b in positions:
    probs, value = model.predict(b)
    print("首选", format_move(probs.index(max(probs))), "价值 %.3f" % value)
print("两端合计 %.4f" % (probs[36] + probs[41]))
