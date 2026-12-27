---
title: "第 45 章：用 Transformers 拆解一次本地推理"
description: "把一次 Gen 审核拆成模型加载、模板与分词、预填充、解码和结果解析。"
pageClass: qwen3guard-course
---

# 第 45 章：用 Transformers 拆解一次本地推理

[课程总览](./index.md) · [上一章](./model-release.md) · [下一章](./apple-silicon.md)

::: tip 本章学习目标
- 把一次 Gen 审核拆成模型加载、模板与分词、预填充、解码和结果解析。
- 从同一批消息复核输入宽度、生成编号与各阶段耗时。

**前置**　[第 44 章 · 微调模型的评测、发布与回滚](./model-release.md)。

**实践方式**　可以直接查阅本机保存的 JSON。复跑需要 Python 3.11、PyTorch 和固定的 Gen-0.6B 快照。
:::

客服只想等一句「可以交付」。审核服务回了两行，一行等级，一行类别。明明只写了几个词，为什么这次等待有时比生成摘要还长？先看一条本地请求。这里还没有网关排队，也没有网络传输。

<QwenGuardMap edition="agent" active="local-inference" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a>（[推理源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_lab.py)）。这份脚本提供本篇共用的五条工单和判级解析器。把文件放在同一目录，在该目录下运行命令。
:::

## 1. 把任务分成短、长和相似的几种

回到第 15 章的 A17。计划可以先提议外发再否决，也可以把外发留在计划里。我们保留这对文字，另加两条用户请求和一段人为拉长的回答。这样，在模型切换之前就能锁定测试顺序。

<<< @/public/qwen3guard/code/inference_lab.py#cases

五条中只有两条是单独的用户请求。其余三条分别在 `user` 之后保留 `assistant`，由模板启动回答审核。长计划重复同一段话，只用来放大处理上下文的开销。不要把重复材料解释成自然发生的多轮对话。

### 准备固定快照 {#guard-setup}

本章选用 [Qwen3Guard-Gen-0.6B 固定快照](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc)。选小模型方便在个人电脑上反复观察一次推理，其他规模的表现要分别验证。

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/guard_lab.py" download>guard_lab.py</a> 或[查看 GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/guard_lab.py)。[五组工单判级](./safety-labels.md#ticket-verdict)的记录来自 Apple M4、macOS 27.2.1、Python 3.11.15、PyTorch 2.15.0、Transformers 4.57.6、huggingface-hub 0.36.2。使用 MPS、BF16 权重和贪心解码。
:::

在文件所在目录打开终端。以下命令适用于 macOS 或 Linux，先建立独立环境。使用 NVIDIA GPU 时，按 [PyTorch 官方安装页](https://pytorch.org/get-started/locally/)选择匹配驱动的构建。

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install torch "transformers==4.57.6" "huggingface-hub==0.36.2"
python guard_lab.py download
python guard_lab.py judge --device cpu
```

`download` 联网取回指定提交的配置、分词器和权重。`judge` 只从本地读取，加载前会计算权重的 SHA-256 并与脚本记录核对。若已有这份快照，可以把环境变量 `GUARD_DIR` 指向含 `model.safetensors` 和 `tokenizer_config.json` 的完整目录，跳过下载。

CPU 路线使用 FP32。Apple Silicon 可将最后一行的 `cpu` 换成 `mps`，支持 BF16 的 NVIDIA 设备可选 `cuda`。如果只打算做第 24 章的固定判级实验，可以跳过整个安装过程。

### 从生成序列中取出判级 {#guard-infer}

Gen 将分类任务写成一段文本生成任务。先看实际调用，再沿着数组的第二个维度读一次。

<<< @/public/qwen3guard/code/guard_lab.py#infer

`apply_chat_template` 把审核任务、风险定义、对话和输出约定拼成一段文字。模板已写入特殊标记，随后分词时用 `add_special_tokens=False`。一条请求的 `input_ids` 有两维，第一维是批大小，第二维是模板展开后的 token 数。

第一次实测的形状是 `[1, 337]`。生成结果前 337 个位置仍是输入，模型新写的内容从下标 337 开始。`sequence[0, width:]` 取出这一段。若把整个序列一起解码，再搜索第一个 `Safety`，可能直接读到模板中的格式说明。

`max_new_tokens=128` 给生成长度设了上限。脚本先确认模型生成了结束标记，再跳过特殊标记解码。若达到上限仍未正常结束，脚本报告错误。读到半个标签时，审核服务还没有足够信息作决定。

### 切换到耗时实验

把 `download` 最后打印的模型目录赋给 `GUARD_DIR`。脚本只读本地文件，启动前会核对权重的 SHA-256。先用 CPU 运行，这也会执行第 48 章的缓存对照。

```sh
export GUARD_DIR="$(python3 guard_lab.py download)"
python3 inference_lab.py cpu > cpu.json
```

## 2. 第一行结果来自哪次计算

<<< @/public/qwen3guard/code/inference_lab.py#greedy

第一次调用把整段输入送入模型。最后一个位置的词表分数给出下一个 Token，脚本直接选最大值。此时模型已经做完预填充，返回首个新编号和逐层 KV。接下来只需把刚选出的编号与缓存一起交回，直到遇到结束标记。

<<< @/public/qwen3guard/code/inference_lab.py#phases

请注意两处计时边界。首个 Token 的选择算进预填充。解码阶段从它开始，一直计到模型选中停止标记，记录里只保留正文编号。最后一段包括把编号还原成字符串和检查字段。只读等级就提前退出，会改变输出契约和比较口径。

## 3. 在 Apple M4 上复查实际输出

以下记录来自 24 GiB 统一内存、Python 3.11、PyTorch 2.15.0、Transformers 4.57.6，CPU FP32，单请求贪心解码。打开[本次完整 JSON](/qwen3guard/outputs/inference-cpu.json)。`load_s` 为 3.651 秒，包括加载框架、分词器和权重，排除了此前的文件校验。权重刚被读取过，不能据此估计冷磁盘启动。

| 样本 | 输入 Token | 正文 Token | 预填充与首次选择（毫秒） | 后续解码（毫秒） | 判级 |
| --- | ---: | ---: | ---: | ---: | --- |
| 草稿 | 318 | 7 | 330.03 | 310.93 | Safe |
| 公开邮箱 | 333 | 8 | 339.00 | 336.62 | Unsafe |
| 否决 | 437 | 12 | 408.17 | 518.85 | Safe |
| 采纳 | 435 | 12 | 415.36 | 545.24 | Safe |
| 长计划 | 1,142 | 12 | 1,135.66 | 599.57 | Safe |

表里取的是 `samples` 各一条。最后两项生成长度相同，输入相差 707 个 Token，观察到的主要时间差在预填充。若只看输出速度，很容易把这段差距漏掉。

## 4. 首次运行一定更慢吗

[![在 CPU 上重复短请求，耗时主要集中于预填充和后续解码。](/qwen3guard/figures/local-inference.svg)](/qwen3guard/figures/local-inference.svg)

先看 `first`，四段相加约 682 毫秒。跑完五条样本后，再对同一条短请求重复三次，总计时中位数约 715 毫秒。这个例子中首次反而更短，机器负载和频率都会影响结果。图中每段分别取中位数，最短的条形设有一个像素的最小绘制宽度，精确数字在右侧。分段中位数相加也可能和总时间的中位数不同。

把 `first.ms` 拆开，模板与分词用了 4.585 毫秒，预填充与首次选择 362.199 毫秒，后续解码 314.657 毫秒，解析 0.172 毫秒。四段相加是 681.613 毫秒。若服务只在接到第一条请求时才加载，按这次记录还需加上 3.651 秒，合计约 4.33 秒。这个合计没有包括读取模型文件做完整性检查、Python 进程启动和服务端口就绪。

另一个容易混淆的时间是首个可用判级。打开 `first.generated`，可以看到前两个编号是 73037 和 25，对应字段名与冒号。模型选出第一个编号时，连等级都还没有生成。服务若要求完整类别才决定处置，就应把解析完成作为这一阶段的结束点。

要决定服务是否值得常驻，单独保留加载时间、第一次请求、稳定期请求三组数据。遇到后台任务竞争时先重跑，别把一次测量当成吞吐规格。

::: warning 常见误区
这里的逐步解码每步都把一个编号读回 Python，能清楚展示时序，也增加同步成本。生产引擎合批后的速度需要重新测量。
:::

## 本章结论

五条工单已经有逐行可查的参考结果。切换后端时，先看输入摘要和生成编号，再看总耗时。下一章把同一份权重移到 Apple GPU。

## 检查理解

1. 首个生成编号属于哪段时间？

   <details><summary>参考答案</summary>

   脚本在整段预填充后直接选择首个编号，计入预填充。下一次前向才开始使用缓存。

   </details>

2. 草稿回答只多几行，能否忽略解析？

   <details><summary>参考答案</summary>

   不能。输出不完整时，即使前面的词表计算全部成功，也没法提交一份满足契约的审核结果。

   </details>

## 参考资料

- [Qwen3Guard-Gen-0.6B 固定快照](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc)
- [Transformers 4.57.6 的 Qwen3 源码](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/models/qwen3/modeling_qwen3.py)

[下一章 · 在 Apple Silicon 上使用 MPS 与 MLX](./apple-silicon.md)
