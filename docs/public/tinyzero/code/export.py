# %% 保存自己训练的模型
# 导读：默认重新训练种子 7。要用第 9 章的权重，请把 checkpoint 指向自己保存的 .pt 文件。导出会更新当前目录下的 tinyzero-model.json。
import json
from pathlib import Path
import torch
from tinyzero import Board, format_move
from tinyzero.match import PUZZLE, RACE
from tinyzero.network import initialize
from tinyzero.training import train
from tinyzero.portable import read_model, portable_predict
from tinyzero.search import best

# region export
checkpoint = None
if checkpoint is None:
    model, _ = train(7)
else:
    model = initialize()
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
weights = {name: t.tolist() for name, t in model.state_dict().items()}
payload = {"format": "tinyzero-1", "weights": weights}
target = Path("tinyzero-model.json")
target.write_text(json.dumps(payload, allow_nan=False), encoding="utf8")
print(target.name, "参数", sum(t.numel() for t in model.parameters()))
# endregion export

# %% 在 Python 里走一遍网页的计算
# 导读：先看空盘，再看有黑有白的局面和白棋行动的局面。逐项比对概率，不能只比首选。
# region verify
params = read_model(target.read_text(encoding="utf8"))
cases = ["", PUZZLE, PUZZLE + " D4", RACE + " I9"]
for record in cases:
    board = Board.from_record(record)
    p, v = model.predict(board)
    q, w = portable_predict(params, board)
    legal = board.legal_moves()
    assert [m for m in range(81) if q[m] > 0] == legal
    assert abs(sum(q) - 1) < 1e-6
    assert max(abs(a - b) for a, b in zip(p, q)) < 1e-6
    assert abs(v - w) < 1e-6 and best(p) == best(q)
    print(len(legal), "个合法点", format_move(best(q)), "价值 %.4f" % w)
# endregion verify

# %% 检查两条路径的局面约定
# 导读：网页里你执黑，网络替白方选点。把 D4 换成 F5，再用网页复核回应。
board = Board.from_record(PUZZLE + " D4")
probs, value = portable_predict(params, board)
print("白棋首选", format_move(best(probs)), "F5 概率 %.5f" % probs[41])
