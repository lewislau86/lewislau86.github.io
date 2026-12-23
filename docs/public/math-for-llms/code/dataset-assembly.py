# %% 把同一航线的版本放在同一侧
# 导读：编号指向原始文档族。更换分片顺序不应改变所在集合。
from hashlib import sha256


def split(family):
    slot = int(sha256(family.encode()).hexdigest(), 16) % 10
    return "测试" if slot == 0 else "验证" if slot == 1 else "训练"


families = ["A", "A", "B", "C", "H", "I"]
assert split(families[0]) == split(families[1])
print("按族划分", [split(f) for f in families])

# %% 按词元数反推文档数
# 导读：独立的训练池里每篇手册含 6 格，每条问答含 3 格，均含结束符。
# region budget
pools = {"手册": ["北岸八点开", "南岸九点开", "东岸十点开"], "问答": ["半票", "停航", "东岸", "西岸"]}
target = {"手册": 18, "问答": 9}
selected = []
for name, pool in pools.items():
    used = 0
    for text in pool:
        piece = [*text, "止"]
        if used + len(piece) <= target[name]:
            selected.append((name, piece))
            used += len(piece)
    print(name, "文档", sum(k == name for k, _ in selected), "词元", used)
# endregion budget

# %% 不跨块截断的顺序装箱
# 导读：改变文档次序，检查总词元数和填充是否一起变化。
# region pack
def pack(items, width):
    block = []
    for i, (_, doc) in enumerate(items):
        if len(doc) > width:
            raise ValueError("需要先制定长文切分策略")
        if len(block)+len(doc) > width:
            yield block
            block = []
        block.extend((i, token) for token in doc)
    if block:
        yield block


width = 9
blocks = list(pack(selected, width))
from itertools import zip_longest

groups = [[item for item in selected if item[0] == k] for k in pools]
balanced = [doc for pair in zip_longest(*groups) for doc in pair if doc is not None]
better = list(pack(balanced, width))
for plan in (blocks, better):
    counts = list(map(len, plan))
    print("块内词元", counts, f"利用率 {sum(counts)/(len(plan)*width):.2%}")
# endregion pack

# %% 用文档编号隔离注意力和跨界标签
# 导读：分别检查换文档后能看到哪些键，以及每一格能否作为上一格的训练目标。
block = better[0]
visible = [[j for j in range(i+1) if block[j][0] == doc] for i, (doc, _) in enumerate(block)]
targets = [int(i > 0 and block[i-1][0] == doc) for i, (doc, _) in enumerate(block)]
print("目标掩码", targets)
print("末格可见下标", visible[-1])

# %% 从组装结果复核清单
# 导读：滑到第二篇文档的开头，观察可见键数量是否从一重新开始。
import json

flat = [token for part in better for _, token in part]
assert flat == [token for _, doc in balanced for token in doc]
manifest = dict(version=1, tokenizer="char-v1", width=width, blocks=len(better),
                tokens=len(flat), digest=sha256(json.dumps(better).encode()).hexdigest())
print("块数", manifest["blocks"], "词元", manifest["tokens"], "复读一致")
frames = []
for i, (doc, word) in enumerate(block):
    frames.append(dict(cells=[["下标", str(i)], ["词元", word], ["可见键", str(len(visible[i]))],
                              ["作为目标", "是" if targets[i] else "否"]],
                       caption=f"下标 {i} 属于文档 {doc+1}，可见范围从 {visible[i][0]} 到 {i}。"))
