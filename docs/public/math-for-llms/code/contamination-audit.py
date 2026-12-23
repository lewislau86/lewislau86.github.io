# %% 找出只差空白的副本
# 导读：保留原始编号。改变规范化规则，观察哪些证据会被合并。
from hashlib import sha256

texts = ["北岸 末班 八点 开船 请 提前 到达", "北岸 末班  八点 开船 请 提前 到达",
         "北岸 末班 九点 开船 请 提前 到达", "北岸 末班 八点 开船 请 提前 到达 候船",
         "南岸 票价 五元"]
words = [t.casefold().split() for t in texts]
groups = {}
for i, doc in enumerate(words):
    key = sha256(" ".join(doc).encode()).hexdigest()
    groups.setdefault(key, []).append(i)
print("相同内容组", list(groups.values()))

# %% 逐个比对连续词对
# 导读：一处时刻变化会影响左右两个词对。注意集合不保留重复次数。
# region shingles
def shingles(doc, n=2):
    return {tuple(doc[j:j+n]) for j in range(len(doc)-n+1)}


def jaccard(a, b):
    return len(a & b)/len(a | b) if a | b else None


sets = [shingles(doc) for doc in words]
scores = [jaccard(sets[0], b) for b in sets]
print("相对首篇", [round(v, 4) for v in scores])
# endregion shingles

# %% 用固定顺序族构造 MinHash 签名
# 导读：每次给词对排一个新顺序，取排在最前面的词对。仅在候选上复算准确相似度。
# region minhash
def signature(items, count):
    if not items:
        raise ValueError("空词片集合需单独处理")
    result = []
    for seed in range(count):
        def rank(item):
            return sha256(f"{seed}:{item!r}".encode()).digest(), item

        result.append(min(items, key=rank))
    return result


bands, size = 16, 4
sigs = [signature(b, bands*size) for b in sets]
candidates = []
for i, sig in enumerate(sigs[1:], 1):
    same = sum(a == b for a, b in zip(sigs[0], sig))
    hit = any(sig[j:j+size] == sigs[0][j:j+size] for j in range(0, len(sig), size))
    if hit:
        candidates.append(i)
    print(f"文档 {i}  相同位置 {same}/{len(sig)}  候选 {hit}")
# endregion minhash

# %% 审计短题是否藏在长文档里
# 导读：对同一对集合，切换分母。比较整篇相似度和短题覆盖率。
prompt = shingles("北岸 末班 八点 开船".split())
coverage = [len(prompt & b)/len(prompt) for b in sets]
print(f"首篇与短题 Jaccard {jaccard(prompt,sets[0]):.2f}  题面覆盖 {coverage[0]:.2f}")
print("需复核的训练编号", [i for i, ratio in enumerate(coverage) if ratio == 1])

# %% 比较不同相似度下的理论召回概率
# 导读：这里假设签名位置独立。改变每带行数时同时修改带数，固定总签名长度。
frames = []
for s in (.2, .4, .6, .8, 1.0):
    band = s**size
    chance = 1-(1-band)**bands
    assert 0 <= chance <= 1
    print(f"相似度 {s:.1f}  至少命中一带 {chance:.4f}")
    frames.append(dict(cells=[["相似度", f"{s:.1f}"], ["每带行数", str(size)],
                              ["单带命中", f"{band:.2%}"], ["至少一带", f"{chance:.2%}"]],
                       caption=f"相似度为 {s:.1f} 时，{bands} 带都错过的理论概率为 {1-chance:.2%}。"))
