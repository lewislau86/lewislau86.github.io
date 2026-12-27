# %% 同一局面写出三种记录
# 导读：示范只需一条答案。偏好要两条有序答案。轨迹还要动作后的状态和裁判。
# region step1
from tinyzero import Board, format_move, parse_move
from tinyzero.review import turning_point, H6, B7, F5
from tinyzero.network import initialize
from tinyzero.search import search, visits

board, rows, seed = turning_point()
prompt = board.record()
demo = {"prompt": prompt, "answer": "H6"}
pair = {"prompt": prompt, "chosen": "H6", "rejected": "B7"}


def verify(actions):
    position = Board.from_record(prompt)
    transitions = []
    for action in actions:
        state = position.record()
        position.play(parse_move(action))
        transitions.append((state, action, position.record()))
    return transitions, position.result


for actions in (["H6"], ["B7"], ["B7", "F5"], ["F5"]):
    transitions, result = verify(actions)
    print(actions, "状态转移", len(transitions), "黑方结果", result)
# endregion step1

# %% 搜索票数能填进策略概率吗
# 导读：只对当前网络重新计算概率，不冒充以前没有保存的行为策略。
# region step2
p, _ = initialize().predict(board)
pi = rows[40][1]
for move in (H6, B7):
    print(format_move(move), "网络 %.5f 搜索 %.5f" % (p[move], pi[move]))
chart = ("同一局面 · 网络概率与访问比例", [("网络 H6", p[H6]), ("访问 H6", pi[H6]),
                                      ("网络 B7", p[B7]), ("访问 B7", pi[B7])])
# endregion step2

# %% 换一道有裁判的算术题
# 导读：玩具策略只输出十进制整数。保存采样概率和组内奖励，检查整组答错时的信号。
# region step3
import torch
import re

question = "17 + 25 = ?"
choices = ["41", "42", "43"]
policy = torch.tensor([0.25, 0.5, 0.25])
indices = torch.multinomial(policy, 6, replacement=True, generator=torch.Generator().manual_seed(17))


def judge(text):
    if not re.fullmatch(r"[0-9]{1,3}", text):
        return None
    return int(int(text) == 17 + 25)


records = [(question, choices[i], float(policy[i].log()), judge(choices[i])) for i in indices]
assert judge("还没答完") is None
for rewards in (torch.tensor([r[-1] for r in records]).float(), torch.zeros(6)):
    relative = (rewards-rewards.mean())/(rewards.std(unbiased=False)+1e-8)
    print("奖励", rewards.int().tolist(), "组内优势", [round(a, 2) for a in relative.tolist()])
# endregion step3
