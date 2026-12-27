# %% 黑方眼里的第五行
# 导读：模型在第一个通道里看到自己的棋子。试着指认 A5 和 B5。
import torch
from tinyzero import Board, parse_move
from tinyzero.match import PUZZLE
from tinyzero.network import encode, masked

# region swap
board = Board.from_record(PUZZLE)
before = encode(board)
board.play(parse_move("F5"))
after = encode(board)
for name, x in (("黑走前", before), ("白走前", after)):
    print(name, "己方", x[0, 4].int().tolist())
    print(name, "对方", x[1, 4].int().tolist())
assert torch.equal(before[1], after[0])
# endregion swap

# %% 给已占位置一个极高的分数
# 导读：把 E5 的分数改成一百万，比较屏蔽前后。注意 softmax 在每一行单独归一化。
# region mask
batch = torch.stack([before, after])
logits = torch.zeros(2, 81)
logits[:, 40] = 100
p = masked(logits, batch)
print("形状", list(batch.shape), list(p.shape))
for row in p:
    print("E5 %.4f F5 %.4f 总计 %.4f" % (row[40], row[41], row.sum()))
assert (p[batch.sum(1).flatten(1).bool()] == 0).all()
assert torch.allclose(p.sum(1), torch.ones(2))
# endregion mask

# %% 检查视角有没有串样本
# 导读：撤销 F5，确认已保存的张量与游戏互不影响。
board.undo()
print("撤回后棋盘", int(encode(board).sum()), "保存的快照", int(after.sum()))
