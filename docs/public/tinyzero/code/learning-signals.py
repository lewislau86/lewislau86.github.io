# %% 同一盘棋的三份标签
# 导读：观察两个候选点的原始分数和第 8 章的搜索票数。
# region step1
import torch
from copy import deepcopy
from tinyzero import Board, RulePlayer, format_move
from tinyzero.network import initialize, encode, losses
from tinyzero.review import turning_point, B7, H6

board, rows, _ = turning_point()
model = initialize()
x = encode(board)[None]
pi = torch.tensor(rows[40][1])
for m in (B7, H6):
    print(format_move(m), "分数 %.5f 票数 %d" % (model(x)[0][0, m].item(), round(12*float(pi[m]))))
# endregion step1

# %% 让策略自己抽，别把实战记录当作采样
# 导读：如果黑方没有马上赢，双方都用规则玩家完成后续。
# region step2
def sample_result(a):
    trial = Board.from_record(board.record())
    trial.play(a)
    player = RulePlayer(20)
    while trial.result is None:
        trial.play(player.choose(trial))
    return trial.result


p = torch.tensor(model.predict(board)[0])
actions = torch.multinomial(p, 32, replacement=True, generator=torch.Generator().manual_seed(42))
rewards = torch.tensor([sample_result(int(a)) for a in actions])
print("首个样本", format_move(int(actions[0])), int(rewards[0]), "批内黑胜", int((rewards == 1).sum()))
# endregion step2

# %% 复制四个学生，只改变损失
# 导读：对策略分数求偏导，再更新整个网络。搜索组保留第 6 章的 81 格分母。
# region step3
changes = []
for name in ("示范", "单次采样", "批量采样", "搜索"):
    student = deepcopy(model)
    logits, value = student(x)
    logits.retain_grad()
    logp = logits.masked_fill(x.sum(1).flatten(1).bool(), -torch.inf).log_softmax(1)[0]
    if name == "示范":
        loss = -logp[H6]
    elif name == "搜索":
        loss = -(pi * logits.log_softmax(1)[0]).sum() + (value[0] + 1)**2
    else:
        n = 1 if name == "单次采样" else len(actions)
        loss = -(rewards[:n] * logp[actions[:n]]).mean()
    loss.backward()
    torch.optim.SGD(student.parameters(), lr=0.01).step()
    after = student.predict(board)[0]
    for a in (B7, H6):
        print(name, format_move(a), "梯度 %+.5f 概率 %.5f → %.5f" %
              (logits.grad[0, a], p[a], after[a]))
    changes.append((name, after[H6] - float(p[H6])))
chart = ("相同起点 · H6 合法概率的变化量", changes)
# endregion step3
