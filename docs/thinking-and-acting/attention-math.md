---
title: "第 1.0 章：先导——注意力在算什么、怎样分给多张卡，以及 KV 缓存从何而来"
description: "专题一的先导数学：注意力要解决什么问题，多头注意力怎样用 view、transpose 和批量矩阵乘一次算完；注意力的四个下标里哪三个可以直接切开、哪一个要合并；再补上多卡并行需要的三件数学工具（softmax 的可合并性、分块矩阵乘法、all_to_all 即转置），并在本机用 4 个进程真跑张量并行、Ulysses 和 Ring Attention；最后用同一套下标解释推理的核心 KV 缓存：为什么只存 K、V，为什么能分页共享，解码为什么慢，多卡上怎样放。"
pageClass: tinyllm-course
---

# 第 1.0 章：先导——注意力在算什么、怎样分给多张卡，以及 KV 缓存从何而来

[全书总览](./index.md) · 下一章：[1.1 Transformer](./transformer.md)

::: tip 本章学习目标
这一章不精读论文，只准备后面九章都要用到的数学。读完后，你能说出注意力要解决的核心问题，并写出它的公式；能用一个 2 个 token、2 个头的例子手算多头注意力，说清 `view`、`transpose` 和批量矩阵乘各做了什么；能指出注意力分数的四个下标里，哪三个可以直接切开并行、哪一个被 softmax 绑在一起；还能用三件数学工具（softmax 的可合并性、分块矩阵乘法、all_to_all 即跨卡转置）解释张量并行、Ulysses 和 Ring Attention 为什么算得对、各要传多少数据；最后能用同一套下标说明推理的核心 KV 缓存：为什么只缓存 K、V，为什么因果掩码是它成立的前提，为什么可以分页和共享，解码为什么受显存带宽限制、加大 batch 也救不了，以及缓存在多卡上按头切和按序列切的区别。

**前置：** 知道矩阵乘法。注意力的逐行实现见 [TinyLLM 第 6 章](/tinyllm/self-attention)；数据并行、ZeRO 和前馈层的张量并行见 [TinyLLM 第 25 章 §7–8](/tinyllm/large-model-stability)，本章只补注意力特有的部分。

**实践方式：** 配套代码 <a href="/thinking-and-acting/code/attention-parallel.py" download>attention-parallel.py</a> 只需要 `torch`，几秒钟跑完。后半部分用 `torch.distributed` 的 gloo 后端在本机起 4 个进程，每个进程扮演一张卡，卡之间真的用 all_reduce、all_to_all 和点对点收发交换数据（走本机回环网络，不是 NVLink）。
:::

<ThinkingActingMap :active="0" label="本章：1.0 先导数学" />

专题一后面的九章，讲的都是同一个计算的各种算法：FlashAttention 换读写顺序，GQA 和 MLA 改缓存的形状，线性注意力改归一化，稀疏注意力只算一部分。读这些论文时，经常会遇到“这一步为什么可以切开算”“切开以后为什么结果还对”这类问题。答案几乎都落在同一处：**注意力公式里，哪些下标互不相干，哪一个被 softmax 绑在了一起。**

这一章先把这件事讲清楚，再看它怎样决定了一张卡内和多张卡之间的并行，最后换到推理时看：同样这几个下标，解释了推理优化的核心对象 KV 缓存。

## 1. 注意力要解决的核心问题

一个 token 的含义取决于上下文。“打”在“打电话”和“打篮球”里是两个意思；“它”指代什么，要看前面出现过什么。所以每个位置都需要一个**随上下文变化的**表示：从别的位置收集信息，而且收集哪些、收集多少，要由内容决定。

在 Transformer 之前，主流做法有两种（注意力当时只是循环网络的附件），第 1.1 章的表 1 比较过：

- **循环网络**一个位置接一个位置传递状态，信息从远处传过来要走很多步，而且没法并行。
- **卷积**并行很好，但每层只看固定宽度的邻居，权重也与内容无关。

注意力的回答像查字典。每个位置同时扮演三个角色：提出问题的 **query**、被查找的 **key**、被取走的 **value**。位置 $i$ 拿自己的 $q_i$ 和每个位置的 $k_j$ 比对，比对得越像，就从 $v_j$ 取得越多：

$$
o_i = \sum_j \underbrace{\frac{\exp(q_i\cdot k_j/\sqrt{d})}{\sum_{j'}\exp(q_i\cdot k_{j'}/\sqrt{d})}}_{\text{权重 } p_{ij}}\; v_j .
$$

这一个式子同时满足了三个要求：

- **按内容选择。** 权重由 $q_i\cdot k_j$ 决定，换一句话，权重就跟着变。
- **一步可达。** 任意两个位置之间只隔一次加权求和，不管相距多远。
- **完全并行。** 每个 $o_i$ 的计算互不依赖（下面第 3 节会看到，这是并行的根源）。

softmax 让每一行的权重都是正数、加起来等于 1，所以 $o_i$ 是 value 的加权平均。除以 $\sqrt{d}$ 是为了让点积的量级不随维度增长（第 1.1 章 §6 算过）。语言模型生成时位置 $i$ 只能看 $j \le i$，这就是因果掩码。

**多头**是同时做几次这样的查找。把 Q、K、V 的维度切成 $h$ 份，每份独立地算一次注意力，再把 $h$ 个结果拼起来，乘一个输出矩阵 $W_O$。不同的头可以关注不同的关系（一个看前一个字，一个看押韵的位置），总计算量和单头满宽差不多。

## 2. 用最小的例子手算一遍

1 条文本、2 个 token、2 个头、每个头 1 维。线性投影之后：

| | Q：头 0 | Q：头 1 | K：头 0 | K：头 1 | V：头 0 | V：头 1 |
| --- | --- | --- | --- | --- | --- | --- |
| token 0 | 1 | 2 | 1 | 3 | 5 | 7 |
| token 1 | 3 | 4 | 2 | 4 | 6 | 8 |

张量的形状是 `[batch, token, 头数 × 每头维度] = [1, 2, 2]`，数据按 token 排列：每个 token 的那一行里，先是头 0、再是头 1。

可是每个头要算的是 $S_h = Q_hK_h^\top$，需要的是“头 $h$ 的所有 token”。代码分两步把数据重新组织：

1. **`view(B, T, H, D)`**：把最后一维拆成“头 × 每头维度”，形状变成 `[1, 2, 2, 1]`。数据没动，只是告诉程序怎样解读。
2. **`transpose(1, 2)`**：交换 token 维和头维，形状变成 `[batch, head, token, D]`。现在沿着头维取一片，拿到的就是这个头的全部 token：$Q_0 = \begin{bmatrix}1\\3\end{bmatrix}$，$Q_1 = \begin{bmatrix}2\\4\end{bmatrix}$。

这两步都只创建视图，改变索引方式，不复制数据（`view` 要求步长兼容，刚从线性层出来的连续张量总满足）。然后一个 `@` 算出所有头：

$$
S_0 = \begin{bmatrix}1\\3\end{bmatrix}\begin{bmatrix}1 & 2\end{bmatrix} = \begin{bmatrix}1 & 2\\ 3 & 6\end{bmatrix},\qquad
S_1 = \begin{bmatrix}2\\4\end{bmatrix}\begin{bmatrix}3 & 4\end{bmatrix} = \begin{bmatrix}6 & 8\\ 12 & 16\end{bmatrix}.
$$

`[1, 2, 2, 1] @ [1, 2, 1, 2]` 得到 `[1, 2, 2, 2]`：PyTorch 的 `matmul` 把前面的维度当作批次，只在最后两维做矩阵乘法。**把“头”放到批次的位置上，一个 `@` 就表达了多个互相独立的矩阵乘法。**

下面把这个例子算完：除以 $\sqrt{D}=1$、加因果掩码、softmax、乘 V，最后把头合并回去（先转置回 `[batch, token, head, D]`，再把头和维度拼成一维）：

::: info 本章代码
下面的代码块都截取自 <a href="/thinking-and-acting/code/attention-parallel.py" download>attention-parallel.py</a>（[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/thinking-and-acting/code/attention-parallel.py)），单独复制一段可能缺少 `import` 或前面定义的变量。输出来自 torch 2.14.1+cpu，全部用 float64。
:::

<<< @/public/thinking-and-acting/code/attention-parallel.py#tiny

```text
原始分数（头 0、头 1）： [[1.0, 2.0], [3.0, 6.0]] [[6.0, 8.0], [12.0, 16.0]]
softmax 之后（头 0、头 1）： [[1.0, 0.0], [0.0474, 0.9526]] [[1.0, 0.0], [0.018, 0.982]]
每个 token 的输出（拼好两个头）： [[5.0, 7.0], [5.9526, 7.982]]
和 PyTorch 的 scaled_dot_product_attention 最大差 8.9e-16
```

可以逐个核对：token 0 只能看自己，权重是 $[1, 0]$，输出就是它自己的 value $[5, 7]$；token 1 在头 0 里的分数是 $[3, 6]$，softmax 得 $[0.0474, 0.9526]$，输出 $0.0474\times5 + 0.9526\times6 = 5.9526$。整个过程和 PyTorch 自带的 `scaled_dot_product_attention` 只差浮点舍入。

## 3. 四个下标：三个可以切开，一个要合并

把整个计算写成带下标的形式：

$$
S_{b,h,i,j} = \sum_{c} Q_{b,h,i,c}\,K_{b,h,j,c},\qquad
O_{b,h,i} = \sum_j \mathrm{softmax}_j\!\left(S_{b,h,i,\cdot}\right)_j \, V_{b,h,j}.
$$

（这里省略了缩放和掩码。）逐个下标问一句：如果沿着它切开，各算各的，结果还对吗？

![注意力分数有四个下标：样本 b、头 h、query 位置 i、key 位置 j。前三个互不依赖，切开后各算各的；key 位置 j 被 softmax 绑在一起，切开后要用可结合的合并操作合起来](/thinking-and-acting/figures/attention-math-axes.svg)

**怎么读这张图：** 每一栏是一个下标。前三栏切开以后，每一份只需要自己那部分的输入，算完直接拼起来；最后一栏不行，因为 softmax 的分母要对一整行求和。下面每一栏的“对应的技术”就是这本书后面要讲的东西。

<<< @/public/thinking-and-acting/code/attention-parallel.py#axes

```text
按 (batch, 头) 分开算 vs 一起算：最大差 6.7e-16
按 query 位置一行一行算 vs 一起算：最大差 5.6e-16
沿 key 切两半、各自 softmax 后取平均：最大差 2.6e-01（错）
```

- **$b$ 和 $h$**：样本之间、头之间什么都不共享。第 2 节的 `view` + `transpose` 正是把 $h$ 挪到和 $b$ 并列的批次位置上。
- **$i$**：每个 query 位置只需要读全部的 K、V，不需要别的 query。这一点常被忽略，但它是 FlashAttention-2 “沿序列并行”的根据（第 1.3 章），也是上下文并行里“Q 留在本卡”的根据。
- **$j$**：softmax 的分母 $\sum_{j'} \exp(S_{ij'})$ 要对一整行求和。沿 key 切两半、各自 softmax 再平均，误差 0.26，完全错了：两半的分母不一样，不能简单平均。

## 4. 数学工具一：softmax 可以分块合并

沿 key 切开以后怎样合起来？关键是把加权平均写成两个和的比：

$$
o_i = \frac{\sum_j e^{s_{ij}}\, v_j}{\sum_j e^{s_{ij}}} = \frac{N}{Z}.
$$

$N$ 和 $Z$ 都是普通的求和，而求和可以任意分组、任意顺序。所以只要每一块 key 交出自己的部分和 $(N, Z)$，把各块的 $N$ 相加、$Z$ 相加，最后相除，就是精确的结果。

实际计算时，$e^{s}$ 会溢出，所以每块还要记一个本块的最大值 $m$，存成 $(m,\ \ell = \sum e^{s-m},\ o = N/Z)$。两块合并时，把两边换算到共同的最大值 $m=\max(m_1,m_2)$ 下：

$$
(m_1,\ell_1,o_1)\oplus(m_2,\ell_2,o_2) = \Big(m,\ \ w_1 + w_2,\ \ \frac{w_1 o_1 + w_2 o_2}{w_1+w_2}\Big),\qquad w_k = \ell_k\, e^{m_k - m}.
$$

这个 $\oplus$ 只是“$N$ 相加、$Z$ 相加”换了一种数值稳定的写法，所以它**满足结合律和交换律**：块可以按任意顺序、在任意地方算，最后怎么合，数学上都一样（浮点下只差舍入，见下面三种顺序的误差）。

<<< @/public/thinking-and-acting/code/attention-parallel.py#merge

```text
从左到右逐块合并     与一次算完最大差 6.7e-16
两两配对、树状合并    与一次算完最大差 4.4e-16
打乱顺序合并       与一次算完最大差 6.7e-16
```

这个小小的代数性质，是后面好几章的共同基础：

| 在哪里切开 key | 怎样合并 | 章节 |
| --- | --- | --- |
| 一张卡内，按块从显存读进片上存储 | 读一块合一块（online softmax） | 第 1.2、1.3 章 FlashAttention |
| 一张卡内，解码时把很长的 KV 分给多个线程块 | 各块算完，再做一次归约 | Flash-Decoding（第 1.2 章 §7） |
| 多张卡，每张卡拿一段 K、V | 沿环传递，收到一块合一块 | 本章第 6 节 Ring Attention |
| 只挑一部分 key | 只合被挑中的块 | 第 1.8 章稀疏注意力 |

online softmax 不是 FlashAttention 发明的（第 1.2 章 §1 理过它的来历），但正是这个性质让“不看完整一行也能算对”成为可能。

## 5. 数学工具二：分块矩阵乘法与张量并行

模型大到一张卡放不下时，最常用的是**张量并行**（Megatron-LM，Shoeybi 等 2019）：把每一层的权重矩阵切开，分给几张卡。注意力层的切法，正好利用了“头之间互不依赖”。

$W_Q$、$W_K$、$W_V$ 的列对应各个头，按列切，每张卡拿 $H/P$ 个头；每张卡用完整的输入 $x$ 算出自己那几个头的 Q、K、V，做完整的注意力，**不需要和别的卡交换任何东西**。最后一步乘 $W_O$，用的是分块矩阵乘法：

$$
y = \big[\,o^{(0)}\ \ o^{(1)}\ \cdots\ o^{(P-1)}\,\big]
\begin{bmatrix} W_O^{(0)} \\ W_O^{(1)} \\ \vdots \\ W_O^{(P-1)} \end{bmatrix}
= \sum_{r=0}^{P-1} o^{(r)}\,W_O^{(r)} .
$$

$W_O$ 按行切，第 $r$ 张卡用自己的头输出 $o^{(r)}$ 乘自己那几行，得到输出的一个“加数”；所有卡做一次 **all-reduce**（求和后每张卡都拿到结果）就是完整的 $y$。整个注意力层前向只通信这一次。

<<< @/public/thinking-and-acting/code/attention-parallel.py#tensor-parallel

用 4 个进程真跑一遍（下面的启动代码对后面两种切法也适用）：

<<< @/public/thinking-and-acting/code/attention-parallel.py#launch

```text
4 张卡，8 个头，32 个 token：
张量并行（每卡 2 个头，all_reduce）    与一张卡算的最大差 1.6e-15
```

两个现代结构会让这件事变复杂，前几章都提到过：

- **GQA 的 KV 头比 query 头少。** Llama 3 70B 有 64 个 query 头、8 个 KV 头。8 张卡张量并行时，每张卡刚好拿 1 个 KV 头和 8 个 query 头；切到 16 张卡，KV 头不够分，每个 KV 头要在 2 张卡上各存一份。
- **MLA 只有一份潜在向量**（第 1.4 章）。所有头共用它，没法按头切开，每张卡都得存一份完整的；第 1.4 章 §5 引用的分析指出，4 路张量并行下每张卡上 MLA 和 GQA-8 的缓存差不多大。

张量并行切的是头，每张卡仍要处理全部 token：进入注意力前要收齐完整的 $L\times d$ 输入，每个头的 $L\times L$ 计算也都落在一张卡上。（Megatron 后来的“序列并行”把注意力以外的激活按序列切开，但注意力内部仍是按头切。）序列很长时这就成了瓶颈，要沿序列切：这就是下一节的两种做法。

## 6. 数学工具三：all_to_all 就是跨卡的转置

### Ulysses：先换成按头切

DeepSpeed-Ulysses（Jacobs 等，2023）的出发点是：沿序列切开以后，注意力需要每个 query 看到全部 key，这在序列维上做不到；可是在头维上，各头本来就互不依赖。那就**临时把切分方式从“按 token”换成“按头”**。

设每张卡原本拿 $L/P$ 个 token 的全部 $H$ 个头。把一个张量看成 $P\times P$ 的块矩阵：行是 token 段，列是头组。第 $r$ 张卡拿着第 $r$ 行。all_to_all 让第 $r$ 张卡把自己这一行的第 $c$ 块发给第 $c$ 张卡，同时从每张卡收到第 $r$ 列：做完以后，第 $r$ 张卡拿着第 $r$ 列，即**全部 token 的第 $r$ 组头**。这正是一次块矩阵的转置。

![4 张卡的三种切法：张量并行每张卡拿全部 token 的一组头，最后 all-reduce 求和；Ulysses 先按 token 段切，用一次 all_to_all 换成按头切，算完再换回来，相当于跨卡的转置；Ring Attention 中 Q 留在原卡，K、V 块沿环传递，每收到一块用合并操作合进结果](/thinking-and-acting/figures/attention-math-parallel.svg)

**怎么读这张图：** 每个 4×4 网格是同一个张量，行是 token 段，列是头组，方块里的数字是它放在哪张卡上。中间两个网格就是 Ulysses 的 all_to_all：数字从“按行”变成“按列”，和第 2 节里 `transpose(1, 2)` 交换 token 维与头维是同一件事，只是这一次被交换的是“哪一维分布在不同的卡上”。

换完以后，每张卡拿着全部 token 的几个头，可以直接做完整的注意力（包括因果掩码），不需要任何合并；算完再用一次 all_to_all 换回按 token 切的布局，交给后面的前馈层。

<<< @/public/thinking-and-acting/code/attention-parallel.py#ulysses

```text
Ulysses（两次 all_to_all）               与一张卡算的最大差 0.0e+00
```

差是精确的 0：每个头的计算和一张卡上完全一样，只是换了一张卡来做。它的限制也很直接：头数要能被卡数整除。GQA 下 KV 头更少，比如 8 个 KV 头最多切 8 张卡，再多就要把 KV 头复制几份。

### Ring Attention：Q 不动，K、V 转一圈

Ring Attention（Liu、Zaharia 与 Abbeel，2023）走另一条路：一直按序列切，用第 4 节的 $\oplus$ 解决“一个 query 要看全部 key”的问题。每张卡的 Q 留在本地，K、V 块沿一个环传递 $P-1$ 次；每收到一块，就算一个“半成品” $(m,\ell,o)$ 合进结果。传下一块的同时算这一块，通信可以藏在计算后面。

因果掩码按全局位置判断：一整块 key 都在 query 的未来，就直接跳过。

<<< @/public/thinking-and-acting/code/attention-parallel.py#ring

```text
Ring Attention（连续切）                与一张卡算的最大差 6.7e-16
Ring Attention（之字形切）              与一张卡算的最大差 8.9e-16
因果掩码下每张卡真正要算的分数个数：
  连续切：  卡0   36  卡1  100  卡2  164  卡3  228
  之字形切：卡0  132  卡1  132  卡2  132  卡3  132
```

![32 个 token 分给 4 张卡，连续切时 4 张卡要算的分数分别是 36、100、164、228，之字形切时每张卡都是 132](/thinking-and-acting/figures/attention-math-load.svg)

**怎么读这张图：** 结果都对，但工作量差得很远。连续切时，卡 0 拿最前面的 token，它们能看的 key 很少；卡 3 拿最后的 token，几乎要看全部 key。最忙的卡是最闲的 6 倍多，整体速度由最忙的那张决定。

解决办法是换一种分法：把序列切成 $2P$ 段，第 $r$ 张卡拿第 $r$ 段和第 $2P-1-r$ 段，一前一后互相补齐，工作量完全相同。这正是 Llama 3 报告里上下文并行的分法（§3.3.2）。Striped Attention（Brandon 等，2023）用的是另一种交错方式，目的相同。

Llama 3 的报告还提到一个取舍：他们没有用环形传递，而是**先 all-gather 全部 K、V，再算本卡 Q 的注意力**。理由有两条：这样更容易支持文档掩码之类的复杂掩码；而且有了 GQA，K、V 各只有 Q 的 1/8，收齐它们的开销相对 $O(S^2)$ 的注意力计算可以忽略。

## 7. 通信量的账

前面几节回答了“算得对不对”，最后一个问题是“划不划算”。三种基本通信的代价（每张卡发出的数据量，收到的也一样多；$P$ 张卡，all-reduce 与 all-gather 按环形算法）：

| 通信 | 做什么 | 每张卡发出 |
| --- | --- | --- |
| all-reduce | 各卡的张量求和，每张卡都拿到结果 | 约 $2\frac{P-1}{P}$ 倍张量大小 |
| all_to_all | 第 $r$ 张卡把第 $c$ 块发给第 $c$ 张卡 | 约 $\frac{P-1}{P}$ 倍本卡的数据 |
| 环形传递 / all-gather | 每张卡依次拿到别人的那一块 | 约 $(P-1)$ 倍一块的大小 |

按 Llama 3 70B 的形状（宽 8192，64 个 query 头、8 个 KV 头，每头 128 维），128K 上下文、8 张卡，算一层注意力前向的通信：

<<< @/public/thinking-and-acting/code/attention-parallel.py#comm

```text
张量并行（按头切）            每张卡约   3.50 GiB   输出 all-reduce 一次；卡再多，每张卡收发的量也几乎不减
Ulysses（序列 ↔ 头）      每张卡约   0.49 GiB   Q、K、V 换一次、输出换回一次；要求头数能被 P 整除（这里 KV 头 8 个，P 最多 8）
Ring（K、V 沿环转）        每张卡约   0.44 GiB   可以和计算重叠；每步要算的块足够大才藏得住
all-gather K、V（Llama 3） 每张卡约   0.44 GiB   先收齐全部 K、V 再算；GQA 让 K、V 各只有 Q 的 1/8
Ring 每一步：计算约 8.89 ms，传一块 K、V 约 0.15 ms（计算是通信的 60 倍，藏得住）
```

几点：

- **张量并行的通信量最大，而且不随卡数减少。** 它每层都要 all-reduce 整个 $L\times d$ 的输出，每张卡收发约 $2Ld$ 个数，卡再多也省不下来；沿序列切的做法，每张卡只收发自己那 $1/P$。所以张量并行通常限制在一台机器的几张卡内，长序列另用 Ulysses 或环形、all-gather 式的上下文并行。
- **沿序列切的几种做法，通信量在同一个量级。** 区别在别处：Ulysses 受头数限制；环形可以和计算重叠；all-gather 实现最简单、最容易支持复杂掩码。
- **能不能“藏住”通信，取决于每张卡分到的块有多大。** 每一步的计算量随 $(L/P)^2$ 增长，传一块 K、V 只随 $L/P$ 增长。块越大，计算越能盖住通信；这里每张卡 16K 个 token，计算是通信的约 60 倍。卡数加得太多、每块太小时，这个比例就会掉下来。

这里的估算只算了注意力这一层的前向（不算前馈层、不算反向），时间按 H100 BF16 峰值的 50% 和 NVLink 单向约 450GB/s 粗算，只用来比较量级。

## 8. KV 缓存：同样的下标，换到推理时看

前面几节讲的都是“一次算完一整段”，也就是训练和预填充。推理真正的大头是逐 token 生成，而生成时最贵的东西是 KV 缓存：一张卡能同时服务多少个请求、能支持多长的上下文、每个 token 要等多久，基本都由它决定。专题一后面一半的章节（1.4 到 1.9）都在和它打交道。这一节用同一套下标说明：**KV 缓存为什么存在、为什么只存 K 和 V、为什么可以分页和共享，以及它在多卡上怎样放。**

### 为什么只缓存 K、V，而且缓存是对的

第 3 节说，下标 $i$（query 位置）互不依赖：$o_i$ 只需要 $q_i$ 和 $j \le i$ 的全部 $k_j, v_j$。生成第 $t$ 个 token 时，只有一个新的 query $q_t$；它要的是之前所有位置的 K 和 V，从来不需要之前的 Q。所以缓存里只放 K、V：**Q 用一次就扔，K、V 要被后面每一个 token 反复读。**

这件事成立还有一个前提：**因果掩码**。有了它，位置 $i$ 只看 $j\le i$，后来的 token 不会改变前面位置的任何中间结果，前面算好的 K、V 永远有效。没有因果掩码（双向注意力，如 BERT 的编码器），每来一个新 token，前面所有位置的输出都要变，缓存就失效了：

<<< @/public/thinking-and-acting/code/attention-parallel.py#kv-why

```text
因果注意力：逐个生成、只缓存 K 和 V vs 整段一次算  最大差 4.4e-16
双向注意力：多来 1 个 token，前面 11 个位置的输出最多变了 0.71
把缓存里的 12 个 K、V 打乱顺序存放：输出最大差 1.1e-16
```

第一行说明，逐个生成、每步只把新 token 的 K、V 追加进缓存，和整段一次算完的结果一致：KV 缓存是精确的，不是近似。第二行是反例。

### 为什么缓存可以分页、共享、挑着读

第三行说明另一件事：把缓存里的 K、V 打乱顺序存放，结果不变。原因有两层：位置信息在写进缓存之前已经由 RoPE 转进了 K 里（第 1.5 章），而注意力对 $j$ 做的是求和，求和不在乎顺序。这个“对 $j$ 的顺序无关”，加上第 4 节“对 $j$ 可以分块合并”，就是推理系统里一整套 KV 管理技术的数学根据：

- **分页存储**（PagedAttention，[TinyLLM 第 33 章](/tinyllm/kv-memory)）：一条序列的 KV 不必放在连续的显存里，可以切成固定大小的块，用一张块表记录位置。
- **前缀共享**：因果掩码下，一个 token 的 K、V 只取决于它和它之前的 token；两个请求开头相同，开头那段的 KV 就完全相同，可以只存一份。
- **淘汰和挑选**：只要合并得对，哪些块参与计算可以自由决定。第 1.6 章的 StreamingLLM 只留开头和最近的块，第 1.8 章的稀疏注意力只挑最相关的块。

### 解码只剩一行：为什么慢

预填充时有 $T$ 个 query 一起算，读一遍 K、V 可以用 $T$ 次；生成时 $i$ 这一维只剩 1，每读一遍全部 KV，只做一次点积和一次加权求和。按 Llama 3 70B 算一笔账：

<<< @/public/thinking-and-acting/code/attention-parallel.py#kv-size

```text
Llama 3 70B 每个 token 的 KV：2 × 80 层 × 8 头 × 128 维 × 2 字节 = 320 KiB
  一条   8,192 token 的序列：  2.50 GiB；8 卡按头切每卡  0.31 GiB
  一条 131,072 token 的序列： 40.00 GiB；8 卡按头切每卡  5.00 GiB
  128K 上下文生成 1 个 token：注意力 344 GFLOPs，读 KV 40.0 GiB，每字节 8 次运算（H100 的拐点约 295）
  同样 128K 的预填充：注意力约 23 PFLOPs，KV 本身同样约 40.0 GiB，按 KV 的大小算每字节约 524,288 次运算
```

生成时每读 1 字节 KV 只做 8 次运算，正好是“每个 KV 头被几个 query 头共用”（64 ÷ 8）：这就是第 1.4 章的算术强度。离 H100 的拐点差了几十倍，GPU 大部分时间在等显存。预填充则完全相反，计算远多于读写。**同一个注意力公式，预填充受计算限制，生成受显存带宽限制**，推理系统把这两段分开调度、甚至放到不同的机器上（预填充与解码分离），根源就在这里。

还有一点容易忽略：**加大 batch 救不了注意力这一部分。** 批处理能提高线性层的算术强度，因为同一份权重被 batch 里的所有请求共用；可是每个请求有自己的 KV 缓存，batch 翻倍，要读的 KV 也翻倍。所以让解码变快，只能从缓存本身下手。把缓存大小写成下标的乘积，每个因子正好对应一类方法：

![KV 缓存的大小是 2 × 层数 × 序列长度 × KV 头数 × 每头维度 × 字节数，每个因子对应一类推理优化：混合架构减少存 KV 的层，窗口、稀疏、压缩和线性状态处理序列长度，GQA、MQA 减少 KV 头，MLA 压缩每头维度，量化减少字节数](/thinking-and-acting/figures/attention-math-kv.svg)

**怎么读这张图：** 上面一行是公式里的因子，下面是把这个因子变小的方法和对应章节。这张图基本就是专题一后半部分的目录。

### KV 缓存在多卡上怎样放

推理时一张卡放不下缓存，也要切。可切的方向，仍然是第 3 节的那几个下标：

- **按头切**（张量并行）：每张卡存几个 KV 头的全部 token，这几个头的注意力在本卡算完，最后照第 5 节的方式 all-reduce。缓存跟着头走，卡之间不用交换 KV。限制也一样：KV 头比卡少时要复制；MLA 只有一份潜在向量，没法按头切，张量并行切得越多，重复存的缓存越多。DeepSeek-V3 的解码部署里，注意力只用 4 路张量并行，外面再套 80 路数据并行（V3 报告 §3.4.2），注意力部分主要靠把不同请求分到不同的卡上来扩展。
- **按序列切**：每张卡存所有头的一段 token。新 query 广播给每张卡，各算一个 $(m,\ell,o)$ 半成品，收齐后用第 4 节的 $\oplus$ 合并，就是 Flash-Decoding 的跨卡版本。卡之间传的只是每个头 $2+d$ 个数，和缓存有多长无关。
- **按样本切**（数据并行）：不同请求放在不同的卡上，各存各的缓存。

<<< @/public/thinking-and-acting/code/attention-parallel.py#kv-shard

```text
解码 1 个新 token，KV 缓存按头切   与一张卡算的最大差 0.0e+00（每卡存 2048 个数）
解码 1 个新 token，KV 缓存按序列切 与一张卡算的最大差 6.7e-16（每卡存 2048 个数，合并只传 m、ℓ、o）
```

两种切法每张卡存的一样多，结果都和一张卡一致。区别在通信和限制：按头切要 all-reduce 输出，受 KV 头数限制；按序列切只传很小的半成品，不受头数限制，但每张卡都要收到 query。上下文越长、KV 头越少，按序列切越有吸引力。

## 9. 一张对照表

| 切哪个下标 | 依据的数学 | 一张卡内 | 多张卡之间 | 推理时的 KV 缓存 |
| --- | --- | --- | --- | --- |
| $b$（样本） | 样本互不依赖 | 批次维 | 数据并行（TinyLLM 第 25 章） | 每个请求一份缓存；加大 batch 不能摊薄 KV 读取 |
| $h$（头） | 头互不依赖；分块矩阵乘法 | `view` + `transpose` + 批量矩阵乘；内核按头分配线程块 | 张量并行（all-reduce）；Ulysses（all_to_all 即转置） | 按 KV 头切缓存；GQA、MQA、MLA 减少要存的头（1.4） |
| $i$（query） | 每行只读 K、V | FlashAttention-2 按 Q 块并行 | 上下文并行中 Q 留在本卡 | 只缓存 K、V 不缓存 Q；因果掩码保证缓存有效；解码时只剩一行 |
| $j$（key） | softmax 可分块合并（$\oplus$ 可结合）；求和与顺序无关 | FlashAttention 的 online softmax；Flash-Decoding | Ring Attention（跨卡 $\oplus$）；all-gather 式则把 $j$ 收回本卡，由本地内核合并 | 分页、前缀共享、窗口与稀疏挑选（1.6、1.8）；按序列切缓存 |

第 2 节那个小例子里的 `view` 和 `transpose`，在这张表里只占了一格。今天的注意力并行，是把这四个下标的独立性和可合并性，按硬件的层级（线程块、GPU、机器）分别用上。

## 10. 和这本书的关系

第 1.1 章说，训练是并行的，生成是串行的。这一章把“并行”这半句拆开了：注意力在 $b$、$h$、$i$ 三个方向上天然可并行，在 $j$ 方向上靠一个可结合的合并操作也能并行。这四个方向上的计算都不需要按先后顺序进行；真正串行的，是生成时一个 token 接一个 token 地往前走。后面几章里，FlashAttention 和多卡切分都在加速并行的那部分；串行的每一步都要把整个 KV 缓存读一遍，所以 KV 缓存瘦身（1.4）、窗口与汇聚（1.6）、线性注意力（1.7）、稀疏注意力（1.8）和混合架构（1.9）都在想办法让这一步更便宜。

::: warning 常见误区
- **“注意力的并行就是多头并行。”** 头只是四个可并行方向中的一个；FlashAttention-2 沿 query 并行，Flash-Decoding 和 Ring Attention 沿 key 并行。
- **“沿 key 切开以后，各算各的 softmax 再平均就行。”** 各块的分母不同，直接平均是错的（本章误差 0.26）；必须带上每块的最大值和指数和，用 $\oplus$ 合并。
- **“`transpose` 会把数据复制一遍。”** `transpose` 永远只创建视图、改变步长；`view` 要求步长兼容（连续张量总满足）。后续算子需要连续内存时才会复制。
- **“多卡注意力需要全新的数学。”** 张量并行只用到分块矩阵乘法，Ulysses 是跨卡的转置，Ring Attention 用的是单卡 FlashAttention 同一个合并公式；新的只是通信的安排。
- **“KV 缓存是一种近似。”** 它是精确的：因果掩码下逐个生成、只缓存 K 和 V，与整段一次算完只差浮点舍入。
- **“解码慢，加大 batch 就好了。”** batch 只能摊薄权重的读取；每个请求的 KV 缓存各读各的，注意力部分的算术强度不随 batch 提高。
- **“沿序列切开，每张卡的工作量自然相同。”** 因果掩码下靠后的 token 要看的 key 更多；连续切时最忙的卡是最闲的 6 倍多，要用之字形分法平衡。
:::

## 本章结论

注意力解决的是“每个位置怎样按内容从别的位置收集信息”：query 与 key 比对得到权重，再对 value 加权平均。多头注意力同时做几次这样的查找；代码用 `view` 拆出头维，用 `transpose` 把头挪到批次的位置，一次批量矩阵乘算完所有头，和逐头单独计算完全一致。

注意力分数 $S_{b,h,i,j}$ 的四个下标里，样本、头、query 位置互不依赖，切开以后各算各的；key 位置被 softmax 绑在一起，但加权平均可以写成两个和的比，所以切开以后用一个可结合、可交换的 $\oplus$ 就能精确合并。这四个性质，分别是数据并行、张量并行与 Ulysses、FlashAttention-2 的序列并行，以及 FlashAttention、Flash-Decoding 和 Ring Attention 的数学基础。

多卡上需要补的数学只有三件：softmax 的可合并性（Ring Attention）、分块矩阵乘法（张量并行的 all-reduce），以及“all_to_all 就是块矩阵的转置”（Ulysses）；再加一笔通信量的账。在本机用 4 个进程真跑，三种切法都和单卡结果一致到 $10^{-15}$；因果掩码下要用之字形分法平衡负载；长序列时张量并行的通信最贵，沿序列切的几种做法量级相同，各有取舍。

推理时，同样的下标解释了 KV 缓存：query 位置互不依赖，加上因果掩码，使得只缓存 K、V 就能精确地逐个生成；对 key 求和与顺序无关、又能分块合并，使得缓存可以分页、共享、淘汰和挑着读。生成时每步只有一个 query，每读 1 字节 KV 只做“每个 KV 头被几个 query 头共用”那么多次运算，受显存带宽限制，加大 batch 也摊不薄；所以推理优化只能沿着缓存大小的各个因子下手（层数、序列长度、KV 头数、每头维度、字节数），这正是专题一后半部分各章的分工。缓存在多卡上可以按头切（随张量并行，受 KV 头数限制）或按序列切（只传很小的半成品，用 $\oplus$ 合并）。

## 检查理解

1. 在第 2 节的例子里，如果不做 `transpose`，直接对 `view` 之后形状为 `[1, 2, 2, 1]` 的张量做 `Q @ K.transpose(-2, -1)`，算出来的是什么？为什么不对？

   <details><summary>参考答案</summary>

   `view` 之后的维度含义是 `[batch, token, head, D]`，`matmul` 把前两维 `[batch, token]` 当作批次，在最后两维 `[head, D]` 上做矩阵乘法。算出来的是“同一个 token 内部，不同头之间的点积”，比如 token 1 的 $[3, 4]$ 与它自己的 K $[2, 4]$ 两两相乘，得到 $[[6, 12], [8, 16]]$。注意力要的是“同一个头内部，不同 token 之间的点积”，所以必须先把头挪到批次位置、让 token 落在倒数第二维。

   </details>

2. 为什么沿 query 位置 $i$ 切开可以直接拼起来，沿 key 位置 $j$ 切开却不行？

   <details><summary>参考答案</summary>

   每个 $o_i$ 只依赖 $q_i$ 和全部的 K、V，不同的 $i$ 之间不共享任何中间量，所以按 $i$ 切开各算各的，结果直接拼起来就对。softmax 的分母 $\sum_{j'}\exp(S_{ij'})$ 要对一整行的 $j$ 求和，沿 $j$ 切开以后每一块只知道自己那部分的和；各块单独做 softmax 会用错分母，直接平均是错的，必须带上每块的最大值和指数和再合并。

   </details>

3. 证明（或者说明）$\oplus$ 满足结合律。它为什么对 Ring Attention 很重要？

   <details><summary>参考答案</summary>

   每块的 $(m,\ell,o)$ 等价于两个部分和 $Z = \ell e^{m} = \sum e^{s}$、$N = Z\cdot o = \sum e^{s}v$。$\oplus$ 换算到共同的最大值后，做的就是 $Z_1+Z_2$、$N_1+N_2$，最后 $o = N/Z$。加法满足结合律和交换律，所以 $\oplus$ 也满足。Ring Attention 中每张卡收到 K、V 块的顺序各不相同（第 $r$ 张卡依次收到第 $r, r-1, \dots$ 张卡的块），只有合并与顺序无关，各卡的结果才都等于完整的注意力。

   </details>

4. 张量并行的注意力层为什么前向只需要一次 all-reduce？如果模型用 GQA，8 个 KV 头、16 张卡，会出现什么情况？

   <details><summary>参考答案</summary>

   $W_Q$、$W_K$、$W_V$ 按列切，每张卡拿几个完整的头，头之间互不依赖，注意力本身不需要通信；$W_O$ 按行切，由分块矩阵乘法 $y = \sum_r o^{(r)}W_O^{(r)}$，每张卡得到一个加数，一次 all-reduce 求和即可。GQA 下 8 个 KV 头分不到 16 张卡上，每个 KV 头要在 2 张卡上各存一份（这两张卡上的 query 头共用它），KV 的显存和计算都有一半是重复的。

   </details>

5. Ulysses 的 all_to_all 和第 2 节例子里的 `transpose(1, 2)` 有什么相同、有什么不同？

   <details><summary>参考答案</summary>

   相同之处在于都是交换 token 维和头维的角色：`transpose(1, 2)` 让一个张量从“按 token 排”变成“按头排”，好让头成为批次维；Ulysses 的 all_to_all 把一个 $P\times P$ 的块矩阵转置，让每张卡从“拿一段 token 的全部头”变成“拿全部 token 的一组头”。不同之处在于，`transpose` 只改变一张卡内的索引方式、不搬数据；all_to_all 交换的是“哪一维分布在不同卡上”，要真的在卡之间收发约 $\frac{P-1}{P}$ 倍的数据。

   </details>

6. 为什么推理时只缓存 K、V，不缓存 Q？如果换成没有因果掩码的双向注意力，KV 缓存还成立吗？

   <details><summary>参考答案</summary>

   生成第 $t$ 个 token 时只有一个新 query $q_t$，它要读的是之前所有位置的 K、V；之前的 Q 只在算各自那一行时用过一次，以后不会再用。因果掩码保证位置 $i$ 只看 $j\le i$，后来的 token 不会改变前面位置的任何结果，所以缓存的 K、V 永远有效。双向注意力里每个位置都能看见后面的 token，新来一个 token，前面所有位置的输出都会变（本章实验里最多变了 0.71），缓存就失效了。

   </details>

7. 生成时把 batch 从 8 加到 64，线性层的效率明显提高，注意力部分却几乎不变。为什么？想让注意力部分变快，可以从哪些地方下手？

   <details><summary>参考答案</summary>

   线性层的权重被 batch 里的所有请求共用，batch 越大，每读一次权重做的运算越多。注意力读的是 KV 缓存，每个请求各有一份，batch 翻倍，要读的 KV 也翻倍，每字节的运算次数不变（约等于每个 KV 头被几个 query 头共用，Llama 3 70B 是 8）。所以只能让缓存变小：减少存 KV 的层（混合架构）、减少要读的 token（窗口、稀疏、压缩、线性状态）、减少 KV 头（GQA、MQA）、压缩每头维度（MLA）、降低精度（量化）。

   </details>

## 参考资料

- Vaswani 等，[Attention Is All You Need](https://arxiv.org/abs/1706.03762)，2017——见[第 1.1 章](./transformer.md)。
- Milakov 与 Gimelshein，[Online normalizer calculation for softmax](https://arxiv.org/abs/1805.02867)，2018——单遍计算 softmax 的最大值与归一化因子。
- Shoeybi 等，[Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism](https://arxiv.org/abs/1909.08053)，2019——注意力与前馈层的张量并行切法。
- Kwon 等，[Efficient Memory Management for Large Language Model Serving with PagedAttention](https://arxiv.org/abs/2309.06180)，SOSP 2023——KV 缓存分页。
- DeepSeek-AI，[DeepSeek-V3 Technical Report](https://arxiv.org/abs/2412.19437)，2024——§3.4.2 解码时注意力的并行方式。
- Korthikanti 等，[Reducing Activation Recomputation in Large Transformer Models](https://arxiv.org/abs/2205.05198)，2022——Megatron 的序列并行。
- Jacobs 等，[DeepSpeed Ulysses: System Optimizations for Enabling Training of Extreme Long Sequence Transformer Models](https://arxiv.org/abs/2309.14509)，2023。
- Liu、Zaharia 与 Abbeel，[Ring Attention with Blockwise Transformers for Near-Infinite Context](https://arxiv.org/abs/2310.01889)，2023；Brandon 等，[Striped Attention: Faster Ring Attention for Causal Transformers](https://arxiv.org/abs/2311.09431)，2023。
- Llama Team，[The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783)，2024——§3.3.2 上下文并行（之字形分段、all-gather K 与 V）。
- PyTorch 文档：[torch.matmul](https://docs.pytorch.org/docs/stable/generated/torch.matmul.html)（批量矩阵乘法的广播规则）、[Tensor Views](https://docs.pytorch.org/docs/main/tensor_view.html)、[torch.distributed](https://docs.pytorch.org/docs/stable/distributed.html)。
- TinyLLM [第 6 章：自注意力](/tinyllm/self-attention)、[第 25 章：大规模训练稳定性](/tinyllm/large-model-stability)（数据并行、ZeRO、前馈层的张量并行）、[第 28 章：推理效率](/tinyllm/inference-efficiency)（prefill 与 decode、KV 缓存）、[第 33 章：KV 显存管理](/tinyllm/kv-memory)（分页与前缀缓存）。
- 本章代码：<a href="/thinking-and-acting/code/attention-parallel.py" download>attention-parallel.py</a>；数据 `scripts/data/thinking-acting/attention-parallel.json`，配图脚本 `scripts/generate-thinking-acting-figures.py --only math`。

[返回全书总览](./index.md) · 下一章：[1.1 Transformer——重读 Attention Is All You Need](./transformer.md)
