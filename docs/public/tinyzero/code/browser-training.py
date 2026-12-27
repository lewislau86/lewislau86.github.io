# %% 把第九手写成一个小批
# 导读：一个样本只需原棋谱、合法分布和行动方回报。两个样本分别从黑白视角看。
# region step1
import json
from copy import deepcopy
import torch
from tinyzero import Board, parse_move
from tinyzero.network import initialize, encode
from tinyzero.local import new_session, train_game, update, learner

net = initialize(7)
weights = {k: v.tolist() for k, v in net.state_dict().items()}
start = "C3 B5 E3 C5 G7 D5 A5 E5"
samples = [(s, [float(i == parse_move(a)) for i in range(81)], z)
           for s, a, z in ((start, "D4", -1), (start+" D4", "F5", 1))]
agent = learner(weights)
update(agent, samples)
print("批大小", len(samples), "参数组", len(agent["momentum"]))
# endregion step1

# %% 用自动求导核对每个数
# 导读：PyTorch 同样在合法点归一化，用目标动作下标避开零乘负无穷。
# region step2
x = torch.stack([encode(Board.from_record(s)) for s, _, _ in samples])
logits, value = net(x)
scores = logits.masked_fill(x.sum(1).flatten(1).bool(), -torch.inf)
target = torch.tensor([pi.index(1.) for _, pi, _ in samples])
z = torch.tensor([r for _, _, r in samples]).float()
loss = torch.nn.functional.cross_entropy(scores, target) + (value-z).square().mean()
loss.backward()
torch.optim.SGD(net.parameters(), lr=0.04, momentum=0.8).step()
errors = {k: (v-torch.tensor(agent["weights"][k])).abs().max().item()
          for k, v in net.state_dict().items()}
assert max(errors.values()) < 1e-6
print("六组最大绝对误差均小于 0.000001")
# endregion step2

# %% 断点恢复对照
# 导读：序列化整份状态再继续一盘。另一路只保留权重和轮号，使用同一随机种子。
# region step3
state = new_session(weights)
train_game(state)
resumed = json.loads(json.dumps(state))
only = new_session(state["main"]["weights"])
only["round"] = state["round"]
for run in (state, resumed, only):
    train_game(run)
assert json.loads(json.dumps(state)) == json.loads(json.dumps(resumed))
print("恢复后轮次", resumed["round"], "完整状态一致")
print("只恢复权重仍一致", only["main"]["weights"] == state["main"]["weights"])
print("候选池", len(state["main"]["pool"]), "仅权重池", len(only["main"]["pool"]))
chart = ("第二盘结束后 · 经验池中保留的决策数", [("完整恢复", len(resumed["main"]["pool"])),
                                         ("只读权重", len(only["main"]["pool"]))])
# endregion step3
