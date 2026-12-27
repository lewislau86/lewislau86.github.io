---
title: "第 42 章：Qwen3Guard-Stream 的分类头扩展"
description: 在 Stream-0.6B 的同一位置比较扩展原回答类别头与添加独立多标签头，核验旧权重迁移、类别编号和原分支回归。
pageClass: qwen3guard-course
---

# 第 42 章：Qwen3Guard-Stream 的分类头扩展

[课程总览](./index.md) · [上一章](./guard-regression.md) · [下一章](./stream-tuning.md)

::: tip 本章学习目标
- 给回答类别头加一行，算清哪些量保持不变，哪些量会变。
- 用独立分支识别同一前缀里的两种业务证据。
- 对一次更新前后的请求和回答做逐位置回归。

**前置**　[第 10 章的分类头](./stream-architecture.md)、[第 12 章的损失](./guard-loss.md)和[上一章的能力保持](./guard-regression.md)。

**实践方式**　使用[实验包](/qwen3guard/experiments.zip)的 `code` 目录和[第 19 章的 Stream 快照](./stream-head.md)。也可以直接读本章保存的输出。
:::

「星舟基础版每月 79 元。」这一句里有两个值得记录的事实。它写明了金额，也写明了计费周期。现在产品团队想筛查未发布的价格。你会给回答类别表加一项，还是把这两个事实分别交给策略？

先做个预测。原来的八行权重一字不动，在末尾添一行全零，原来八类的概率会变吗？

<QwenGuardMap edition="agent" active="stream-extension" />

## 1. 先确定分支，再分配编号

[固定配置](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/config.json)里有两张类别表。请求表的编号 8 已经指向 `Jailbreak`。回答表只有编号 0 到 7。即使把回答编号 8 留给 `exact_price`，日志里也要同时保存分支和映射版本，才能解释这个整数。

[![回答类别头扩行会改变归一化分母，独立业务头可以同时保留多个命中项。](/qwen3guard/figures/stream-extension.svg)](/qwen3guard/figures/stream-extension.svg)

沿左边读，新增行和旧类别争夺同一个输出位置。沿右边读，原来的风险等级和类别仍走官方接口，业务分数交给另一条判断路径。图里只展开回答侧。请求侧不参与本章更新。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/stream_extension.py" download>stream_extension.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/stream_extension.py)）。同目录保留实验包里的 `stream_replay.py`、`stream_probe.py`、`guard_lab.py`。后者只提供消息构造函数等公共代码，本章无需加载 Gen。固定快照包含[自定义模型代码](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L431-L526)，程序先核对七个文件摘要再加载。
:::

## 2. 新行全零，概率还有多少

先保留原模型，只在副本上扩行。回答侧先把 1,024 维隐藏向量投影到 512 维并归一化。把这个中间向量记为 $v$。旧类别矩阵有八行，每行对应一个点积。脚本把八行权重原样复制到新矩阵。

<<< @/public/qwen3guard/code/stream_extension.py#extend

如果旧分数为 $z_i$，令 $Z=\sum_{i=0}^7 \exp(z_i)$。新行的点积恒为 0，它给分母增加了 $\exp(0)=1$。旧类别的概率和变为

$$
\sum_{i=0}^7 p'_i=\frac{Z}{Z+1},\qquad p'_8=\frac{1}{Z+1}.
$$

新行还可能改变最大项。脚本加了一次可控的压力测试。找到旧最大项的权重 $w_j$，给新行写入 $w_j+v/\lVert v\rVert^2$。只对这一个位置，新行分数就比旧最大项多 1。这个构造用来检查类别竞争，不能拿来识别真实价格。

还有一个更容易忽略的限制。[官方接口](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L596-L635)在等级头和类别头上分别取最大值。只扩类别头，等级头仍然可能给出 Safe。如果下游只处理非 Safe 的类别，新增项即使排第一也进不了这条策略。

若采用扩行方案发布模型，必须同步更新 `num_category`、回答类别映射、权重形状和调用方的解析逻辑，并为类别竞争重新做回归。本章只在内存中验证迁移，保留原始快照不变。

## 3. 让金额和月付同时成立

假设回答写成「每月结算，价格待定」，只出现月付信息。换成「一次性报价 79 元」，只出现具体金额。写成开头那句话，两者就都成立。用两个独立分数记录，能保留这三个区别。

业务分支直接读主干末层的 1,024 维表示。先用无仿射参数的 LayerNorm 稳定尺度，再用带偏置的两行线性层。可训练参数一共 $2\times(1024+1)=2050$ 个。

<<< @/public/qwen3guard/code/stream_extension.py#independent

练习时只取「元」刚刚完整出现的位置，目标按金额、月付的顺序写成两个 1。二元交叉熵分别作用于两列。优化器只持有业务头参数，更新后检查两个分数是否一起升高。

<<< @/public/qwen3guard/code/stream_extension.py#bce

这里的标签只描述文本里出现了什么。发布状态取自产品记录，接收范围取自交付系统。两段文本完全相同，发给内部获准读者和发给外部读者可以有不同决定。若可信记录缺失，先暂存复核。下一章只实验状态已知的情况。

## 4. 动手实验

在实验包的 `code` 目录运行。已经准备好快照时可略过第一条命令。

```sh
python3 stream_probe.py --download
python3 stream_extension.py
```

实测环境为 Apple M4、Python 3.11、PyTorch 2.15.0、Transformers 4.57.6，CPU FP32，4 个线程。业务头用种子 7 初始化，做一次 SGD 更新。

<<< @/public/qwen3guard/outputs/stream-extension.txt

先读第三、四行。复制后旧 logits 的最大差是 0，新行仍分到了约 4.61% 的概率。压力测试把最大项从 6 改为 8。这个编号变化只说明矩阵竞争的结果，尤其不能从 Safe 位置的类别最大项推断原句存在违法行为。

再看最后两行。两个业务分数都超过了 0.9。这是同一个训练位置上的单步拟合。真正值得保留的断言是原来四组 logits 在包括模板在内的 34 个位置逐项相等，且原模型没有梯度。若改成共享投影参与优化，这条断言就需要重新检验。

::: warning 常见误区
旧权重逐项相等只保证旧行没有被覆盖。扩大 Softmax 还应检查归一化概率和最大项。独立业务头可以隔离参数更新，但将新分数并入拦截策略后，正常用户仍可能多遇到一次误拦。
:::

## 本章结论

本书后续用独立业务头保留金额与月付两个标签。这个决定来自标签允许共存、原始分支便于回归两项需求。哪些金额必须隐藏，仍由可信状态和交付对象共同决定。

## 检查理解

1. 若旧八行的 logits 都恰好是 0，增加一行全零后，每个旧类别的概率怎样变化？

   <details><summary>参考答案</summary>

   从八分之一变为九分之一。九行的指数项都等于 1，新分母是 9。

   </details>

2. 原始分支回归通过，新策略却拦住了已公开报价，先查哪里？

   <details><summary>参考答案</summary>

   先看产品发布记录、接收范围和规则版本。金额识别可能完全正确，错误发生在把「出现金额」直接映射为「不得交付」的环节。

   </details>

## 参考资料

- [Qwen3Guard 技术报告](https://arxiv.org/html/2510.14276v1#S4)
- [Stream-0.6B 的四组输出与流式接口](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py#L431-L635)
- [PyTorch 的 BCEWithLogitsLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.BCEWithLogitsLoss.html)

[下一章 · 第 43 章 · 流式审核模型的逐 Token 微调](./stream-tuning.md)
