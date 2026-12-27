# %% 从网页棋谱恢复局面
# 导读：默认复现网页「训练前」执白。也可以把 path 改为你在自由对局导出的文件路径。
# region step1
from pathlib import Path
from copy import deepcopy
import json
import torch
from tinyzero import Board, format_move
from tinyzero.network import initialize, encode
from tinyzero.practice import fit, one_hot, schedule
from tinyzero.search import search, visits, best

path = None
text = "A1 F9 B1 H7 C1 I5 D1 C6 E1" if path is None else Path(path).read_text().strip()
game = Board.from_record(text)
if not game.moves:
    raise ValueError("请至少落一子")
base = initialize()
print("手数", len(game.moves), "黑方结果", game.result)
# endregion step1

# %% 只改训练目标
# 导读：黑方是操作者，白方是网络。只在黑方示范的相同盘面上比较两种学习方式。
# region step2
cursor = Board()
demos, analysis = [], []
for move in game.moves:
    if cursor.turn == 1:
        pi = visits(search(cursor, 64, base.predict))
        demos.append((encode(cursor), one_hot(move), None))
        analysis.append((encode(cursor), pi, None))
    cursor.play(move)
print("黑方示范", len(demos), "末手示范", format_move(best(demos[-1][1])),
      "重搜首选", format_move(best(analysis[-1][1])))
# endregion step2

# %% 读回下一局真正使用的参数
# 导读：同一份初始权重分三路。只比较原题末手的概率，留出胜率需另测。
# region step3
plan = schedule(len(demos), steps=24)
probe = Board.from_record(" ".join(text.split()[:2*(len(demos)-1)]))
a = best(demos[-1][1])
changes = []
for name, data in (("存档", None), ("模仿", demos), ("重搜", analysis)):
    student = deepcopy(base)
    if data:
        fit(student, data, plan)
    weights = {k: t.tolist() for k, t in student.state_dict().items()}
    payload = json.dumps({"format": "tinyzero-1", "weights": weights})
    restored = initialize()
    restored.load_state_dict({k: torch.tensor(v) for k, v in json.loads(payload)["weights"].items()})
    assert student.predict(probe) == restored.predict(probe)
    prob = restored.predict(probe)[0][a]
    changes.append((name, prob))
    print(name, "原题概率 %.4f" % prob, "下一局空盘首选", format_move(best(restored.predict(Board())[0])))
    if name == "重搜":
        Path("tinyzero-review.json").write_text(payload)
chart = ("同一盘示范 · 末手在更新后的概率", changes)
# endregion step3
