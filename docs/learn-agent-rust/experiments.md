---
title: 全书实验代码库
description: 按章节下载、运行和检查 Learn Agent by Rust 的全部实验。
pageClass: learn-agent-rust-course
---

# 全书实验代码库

[课程总览](./index.md) · [环境准备](./setup.md) · [学习路径](./learning-path.md)

全书 46 个实验单元按主题目录打包，包含源码、Cargo 锁文件、夹具、运行说明、发布时输出和检查证据。解压后可独立运行。

下载包包含[第五部分设计模式](./agent-design-patterns.md)的 D01–D08 独立实验。D08 附标准 OpenAI 兼容模型对照入口，真实服务需自行配置；默认只运行固定输入。

<a href="/learn-agent-rust/learn-agent-rust-experiments.zip" download>下载全书实验代码库（zip）</a> · [在 GitHub 浏览代码库](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust)

## 下载后先跑一章

按[环境准备](./setup.md)安装 Rust 1.99.1、rustfmt、Clippy、Git 和 C 编译工具；统一入口需要 Python 3.9+ 标准库。建议使用 macOS、Linux 或 WSL。

解压后进入 `learn-agent-rust-experiments` 目录：

```sh
python3 run.py list
python3 run.py doctor
python3 run.py integrity
python3 run.py run R01
python3 run.py test R01
python3 run.py run R20 --keep ./my-results
```

::: info 基于 ADK-Rust 3.0
全书各章都基于 ADK-Rust 3.0（发布候选版，尚未发布到 crates.io）。运行任何一章之前，先在代码库根目录运行一次 `python3 run.py fetch-adk`，把固定提交的源码取到 `chapters/adk-rust/`（需要 Git 与 GitHub 访问）。迁移前的旧版实验（graph-flow 与 langchain-rust）不再维护，可从网站仓库的 git 标签 [`learn-agent-rust-v1`](https://github.com/lewislau86/lewislau86.github.io/tree/learn-agent-rust-v1/experiments/learn-agent-rust) 取得。
:::

`run` 编译并执行本页对应的演示；`test` 增加 Rust 测试、格式检查和 Cargo 工程的 Clippy。程序在临时目录运行，`--keep` 保存运行产物。每章也可进入 `chapters/<主题>/`，按 README 单独操作。

## 全书重跑

```sh
python3 run.py test --all
# 工具链和依赖已缓存后，可检查离线运行：
python3 run.py test --all --offline
```

首次构建需要网络下载依赖。P01、P04 另需 PostgreSQL 服务端工具（任意较新的主版本），程序以普通用户创建并清理专用临时集群；工具不在 PATH 时设置 `P01_PG_BIN` 和 `P04_PG_BIN`。没有数据库环境时可显式加 `--skip-postgres`，结果会列出跳过项。

## 按章找到实验

目录名与文章主题名一致。主线按章号阅读；R/G/K/D/P 是稳定实验标识，用于命令与证据定位。例如 RAG 是第 11 章，仍运行 `python3 run.py run K01`。

### 第 0 章 · 整体架构与环境 {#architecture-and-setup}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./architecture-and-setup.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/architecture-and-setup)

目录：`chapters/architecture-and-setup/`；运行：`python3 run.py run R00`。本章正常路径演示。

原章节验证器：`scripts/verify-learn-agent-rust.py`。

### 第 1 章 · 最小 Agent 循环 {#agent-loop}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./agent-loop.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/agent-loop)

目录：`chapters/agent-loop/`；运行：`python3 run.py run R01`。本章正常路径演示。

原章节验证器：`scripts/verify-learn-agent-rust-loop.py`。

### 第 2 章 · 工具注册与图调度 {#tools-and-graph}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./tools-and-graph.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/tools-and-graph)

目录：`chapters/tools-and-graph/`；运行：`python3 run.py run R02`。本章正常路径演示。

原章节验证器：`scripts/verify-learn-agent-rust-r02.py`。

### 第 3 章 · 工具权限与审批 {#permissions}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./permissions.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/permissions)

目录：`chapters/permissions/`；运行：`python3 run.py run R03`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-permissions.py`。

### 第 4 章 · 生命周期与 Hooks {#hooks}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./hooks.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/hooks)

目录：`chapters/hooks/`；运行：`python3 run.py run R04`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-hooks.py`。

### 第 5 章 · 图状态、条件路由与有界循环 {#graph-state-routing}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./graph-state-routing.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/graph-state-routing)

目录：`chapters/graph-state-routing/`；运行：`python3 run.py run G01`。4 组路由、修复额度、超步上限与建图探针演示。

原章节验证器：`scripts/verify-agent-orchestration.py`。

### 第 6 章 · 图暂停、检查点与恢复 {#graph-pause-resume}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./graph-pause-resume.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/graph-pause-resume)

目录：`chapters/graph-pause-resume/`；运行：`python3 run.py run G02`。跨进程暂停、检查点与按节点名恢复的对照演示。

原章节验证器：`scripts/verify-agent-orchestration.py`。

### 第 7 章 · 图并行、归并与子图 {#graph-parallel-subgraphs}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./graph-parallel-subgraphs.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/graph-parallel-subgraphs)

目录：`chapters/graph-parallel-subgraphs/`；运行：`python3 run.py run G03`。5 组并行、失败、子图与超时演示。

原章节验证器：`scripts/verify-agent-orchestration.py`。

### 第 8 章 · 可见的任务清单 {#todo-planning}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./todo-planning.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/todo-planning)

目录：`chapters/todo-planning/`；运行：`python3 run.py run R05`。本章正常路径演示。

原章节验证器：`scripts/verify-learn-agent-rust-r05.py`。

### 第 9 章 · 子 Agent 与上下文隔离 {#subagents}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./subagents.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/subagents)

目录：`chapters/subagents/`；运行：`python3 run.py run R06`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-subagents.py`。

### 第 10 章 · 按需加载技能 {#skill-loading}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./skill-loading.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/skill-loading)

目录：`chapters/skill-loading/`；运行：`python3 run.py run R07`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-skills.py`。

### 第 11 章 · RAG：检索、证据与回答 {#retrieval-augmented-generation}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./retrieval-augmented-generation.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/retrieval-augmented-generation)

目录：`chapters/retrieval-augmented-generation/`；运行：`python3 run.py run K01`。16 个检索、证据与 Agent 引用场景。

原章节验证器：`scripts/verify-agent-rag.py`。

### 第 12 章 · 联网搜索 {#web-search}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./web-search.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/web-search)

目录：`chapters/web-search/`；运行：`python3 run.py run K02`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-web-search.py`。

### 第 13 章 · 上下文压缩 {#context-compaction}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./context-compaction.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/context-compaction)

目录：`chapters/context-compaction/`；运行：`python3 run.py run R08`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-compaction.py`。

### 第 14 章 · 跨会话记忆 {#memory}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./memory.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/memory)

目录：`chapters/memory/`；运行：`python3 run.py run R09`。跨进程写入与召回演示。

原章节验证器：`scripts/verify-agent-memory.py`。

### 第 15 章 · 系统提示词组装 {#system-prompts}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./system-prompts.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/system-prompts)

目录：`chapters/system-prompts/`；运行：`python3 run.py run R10`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-prompts.py`。

### 第 16 章 · 模式选择：单次调用、工作流与自主循环 {#pattern-selection}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./pattern-selection.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/pattern-selection)

目录：`chapters/pattern-selection/`；运行：`python3 run.py run D01`。9 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 17 章 · 提示链与条件路由 {#prompt-chaining-routing}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./prompt-chaining-routing.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/prompt-chaining-routing)

目录：`chapters/prompt-chaining-routing/`；运行：`python3 run.py run D02`。10 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 18 章 · 并行分解与结果归并 {#parallel-decomposition}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./parallel-decomposition.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/parallel-decomposition)

目录：`chapters/parallel-decomposition/`；运行：`python3 run.py run D03`。7 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 19 章 · 规划、执行与动态重规划 {#plan-execute-replan}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./plan-execute-replan.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/plan-execute-replan)

目录：`chapters/plan-execute-replan/`；运行：`python3 run.py run D04`。7 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 20 章 · 协调者、工作者与任务交接 {#orchestrator-workers-handoffs}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./orchestrator-workers-handoffs.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/orchestrator-workers-handoffs)

目录：`chapters/orchestrator-workers-handoffs/`；运行：`python3 run.py run D05`。10 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 21 章 · 评估、反思与有界修复 {#evaluator-reflection}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./evaluator-reflection.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/evaluator-reflection)

目录：`chapters/evaluator-reflection/`；运行：`python3 run.py run D06`。8 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 22 章 · 人工介入与审批恢复 {#human-in-the-loop}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./human-in-the-loop.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/human-in-the-loop)

目录：`chapters/human-in-the-loop/`；运行：`python3 run.py run D07`。8 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 23 章 · 模式组合与选型实战 {#pattern-composition}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./pattern-composition.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/pattern-composition)

目录：`chapters/pattern-composition/`；运行：`python3 run.py run D08`。7 个场景（ADK-Rust 3.0，规则模型）。

原章节验证器：`scripts/verify-agent-patterns-adk.py`。

### 第 24 章 · 错误分类与恢复 {#error-recovery}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./error-recovery.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/error-recovery)

目录：`chapters/error-recovery/`；运行：`python3 run.py run R11`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 25 章 · 持久化任务系统 {#task-system}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./task-system.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/task-system)

目录：`chapters/task-system/`；运行：`python3 run.py run R12`。多步持久状态演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 26 章 · 后台任务 {#background-tasks}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./background-tasks.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/background-tasks)

目录：`chapters/background-tasks/`；运行：`python3 run.py run R13`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 27 章 · 定时调度 {#scheduling}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./scheduling.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/scheduling)

目录：`chapters/scheduling/`；运行：`python3 run.py run R14`。多步持久状态演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 28 章 · Agent 团队 {#agent-teams}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./agent-teams.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/agent-teams)

目录：`chapters/agent-teams/`；运行：`python3 run.py run R15`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 29 章 · 团队协作协议 {#team-protocols}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./team-protocols.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/team-protocols)

目录：`chapters/team-protocols/`；运行：`python3 run.py run R16`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 30 章 · 自主任务领取 {#autonomous-workers}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./autonomous-workers.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/autonomous-workers)

目录：`chapters/autonomous-workers/`；运行：`python3 run.py run R17`。多步持久状态演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 31 章 · 工作区隔离 {#worktree-isolation}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./worktree-isolation.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/worktree-isolation)

目录：`chapters/worktree-isolation/`；运行：`python3 run.py run R18`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-longrun-adk.py`。

### 第 32 章 · MCP 外部工具 {#mcp-tools}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./mcp-tools.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/mcp-tools)

目录：`chapters/mcp-tools/`；运行：`python3 run.py run R19`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 第 33 章 · 完整 Agent 集成 {#integrated-agent}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./integrated-agent.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/integrated-agent)

目录：`chapters/integrated-agent/`；运行：`python3 run.py run R20`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 1 · PostgreSQL 检查点 {#postgres-checkpoints}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./postgres-checkpoints.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/postgres-checkpoints)

目录：`chapters/postgres-checkpoints/`；运行：`python3 run.py run P01`。全部场景摘要与一条详细轨迹；需要 PostgreSQL 服务端工具。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 2 · 外部操作的可靠性 {#side-effect-reliability}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./side-effect-reliability.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/side-effect-reliability)

目录：`chapters/side-effect-reliability/`；运行：`python3 run.py run P02`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 3 · 模型协议与质量评估 {#model-evaluation}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./model-evaluation.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/model-evaluation)

目录：`chapters/model-evaluation/`；运行：`python3 run.py run P03`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 4 · 生产准入与演练 {#production-readiness}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./production-readiness.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/production-readiness)

目录：`chapters/production-readiness/`；运行：`python3 run.py run P04`。全部场景摘要与一条详细轨迹；需要 PostgreSQL 服务端工具。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 5 · 固定工作流与目标控制 {#workflow-and-goal-control}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./workflow-and-goal-control.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/workflow-and-goal-control)

目录：`chapters/workflow-and-goal-control/`；运行：`python3 run.py run P05`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 专题 6 · Agent RSI 与受控自我改进 {#agent-rsi}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./agent-rsi.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/agent-rsi)

目录：`chapters/agent-rsi/`；运行：`python3 run.py run P06`。全部场景摘要与一条详细轨迹。

原章节验证器：`scripts/verify-agent-capstone-adk.py`。

### 第 34 章 · 沙盒与代码执行 {#sandboxed-execution}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./sandboxed-execution.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/sandboxed-execution)

目录：`chapters/sandboxed-execution/`；运行：`python3 run.py run X01`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

### 第 35 章 · 浏览器操作 {#browser-automation}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./browser-automation.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/browser-automation)

目录：`chapters/browser-automation/`；运行：`python3 run.py run X02`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

### 第 36 章 · Computer Use：受控桌面操作 {#computer-use}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./computer-use.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/computer-use)

目录：`chapters/computer-use/`；运行：`python3 run.py run X03`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

### 第 37 章 · Agent 间协议：A2A 与 ACP {#agent-protocols}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./agent-protocols.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/agent-protocols)

目录：`chapters/agent-protocols/`；运行：`python3 run.py run X04`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

### 第 38 章 · 常驻 Agent：Kernel、唤醒与引导 {#resident-agents}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./resident-agents.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/resident-agents)

目录：`chapters/resident-agents/`；运行：`python3 run.py run X05`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

### 第 39 章 · 编码 Agent Harness {#coding-harness}

实验基于 ADK-Rust 3.0；运行前先 `python3 run.py fetch-adk`。

[阅读本章](./coding-harness.md) · [查看实验目录](https://github.com/lewislau86/lewislau86.github.io/tree/master/experiments/learn-agent-rust/chapters/coding-harness)

目录：`chapters/coding-harness/`；运行：`python3 run.py run X06`。本章正常路径演示。

原章节验证器：`scripts/verify-agent-frontier-adk.py`。

## 发布前检查记录

逐章原验证器 46/46 通过。<a href="/learn-agent-rust/experiment-audit.json" download>下载全书检查记录</a>，内含检查日期、逐章退出码、工具环境和源码摘要。

这些原验证器检查各章正常与故障场景、正文引用输出和已有章节包。统一代码库的 `test --all` 另行检查格式、Rust 测试、Clippy 和本页列出的演示；P01、P04 需要 PostgreSQL 服务端工具。

模型响应与审批使用固定夹具；HTTP、stdio、文件、SQLite、PostgreSQL 与 Git 操作是否真实执行，以各章 evidence.json 的范围为准。P03 可选外部模型请求未纳入默认命令，协议通过和模型质量分别记录。时延、进程号与平台路径属于当次观测。

## 维护唯一来源

`experiments/learn-agent-rust/` 和 zip 均由 `scripts/package-agent-experiments.py` 生成；修改实验时先改网站 `docs/public/learn-agent-rust/code/` 的源码，更新章节验证产物，再运行全书检查与打包。`--check` 会拒绝缺章、源码与章节包不一致、检查证据过期或生成目录漂移。
