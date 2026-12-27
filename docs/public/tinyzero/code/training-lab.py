# %% 三种数据进入同一个训练场
# 导读：先载入第 23 章的棋谱，再做一盘自弈与一盘双模型对抗。
# region step1
from copy import deepcopy
from statistics import mean
from tinyzero.network import initialize
from tinyzero.metrics import SEEDS, span
from tinyzero.local import new_session, train_game, select_version, challenge, restore_champion, AUDIT, QUALIFY
from tinyzero.arena import canonical
from tinyzero import Board

record = "A1 F9 B1 H7 C1 I5 D1 C6 E1"
held = {canonical(Board.from_record(s)) for s in QUALIFY + AUDIT}
assert len(held) == 8


def collect(seed):
    net = initialize(seed)
    state = new_session({k: v.tolist() for k, v in net.state_dict().items()})
    for mode in ("human", "self", "dual"):
        train_game(state, mode, record)
        prefix = " ".join(state["last"]["record"].split()[:4])
        assert canonical(Board.from_record(prefix)) not in held
    return state


states = [collect(seed) for seed in SEEDS]
print("种子 7 已用真人棋谱", len(states[0]["used"]), "训练轮次", states[0]["round"])
# endregion step1

# %% 用开发开局做决定
# 导读：候选者和冠军各执黑白四次。若没有过半，恢复冠军模型、动量和经验池。
# region step2
old = [deepcopy(state["champion"]) for state in states]
for seed, state in zip(SEEDS, states):
    result = select_version(state)
    if not result["passed"]:
        restore_champion(state)
    assert state["main"] == state["champion"]
    print(seed, "得分", result["points"], "晋级", result["passed"], "冠军轮次", state["title"])
# endregion step2

# %% 打开封存的四个开局
# 导读：只测选定版本。强制用同一版本挑战自己，再验证平分时能够回退。
# region step3
scores = [challenge(state["main"], original, AUDIT)["points"]/8
          for state, original in zip(states, old)]
print("最终对初始", span(scores))
trial = deepcopy(states[0])
assert not select_version(trial)["passed"]
restore_champion(trial)
assert trial["main"] == states[0]["champion"]
print("平分保留冠军，回退复核通过")
chart = ("未参与选版的四个开局 · 对初始版本得分率", [(str(s), x) for s, x in zip(SEEDS, scores)])
# endregion step3
