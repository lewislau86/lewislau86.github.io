# %% 准备输入与记录表
from collections import Counter
original = ["abab", "abab", "abac"]
words = [list(word) for word in original]
chart = "按频次逐轮合并相邻符号"
columns = ['轮次', '合并项', '命中次数', '总词元数']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 按频次逐轮合并相邻符号
# region model
def merge(word, pair):
    result = []
    i = 0
    while i < len(word):
        if tuple(word[i:i+2]) == pair:
            result.append("".join(pair))
            i += 2
        else:
            result.append(word[i])
            i += 1
    return result


for step in range(1, 4):
    counts = Counter(pair for w in words for pair in zip(w, w[1:]))
    pair = min(counts, key=lambda p: (-counts[p], p))
    before = sum(map(len, words))
    words = [merge(w, pair) for w in words]
    after = sum(map(len, words))
    record([step, "+".join(pair), before-after, after],
           "各词内部的切分为 " + " / ".join("·".join(w) for w in words))
# endregion model

# %% 用独立条件复核
assert ["".join(w) for w in words] == original
assert merge(list("aaa"), ("a","a")) == ["aa","a"]
print("末轮", words)
