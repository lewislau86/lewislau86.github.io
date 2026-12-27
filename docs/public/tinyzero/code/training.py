# %% 用两轮对局更新同一个棋手
# 导读：每轮先收齐三盘，再训练 16 步。观察哪一轮开始丢弃最早的样本。
from pathlib import Path
import torch
from tinyzero import Board
from tinyzero.match import PUZZLE
from tinyzero.network import initialize
from tinyzero.training import train

# region run
model, history = train(seed=7)
for i, (records, size, p, v) in enumerate(history, 1):
    print("轮", i, "手数", [len(r.split()) for r in records], "池", size,
          "末批损失 %.4f %.4f" % (p, v))
# endregion run

# %% 数一数这一轮读过多少张不同的卡
# 导读：按训练时的抽样比例还原下标。比较独立均匀抽样的理论期望与这次实际覆盖的下标数。
from tinyzero.training import batch_plan
# region coverage
plan = batch_plan(len(history), 16)
for fractions, (_, size, _, _) in zip(plan, history):
    indices = [int(f * size) for f in fractions.flatten().tolist()]
    expected = size * (1 - (1 - 1 / size) ** len(indices))
    print("池", size, "抽取", len(indices), "期望 %.2f" % expected,
          "实际", len(set(indices)))
# endregion coverage

# %% 把参数存到磁盘
# 导读：这里保留训练后的权重。逐个比对参数，再比较输出。运行多次会更新当前目录下的同名实验文件。
# region save
path = Path("tinyzero-7.pt")
torch.save(model.state_dict(), path)
restored = initialize(7)
board = Board.from_record(PUZZLE)
before = restored.predict(board)
restored.load_state_dict(torch.load(path, weights_only=True))
after = restored.predict(board)
assert all(torch.equal(a, b) for a, b in zip(restored.parameters(), model.parameters()))
print("F5 更新前 %.6f 更新后 %.6f" % (before[0][41], after[0][41]))
print("读回一致", after == model.predict(board))
# endregion save

# %% 确认下一局读到了新网络
# 导读：让恢复的模型实际评估下一局的空盘。空盘价值不代表胜率。
from tinyzero.search import search, best, visits
from tinyzero import format_move

tree = search(Board(), 12, restored.predict)
print("新局搜索首选", format_move(best(visits(tree))))
