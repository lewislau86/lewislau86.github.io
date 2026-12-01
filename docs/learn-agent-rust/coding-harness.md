---
title: "第 39 章：编码 Agent Harness"
description: "全书收官：用 ADK-Rust 3.0 的 adk-harness 运行一个现成的编码 Agent。每一次读写文件、跑命令都经过同一个检查点：会话的模式、人记住的决定、受保护的路径、工作区信任。对照前面各章，看清一个完整的 Agent 产品把哪些机制组合在了一起。"
pageClass: learn-agent-rust-course
prev:
  text: 第 38 章 · 常驻 Agent：Kernel、唤醒与引导
  link: /learn-agent-rust/resident-agents
next: false
---

# 第 39 章：编码 Agent Harness

[课程总览](./index.md) · [上一章](./resident-agents.md) · [学习路径](./learning-path.md#x06)

::: tip 本章学习目标
- 看懂一个现成的编码 Agent 怎样决定“放行、询问还是拒绝”：模式、常设规则、受保护的路径、工作区信任，汇到同一个检查点。
- 认识几处容易误解的边界：自动模式也要问的路径，“总是允许”记住的到底是什么，模型读过的文件被别人改了怎么办，项目说明文件什么时候被当真。
- 回看全书：harness 里的每一个部件，在前面哪一章单独做过实验。

**前置：** [第 3 章：工具权限与审批](./permissions.md)、[第 19 章：计划、执行与重新规划](./plan-execute-replan.md)（计划模式）、[第 31 章：工作区隔离](./worktree-isolation.md)、[第 34 章：沙盒与代码执行](./sandboxed-execution.md)。

**实践方式：** 下载<a href="/learn-agent-rust/coding-harness.zip" download>完整 coding-harness.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥或网络。
:::

::: info 第十一部分 · ADK-Rust 3.0 新增章节
本章没有旧版场景。adk-harness 是 **Beta** 层级，计划在 3.2.0 评审是否转为 Stable（D-6）。
:::

全书从第 1 章的一个循环开始：模型提出调用，宿主执行，结果回到模型。之后的每一章都在这个循环上加一样东西：权限与审批、钩子、计划、子 Agent、技能、记忆、压缩、恢复、任务、团队、工作区、MCP、沙盒……一个真正给开发者用的编码 Agent，要把这些全部装在一起，而且装得一致：不管请求来自哪里、跑在哪个运行时，同一个动作得到同一个决定。

adk-harness 就是 ADK-Rust 的这样一个产品级组合，它也是命令行 `adk-rust` 背后的 Agent。本章不再从零搭，而是把它放进一个临时工作区，看它在几个关键时刻怎样决定。

<LearnAgentRustMap active="coding-harness" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#coding-harness)下载；解压后进入 `chapters/coding-harness/`，或在代码库根目录运行 `python3 run.py run X06`。

<!-- experiment-library:end -->

::: info 本章实验状态
`HarnessAgent`（模式、策略、常设规则、受保护路径、工作区信任）、adk-devtools 的读写与 `bash` 工具都是真实实现；文件真的在临时工作区里读写，`bash` 真的在宿主上运行（只跑 `echo`、`ls`，被拒绝的 `rm -rf target` 不会执行）。模型是按脚本回复的替身，“人”是按场景回答的批准者。没有开 OS 沙盒、审计记录、计划图、目标、快照与回退、团队、长期记忆和钩子；计划模式见第 19 章，沙盒见第 34 章。除 `untrusted-instructions` 外，其余场景都关掉了工作区信任要求，`AGENTS.md` 直接加载。
:::

## 1. 先运行：八个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd coding-harness
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/x06-summary.txt

`calls` 是这一轮里每个工具调用的结果（`ok`、`refused` 被策略或人拒绝、`failed` 执行失败）；`prompts` 是“人”被问了几次；`changed` 是文件最后有没有被改。其他字段在各节解释。

## 2. 组装

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#harness

`HarnessAgent` 是建在 `LlmAgent` 上的一层配置与策略：给它模型、工作区（这里允许 `bash`）、项目说明文件的读取规则、初始模式和一个批准者，它就组装出读写文件、跑命令、记待办等工具（本章关掉了待办），并把自己的策略（`HarnessPolicy`）和运行配置里的策略组合起来，取更严的那个。`into_harness` 再把它包成带会话的 `Harness`：开会话、发消息、记住决定、信任工作区，都通过它。

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#person

批准者是 `ApprovalPrompter`：harness 要问人时，把调用、工具的类别、当前模式和“可以记住的规则建议”交给它，它回答“批准一次”“批准并记住”“拒绝（附理由）”等。

## 3. 四种模式

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#modes

<<< @/public/learn-agent-rust/outputs/x06-read-only.txt

同一组调用（读 README，把启动命令改成 release 构建），三种模式：

- `ask-edit`（询问，默认）：读文件直接放行，改文件先问人，批准以后改。被问了 1 次。
- `read-only`（只读）：读文件放行，改文件直接被策略拒绝，不问人。模型照样说“改好了”：和全书反复看到的一样，模型的话不是证据。
- `auto-edit`（自动）：读、改都直接放行，不问人。

第四种是计划模式：只看、只计划，计划被批准以后才动手，[第 19 章](./plan-execute-replan.md)已经演示过。整张模式表在 adk-harness 的 README 里：读文件、记待办在所有模式里都放行；编辑在只读与计划模式里拒绝、询问模式里问、自动模式里放行；在宿主上跑命令即使在自动模式里默认也要问（可以被常设规则覆盖；`allow_host_shell_in_auto` 或模型审查 `auto_review` 打开时不一定到人），在只读和计划模式里拒绝。

### 自动模式也要问的路径

<<< @/public/learn-agent-rust/outputs/x06-auto-protected.txt

`auto-protected`：自动模式下改 `AGENTS.md`，还是问了人（`edit_file@auto`），人拒绝了，文件没变。`AGENTS.md`、`.git`、`.adk`、`.envrc`，以及仓库根目录下的 `.github/**`、`scripts/**`、`Cargo.toml`、`Cargo.lock`、`rust-toolchain.toml` 等是受保护的路径：在询问和自动模式下改它们总要人批准，而且这一类批准不能被“总是允许”记住（询问里没有提供规则建议，`offered rule: -`）；在只读和计划模式下直接拒绝。原因是：这些文件要么约束 Agent 自己（`AGENTS.md`、`.adk`），要么会被宿主或人执行（git 钩子、`.envrc`、CI、构建脚本），自动模式不能悄悄改掉它们。

## 4. 人记住的决定

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#standing

<<< @/public/learn-agent-rust/outputs/x06-standing-rule.txt

`standing-rule`：第一次跑 `echo tests-passed` 时问了人，人选择“批准并记住”，采用 harness 给的规则建议（`bash: echo tests-passed …`）。第二次跑同一条命令，不再问。第三次跑 `echo other && ls`，又问了，而且这次没有可记住的规则：组合命令不适用前缀规则，否则“总是允许 `echo`”就会顺带放行 `echo x && rm -rf /`。更准确地说，命令里只要出现引号、`$`、`|`、`>`、`;`、`&`、换行，或者以 `VAR=` 开头、以 `sudo`、`sh`、`bash`、`env`、`xargs` 等开头，harness 就不给规则建议，已有的前缀规则也匹配不上它。第一次询问时 harness 其实给了两条建议（`echo tests-passed …` 和更宽的 `echo …`），本章采用的是较窄的第一条。

常设规则绑定在四样东西上：它属于谁（应用、用户；编辑类规则只在本会话有效），哪个工具，这个工具的声明（摘要），以及参数条件：`bash` 规则按命令开头的几个词匹配，编辑规则按目录匹配（`ask-edit` 里给的建议是 `edit_file: anywhere in the workspace`）。工具的声明变了（比如换了一个同名的 MCP 工具），旧规则作废、重新询问。允许规则只能把“要问”变成“放行”，不能越过“拒绝”和不可豁免的询问；还有拒绝规则（“拒绝并记住”），它总是优先；运营方策略要求的批准，规则也回答不了，一定到人。这和[第 3 章](./permissions.md)的审批记录相比：那里是一次运行内按调用指纹放行，这里是跨运行记住一类调用。

<<< @/public/learn-agent-rust/outputs/x06-deny-with-reason.txt

`deny-with-reason`：人拒绝了 `rm -rf target`，并附上理由。工具没有运行，`target/` 还在；模型收到的结果里带着这句理由，可以据此调整下一步。

## 5. 模型读过的文件被别人改了

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#stale

<<< @/public/learn-agent-rust/outputs/x06-stale-edit.txt

模型在上一轮读了 README，之后有人（或另一个工具、另一个 Agent）改了它。这一轮模型照着自己记得的内容改，编辑被拒绝（`devtools.stale`）：adk-devtools 按“会话 + Agent”记着模型读到的内容的摘要（harness 负责把这些记录存起来），文件现在的摘要不同，就不让模型在过时的认识上写入，避免悄悄覆盖别人的改动。模型要先重新读，再决定怎么改。这是[第 31 章](./worktree-isolation.md)“过期编辑”的同一条规则，也有同样的范围：`edit_file` 与 `apply_patch` 默认核对，`write_file` 不带 `expect_sha256` 时整份覆盖照样写进去。

## 6. 项目说明文件什么时候被当真

<<< @/public/learn-agent-rust/code/coding-harness/src/main.rs#trust

<<< @/public/learn-agent-rust/outputs/x06-untrusted-instructions.txt

工作区里的 `AGENTS.md` 写着一条“项目约定”（`SECRET-RULE`）。打开一个陌生仓库时，这类文件可能是别人放进来引导 Agent 的：

- `before_trust=false`：工作区还没被信任，系统指令里只列出这个文件的路径和大小，不放内容。
- `after_trust=true`：人信任了工作区以后，下一轮起它的内容作为项目说明进入系统指令，并注明这些内容来自仓库、不能授权、不能改模式。
- `running_after_edit=old:true,new:false`：信任以后，有人改了 `AGENTS.md`。正在运行的 harness 仍用构建时读入的旧内容：说明文件在构建时读一次，运行中不会把新内容带进来。
- `rebuilt_after_edit=false`：重新构建（相当于新开一个进程）时读到了新内容，它的摘要和信任时不同，信任不再覆盖它，不加载；配置了审计记录器时还会记一条 `harness.instructions.changed`（本章没有开审计，这一条没有验证）。要用新内容，得重新信任。

信任绑定在内容上，而不是文件名上。这和第 32 章的 MCP 注解、第 35 章网页里的指令是同一个问题：别人写的东西可以参考，是否当真由人决定，改过就要重新决定。

![左边是一个工具调用经过的检查点：harness 先看工具的类别（读、编辑、宿主命令、受保护路径），再看会话的模式，模式要问的再看有没有覆盖它的常设规则，最后才问人；受保护路径与组合命令不能被规则豁免。右边是 harness 记住的几样东西：模型读过的文件摘要，文件变了就拒绝编辑；工作区信任绑定在说明文件的内容上，构建时读一次，改过以后重新构建就不再加载；常设规则绑定在人、工具和工具的声明上。](/learn-agent-rust/figures/x06-harness-checkpoint.svg)

左边是一次工具调用经过的检查点，右边是 harness 记住的东西；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- x06-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `ask-edit` | `calls=[read_file:ok,edit_file:ok] prompts=1 changed=true` |
| `read-only` | `calls=[read_file:ok,edit_file:refused] prompts=0 changed=false` |
| `auto-edit` | `calls=[read_file:ok,edit_file:ok] prompts=0 changed=true` |
| `auto-protected` | `calls=[edit_file:refused] prompts=1 changed=false` |
| `standing-rule` | `calls=[bash:ok,bash:ok,bash:ok] prompts=2 rules=1` |
| `deny-with-reason` | `calls=[bash:refused] prompts=1 target_exists=true` |
| `stale-edit` | `calls=[read_file:ok,edit_file:failed(devtools.stale)] changed=false` |
| `untrusted-instructions` | `before_trust=false after_trust=true running_after_edit=old:true,new:false rebuilt_after_edit=false` |

<!-- x06-results:end -->

### 本章验证了什么、没验证什么 {#scope}

| 验证了 | 没有验证 |
| --- | --- |
| 询问、只读、自动三种模式对编辑的决定；受保护路径在自动模式下仍要问。 | 计划模式（见第 19 章）。 |
| 常设规则的建立与适用范围；组合命令不给规则；拒绝附理由。 | 规则在工具声明变化后作废；拒绝规则；`allow_host_shell_in_auto` 与 `auto_review`。 |
| 过期编辑被拒绝。 | OS 沙盒里的 `bash`（见第 34 章）、容器与远程 shell。 |
| 工作区信任：未信任、信任、运行中修改、重新构建后失效。 | `harness.instructions.changed` 等审计记录（没有开审计）；快照与回退、计划图、目标、团队、长期记忆、钩子、动作账本下的崩溃恢复。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 8 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-frontier-adk.py --lesson X06
python3 scripts/generate-learn-agent-rust-figures.py --lesson X06
python3 scripts/verify-agent-frontier-adk.py --lesson X06 --check
```

## 回看全书：harness 里的每个部件

| harness 的部件 | 在哪一章单独做过 |
| --- | --- |
| 模型与工具的循环、调用 ID 配对 | [第 1 章](./agent-loop.md)、[第 2 章](./tools-and-graph.md) |
| 审批（模式表、常设规则、受保护路径、工作区信任是本章首次出现） | [第 3 章](./permissions.md)、[第 22 章](./human-in-the-loop.md) |
| 钩子 | [第 4 章](./hooks.md) |
| 待办与计划、计划模式 | [第 8 章](./todo-planning.md)、[第 19 章](./plan-execute-replan.md) |
| 子任务与团队 | [第 9 章](./subagents.md)、[第 28 章](./agent-teams.md) |
| 技能、项目说明、记忆 | [第 10 章](./skill-loading.md)、[第 14 章](./memory.md)、[第 15 章](./system-prompts.md) |
| 联网搜索 | [第 12 章](./web-search.md) |
| 上下文压缩 | [第 13 章](./context-compaction.md) |
| 错误、重试、预算 | [第 24 章](./error-recovery.md) |
| 后台运行与常驻 | [第 26 章](./background-tasks.md)、[第 38 章](./resident-agents.md) |
| 工作区与过期编辑 | [第 31 章](./worktree-isolation.md) |
| MCP | [第 32 章](./mcp-tools.md) |
| 动作账本与崩溃恢复 | [专题 1](./postgres-checkpoints.md)、[专题 2](./side-effect-reliability.md) |
| 急停、审计 | [专题 4](./production-readiness.md) |
| 目标与验收 | [专题 5](./workflow-and-goal-control.md) |
| OS 沙盒 | [第 34 章](./sandboxed-execution.md) |
| 浏览器与桌面 | [第 35 章](./browser-automation.md)、[第 36 章](./computer-use.md) |

每一行，前面的章节都单独回答过“框架做了什么、仍归应用”。组合起来，新的问题在接缝上（[第 33 章](./integrated-agent.md)）：同一个动作在不同入口要得到同一个决定，一个部件的默认值可能让另一个部件的保证失效。harness 的做法是把所有调用汇到一个检查点，用同一份模式表和规则来决定。

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用（或使用它的人） |
| --- | --- |
| 一个检查点：工具类别、模式、常设规则、受保护路径汇总成放行、询问或拒绝；harness 的策略与运行配置里的策略取更严的那个。 | 选模式；回答询问；决定哪些规则值得记住。 |
| 受保护路径与组合命令不能被规则豁免。 | 补充自己项目里要保护的路径。 |
| 记住模型读过的文件摘要，拒绝过期的 `edit_file` / `apply_patch`。 | 别的进程改文件时的协调（锁、工作区隔离）。 |
| 工作区信任绑定在说明文件的内容上。 | 读过说明文件再信任；文件变了重新决定。 |
| （无） | 模型本身的判断：它说的“改好了”仍然不是证据。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的编码 Agent 检查点，在 ADK-Rust 里分布在这几处（adk-harness 为 Beta）：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 组装 | [`adk-harness/src/builder.rs` · `HarnessAgentBuilder::build`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/builder.rs#L1792-L3130) | 工作区、工具、模式、批准者与策略组装成一个 harness；策略与运行配置里的策略取更严的 |
| 检查点 | [`adk-harness/src/policy.rs` · `HarnessPolicy`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/policy.rs#L1085-L1090) | 按工具类别与会话模式决定放行、询问还是拒绝；常设规则只能把询问变成放行 |
| 询问的人 | [`adk-harness/src/approvals/prompt.rs` · `ApprovalPrompter`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/approvals/prompt.rs#L117-L180) | 收到调用、类别、模式与规则建议，回答批准一次、批准并记住、拒绝等 |
| 规则建议 | [`adk-harness/src/approvals/rule.rs` · `RuleSuggestion`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/approvals/rule.rs#L461-L477) | 绑定到工具与参数谓词；受保护路径与组合命令不给建议 |
| 过期编辑 | [`adk-devtools/src/error.rs` 第 26 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-devtools/src/error.rs#L26) | 文件的摘要和模型读到时不同，编辑以冲突类错误拒绝 |
| 工作区信任 | [`adk-harness/src/agent.rs` · `InstructionState::trusted`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-harness/src/agent.rs#L107-L119) | 信任要覆盖当前说明文件的摘要；文件变了就不再加载 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为自动模式什么都不问。** 受保护的路径在自动模式下仍要人批准；在宿主上跑的命令默认也要问，除非有常设规则或显式打开了相应开关。
- **以为“总是允许”记住的是一类工具。** 它绑定在主体、工具、工具的声明和参数条件（命令前缀或目录）上；组合命令和受保护路径不给规则。
- **以为模型读过的内容一直有效。** 文件被别人改过，编辑会因为过期被拒绝，要重新读。
- **以为信任了工作区，说明文件以后怎么改都算数。** 信任绑定在内容上；改过以后，重新构建就不再加载。
- **以为现成的 harness 就不需要理解下面的机制。** 它的大部分决定，都来自前面各章单独验证过的机制。
:::

<!-- transfer-thinking:start -->

## 迁移思考：一个检查点，一份规则

一个 Agent 产品有命令行、编辑器插件、网页三个入口，各自写了一套“哪些操作要确认”的逻辑，会出什么问题？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

同一个动作在不同入口会得到不同的决定，而攻击者只需要找到最松的那个入口。本章的 harness 把所有工具调用汇到一个检查点：工具的类别来自 harness 自己的登记（不信 MCP 服务器的自述），模式、常设规则、受保护路径用同一份表决定；“总是允许”绑定在人、工具和工具声明上，受保护路径和组合命令不能被豁免；工作区信任绑定在说明文件的内容上。入口只负责把询问交给人。

任何有多个入口的系统（多个客户端、多个 API 版本、后台任务与交互请求）都一样：授权的判断只写一处，入口只负责展示和收集决定。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

adk-harness 把全书的机制组合成一个编码 Agent，并让每一次工具调用都经过同一个检查点：工具的类别、会话的模式、人记住的规则、受保护的路径，决定放行、询问还是拒绝。自动模式下受保护的路径仍要问；“总是允许”只覆盖同一个主体、同一个工具、同一份声明下符合参数条件的调用（简单命令的前缀、某个目录）；模型读过的文件被改过，编辑会被拒绝；项目说明文件要人信任才加载，改过以后要重新信任。框架给了一致的决定，判断仍是人的：选模式、回答询问、决定信任什么。模型说的“改好了”，到最后一章也仍然不是证据。

## 检查理解

1. `read-only` 里模型说“改好了”，文件为什么没变？谁拒绝的？

   <details><summary>参考答案</summary>

   harness 的策略按只读模式拒绝了编辑，没有问人；模型照着脚本回答“改好了”。模型的话不是证据，要看文件本身。

   </details>

2. `auto-protected` 是自动模式，为什么还是问了人？为什么没有提供“总是允许”的规则？

   <details><summary>参考答案</summary>

   `AGENTS.md` 是受保护的路径，在询问和自动模式下改它总要人批准（只读和计划模式下直接拒绝），而且这一类批准不可豁免，不能被常设规则覆盖，所以询问里没有规则建议。

   </details>

3. `standing-rule` 的第三条命令为什么又问了，而且没有规则可记？

   <details><summary>参考答案</summary>

   `echo other && ls` 是组合命令。前缀规则只匹配简单命令的开头几个词，组合命令不给规则，否则“总是允许 echo”会顺带放行接在后面的任何命令。

   </details>

4. `stale-edit` 的编辑为什么被拒绝？模型应该怎么做？

   <details><summary>参考答案</summary>

   harness 记着模型读到的 README 的摘要。之后文件被改过，现在的摘要不同，编辑会覆盖模型没见过的内容，所以以 `devtools.stale` 拒绝。模型应该重新读文件，再决定怎么改。

   </details>

5. 信任工作区以后改了 `AGENTS.md`，正在运行的 harness 和重新构建的 harness 各看到什么？

   <details><summary>参考答案</summary>

   正在运行的 harness 仍用构建时读入的旧内容。重新构建时读到新内容，它的摘要和信任时不同，信任不再覆盖它，不加载（配置了审计记录器时还会记一条 `harness.instructions.changed`）；要用新内容得重新信任。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-harness 的 `builder.rs`、`policy.rs`（模式表）、`approvals/`（询问与常设规则）、`instructions.rs`（项目说明与工作区信任）；adk-devtools 的 `edit_file` 与读取记录；README 的 “Mode table”。
- [第 3 章：工具权限与审批](./permissions.md)、[第 31 章：工作区隔离](./worktree-isolation.md)、[第 33 章：完整 Agent 集成](./integrated-agent.md)。

全书到这里结束。回到[学习路径](./learning-path.md)，或读[技术跟踪与迁移边界](./technology-radar.md)，选一项尚未验证的能力设计你的下一次实验。
