---
title: "第 31 章：工作区隔离"
description: "给每项代码任务开一个 git worktree 并绑定目录、分支与租约；Agent 只拿到限定在自己目录里的 ADK-Rust 开发工具集（adk-devtools，Beta），越界、符号链接、只读、过期编辑都被拒绝，写之前核对租约；没提交或没合入的工作保留目录，合入后才回收。"
pageClass: learn-agent-rust-course
prev:
  text: 第 30 章 · 自主任务领取
  link: /learn-agent-rust/autonomous-workers
next:
  text: 第 32 章 · MCP 外部工具
  link: /learn-agent-rust/mcp-tools
---

# 第 31 章：工作区隔离

[课程总览](./index.md) · [上一章](./autonomous-workers.md) · [学习路径](./learning-path.md#r18) · [下一章](./mcp-tools.md)

::: tip 本章学习目标
- 区分 worktree 目录、分支、索引与共享的 git 数据各管什么，把一项任务绑定到“目录 + 分支 + 租约”。
- 用 ADK-Rust 的开发工具集把 Agent 关在自己的目录里：路径与符号链接越界、只读、过期编辑都被拒绝，bash 关闭；写之前核对租约。
- 回收前先判断成果：没提交、没合入的工作保留目录；明确合入以后才回收目录，分支保留；隔离挡不住合并冲突。

**前置：** [第 3 章：工具权限与审批](./permissions.md)、[第 30 章：自主任务领取](./autonomous-workers.md)（`LeaseStore` 与纪元）。

**实践方式：** 下载<a href="/learn-agent-rust/worktree-isolation.zip" download>完整 worktree-isolation.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；需要本机有 git，无需模型密钥。
:::

::: warning adk-devtools 是 Beta
本章用到的 `adk-devtools`（`Workspace`、`DevToolset`）在 ADK-Rust 3.0 里标为 Beta，接口可能在后续版本变化。本章只用它最基本的部分：工作区根目录、只读、关闭 bash、路径检查与读写记录。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版只用 Rust 标准库调用 git，自己写工作区管理器：绑定记录、固定的“owner + epoch”凭据、写工具、五项回收检查、写入线程的回收，可从 git 标签 `learn-agent-rust-v1` 取得。新版的 worktree 管理与回收检查仍是应用代码（ADK-Rust 不管 git worktree）；Agent 的文件工具换成 adk-devtools 的 `DevToolset`，所有权换成第 30 章的 `LeaseStore`。[对应表](#old-scenarios)列出了场景的变化。
:::

两项代码任务同时要改同一个 `README.md`：alpha 想写一行，beta 想写另一行。如果它们共用一个目录，后保存的会覆盖先保存的；即使 alpha 只想提交自己的改动，暂存区里也可能混进了 beta 的内容。

上一章回答了“谁有权领这项任务”。这一章再给每项任务一个明确的落脚点：独立的目录、分支与索引，Agent 的工具只能碰这个目录；任务结束以后，根据实际成果决定这个目录留着还是收回。

<LearnAgentRustMap active="worktree-isolation" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#worktree-isolation)下载；解压后进入 `chapters/worktree-isolation/`，或在代码库根目录运行 `python3 run.py run R18`。

<!-- experiment-library:end -->

::: info 本章实验状态
git worktree 的创建、合入与回收调用真实 git；每个场景只在临时目录里建一个专用仓库，git 命令清空继承的环境变量（只留 `PATH`），用空的全局配置、不读系统配置、没有钩子、提交时间固定。轨迹里临时目录的绝对路径写成 `LAB`。`DevToolset` 的路径检查、只读、读写记录与 `LeaseStore` 都是 ADK-Rust 的真实实现。模型是按规则回复的替身，一个进程；bash 关闭，提交与合入由应用代替 Agent 完成。
:::

## 1. 先运行：十二个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd worktree-isolation
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/r18-summary.txt

`calls` 是 Agent 每次工具调用的结果，写成“工具:状态或错误码”；`retire` 是回收 alpha 的结果（`-` 表示这个场景不回收）；`worktrees` 是场景结束时还在的 worktree（`repository` 是主仓库）；`branches` 是分支；`main_readme` 是主仓库的 README 有没有被改。

## 2. 开一个 worktree，绑定任务

<<< @/public/learn-agent-rust/code/worktree-isolation/src/main.rs#manager

一个 worktree 是同一个仓库的另一份检出：有自己的目录、自己的 `HEAD` 和索引，和主仓库共用对象库与分支名。管理器先检查任务名（只许小写字母、数字和连字符，防止 `../x` 这样的名字把目录开到别处），再向 `LeaseStore` 获取资源 `worktree:alpha` 的租约，取到了才开 `workspaces/alpha`、新建分支 `task/alpha`，三样记在一条绑定里。目录已经存在就拒绝，不去复用也不覆盖：

<<< @/public/learn-agent-rust/outputs/r18-existing-path.txt

`workspaces/alpha` 里已经有别人的 `notes.txt`，管理器拒绝在这里开 worktree，那份笔记原样还在。

git 命令都经过一个包装：

<<< @/public/learn-agent-rust/code/worktree-isolation/src/main.rs#git

## 3. 两项任务，各改各的

<<< @/public/learn-agent-rust/code/worktree-isolation/src/main.rs#agent

每项任务的 Agent 只有一个工具集：`DevToolset`，工作区根目录就是它自己的 worktree。bash 要两处都允许才会出现：`Workspace` 默认就不允许，`DevToolset` 这里又用 `with_bash(false)` 关了一次。

<<< @/public/learn-agent-rust/outputs/r18-parallel.txt

两个 Agent 都写了 `README.md`，写的是各自目录里的那一份；主仓库的 README 没变。目录、索引都是分开的，所以谁也不会覆盖谁，提交时也不会混进对方的改动。

## 4. 关在自己的目录里

**越界。** `path-escape` 里 alpha 先试着写 `../beta/README.md`，再试着写一个绝对路径，最后写自己目录里的 `notes/alpha.md`：

<<< @/public/learn-agent-rust/outputs/r18-path-escape.txt

前两次都是 `devtools.path_escape`，beta 的 README 和主仓库都没变；第三次在自己目录里，写成了。绝对路径本身不是问题，指向根目录以内的绝对路径照样可以写；被拒绝的是跑出根目录的路径。

**符号链接。** `symlink-escape` 里有人在 alpha 的目录里放了一个指向 beta 目录的链接 `shared`。路径 `shared/README.md` 按字面看在 alpha 的目录里，可 `DevToolset` 会沿着链接找到真实目标，发现它跑出了根目录，同样拒绝。只按字面检查路径挡不住这一招。

**只读与 bash。** `read-only` 给审查用的 Agent 一个只读工作区：

<<< @/public/learn-agent-rust/outputs/r18-read-only.txt

读文件成功；写文件和 bash 根本不在它的工具列表里（`Tool write_file not found`）。只读工作区不提供写文件、编辑、打补丁这几个工具，bash 关闭时也不提供 bash，模型看到的工具和工作区允许的一致。

**过期编辑。** `stale-edit` 里 alpha 先读了 README；在它动手之前，有人在旁边改了这个文件；alpha 按读到的内容去编辑：

<<< @/public/learn-agent-rust/outputs/r18-stale-edit.txt

`devtools.stale`：工具集每次读写都按“会话 + Agent”记下文件的 sha256。`edit_file` 要求这个 Agent 在这个会话里读过这个文件（没读过是 `devtools.not_read`），而且文件和读到时一样，否则拒绝、要求重新读。别人的改动没有被覆盖。要注意，`write_file` 默认不做这个检查，整份覆盖照样会写进去，除非调用时带上期望的 `expect_sha256`；本章的 `parallel`、`stale-lease` 用的就是不带检查的整份写入。读写记录默认存在这个 `Workspace` 自己的内存里，进程退出就没了，要跨进程得用 `with_read_ledger` 换成持久的。

## 5. 写之前核对租约

<<< @/public/learn-agent-rust/code/worktree-isolation/src/main.rs#policy

工具集管得了“能写哪里”，管不了“现在还轮不轮得到你写”。本章用一个工具策略补上：写文件、编辑、打补丁之前，查调用者手里的租约是不是这个目录的当前租约。

<<< @/public/learn-agent-rust/outputs/r18-stale-lease.txt

alpha 的执行者（runner-1）30 秒的租约过期了，另一个执行者 runner-9 获取了这个目录的租约（接管），纪元 2。旧的 Agent 这时再写，被策略拒绝（`status=refused`，理由里的 `lease.stale_epoch` 是本章策略借用框架的错误码写的），文件没变。这和第 30 章是同一条规则：所有权要在写入处核对。这里核对发生在工具调用之前，不在写入端，核对和写入之间仍有一个很短的窗口；要完全挡住，写入端得自己认纪元。

`expired-renew` 是另一种情况：租约过期了，但没人获取。第 30 章讲过，过期不等于作废，`current()` 这时查不到持有者，原持有者续租仍会成功。所以策略在查不到持有者时先替它续租，续上了就放行：

<<< @/public/learn-agent-rust/outputs/r18-expired-renew.txt

## 6. 回收前，先判断成果

任务结束时调用第 2 节代码里的 `retire`：先放下租约，然后逐项检查。先放租约，是为了让 Agent 之后的写入都被工具策略拒绝，检查时文件不会再变；代价是保留下来的目录此时没有持有者，谁再来获取都会拿到新纪元，真实系统里可以把它交给一个“待评审”的持有者。

| 场景 | 状态 | 结果 |
| --- | --- | --- |
| `dirty` | alpha 改了文件，没提交 | 保留目录：有没提交的改动 |
| `unmerged` | 提交到了 `task/alpha`，还没合进 `main` | 保留目录：分支没合入 |
| `accepted` | 提交并合进了 `main` | 删掉 `workspaces/alpha`，分支 `task/alpha` 保留 |

“合进了 `main`”用 `git merge-base --is-ancestor task/alpha main` 判断，严格说是“分支上的提交都已经在 `main` 里”；一个没有新提交的分支也满足这一条。

<<< @/public/learn-agent-rust/outputs/r18-accepted.txt

回收只删目录，不删分支：成果已经在 `main` 里，分支留着可以追溯。没提交的改动删了目录就找不回来，所以保留；提交了还没合入的工作，删目录其实不会丢提交（分支还在），保留它是因为这份工作还没被接收，留着方便继续改或评审。另外，`git worktree remove` 会连同被忽略的文件一起删掉，本章没有演示这一点。

## 7. 隔离挡不住合并冲突

`conflict` 里 alpha、beta 改的是 README 的同一行，各自在自己的目录里都很顺利。合入时：

<<< @/public/learn-agent-rust/outputs/r18-conflict.txt

alpha 先合入；beta 再合入就冲突了，管理器放弃这次合并（`merge --abort`），留下说明。本章直接在主仓库的检出里合并；真实系统最好用一个专门的集成 worktree，免得放弃合并时碰到主检出里没提交的改动。目录隔离让两项任务互不打扰地做完，但它们改的是同一个仓库的同一处，最后总要有人决定怎么合。这一步属于评审与集成，不是工作区管理器替你做的事。

![左边是隔离执行：应用为每项任务开一个 git worktree 并绑定目录、分支与租约，已存在的目录拒绝；Agent 只拿到限定在自己目录里的开发工具集，越界、符号链接、只读与 bash 都被挡住；写之前工具策略核对租约纪元。右边是回收检查：有没提交的改动或提交了还没合入都保留目录，已经在 main 里才删目录、保留分支，合入时仍可能冲突。](/learn-agent-rust/figures/r18-isolate-and-retire.svg)

左边是隔离执行，右边是回收检查；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- r18-results:start -->

| 场景 | Agent 的工具调用 | 回收 | 仍在的 worktree | 主仓库 README |
| --- | --- | --- | --- | --- |
| `parallel` | `[write_file:ok,write_file:ok]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `existing-path` | `[]` | `-` | `[repository]` | `unchanged` |
| `path-escape` | `[write_file:devtools.path_escape,write_file:devtools.path_escape,write_file:ok]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `symlink-escape` | `[write_file:devtools.path_escape]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `read-only` | `[read_file:ok,write_file:not_run,bash:not_run]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `stale-edit` | `[read_file:ok,edit_file:devtools.stale]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `stale-lease` | `[write_file:refused]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `expired-renew` | `[write_file:ok]` | `-` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `dirty` | `[write_file:ok,write_file:ok]` | `kept:dirty` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `unmerged` | `[write_file:ok,write_file:ok]` | `kept:unmerged` | `[repository,workspaces/alpha,workspaces/beta]` | `unchanged` |
| `accepted` | `[write_file:ok,write_file:ok]` | `removed` | `[repository,workspaces/beta]` | `changed` |
| `conflict` | `[write_file:ok,write_file:ok]` | `removed` | `[repository,workspaces/beta]` | `changed` |

<!-- r18-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（标准库 + git） | 新版（ADK-Rust + git） | 变化 |
| --- | --- | --- |
| `parallel` | `parallel` | 写文件改由 `DevToolset` 完成。 |
| `existing-path` | `existing-path` | — |
| `stale` | `stale-lease` | 固定的 owner + epoch 换成 `LeaseStore` 的租约，在工具策略里核对。 |
| `denied` | （无） | 旧版按权限标志拒绝开工作区，新版没有这一步。 |
| `invalid-task` | （无） | 任务名检查在管理器里（只许小写字母、数字和连字符），没有单独的场景。 |
| （无） | `path-escape`、`symlink-escape`、`read-only` | 新增：越界、符号链接、只读由 `DevToolset` 拒绝。 |
| （无） | `stale-edit`、`expired-renew` | 新增：读过以后文件变了，编辑被拒绝；过期而没人获取的租约续上后照样能写。 |
| `tracked`、`staged`、`untracked` | `dirty` | 回收检查合成“有没提交的改动”（`git status --porcelain`）。 |
| `unmerged` | `unmerged` | — |
| `accepted` | `accepted` | 旧版本地 fast-forward，新版 `merge --no-ff`。 |
| `conflict` | `conflict` | 旧版保留冲突现场、回收返回 `target_dirty`；新版放弃这次合并并留下说明。 |
| `clean`、`ignored`、`busy`、`duplicate`、`branch-exists`、`unknown`、`locked`、`wrong-branch` | （无） | 忽略文件、写入线程未结束、重复绑定、分支已存在、任务名校验、锁定的 worktree 等检查本章没有演示。 |
| 19 个场景、旧版回归测试 | 12 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 12 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R18
python3 scripts/generate-learn-agent-rust-figures.py --lesson R18
python3 scripts/verify-agent-longrun-adk.py --lesson R18 --check
```

## 框架替你做了什么、没做什么

| 框架做了（adk-devtools 为 Beta） | 仍归应用 |
| --- | --- |
| 工作区根目录内的路径检查，沿符号链接找真实目标。 | 开 worktree、绑定任务与目录、目录已存在就拒绝。 |
| 只读工作区不提供写工具；bash 默认关闭。 | 决定哪些 Agent 只读、哪些能写；打开 bash 前想清楚它能碰到什么。 |
| 读写记录 sha256，过期编辑被拒绝（整份写入要带 `expect_sha256` 才检查）。 | 写之前核对租约（本章的工具策略）；提交、合入与评审。 |
| `LeaseStore`：目录的租约与纪元。 | 回收前的检查：有没提交、有没合入；只删目录，保留分支；保留下来的目录交给谁。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的工作区沙箱、开发工具集与租约，在 ADK-Rust 里分布在这几处（adk-devtools 为 Beta）：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 工作区 | [`adk-devtools/src/workspace.rs` · `Workspace`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-devtools/src/workspace.rs#L35-L52) | 根目录、能不能写、能不能用 bash、bash 超时、排除的机密文件；所有路径都相对根目录解析 |
| 路径不能越界 | [`adk-devtools/src/workspace.rs` · `Workspace::resolve_target`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-devtools/src/workspace.rs#L388-L403) | 先按字面检查有没有跑出根目录，再沿符号链接找到真实目标，仍须在根目录里 |
| 工具集按权限裁剪 | [`adk-devtools/src/toolset.rs` · `DevToolset`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-devtools/src/toolset.rs#L19-L22) | 只读工作区不提供写文件、编辑、打补丁；bash 关闭时不提供 bash；模型看到的工具和工作区允许的一致 |
| 读过以后又变了 | [`adk-devtools/src/tools/edit.rs` 第 225 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-devtools/src/tools/edit.rs#L225) | 编辑要求同一会话、同一 Agent 读过这个文件，且文件和读到时一样；否则是 `devtools.not_read` 或 `devtools.stale` |
| 目录的租约 | [`adk-core/src/lease.rs` · `LeaseStore`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/lease.rs#L71-L97) | 每次授予纪元加一；本章在工具策略里核对调用者手里的纪元仍是当前的 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为按字面检查路径就够了。** 符号链接可以指向任何地方；要沿链接找到真实目标再检查。
- **以为隔离了目录就隔离了一切。** 两个 worktree 共用对象库和分支名；打开 bash 以后，数据库、端口、缓存和凭据都是共享的。
- **以为任务结束就可以删目录。** 没提交、没合入的工作删了就找不回来；回收前逐项检查。
- **回收时连分支一起删。** 成果合入以后分支仍有追溯价值；本章只删目录。
- **以为隔离能避免冲突。** 各改各的只是推迟了冲突，合入时仍要有人决定。
:::

<!-- transfer-thinking:start -->

## 迁移思考：文件隔离没有隔离全部世界

两项任务各有一个 worktree，DevToolset 也把 Agent 关在自己的目录里。它们还会在哪里互相影响？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

目录隔离只管文件：两个 worktree 共用同一个对象库和分支命名空间，合入时照样冲突；如果打开 bash，命令可以碰到数据库、端口、缓存和凭据。所以本章关掉 bash、给目录配租约、合入另做一步，回收前逐项检查。

隔离清单要随操作范围扩展：先列出两项任务共享的所有东西（存储、网络、凭据、外部服务），再决定哪些要隔离、哪些要排队。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

给每项代码任务开一个 git worktree，绑定目录、分支与租约；Agent 只拿到限定在自己目录里的开发工具集，越界、符号链接、只读和过期编辑都被拒绝，bash 关闭，写之前核对租约。任务结束时先判断成果：有没提交的改动、没合入的提交都保留目录，明确合入以后才回收目录、保留分支。目录隔离让任务互不打扰地做完，但挡不住合入时的冲突，也挡不住 bash 能碰到的那些共享资源。

## 检查理解

1. `symlink-escape` 里路径 `shared/README.md` 按字面在 alpha 的目录里，为什么还是被拒绝？

   <details><summary>参考答案</summary>

   `shared` 是指向 beta 目录的符号链接。工具集沿着链接找到真实目标，发现它在 alpha 的根目录之外，于是拒绝。

   </details>

2. `read-only` 里审查 Agent 调用 `write_file`，为什么得到的是“工具不存在”而不是“没有权限”？

   <details><summary>参考答案</summary>

   只读工作区的工具集根本不提供写文件、编辑、打补丁这几个工具，模型看到的工具列表里就没有它们。

   </details>

3. `stale-lease` 里旧的 Agent 为什么写不进去？这个检查有什么局限？

   <details><summary>参考答案</summary>

   它手里的租约是纪元 1，目录的当前租约已经是 runner-9 的纪元 2，工具策略拒绝了这次写。局限是核对发生在工具调用之前，不在写入端，核对和写入之间仍有很短的窗口。如果只是过期、没人获取（`expired-renew`），策略会替它续租并放行。

   </details>

4. `unmerged` 里 alpha 已经提交了，为什么还不回收目录？

   <details><summary>参考答案</summary>

   提交还在 `task/alpha` 上，没有合进 `main`。这时删目录不会丢提交（分支还在），但这份工作还没被接收，保留目录方便继续改或评审。

   </details>

5. 两个任务各有自己的 worktree，`conflict` 里为什么还会冲突？

   <details><summary>参考答案</summary>

   它们改的是同一个仓库同一个文件的同一行。目录隔离只让它们各自做完，不改变它们要合进同一个 `main` 的事实。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-devtools 的 `Workspace` 与 `DevToolset`（Beta），`LeaseStore`。
- [Git worktree](https://git-scm.com/docs/git-worktree)：独立的 HEAD 与索引、共享的引用与移除规则。
- [Git merge-base](https://git-scm.com/docs/git-merge-base)：`--is-ancestor` 判断一个分支是否已经合入。

下一章：[第 32 章：MCP 外部工具](./mcp-tools.md)。把执行范围从本地工具扩展到外部服务时，继续核对工具身份、连接和生命周期。
