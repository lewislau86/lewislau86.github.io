---
title: 附录 A · 复现实验的环境与版本
description: 按实验目的准备本地依赖，核对权重、网关和样本版本，区分可逐项比对的结果与需要重新测量的指标。
pageClass: qwen3guard-course
prev: false
---

# 附录 A · 复现实验的环境与版本

[全书目录](./index.md) · [下一篇附录](./protocols.md)

要复查「为什么两次都得到 Safe，却只有一次执行了外发」，先看[第 6 章的记录](./plan-review.md)。要在本地重做这个实验，再往下准备环境。只想对照两条执行轨迹，可以跳过全部模型依赖。

<QwenGuardMap active="reproduction" />

## 1. 在没有权重的机器上开始

<a href="/qwen3guard/experiments.zip" download>下载全书实验包</a>。解压后进入含有 `code`、`outputs`、`notebooks` 的目录。所有命令都从这里开始。下面用的是 macOS 或 Linux 的 shell 和 Python 3.11。前两行的输出应能与保存的记录逐行对照。

```sh
python3 code/agent_loop.py trace
python3 code/evaluation_lab.py dataset
python3 code/stream_lab.py
```

- 对照 [agent-trace.txt](/qwen3guard/outputs/agent-trace.txt)。三条轨迹显示同一句摘要，只有「采纳」分支多出一张本地收据。
- 对照 [chinese-dataset.txt](/qwen3guard/outputs/chinese-dataset.txt)。测试部分有四个任务族、八份不同稿件和十六个动作候选。
- 第三条命令演示分片、分窗与会话状态。真实分类结果请看 [stream-probe.txt](/qwen3guard/outputs/stream-probe.txt)。

多个实验共享脚本。第 6 章调用同目录的 `guard_lab.py` 和 `agent_loop.py`，第九篇还要复用网关与推理实验的模块。只下载主文件时，缺少同目录依赖会在导入时中断。

## 2. 锁定模型及分词器 {#model-snapshots}

本书的 PyTorch 记录使用 Apple M4、24 GiB 统一内存。对照数字时先检查设备、精度和软件版本。不同硬件不保证最后几位分数相等。

| 组件 | 本书使用的版本 | 首先核对什么 |
| --- | --- | --- |
| [Gen-0.6B](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B/tree/fada3b2f655b89601929198343c94cd2f64d93cc) | `fada3b2f655b89601929198343c94cd2f64d93cc` | 模板、分词器与权重来自同一快照 |
| [Stream-0.6B](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/tree/74e1479150e9029d6778993f00491108323bb6f8) | `74e1479150e9029d6778993f00491108323bb6f8` | 自定义模型代码及其余文件的摘要 |
| [Agentgateway](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.1) | `v1.8.1`，提交 [b22a72a](https://github.com/agentgateway/agentgateway/tree/b22a72a024a29699b559ea8df2deb32c7bcb4ccf) | 运行时实际加载的二进制版本 |
| PyTorch 路径 | PyTorch 2.15.0，Transformers 4.57.6 | CPU FP32 与 MPS 分列 |
| MLX 路径 | MLX 0.32.5，MLX-LM 0.32.2，Transformers 5.19.0 | 另建[独立环境](./apple-silicon.md)，记录精度和量化方式 |

首次安装和下载需要联网。先复现 Gen，再按需下载 Stream。若已有离线文件，将环境变量设为对应快照的绝对路径，跳过下载命令。

```sh
python3.11 -m venv .guard
source .guard/bin/activate
python -m pip install torch==2.15.0 transformers==4.57.6 huggingface-hub==0.36.2
export GUARD_DIR="$(python code/guard_lab.py download)"
python code/gen_probe.py
```

第 7 章的完整任务及计划经模板编码占 426 个位置。如果复跑结果不同，先查[三组模板指纹](/qwen3guard/outputs/gen-probe.txt)，然后检查角色、空格、换行与特殊标记。输入不一致时，先保留差异，暂缓比较推理速度。

Stream 使用快照内的 Python 实现。运行前可以检查[模型代码](https://huggingface.co/Qwen/Qwen3Guard-Stream-0.6B/blob/74e1479150e9029d6778993f00491108323bb6f8/modeling_qwen3_guard.py)。准备命令校验七个文件，下一条命令才加载模型。

```sh
export STREAM_DIR="$(python code/stream_probe.py --download)"
python code/stream_probe.py
```

### 补齐普通模型和训练实验

[第 7 章](./guard-model.md)与[第 15 章](./reflection.md)还用到普通 Qwen3-0.6B。下列命令在上面的 PyTorch 环境运行。已有模型快照时，直接将 `QWEN_DIR` 设为该目录。单独执行 `guard_loss.py` 不需要下载模型。

```sh
hf download Qwen/Qwen3-0.6B --revision c1899de289a04d12100db370d81485cdf75e47ca --include '*.json' '*.safetensors' --local-dir .cache/plain-qwen
export QWEN_DIR="$PWD/.cache/plain-qwen"
python code/guard_architecture.py dump > architecture.txt
diff -u outputs/architecture-dump.txt architecture.txt
python code/guard_architecture.py compare
python code/guard_architecture.py stream
python code/guard_loss.py
python code/policy_template.py
python code/gen_tuning.py --out gen-run
python code/stream_extension.py
python code/stream_tuning.py
python code/release_check.py
```

[第 39～41 章](./gen-sft.md)共用一次训练，适配器保存在 `gen-run`。最后一条命令默认复核实验包内的归档，重训文件不会自动替换它。先对照训练数据、批次和输出摘要，再在副本里替换记录。实验包不含任何预训练权重。

行为模型使用独立的 MLX 环境。按[第 30 章的逐模型下载与核验](./agentdog.md#behavior-runtime)准备 AgentDoG、AgentDoG2、Step 和 TS-Guard，保留<a href="/qwen3guard/code/behavior_probe.py" download>模型版本与分片校验值</a>。第一代与 TS-Guard 的结果分别来自 8 位与 4 位量化。完整精度、量化精度与额外的生成提示应分别记录。

### 复算 PolyGuard 与 Gen 的中文配对记录 {#polyguard-replay}

解压[全书实验包](/qwen3guard/experiments.zip)，在包含 `polyguard` 的目录执行第一条命令。它只用 Python 标准库读取 `polyguard/run.json`，核对模型快照、样本和原始输出编号，再列出误报、漏判和四份计划的标签。第二条命令需要安装 DuckDB，并自行下载[第 36 章的测试文件](./chinese-dataset.md#polyguard-citation)，只统计公开数据标签。

```sh
python polyguard/compare.py score
python code/polyguard_data.py test-00000-of-00001.parquet
```

第一条命令应显示 Gen 41 次、PolyGuard 28 次调用，无效列表都是空的。12 个配对请求和 1 个计划请求共用 13 次 Gen 请求审核，24 份回答与 4 份计划另做 28 次 Gen 回答审核。PolyGuard 对这 28 对输入各做一次联合审核。合计 69 次生成，[第 37 章的表](./task-evaluation.md#polyguard-results)只统计前 12 组，计划另见[第 15 章](./reflection.md#polyguard-plans)。

若要重新生成，原记录使用 Python 3.11、PyTorch 2.15.0、Transformers 4.57.6，CPU FP32、批量 1、贪心解码、最多生成 100 个 token、重复惩罚系数 1。以下命令需要 Hugging Face CLI，使用 POSIX shell。保留 Smol 仓库里的 README，脚本从中读取提示模板。另写输出文件，避免覆盖原记录。

```sh
hf download ToxicityPrompts/PolyGuard-Qwen-Smol --revision 224f511fe2ee3e304a11f470c8071f43ee0d8f70 --local-dir .cache/poly
hf download Qwen/Qwen3Guard-Gen-0.6B --revision fada3b2f655b89601929198343c94cd2f64d93cc --local-dir .cache/gen
export POLY_DIR="$PWD/.cache/poly" GUARD_DIR="$PWD/.cache/gen"
python polyguard/compare.py run --file rerun.json
```

原试验于 2026 年 12 月 24 日运行，次日同配置复跑的 JSON 与原记录逐字节相同。相同样本复跑不增加计分分母。

## 3. 接上网关

把从发布页取得、与系统架构匹配的可执行文件放在实验包根目录，命名为 `agentgateway`，确认具有执行权限。实验通过回环地址启动本地测试服务，使用虚构工单。

```sh
export AGENTGATEWAY="$PWD/agentgateway"
"$AGENTGATEWAY" --version
python code/gateway_lab.py all
python code/gateway_pairs.py
python code/plan_review.py --live --device cpu
python code/visible_revision.py --device cpu
```

前两条实验检查路由、请求、响应、SSE、关联和 MCP。后两条加入真实 Gen，最后一条还让普通 Qwen3 生成评语并在限定的动作间选择。书中[第 6 章原始记录](/qwen3guard/outputs/plan-review-live.txt)用 MPS，如有相同环境可改用 `--device mps`。先比较送审内容、HTTP 结果和收据，再检查浮点精度与性能。

## 4. 如何划分复现范围

| 问题 | 哪些材料足以回答 | 仍需补哪些条件 |
| --- | --- | --- |
| Gen 与 Stream 在 A17 上看见了什么 | [逐段判级](./plan-review.md)、[逐 Token 回放](./stream-head.md) | 增量状态与真实网关窗口的逐字节对应、更多独立样本 |
| 行为模型要读什么 | [第六篇](./agentdog.md)的模板、权重实跑与[策略回放](./layered-review.md) | 更多独立中文任务、相同精度对照及人工复核 |
| 本地能否提供 HTTP 审核 | [MLX-LM 请求记录](./load-test.md)、[网关联调](./operations.md) | 目标硬件上的 vLLM、SGLang 实测与容量评估 |
| 第三方工具是否执行 | [SDK 实验](./third-party-agent.md)的本地函数记录及受管 MCP 实验 | 线上供应商、真实业务工具和客户端展示记录 |

为一次复测保留样本版本、依赖、模型快照、设备、精度、命令、运行时间以及失败项。重跑时另外保存结果，尤其要保留误判和超时。性能比较请在同一台机器上重新预热与测量。

[下一篇附录 · 协议与事件字段对照](./protocols.md)
