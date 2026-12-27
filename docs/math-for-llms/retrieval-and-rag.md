---
title: "15.12 · 检索与 RAG"
description: "从检索评分推到预算装入，分开测量候选召回、上下文证据覆盖和生成依据。"
pageClass: math-book
outline: 2
---

# 15.12 · 检索与 RAG

[全书目录](./index.md) · [上一节](./quantization-and-distillation.md) · [术语表](./glossary.md) · [下一节](./serving-tradeoffs.md)

::: tip 本章学习目标
从检索评分推到预算装入，分开测量候选召回、上下文证据覆盖和生成依据。

**前置：** [15.2 嵌入空间](./embedding-space.md) · [15.5 语言模型的概率基础](./language-model-probability.md)。

**实践方式：** [retrieval-and-rag.ipynb](/math-for-llms/notebooks/retrieval-and-rag)（打开实验室可逐格运行） · <a href="/math-for-llms/code/retrieval-and-rag.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="8" />

有人问“一张申请单要由谁批准，批准后多久生效？”段落 B 给出审批人，C 给出生效期限。检索器把 A、B、C、D 依次送来。前三个就已包含全部证据，为什么回答仍可能漏掉审批人？

## 1. 把检索与阅读拆成两个集合

记问题为 $q$，候选集为 $R_k$，最终放进提示的段落集合为 $C$。确定性检索增强生成（RAG）把问题和实际装入的上下文交给模型，生成分布为 $p_\theta(y\mid q,C)$。记完整证据集合为 $G$，本例把两条证据等权处理：

$$
\operatorname{Recall@}k=\frac{|R_k\cap G|}{|G|},\qquad
\operatorname{Coverage}=\frac{|C\cap G|}{|G|}.
$$

若装入阶段只能从候选里取原段落，覆盖率不会大于候选召回率。这里按证据编号计数，重复塞入同一个段落不会贡献第二次命中。

## 2. 从 100 个词元里挤出两条证据

假设问题、模板和输出预留都已扣除，还能放 100 个词元。四段长度依次为 60、50、40、30。按排名尝试整段装入，放不下就跳过。A 先占 60，B 长 50 放不下，C 恰好装满。

到 $k=3$ 时，候选召回率已达 100%，实际证据覆盖率只有 50%。即使再拿一个候选 D，也没有剩余位置。若把 B 和 C 提前，两段合计 90，就能同时放进问题所需的两条证据。

[![两排总长都代表 100 个词元。只把实际装入上下文的绿色证据计入覆盖率，检索到但装不下的 B 不计入第一排。](/math-for-llms/figures/retrieval-and-rag.svg)](/math-for-llms/figures/retrieval-and-rag.svg)

两排总长都代表 100 个词元。只把实际装入上下文的绿色证据计入覆盖率，检索到但装不下的 B 不计入第一排。

## 动手实验 · 检索深度与可放入的证据 {#lab}

保持候选次序和预算不变，只加深检索。最后用事先知道正确证据的顺序做对照，验证 100 个词元确实够用。

<MathSteps lesson="retrieval-and-rag" title="检索深度与可放入的证据">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/retrieval-and-rag.md)。</MathSteps>

<<< @/public/math-for-llms/code/retrieval-and-rag.py#model

下面是脚本的实际输出，前四列依次为候选数、召回率、已用词元、证据覆盖率。

```text
1  0%  60  0%
2  50%  60  0%
3  100%  100  50%
4  100%  100  50%
重排后 ['B', 'C'] 90
```

## 3. 谁决定 A 排在 B 前面

稀疏检索利用查询词与段落的匹配，BM25 会考虑逆文档频率、词频饱和和长度归一化。具体编号、设备名和版本号常值得单独验收。稠密检索把查询和段落映射为向量，用点积或余弦排序，能否找回同义表述取决于训练与表示。

训练双编码器时，可在一组候选上最小化正确证据的负对数概率。与问题同主题却给出旧版本答案的段落可作为难负例。若把同样有效的另一份说明误标为负例，模型会学到相反的方向。

近似最近邻索引还多一道误差。可以固定同一套向量，统计近似前 $k$ 项与精确前 $k$ 项的重叠比例。这个比例测索引是否忠实于打分函数，不能替代人工证据召回率。

## 4. 融合和重排怎样花预算

当两套检索分数尺度不同，可以用倒数排名融合。对段落 $d$，把它在各列表中的名次 $r_j(d)$ 换算成 $\sum_j 1/(c+r_j(d))$，缺席列表的贡献取零。之后用更昂贵的模型联合阅读问题和少量候选，再调整顺序。

若每段的价值估计为 $v_i$、成本为 $l_i$，最简单的选择模型是

$$
\max_{z_i\in\{0,1\}}\sum_i v_i z_i,\qquad
\sum_i l_i z_i\le B.
$$

真实证据之间可能互补，也可能高度重复。切得过短会把条件和结论拆开，重叠太多又会挤走别处的证据。实际应对拼接后的模板重新分词，计入分隔符、引用标记和标题。

## 5. 错误到底发生在哪一步

为同一批问题保留三份记录：原始候选和分数、最终提示中的段落编号、回答中每条结论的引文。若 B 没有进入候选，先查索引和查询。若 B 被挤掉，改重排和装入。若 B 与 C 都在却引用了错误版本，再检查生成和来源核对。还应加入材料不足的问题，评估模型是否知道何时保留判断。

::: warning 常见误区
末尾的重排使用已知答案作对照，不代表线上重排器可以自动找到这个次序。覆盖率只检查材料到位，未运行生成模型。
:::

## 本章结论

扩大候选池只能解决一部分漏检。把候选命中与实际装入分别记录，才能定位证据消失的位置。

## 检查理解

<details><summary>1 · 只取前两项，候选召回和覆盖分别是多少？</summary>

候选有 B，召回一半。但实际只装入 A，证据覆盖为零。

</details>

<details><summary>2 · 按原顺序，预算至少多少才能同时装入 A、B、C？</summary>

三段合计 150 个词元，不计模板之外的新开销。

</details>

<details><summary>3 · 只把 B 放入两次能替代 C 吗？</summary>

不能。期限只在 C 中，重复审批人信息不会增加证据覆盖。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/12-RAG-Math-and-Retrieval/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/12-RAG-Math-and-Retrieval/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/15-Math-for-LLMs/12-RAG-Math-and-Retrieval/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/retrieval-and-rag.md) · [打开静态图](/math-for-llms/figures/retrieval-and-rag.svg)。

[下一节 · 15.13 推理服务与系统权衡 →](./serving-tradeoffs.md)
