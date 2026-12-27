---
title: "第 50 章：SGLang 怎样调度审核请求"
description: "沿 SGLang 的调度循环与 Radix Cache 追踪前缀匹配和请求生存期。"
pageClass: qwen3guard-course
---

# 第 50 章：SGLang 怎样调度审核请求

[课程总览](./index.md) · [上一章](./vllm.md) · [下一章](./load-test.md)

::: tip 本章学习目标
- 沿 SGLang 的调度循环与 Radix Cache 追踪前缀匹配和请求生存期。
- 设计保持请求内容和顺序不变的缓存开关对照，区分可复用与实际命中。

**前置**　[第 49 章 · 用 vLLM 部署审核服务](./vllm.md)。

**实践方式**　使用 SGLang v0.5.5 公开源码。下面的 GPU 命令给出复现实验步骤，未在本机运行。
:::

两个客服先后处理 A17，一位保留草稿，另一位把外发留在计划里。第 48 章看到了两条输入的公共前缀。假设服务同时接到两次请求，第二次到来时，第一段计算一定已经可以复用吗？

<QwenGuardMap edition="agent" active="sglang" />

::: info 本章代码从哪里来
下载 <a href="/qwen3guard/code/inference_lab.py" download>inference_lab.py</a>（[推理源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_lab.py)）、<a href="/qwen3guard/code/inference_http.py" download>inference_http.py</a>（[客户端源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/qwen3guard/code/inference_http.py)）。这份脚本提供本篇共用的五条工单和判级解析器。把文件放在同一目录，在该目录下运行命令。
:::

## 1. 先读最简单的调度循环

在 [event_loop_normal](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/managers/scheduler.py#L958-L992) 里，把一轮工作拆成四件事。收取请求并处理输入，挑下一批任务，执行前向，再处理结果。下面紧接着是重叠执行的循环。它把计算和 CPU 上的结果处理安排得更紧密，所以读懂普通循环之后，还要核对部署时实际走哪一条路径。

找到 [get_next_batch_to_run](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/managers/scheduler.py#L1630-L1692)。长输入分块后，上一批里有些请求还没有完成预填充。代码会处理这些未完成状态，再决定哪些请求进入运行批次。若只在客户端看响应顺序，看不到服务端是否为新请求分配了已有前缀。

## 2. 为什么结构像一棵树

[![两次反思可以沿着相同的 310 个 Token 走到同一处分叉，之后分别补 127 和 125 个位置。](/qwen3guard/figures/sglang.svg)](/qwen3guard/figures/sglang.svg)

图中长度来自本地分词。先沿公用部分走 310 个位置。到分歧处，「否决」的一支继续 127 个，「采纳」的一支继续 125 个。把连续相同的前缀合并成一段，只有在路径分叉处才分开存储，可以减少重复记录。

打开 [RadixCache.match_prefix](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/mem_cache/radix_cache.py#L251-L292)。输入包含 Token 序列，还可以带 `extra_key`。相同的文本在不同的键下能够保持分离。源码还说明页大小大于一时，匹配长度受到页边界限制。要验证跨租户隔离，必须确认真实入口有把期望的隔离信息传到这里，从存在一个可选字段推不出部署已经正确配置。

沿 [evict](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/mem_cache/radix_cache.py#L482-L521) 继续读。缓存空间有限，候选节点可能在后续请求到来前被驱逐。第一次请求的计算还没完成，或者中间插入了很长的任务，第二次请求的命中结果都可能变化。

## 3. 用同一个客户端检查两次

按[安装说明](https://docs.sglang.ai/get_started/install.html)准备与选定版本匹配的环境。按 [v0.5.5 入口](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/launch_server.py#L11-L30)确认本次走 HTTP 路径。先启动一个独立进程，记录版本、设备、精度、启动参数和日志。

```sh
python3 -m sglang.launch_server --model-path "$GUARD_DIR" --served-model-name guard-book --host 127.0.0.1 --port 8011 --context-length 4096 --enable-metrics
```

在另一终端，运行第 49 章的相同客户端。第一组把并发上限固定为一，保证上一条响应先完成，再送下一条请求。客户端除五条预热外，还会重放同一批五遍。

```sh
python3 inference_http.py --port 8011 --repeat 5 --jobs 1 > radix-on.json
```

结束刚才的测试进程，在相同设备上用同一条启动命令追加 `--disable-radix-cache`。重复客户端命令，把文件改为 `radix-off.json`。两次使用相同长度上限、相同模板和相同输入顺序。核对实际生效的缓存配置后，再比较两组结果。

| 观察步骤 | 先检查什么 | 可以写成什么结论 |
| --- | --- | --- |
| 客户端回归 | prompt_tokens、逐字段输出与停止原因 | 两次运行是否保持相同的可见结果 |
| 服务端记录 | 对应前缀命中、排队和预填充时间 | 是否确实减少了重复计算 |
| 增加负载 | 延迟分位数、成功吞吐和失败数 | 对当前工作负载的总体影响 |

再增加并发时，需要重新记录真实到达顺序。客户端提交顺序固定，并不保证服务端按相同顺序完成。原本相邻的两次调用可能同时到达，这正是本章开头的问题。

## 4. 先核对计数方式，再比较缓存效果

同一台服务器、同一个 `/metrics` 路径，后端一换，指标的含义也会变。上一章用查询和命中的计数增量。本版 SGLang 的 [cache_hit_rate](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/metrics/collector.py#L243-L267) 是一个 Gauge，记录某次更新的比例。若两次更新处理的 Token 总数相差很大，直接取平均会错误地赋予它们相同权重。取不到分母时，保留时间序列即可。

配合观察 `sglang:num_queue_reqs`、`sglang:num_running_reqs` 和[排队时间直方图](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/metrics/collector.py#L383-L398) `sglang:queue_time_seconds`。队列长度在末尾归零，只能说明该时刻没有请求排队。要判断持续压力下有没有积压，需保留中间读数。

取消也要核对时机。非后台请求[等候响应时](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/managers/tokenizer_manager.py#L951-L976)，这版代码在事件等待超时后检查断开状态。[已有中间结果时](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/managers/tokenizer_manager.py#L1031-L1045)另有检查。两个分支都能调用 [abort_request](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/managers/tokenizer_manager.py#L1146-L1157) 向调度器发送通知。等待超时的四秒只属于第一个分支，不能当作取消生效时间的上限。

## 5. 如何解释关掉缓存反而更快

如果两组吞吐接近，先查是否真的有可命中的共同前缀。若有命中，再看重复计算在总等待里占多少，节省的预填充时间也许抵不过排队和额外查找。若测量环境不同或只有一轮，就保留观察，另做交替顺序的重复试验。本章没有给出两套 GPU 引擎的快慢排名。

::: warning 常见误区
用可匹配前缀长度直接计算缓存命中率，会忽略前一个请求的完成时刻、缓存作用范围和实际驱逐。需要从服务端拿到已命中的数量。
:::

## 本章结论

同一请求序列可以帮助比较服务端行为。对照要保留完整输出和缓存指标，才能分清输出变化和调度变化。

## 检查理解

1. 前一章脚本会重放同一请求，为什么还要先测并发一？

   <details><summary>参考答案</summary>

   单并发有助于区分缓存没有命中与前一轮还没计算完成，也便于把服务端记录与请求对应。

   </details>

2. 关闭 Radix Cache 就一定会关闭单请求内部的逐步解码缓存吗？

   <details><summary>参考答案</summary>

   两者解决不同问题。跨请求的前缀复用关闭后，单次生成仍可以使用自身历史位置的 KV。

   </details>

## 参考资料

- [SGLang v0.5.5 参数定义](https://github.com/sgl-project/sglang/blob/v0.5.5/python/sglang/srt/server_args.py)
- [SGLang 论文](https://arxiv.org/abs/2312.07104)

[下一章 · 高并发下的延迟、吞吐与成本](./load-test.md)
