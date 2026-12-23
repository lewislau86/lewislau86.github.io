# %% 给两类合成文本附上人工复核标签
# 导读：标签 1 表示适合本次训练。分数是给定的示意输入，没有调用真实模型。
rows = [
    ("A", "北岸末班八点开船", .95, 1), ("A", "查票查票查票查票", .90, 0),
    ("A", "南岸码头检修中", .80, 1), ("A", "旧版时刻表已过期", .75, 0),
    ("B", "八点", .55, 1), ("B", "东岸停航", .65, 1),
    ("B", "儿童半票", .85, 1), ("B", "联系 test@example.org", .95, 0)]
print("候选", len(rows), "适用", sum(t for _, _, _, t in rows))

# %% 逐条标出重复与待复核内容
# 导读：用不重叠的双字块识别重复，使用虚构邮箱测试隔离路径。
# region rules
import re


def reason(text):
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text):
        return "待复核"
    blocks = [text[i:i+2] for i in range(0, len(text)-1, 2)]
    if len(blocks) >= 3 and len(set(blocks))/len(blocks) < 0.5:
        return "重复"
    if len(text.strip()) < 2:
        return "过短"
    return "通过"


flags = [reason(t) for _, t, _, _ in rows]
print("规则结果", flags)
# endregion rules

# %% 用人工标签核对四种结果
# 导读：门槛是大于等于。修改阈值时，保持相同的待审样本与固定规则。
# region metrics
def assess(threshold, domain=None):
    counts = [0]*4
    for (src, _, score, truth), flag in zip(rows, flags):
        if domain is None or src == domain:
            keep = flag == "通过" and score >= threshold
            counts[(0 if keep else 2) + (0 if truth else 1)] += 1
    return counts


cuts = [.5, .6, .7, .8, .9]
reports = [assess(t) for t in cuts]
for t, counts in zip(cuts, reports):
    print(f"门槛 {t:.1f}  真收、误收、误拒、真拒 {counts}")
# endregion metrics

# %% 检查分组召回率
# 导读：按来源分开计算，看看统一门槛主要挡住谁。
cut = .8
for src in ("A", "B"):
    tp, fp, fn, tn = assess(cut, src)
    recall = tp/(tp+fn) if tp+fn else None
    print(src, "保留", tp+fp, "适用", tp+fn, "召回", f"{recall:.1%}" if recall is not None else "未定义")

# %% 对误收和误拒分别收费
# 导读：把误收代价从 3 改成 1。不要把这组小样本的最佳阈值直接用于其他语料。
cost = 3
frames = []
for t, (tp, fp, fn, tn) in zip(cuts, reports):
    assert tp+fp+fn+tn == len(rows)
    loss = cost*fp + fn
    print(f"门槛 {t:.1f}  代价 {loss}")
    frames.append(dict(cells=[["门槛", f"{t:.1f}"], ["误收", str(fp)], ["误拒", str(fn)],
                              ["总代价", str(loss)]], caption=f"门槛 {t:.1f} 下，留下 {tp+fp} 条，其中 {tp} 条适用。"))
