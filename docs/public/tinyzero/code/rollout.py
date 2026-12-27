# %% 手工指定第九手
# 导读：把白棋也交给随机玩家。猜一猜它会不会总在 F5 收官。
from random import Random
from tinyzero import Board, BLACK, WHITE, parse_move, format_move
from tinyzero.match import PUZZLE
from tinyzero.search import rollout

# region trial
def simulate(coord, seed):
    trial = Board.from_record(PUZZLE)
    trial.play(parse_move(coord))
    result = rollout(trial, Random(seed))
    return trial, result

game, result = simulate("D4", 42)
print("第十手", format_move(game.moves[9]), "总手数", len(game.moves))
print("黑方", BLACK * result, "白方", WHITE * result)
print("棋谱", game.record())
# endregion trial

# %% 用棋谱复核
# 导读：在终局前停一手，观察谁正准备落子。
# region replay
copy = Board.from_record(game.record())
last = copy.undo()
print("最后一手", format_move(last), "执子方", copy.turn)
copy.play(last)
print("连线", list(map(format_move, copy.winning_line)))
assert copy.result == result
# endregion replay

# %% 只给终局奖励
# 导读：固定从黑方看。把折扣改成 0，观察哪一手还看得到终局奖励。
# region returns
short = Board.from_record(PUZZLE + " D4 F5")
for gamma in (1.0, 0.9):
    g9 = short.result
    g8 = 0 + gamma * g9
    print("折扣", gamma, "第九手前", g8, "第十手前", g9)
assert short.result == -1
# endregion returns

# %% 同一套随机种子，两种开局
# 导读：改成 8 次再运行。这里测的是随机续弈，不能替代和规则玩家对赛。
# region trials
for coord in ("D4", "F5"):
    scores = [simulate(coord, i)[1] for i in range(64)]
    print(coord, "黑胜/和/负", [scores.count(v) for v in (1, 0, -1)],
          "均分", round(sum(scores) / len(scores), 3))
# endregion trials
