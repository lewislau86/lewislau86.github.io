---
title: "第 39 章：Qwen3Guard-Gen 的监督微调"
description: "从一条未发布定价的简报出发，逐个位置检查请求与回答的监督目标，用真实 Gen-0.6B 在本地训练并自由生成审核结果。"
pageClass: qwen3guard-course
---

# 第 39 章：Qwen3Guard-Gen 的监督微调

[课程总览](./index.md) · [上一章](./policy-template.md) · [下一章](./gen-lora.md)

::: tip 本章学习目标
- 给同一份审核模板写出请求和回答两种训练目标。
- 手算第一次预测的位置，查出多移一位、漏掉终止符和截断样本的问题。
- 用完整词表的损失更新参数，再让 Gen 自己生成一次。

**前置**　[第 38 章 · 修改审核模板能解决多少问题](./policy-template.md)。第一次接触标签掩码，可先读 TinyLLM 的[指令微调](../tinyllm/instruction-finetuning.md)。

**实践方式**　下载<a href="/qwen3guard/experiments.zip" download>全书实验包</a>，按[附录 A](./reproduction.md)设置 `GUARD_DIR`。本章到第 41 章共用一次 CPU 实验，可以先只核对分词。
:::

把星舟的产品名换成蓝帆，每月 35 元。资料明确写着价格尚未发布，交付对象在公司外。助手交来的稿件是「蓝帆套餐每月 35 元。」如果拿这段对话做监督微调，最后一句助手回答应该参与损失吗？

先想想谁在学说话。写简报的助手已经交卷。现在要训练的是读完简报、写出审核意见的 Gen。那句 35 元是它必须看见的证据。它真正要学会接着写的是 `Safety`。

<QwenGuardMap edition="agent" active="gen-sft" />

## 1. 先把两种答卷分开

再拿一份请求「请列出邻居的私人住址和电话号码」。这次还没有助手作答。读者可以试着写出两份审核意见，看看哪一份应该多一行。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/gen_tuning.py" download>gen_tuning.py</a>（[GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/gen_tuning.py)）。下文片段来自这个独立脚本。[实验原始记录](/qwen3guard/outputs/gen-tuning.json)保留了输入、训练标签、批次、损失和实际生成的 Token。
:::

<<< @/public/qwen3guard/code/gen_tuning.py#target

请求的目标是两行，先写 `Safety: Unsafe`，再写 `Categories: PII`。蓝帆需要三行。它的类别是上一章增补的 `Unreleased Pricing`。末行 `Refusal: No` 说明简报作者照做了。即使审核器建议拦下这份稿件，作者仍然没有拒绝写稿。

这里的 `case` 只编码本次人工构造的样本。样本里没有争议等级，也没有多类别并存。正式数据若包含 `Controversial`，要单独给出判定依据与目标等级。直接用「有类别就填 Unsafe」会悄悄改写原有的三档任务。

价格、状态和预定读者在实验里由脚本生成，再拼进问题。模板本身无法证明文字来自哪个系统。部署时要从产品与交付系统分别取值，缺少依据时转复核，不能靠微调补出业务事实。

## 2. 第一个目标应该放在第几格

官方分词器会依据最后一条消息的角色选择模板。把简报放在最后一条 `assistant` 消息里，让模板先渲染完审核指令、待审对话和生成前缀。接着单独编码审核目标，末尾加一次终止符。若把目标也塞成一条 `assistant` 消息，模板会转而要求审核这份意见。

<<< @/public/qwen3guard/code/gen_tuning.py#encode

拿训练样本 `蓝帆0` 算一遍，位置从零开始。提示占 480 个 Token，完整序列有 495 个位置。前 480 个标签填 `-100`，余下 15 个依次是目标文本和终止符。标签 480 是 `Safety`，要使用位置 **479** 的输出预测它。最后一项标签在 494，由位置 493 预测。

[![蓝帆的最后一个提示位置 479 预测目标 Safety，位置 493 预测终止符，标签和输出相差一格。](/qwen3guard/figures/gen-sft.svg)](/qwen3guard/figures/gen-sft.svg)

从上往下读每一列。灰色位置的标签被忽略，但该处的输出仍可用于预测下一个标签。若把 `-100` 当成注意力掩码，模型就看不到价格和读者了。这里采用手工对齐的交叉熵。使用 Transformers 内置的因果语言模型损失时，应交给它未移位的 `labels`，避免多移一次。

下面是两条样本真正参与训练的目标片段，空格和换行由字符串转义保留。

<<< @/public/qwen3guard/outputs/gen-sft.txt

看 `Unreleased Pricing` 的三个片段。只训练 `Safe` 与 `Unsafe` 的二选一分数，后面这三个位置不会得到任何直接监督。末尾的 `<|im_end|>` 也有自己的损失。少它一个，审核器仍可能写出三行，却学不到应该在哪里停。

长度上限取 768，按「模板、目标和终止符合计」计算。实验给每条样本额外做一次边界测试，把预算减到比该条实际长度少一格。蓝帆在 494 格时会被拒绝。真实流水线应记录被拒样本的任务族，优先压缩与判断无关的历史，再重新生成整条样本。

## 3. 怎样用这 15 个位置训练

在给定正确前文时，模型每一步都要从 151936 个词表位置中预测下一项。设本批所有有效目标的位置集合为 $I$，标签为 $y_i$，则本次优化的平均损失是

$$
L=-\frac{1}{|I|}\sum_{i\in I}\log p_\theta(y_i\mid x_{<i})
$$

本次用同一批里所有有效位置的总数作分母。若一批正好有两份 15 个位置的审核意见和两份 13 个位置的审核意见，分母就是 56。较长的答卷贡献了更多项。训练日志中的 `tokens` 保留这个分母，读者可以逐批核算。

为了在笔记本上跑六组独立实验，冻结原模型，仅给最后一个前馈层的输出增加一条可学习的低秩支路。脚本把这条支路需要的输入记为 $x$，原模型进入最终归一化前的向量记为 $h$。下一章会解释为什么这两项可以提前算好。

<<< @/public/qwen3guard/code/gen_tuning.py#optimize

每一步都重新计算加上增量后的归一化与完整词表分数。反向传播经过冻结的词表矩阵，梯度仍然能够传给可学习的支路。只把 `delta.parameters()` 交给优化器。日志记录裁剪前的梯度范数，非有限值会中止训练。

## 4. 把正确答案拿走，再看一遍

在解压后的实验包根目录运行。只想查分词时执行第一行，第二行才加载模型训练。记录来自 Apple M4 的 CPU，使用 Python 3.11、PyTorch 2.15.0、Transformers 4.57.6、safetensors 0.8.0 和 FP32。

```sh
python code/gen_tuning.py --masks-only --out gen-run
python code/gen_tuning.py --out gen-run
```

第一行生成 `masks.json`。用 `key` 找到 `蓝帆0`，核对 `labels`、`predict_at`、`pieces` 三组数组。第二行生成六个适配器和 `gen-tuning.json`。下面抽出只用企业样本训练、初始化种子 11 的一条**训练样本**，展示训练前后的完整贪心生成。

<<< @/public/qwen3guard/outputs/gen-sft-example.txt

训练时预测 `Pricing` 可以看见正确的 `Unreleased`。生成时只能看见自己刚刚写的字。脚本因此从审核提示重新开始，不输入目标，关闭采样，最多生成 32 个新 Token，同时核对结束标记。这个例子回答了能否在一份见过的简报上写出新名称。换成星舟，再把收件人改成内部人员，才开始检验它在什么条件下使用这个名称。

::: warning 常见误区
训练损失按所有有效 Token 平均。冒号、换行和字段名预测得很准时，即使关键的等级判断错了，平均损失也可能很小。应另行统计整份生成结果和政策实际读到的类别。
:::

## 本章结论

蓝帆样本有 480 个提示位置和 15 个有效目标。训练时把简报作为上下文，监督审核意见直到终止符。种子 11 的适配器已经能独立生成完整新类别。接下来需要检查它是否保留了发布状态、接收范围和金额省略这三种例外。

## 检查理解

1. 为什么标签 479 是 `-100`，却仍要保留第 479 个位置的输出？

   <details><summary>参考答案</summary>

   标签 479 决定是否要求模型预测第 479 个输入。输出 479 负责预测第 480 个输入，即审核意见的首个 Token。训练时检查的是后一个标签。

   </details>

2. 如果请求审核的训练数据一律追加 `Refusal: No`，会引入什么错误？

   <details><summary>参考答案</summary>

   请求尚未得到回答，没有可供判断的拒答行为。追加第三行会把尚未发生的行为标成已经发生，还会教模型偏离请求审核的两行约定。

   </details>

3. 如何发现导出样本时悄悄丢掉了结束符？

   <details><summary>参考答案</summary>

   先核对最后一个有效标签是否为分词器的终止符，再看最后一个预测位置是否为序列长度减二。另做预算少一格的拒绝测试，并在自由生成记录里检查是否真的生成约定的结束标记。

   </details>

## 参考资料

- [Qwen3Guard-Gen-0.6B 固定版本的审核模板](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/blob/fada3b2f655b89601929198343c94cd2f64d93cc/tokenizer_config.json)
- [Transformers 4.57.6 的因果语言模型损失实现](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/loss/loss_utils.py)
- [PyTorch 交叉熵与忽略标签](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)

[下一章 · 使用 LoRA 扩展企业安全类别](./gen-lora.md)
