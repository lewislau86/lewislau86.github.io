# %% 准备输入与记录表
# 甲、乙都能选 A 或 B。两人选同一项时记一次碰撞。
def best(other):
    return "B" if other == "A" else "A"
chart = "同步改选与轮流改选的五轮轨迹"
columns = ['轮次', '同步分工', '轮流分工', '累计碰撞']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同步改选与轮流改选的五轮轨迹
# region model
sync = turn = ("A","A")
collisions = [0,0]
for t in range(6):
    if t:
        a,b = sync
        sync = (best(b),best(a))
        a,b = turn
        turn = (best(b),b) if t%2 else (a,best(a))
    for j,state in enumerate((sync,turn)):
        collisions[j] += int(state[0] == state[1])
    record([t,"".join(sync),"".join(turn),f"{collisions[0]} / {collisions[1]}"],
           "累计次数包含初始轮。斜线左边是同步更新，右边是甲先行动的轮流更新。")
# endregion model

# %% 用独立条件复核
assert collisions == [6,1]
assert turn == ("B","A")
assert best(turn[1]) == turn[0] and best(turn[0]) == turn[1]
print("乙先改时的稳定分工", "A"+best("A"))
