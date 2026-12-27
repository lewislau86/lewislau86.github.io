# %% 检查留出开局
# 导读：每个开局只包含四手。将其中一组替换为另一组的镜像，检查是否还能通过。
from statistics import mean
from tinyzero import Board
from tinyzero.arena import OPENINGS, canonical, check_split, arena
from tinyzero.network import initialize
from tinyzero.training import train

print("去重后开局", len({canonical(Board.from_record(s)) for s in OPENINGS}))

# %% 三个种子，交换先后手
# 导读：按新模型的视角统计胜、和、负。注意每个开局都要交换先后手。
# region tournament
scores = {"old": [], "rule": []}
logs, matches = {}, {}
for seed in (7, 17, 27):
    original = initialize(seed)
    trained, history = train(seed)
    check_split(history)
    logs[seed] = history
    for who in scores:
        games = matches[f"{seed}-{who}"] = []
        w, d, l = arena(trained, original, who, games)
        assert w + d + l == 2 * len(OPENINGS)
        rate = (w + d / 2) / (w + d + l)
        scores[who].append(rate)
        print(seed, who, w, d, l, "得分率 %.2f%%" % (100 * rate))
# endregion tournament

# %% 先按种子算，再做汇总
# 导读：和棋改算 0 分时，哪一组数会变？注意调整上一格的公式后再运行。
# region summary
for who, rates in scores.items():
    print(f"{who} 平均 {mean(rates):.2%} 范围 {min(rates):.2%}–{max(rates):.2%}")
# endregion summary

# %% 分开统计两个座位
# 导读：取种子 7 对初始模型的四对棋。先读每对的两局，再换算成得分率。
# region pairs
games = matches["7-old"]
pairs = []
for opening in OPENINGS:
    by_side = {g["side"]: g["score"] for g in games if g["opening"] == opening}
    pairs.append((by_side[1], by_side[-1]))
black, white = (mean(column) for column in zip(*pairs))
rate = (1 + (black + white) / 2) / 2
print("黑白配对", pairs)
print("执黑均分", black, "执白均分", white, "得分率 %.2f%%" % (100 * rate))
# endregion pairs
