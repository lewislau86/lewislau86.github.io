# %% 先检验字段，再决定能否入库
# 导读：每条数据依次是借阅单、业务发生时刻、服务可见时刻、剩余续借次数。时间单位为分钟。
# region contract
events = [("甲", 0, 0, 2), ("甲", 4, 9, 1), ("乙", 5, 5, 0),
          ("甲", 12, 13, 0), ("甲", 6, 15, 1)]


def valid(row):
    key, event, seen, left = row
    return (isinstance(key, str) and bool(key.strip())
            and all(type(v) is int for v in (event, seen, left))
            and 0 <= event <= seen and 0 <= left <= 2)


assert all(map(valid, events))
bad = [("甲", 3, 2, 1), ("", 3, 3, 1), ("甲", 3, 3, True), ("甲", 3, 3, 3)]
print("合格记录", len(events), "拒绝样例", sum(not valid(r) for r in bad))
# endregion contract

# %% 同一时点的两种历史查询
# 导读：先限实体与事件时刻，再决定是否要求当时可见。按事件时间优先，次按可见时间。
# region lookup
def lookup(key, t, strict=True, ttl=None):
    eligible = [r for r in events if r[0] == key and r[1] <= t
                and (not strict or r[2] <= t)]
    if not eligible:
        return None
    row = max(eligible, key=lambda r: (r[1], r[2]))
    return row[3] if ttl is None or t-row[1] <= ttl else None


for t in [5, 9, 12, 15]:
    print(f"第 {t} 分钟，只看发生 {lookup('甲',t,False)}，当时可见 {lookup('甲',t)}")
# endregion lookup

# %% 检查历史泄漏
# 导读：用每个整分钟的一次请求做对照。只数不同的时点，不把同一事件重复当作独立证据。
# region skew
rows = [(t, lookup("甲", t, False), lookup("甲", t)) for t in range(17)]
mismatch = [t for t, a, b in rows if a != b]
print("不一致时点", mismatch)
print(f"时点不一致率 {len(mismatch)/len(rows):.2%}")
# endregion skew

# %% 加一道新鲜度约束
# 导读：业务发生后保鲜六分钟，恰好六分钟仍有效。过期走查询分支。
# region ttl
for t in [6, 7, 9, 11, 13]:
    value = lookup("甲", t, ttl=6)
    print(f"第 {t} 分钟", "重新查询" if value is None else f"剩余 {value} 次")
assert lookup("乙", 5, ttl=6) == 0 and lookup("丙", 5, ttl=6) is None
# endregion ttl

# %% 按到达顺序物化，拒绝旧事件覆盖新状态
# 导读：重放每个时点。保留业务时间最大的记录，对照离线历史查询。
# region materialize
store = {}
for t, _, expected in rows:
    for key, event, seen, left in events:
        if seen == t and (key not in store or (event, seen) > store[key][:2]):
            store[key] = (event, seen, left)
    assert store["甲"][2] == expected
print(f"{len(rows)} 个时点回放一致，最终剩余 {store['甲'][2]} 次")
# endregion materialize
frames = []
for t, retrospective, online in rows:
    value = lookup("甲", t, ttl=6)
    frames.append(dict(cells=[["分钟", str(t)], ["事后回看", str(retrospective)],
                              ["当时可见", str(online)], ["检查时效后", "重查" if value is None else str(value)]],
                       caption=f"第 {t} 分钟，两种历史查询{'一致' if retrospective == online else '有分歧'}。时效按业务发生时刻计算。"))
