---
title: "误差分析与消融实验（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/error-analysis-and-ablations) · <a href="/math-for-llms/notebooks/error-analysis-and-ablations.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/error-analysis-and-ablations.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 误差分析与消融实验

[返回中文讲义](/math-for-llms/error-analysis-and-ablations) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用题号保留错误的交集

固定一百道合成题，前八十道单篇。R 表示重排，C 表示引用核验，集合内为答错题号。
:::

<p class="nb-label">In [1]</p>

```python
items = set(range(1, 101))
base = set(range(65, 81)) | set(range(97, 101))
fixed = set(range(65, 75)) | {97}
broken = {63, 64} | set(range(92, 97))
full = (base - fixed) | broken
print(f"修复 {len(base-full)}，回退 {len(full-base)}，持续错误 {len(full & base)}")
```

```text
修复 11，回退 7，持续错误 9
```

::: v-pre
## 2. 把发生频率和影响分开

为每个失败指定一个主要类别。类别与题型可以交叉，但同一维度内不重复计数。
:::

<p class="nb-label">In [2]</p>

```python
tags = {"检索遗漏": {63, 75, 76, 92, 93, 94, 98},
        "证据不符": {64, 77, 95, 96, 99, 100},
        "格式错误": {78, 79, 80}}
assert set.union(*tags.values()) == full and sum(map(len, tags.values())) == len(full)
for name, group, cost in [("单篇", set(range(1, 81)), 1), ("跨篇", set(range(81, 101)), 5)]:
    k = len(group & full)
    print(f"{name} {k}/{len(group)}，错误率 {k/len(group):.0%}，总损失 {cost*k}")
print("回退题中的检索遗漏", sorted(broken & tags["检索遗漏"]))
```

```text
单篇 8/80，错误率 10%，总损失 8
跨篇 8/20，错误率 40%，总损失 40
回退题中的检索遗漏 [63, 92, 93, 94]
```

::: v-pre
## 3. 四种配置共用题目、打分器和预算

先把表格补全，第一位表示重排，第二位表示核验。每种配置只给出确定的合成结果。
:::

<p class="nb-label">In [3]</p>

```python
errors = {(0, 0): base,
          (1, 0): (base - {65, 66}) | {63, 92, 93, 94},
          (0, 1): (base - {67, 68, 69}) | {64, 95},
          (1, 1): full}
points = {}
for key, bad in errors.items():
    assert bad <= items
    points[key] = 100 * (1 - len(bad)/len(items))
    print(f"R={key[0]} C={key[1]} 正确率 {points[key]:.0f}%")
```

```text
R=0 C=0 正确率 80%
R=1 C=0 正确率 78%
R=0 C=1 正确率 81%
R=1 C=1 正确率 84%
```

::: v-pre
## 4. 同一个开关的两个条件效应

先横向相减，再比较两个差。主效应采用另一开关等权的约定。
:::

<p class="nb-label">In [4]</p>

```python
r0, r1 = [points[1,c]-points[0,c] for c in (0, 1)]
c0, c1 = [points[r,1]-points[r,0] for r in (0, 1)]
print(f"重排效应 {r0:+.1f} / {r1:+.1f}，等权平均 {(r0+r1)/2:+.1f}")
print(f"核验效应 {c0:+.1f} / {c1:+.1f}，交互 {r1-r0:+.1f}（百分点）")
assert abs((r1-r0)-(c1-c0)) < 1e-9
```

```text
重排效应 -2.0 / +3.0，等权平均 +0.5
核验效应 +1.0 / +6.0，交互 +5.0（百分点）
```

::: v-pre
## 5. 旧病例全过，仍会出现新错误

补丁修复三个检索遗漏，却让原来答对的两道题失败。保留未受影响的对照题。
:::

<p class="nb-label">In [5]</p>

```python
suite = {92, 93, 94}
controls = {81, 82, 83, 84}
patched = (full - suite) | {81, 82}
print(f"专项残留 {sorted(suite & patched)}，对照回退 {sorted((patched-full) & controls)}")
print(f"补丁后总错误 {len(patched)}，新增错误 {len(patched-full)}")
frames = []
for (r, c), bad in errors.items():
    frames.append(dict(cells=[["重排 R", "开" if r else "关"], ["核验 C", "开" if c else "关"],
                              ["正确率", f"{points[r,c]:.0f}%"], ["较基线回退", str(len(bad-base))]],
                       caption=f"配置 {r}{c} 修复基线的 {len(base-bad)} 题，留下 {len(bad & base)} 道老错题。"))
```

```text
专项残留 []，对照回退 [81, 82]
补丁后总错误 15，新增错误 2
```

[返回《误差分析与消融实验》](/math-for-llms/error-analysis-and-ablations) · [全书目录](/math-for-llms/)
