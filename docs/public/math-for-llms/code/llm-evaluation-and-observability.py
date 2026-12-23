# %% 将一次续借问答拆成可计时的操作
# 导读：只使用合成编号、版本和相对毫秒。规则检索与借阅状态读取可以并行。
# region trace
spans = [("接入", 0, 8), ("检索", 8, 38), ("状态", 8, 58),
         ("生成", 58, 138), ("核验", 138, 150)]
wall = max(b for _, a, b in spans) - min(a for _, a, b in spans)
work = sum(b-a for _, a, b in spans)
print(f"请求历时 {wall} ms，子操作总计 {work} ms，重叠 {work-wall} ms")
# endregion trace

# %% 沿关键路径估算节省
# 导读：把两个并行分支分别加速二十毫秒，保持其他环节不变。
# region critical
def elapsed(retrieval, state):
    return 8 + max(retrieval, state) + 80 + 12


for r, s in [(30, 50), (10, 50), (30, 30)]:
    print(f"检索 {r}，状态 {s}，总历时 {elapsed(r,s)} ms")
assert elapsed(30, 50) == wall
# endregion critical

# %% 在交付前核查规则与回执
# 导读：证据里记录规则版本与天数。声称续借完成时，额外要求同一请求的成功回执。
# region guard
def action(case):
    if case["rule"] != "v2" or case["days"] != 3:
        return "重查规则"
    if case["claim"] and case["receipt"] != (case["id"], "成功"):
        return "转人工"
    return "放行"


ok = dict(id="Q7", rule="v2", days=3, claim=True, receipt=("Q7", "成功"))
cases = [ok, {**ok, "rule": "v1", "days": 7}, {**ok, "receipt": None},
         {**ok, "receipt": ("Q8", "成功")}, {**ok, "claim": False, "receipt": None}]
for i, case in enumerate(cases, 1):
    print(f"用例 {i}，{action(case)}")
# endregion guard

# %% 用独立标注的冻结样本衡量防护代价
# 导读：共一百条合成记录，风险档为零至四。各档给出人工判定的错误数和合格数。
# region tradeoff
bad, good = [1, 1, 2, 5, 7], [40, 25, 13, 5, 1]
rows = []
for threshold in range(6):
    missed = sum(bad[:threshold])
    blocked = sum(good[threshold:])
    passed = sum(good[:threshold]) + missed
    loss = 5*missed + blocked
    rows.append((threshold, missed, blocked, passed, loss))
    print(f"阈值 {threshold}，漏放 {missed:2}，误拦 {blocked:2}，放行 {passed:3}，损失 {loss:2}")
# endregion tradeoff

# %% 把事故变成回归用例，再核算成本
# 导读：固定预期动作并检查。单独估算一次生成的词元成本，价格是虚构的教学单位。
# region regression
expected = ["放行", "重查规则", "转人工", "转人工", "放行"]
assert [action(c) for c in cases] == expected
cost = (800*2+120*6)/1000
best = min(rows, key=lambda row: row[-1])
print(f"{len(cases)} 条回归全部通过，单次生成 {cost:.2f} 单位")
print(f"风险档实验最低损失阈值 {best[0]}，放行内错误率 {best[1]/best[3]:.2%}")
# endregion regression
frames = []
for t, missed, blocked, passed, loss in rows:
    frames.append(dict(cells=[["拦截阈值", str(t)], ["错误放行", str(missed)],
                              ["误拦合格", str(blocked)], ["总损失", str(loss)]],
                       caption=f"阈值 {t} 放行 {passed} 条，每次漏放计五分，每次误拦计一分。"))
