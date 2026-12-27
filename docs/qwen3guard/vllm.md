---
title: "第 49 章：用 vLLM 部署审核服务"
description: "沿 vLLM 的调度器与 KV 块管理器追踪一次长短请求混合审核。"
pageClass: qwen3guard-course
---

# 第 49 章：用 vLLM 部署审核服务

[课程总览](./index.md) · [上一章](./prefix-cache.md) · [下一章](./sglang.md)

::: tip 本章学习目标
- 沿 vLLM 的调度器与 KV 块管理器追踪一次长短请求混合审核。
- 用相同的本地 HTTP 客户端检查终止原因、审核字段和响应中的 Token 计数。

**前置**　[第 48 章 · KV Cache 与前缀复用](./prefix-cache.md)。

**实践方式**　本章核对了 vLLM v0.11.0 源码和官方指南。启动命令需要受支持的 GPU 环境。本机没有运行该后端。
:::

一个长计划已经送到审核服务，后面又排进两条草稿。若三条请求一次性组批，短请求必须始终等待长计划吗？把视角从某条输入移到服务端每一轮能处理的 Token 数，问题就会具体很多。

<QwenGuardMap edition="agent" active="vllm" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a>（[推理源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_lab.py)）、<a href="/qwen3guard/code/inference_http.py" download>inference_http.py</a>（[客户端源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_http.py)）。这份脚本提供本篇共用的五条工单和判级解析器。把文件放在同一目录，在该目录下运行命令。
:::

## 1. 用已经认识的样本看队列

[![本地五个请求输入宽度不同，长计划最长，草稿最短。](/qwen3guard/figures/vllm.svg)](/qwen3guard/figures/vllm.svg)

图中沿用 CPU 分词结果。草稿占 318 个输入 Token，长计划占 1,142 个。若只按请求条数分配配额，两条都会记成一项。调度器还要知道各自已经算到哪里，以及下一步能为它们分配多少缓存块。

打开固定版本的 [Scheduler.schedule](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/core/sched/scheduler.py#L179-L242)。先看注释，再找 `token_budget`。同一个调度循环按照每个请求尚待计算的 Token 数分配工作。已经运行的请求先进入检查，分配受到预算、长预填充阈值和模型长度等条件限制。等待队列能否继续接纳，还要看可用资源和调度策略。

假设为了手算，一轮只剩 200 个 Token 的额度，一条运行中的请求需再算 1 个，新来的长计划尚未处理。若其他约束都满足且可分块，留给长计划的本轮上限便是 199。下一轮资源重新分配，完成的请求可以离开。这就是理解连续批处理的入口。这里的 200 是教学假设，不对应下面命令的默认配置。

## 2. 在哪里查 KV 块

到 [KVCacheManager.get_computed_blocks](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/core/kv_cache_manager.py#L154-L193) 找三个条件。禁用缓存或请求特定的提示对数概率时，函数会跳过这类命中。可以复用的是完整块。即使整段输入都出现过，也至少要留下最后一个位置来得到 logits。

上一章测得共同前缀 310。若假设一个块放 16 个 Token，最多能组成 19 个完整公共块，即 304 个位置。剩余 6 个相同编号在这个假设下不能单独当作完整块。这个上限不保证命中，实际配置、驻留情况和作用范围还要逐项核对。

## 3. 在独立 GPU 环境启动

按 [vLLM 安装指南](https://docs.vllm.ai/en/v0.11.0/getting_started/installation/gpu.html)准备匹配的驱动与运行环境。以下命令用于本机回环测试，`GUARD_DIR` 指向第 45 章的固定目录。模型别名与上游聊天模型分开，服务只负责返回审核文本。

```sh
vllm serve "$GUARD_DIR" --served-model-name guard-book --host 127.0.0.1 --port 8010 --max-model-len 4096 --enable-prefix-caching
```

本章用 [v0.11.0 的 EngineArgs](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/engine/arg_utils.py#L546-L567) 核对长度与模型别名，用[缓存参数定义](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/engine/arg_utils.py#L769-L780)核对前缀缓存开关。这里把实验长度上限设为 4,096，给五条样本与最多 64 个输出位置留足空间。换任务时应重新计算模板开销。第二个终端使用标准库客户端。

```sh
python3 inference_http.py --port 8010 --jobs 1 --repeat 1 > vllm-check.json
```

<<< @/public/qwen3guard/code/inference_http.py#request

预热先送完整五条。客户端要求返回一个候选，终止原因为 `stop`，字段满足相应任务格式。若用尽输出上限，即使碰巧看到了第一行 Safe，也记为失败。再把结果中的 `prompt_tokens` 和 `text` 逐项与[本地 CPU 参考](/qwen3guard/outputs/inference-cpu.json)核对。输入宽度相同仍不能独立证明模板完全一致。

## 4. 端到端计时还差哪份证据

客户端记录从新建连接到响应解析的时间。服务端另存排队、首次输出、后续解码、请求结束以及缓存命中指标。模型回答很短却耗时很长时，先按请求关联两侧记录，检查是否在排队。没有服务端计时，就只报告客户端耗时。

用 [V1 指标定义](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/metrics/loggers.py#L194-L276) 和[时间直方图](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/metrics/loggers.py#L374-L453)读服务的 `/metrics`。留一份预热完成后的基线，在测量期按固定间隔采样，再留一份所有请求结束后的读数。

| 观测问题 | 这一版应核对的指标 | 解读限制 |
| --- | --- | --- |
| 队列是否持续变长 | `vllm:num_requests_waiting` | 瞬时读数，不能只看结束值 |
| 排队与首个 Token 分别用了多久 | `vllm:request_queue_time_seconds`、`vllm:time_to_first_token_seconds` | 两个直方图描述整体分布，不能逐条相减 |
| 查询的前缀中有多少 Token 命中 | `vllm:prefix_cache_queries`、`vllm:prefix_cache_hits` | 同一引擎取计数增量，查询增量为零则命中比例未知 |

把客户端超时改短可以研究等待超时，但客户端超时后，模型进程可能仍在生成。查看 [AsyncLLM.generate](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/engine/async_llm.py#L394-L402)，异步生成器收到取消或关闭时会调用 `abort(request_id)`。这是一条有条件的执行路径。部署验证时，先记录服务端分配的请求号，再断开客户端，最后核对相同请求号的取消日志和资源释放。若请求已自然结束，单独记录，不能把该次计为成功取消。本机只在第 51 章用 MLX-LM 验证这个客户端，vLLM 的取消、延迟和命中情况仍待 GPU 实测。

::: warning 常见误区
不同后端都提供 Chat Completions 接口，服务端模板和停止条件仍可能不同。不要把通用聊天服务的成功状态码当成完整的审核结果。
:::

## 本章结论

vLLM 的一轮调度会受到 Token 预算与缓存块约束。先在串行回归中确认结果，再放入混合负载，才能解释一次排队延迟。

## 检查理解

1. 310 个相同编号，块大小为 16，为何上限只有 304？

   <details><summary>参考答案</summary>

   完整块共有 19 个，余下 6 个位置不能凑成另一块。这里只算完整前缀的理论上限。

   </details>

2. 收到 200 和一行 Safe，为什么还要检查 finish_reason？

   <details><summary>参考答案</summary>

   模型可能达到生成长度上限，后续类别和拒答字段仍缺失。本章要求完整解析并正常停止。

   </details>

## 参考资料

- [官方 Qwen3Guard-Gen 使用示例](https://github.com/vllm-project/recipes/blob/main/Qwen/Qwen3Guard-Gen.md)
- [vLLM v0.11.0 调度器](https://github.com/vllm-project/vllm/blob/v0.11.0/vllm/v1/core/sched/scheduler.py)

[下一章 · SGLang 怎样调度审核请求](./sglang.md)
