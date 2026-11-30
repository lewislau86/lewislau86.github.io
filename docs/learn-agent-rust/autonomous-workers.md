---
title: "第 30 章：自主任务领取"
description: "几个工作者进程各跑一个 ADK-Rust 3.0 的 DurableWorker，从同一个 SQLite 运行队列领取：一次只给一个进程、心跳续租、被杀或卡住后由别的进程接管；卡住的旧执行者醒来什么都写不进会话，但工具里已经发出的写照样落地，所以应用资源要用 LeaseStore 的纪元，在写入端挡住旧持有者。"
pageClass: learn-agent-rust-course
prev:
  text: 第 29 章 · 团队协作协议
  link: /learn-agent-rust/team-protocols
next:
  text: 第 31 章 · 工作区隔离
  link: /learn-agent-rust/worktree-isolation
---

# 第 30 章：自主任务领取

[课程总览](./index.md) · [上一章](./team-protocols.md) · [学习路径](./learning-path.md#r17) · [下一章](./worktree-isolation.md)

::: tip 本章学习目标
- 让几个工作者进程从同一个运行队列自己认领工作：一次只给一个进程，活着的执行者靠心跳续租，别人认领不走。
- 验证执行者被杀、被卡住以后，别的进程什么时候接管、接着做什么，旧执行者醒来以后还能写进什么。
- 分清框架挡得住的写（运行队列、会话事件）和挡不住的写（工具已经发出去的外部写入），用 `LeaseStore` 的纪元在写入端挡住旧持有者。

**前置：** [第 25 章：持久化任务系统](./task-system.md)（纪元与接管）、[第 26 章：后台任务](./background-tasks.md)（`DurableWorker`）。

**实践方式：** 下载<a href="/learn-agent-rust/autonomous-workers.zip" download>完整 autonomous-workers.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥，SQLite 随工程编译（需要 C 编译工具）。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 rusqlite 自己写领取队列：`BEGIN IMMEDIATE` 里选出并标记任务、执行者身份加领取代次、租约续期与过期接管、旧代次拒写、有限领取次数，以及独立业务库里的重放与去重，可从 git 标签 `learn-agent-rust-v1` 取得。新版的认领、续租、接管、旧纪元拒写都交给 ADK-Rust 的 `SqliteRunStore` 与 `DurableWorker`；应用自己的资源用 `LeaseStore`。[对应表](#old-scenarios)列出了场景的变化。
:::

第 26 章的工作者在一个进程里跑。现在用户的代码库多了，一台机器上起了几个工作者进程，都盯着同一个队列：“扫描 api 并写报告”。

几个进程同时看到这一条，会不会都动手？一个进程扫描到一半被运维杀掉了，这一条由谁接着做、什么时候接？更麻烦的是没死、只是卡住的进程：它停了十几秒，别人已经接管做完了，它醒过来以后，接着把自己那一半做完、把结果写回去，会发生什么？

第 25 章已经从运行队列这一层回答过一部分：认领时纪元加一，旧纪元的写入被拒。这一章让真正的工作者进程去跑，看框架在哪些地方把旧执行者挡住，又在哪里挡不住。

<LearnAgentRustMap active="autonomous-workers" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#autonomous-workers)下载；解压后进入 `chapters/autonomous-workers/`，或在代码库根目录运行 `python3 run.py run R17`。

<!-- experiment-library:end -->

::: info 本章实验状态
工作者场景里，每个工作者都是程序另起的一个子进程，各跑一个 ADK-Rust 的 `DurableWorker`；运行队列、会话、动作账本都是真实的 SQLite 实现，放在同一个文件里共用。这些场景用真实时钟和 2 秒的租约，进程被杀用 SIGKILL，“卡住”是工具里同步等待、整个进程停住。轨迹只打印与进程先后无关的结果，连跑两次逐字节相同。租约场景用 `SqliteLeaseStore` 和注入的时钟：摘要和轨迹里每一步的时刻写在脚本里，`lease` 子命令由命令行 `--at` 给出。模型是按规则回复的替身，扫描工具写真实文件。几个进程都在同一台机器上，没有演示多机和网络分区。
:::

## 1. 先运行：八个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd autonomous-workers
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。工作者场景要等租约真的过期，全部跑完约 10 秒。

<<< @/public/learn-agent-rust/outputs/r17-summary.txt

前五行是工作者场景：`runs` 是运行最后的状态，写成“状态@尝试次数:回答的开头”；`scans` 是扫描工具开始了几次，`reports` 是报告文件写了几次（都按工具自己记的效果日志数）。后三行是租约场景：`grants` 是每次授予的“持有者:纪元”，`refused` 是被拒的操作数，`report` 是报告最后停在谁、哪个纪元。

## 2. 每个进程一个工作者，共用一个文件

<<< @/public/learn-agent-rust/code/autonomous-workers/src/main.rs#stores

<<< @/public/learn-agent-rust/code/autonomous-workers/src/main.rs#worker

每个工作者进程打开同一个 SQLite 文件，建自己的 `DurableWorker`。租约 2 秒，框架每 `租约/3`（约 0.67 秒）心跳一次。`worker_process` 调用 `run_next`：认领一个运行，交给 Agent 执行到这次尝试结束。没得认领时它返回 `None`；中途丢了租约，它也返回 `None`，所以程序看这个进程里的扫描有没有开始过，来区分这两种情况。

接管要用到三样东西：运行队列（谁在做、第几个纪元）、会话（做到哪了）、动作账本（哪些写操作开始了却没有结果）。第 26 章它们在一个进程的内存里；这里换成 SQLite，别的进程才读得到。

## 3. 四个进程抢一个运行

`race` 入队一个运行，同时起四个工作者进程，每个认领一次：

<<< @/public/learn-agent-rust/outputs/r17-race.txt

一个进程认领到并做完，另外三个都没得认领。谁认领到每次可能不同，所以轨迹只打印数目。认领是运行队列的一次原子操作：SQLite 用 `BEGIN IMMEDIATE` 保证同一时刻只有一个写者，查出可认领的运行和把它标成“执行中、纪元加一”在同一个事务里（第 25 章）。`share-queue` 是三个进程一直认领到队列空：六个运行各做了一次，没有一个被做两遍（轨迹只打印总数，不打印每个进程分到几个）。

## 4. 活着就续租

`renewal` 的扫描要 5 秒，比 2 秒的租约长。扫描进行到 2.5 秒时，另起 worker-b 来认领：

<<< @/public/learn-agent-rust/outputs/r17-renewal.txt

worker-b 认领不到：worker-a 的扫描在异步等待，心跳照常每 0.67 秒续一次租约，租约一直没过期。能不能认领只看租约，不看这个运行做了多久，所以慢活不需要把租约设得比最长的活还长，只要心跳不停。

心跳和 Agent 的执行在同一个任务里轮流推进：工具要是同步阻塞线程（比如本章 `stall` 模式的同步等待、一次很重的同步计算），心跳也跟着停了，哪怕运行时有多个线程。慢的同步工作要放进 `spawn_blocking`，让出线程给心跳。

## 5. 被杀以后

`kill-takeover` 里 worker-a 扫描开始后被 SIGKILL：

<<< @/public/learn-agent-rust/outputs/r17-kill-takeover.txt

1. 刚杀掉时，运行还是 `running`、纪元 1。worker-b 马上来认领，认领不到：租约还没过期，框架无从知道 worker-a 是死了还是只是慢。
2. 2.5 秒后租约过期，worker-b 认领到，纪元 2。它接着原来的会话做：会话里有一个发出了却没有结果的 `scan_repo` 调用，动作账本记着它开始了、没有结束，于是答成 `outcome_unknown`（“可能已经生效，先核对再调用”），不再执行一次。
3. 模型据此回答“结果不确定”，运行 `completed@2`。效果日志里只有 worker-a 的一次“started”，没有报告：扫描确实没做完，但接管的一方只能知道“结果未知”。

这和第 26 章的 `crash-resume` 是同一件事，只是换成了真的进程和真的 SQLite：被杀的进程内存里的东西全没了，接管靠的是它写进运行队列、会话和账本里的记录。

## 6. 卡住以后醒来

最难的是没死的执行者。`stall-fenced` 里 worker-a 在扫描里同步卡住（整个进程停住，心跳也停了），2.5 秒后 worker-b 接管做完；然后 worker-a 醒来：

<<< @/public/learn-agent-rust/outputs/r17-stall-fenced.txt

醒来的 worker-a 先把扫描剩下的部分做完，写了报告文件，工具返回。接下来框架拦住了它：`DurableWorker` 给 Agent 运行装了一道租约栅栏（第 25 章的栅栏，这里由工作者自己检查），在每次模型调用、工具调用之前和之后检查“最后一次成功发出的心跳离现在是否还不到一个租约时长”。worker-a 停了好几秒，检查不通过，栅栏就再也不返回，并把租约标成丢失；工作者随即丢下这次尝试，`run_next` 返回 `None`（心跳若先收到 `run_store.stale_epoch`，结果一样）。会话事件在它醒来前后都是 5 个，运行队列里还是 worker-b 写的 `completed@2`。worker-a 根本没走到结束这一步；就算走到了，结束运行的写入也带着纪元 1，会被运行队列拒绝，这是第二道防线，本场景没有用到。

可是报告文件 `reports/api.txt` 写着“written by worker-a”。这次写入发生在工具内部，在栅栏检查之前就已经落地了。框架挡住的是运行队列的写（都带纪元）和会话事件（要过栅栏）。工具对外部世界的写，框架看不到，也就挡不住。

还有一处要知道：工具返回以后、过栅栏之前，框架会先在动作账本里记下这次调用的结果。所以醒来的 worker-a 很可能把账本里 `scan-api` 那一条记成成功，而会话里 worker-b 已经把它答成了 `outcome_unknown`。这一步和心跳谁先完成不确定，本章没有打印账本，只从代码顺序推断。

这里只有 worker-a 写了报告，因为接管时不会重做没结果的调用，替身模型拿到 `outcome_unknown` 也就停了；结果只是“报告出现在接管方说‘结果不确定’之后”。如果接管方核对以后决定重新扫描、写了新报告，醒来的旧执行者就会用旧结果把它覆盖掉。要挡住这种写，只能让写入的那一端自己认纪元。

## 7. 写入端认纪元：LeaseStore

运行队列的纪元只管运行队列里的写。应用自己的资源（这里是一份报告）要用 adk-core 的 `LeaseStore`：给资源名授予有期限的租约，每次授予纪元加一。本章把这一半单独做成脚本化的租约场景；上面的 `scan_repo` 没有用它，把两者接起来（工具写报告前先获取租约、写时带上纪元）留作练习。

<<< @/public/learn-agent-rust/code/autonomous-workers/src/main.rs#lease

`write_report` 是本章应用自己的写入端：记下见过的最大纪元，比它小的写入一律拒绝。`lease-takeover`：

<<< @/public/learn-agent-rust/outputs/r17-lease-takeover.txt

a 拿到纪元 1，b 来获取被拒；a 写了一次报告（纪元 1）。a 的 30 秒租约过期后 b 获取到纪元 2，写了报告。这时 a 回来：续租被 `LeaseStore` 拒绝（`lease.stale_epoch`），写报告被写入端拒绝（1 小于 2），释放什么都不做（它的纪元已经不是当前的；程序先查当前持有者再释放，据此打印 `no-op`）。之后 c 获取到纪元 3。纪元从不重复：资源释放以后存储仍留着记录，下一次授予接着往上数。

验证脚本把其中几步拆成独立进程再跑一遍，结果相同：

<<< @/public/learn-agent-rust/outputs/r17-disk.txt

**同一个名字重启。** `lease-same-owner` 里 a 重启后用同一个名字再获取（`a#2` 表示 a 的第二次启动）：所有者是自己，照样授予，纪元变成 2。旧的那次启动续租被拒。但它紧接着写报告，被接受了：写入端只认见过的最大纪元，`a#2` 还没写过，写入端只见过 0。等 `a#2` 用纪元 2 写过以后，旧的纪元 1 再写才被拒绝。所以纪元要在每一次写里都带上，写入端拿到新纪元越早，旧持有者能写进来的窗口越小。

<<< @/public/learn-agent-rust/outputs/r17-lease-same-owner.txt

**过期了但没人获取。** `lease-expired-renew` 里 a 的租约过期 15 秒才来续租，没人获取过，续租成功，纪元还是 1；释放以后再续租就被拒绝了，b 获取到纪元 2。过期不等于作废：过期期间 `current()` 查不到持有者，但资源的纪元没变，原持有者还能续上。只有纪元变了（别人获取、或者同一个所有者重新获取）或者自己释放，旧租约才作废。

![左边是多个工作者进程共用一个运行队列：一次只有一个进程认领到，心跳续租，被杀或卡住后租约过期由别的进程接管，没有结果的调用答成结果未知；右边是卡住的旧执行者醒来以后，会话事件和运行队列的写被框架挡住，但工具里已经发出的文件写入照样落地，所以应用资源用 LeaseStore 的纪元，由写入端拒绝旧纪元。](/learn-agent-rust/figures/r17-fenced-ownership.svg)

左边是框架管的认领、续租与接管，右边是旧执行者醒来以后哪些写被挡住、哪些要写入端来挡；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- r17-results:start -->

| 场景 | 运行（状态@尝试:回答） | 扫描开始 | 报告写入 | 租约（持有者:纪元） | 被拒 | 报告（持有者@纪元） |
| --- | --- | --- | --- | --- | --- | --- |
| `race` | `[completed@1:完成]` | `1` | `1` | — | — | — |
| `share-queue` | `[completed@1:完成×6]` | `6` | `6` | — | — | — |
| `renewal` | `[completed@1:完成]` | `1` | `1` | — | — | — |
| `kill-takeover` | `[completed@2:结果不确定]` | `1` | `0` | — | — | — |
| `stall-fenced` | `[completed@2:结果不确定]` | `1` | `1` | — | — | — |
| `lease-takeover` | — | — | — | `[a:1,b:2,c:3]` | `3` | `b@2` |
| `lease-same-owner` | — | — | — | `[a:1,a#2:2]` | `2` | `a@2` |
| `lease-expired-renew` | — | — | — | `[a:1,b:2]` | `1` | `-` |

<!-- r17-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（rusqlite 自写领取队列） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal`、`race-four`、`selection`、`empty` | `race`、`share-queue` | 认领由 `SqliteRunStore` 完成；四个真实工作者进程抢一个运行；三个进程认领六个运行，只核对总数。 |
| `renewal` | `renewal` | 续租由 `DurableWorker` 的心跳完成，不再手动调用。 |
| `restart-takeover` | `kill-takeover` | 新增：进程被 SIGKILL，接管方用动作账本把没结果的调用答成 `outcome_unknown`。 |
| `stale-live-process` | `stall-fenced` | 卡住的进程醒来：会话事件写不进，工具已经发出的文件写入照样落地。 |
| `late-renewal`、`expiry-boundary` | `lease-expired-renew` | 过期但没人获取的租约还能续；释放的不能。边界时刻没有单独演示。 |
| `same-name` | `lease-same-owner` | 同一个所有者再获取，纪元加一，旧的那次启动续租被拒；写入端在见到新纪元以后才拒绝它的写。 |
| `effect-replay`、`effect-dedupe` | `stall-fenced`、`lease-takeover` | `stall-fenced` 演示旧执行者的外部写入照样落地；`lease-takeover` 演示写入端按纪元拒绝。旧版按业务键去重，见[专题 2](./side-effect-reliability.md)。 |
| `claim-budget` | （无） | 认领次数上限是运行的 `max_attempts`（第 25 章 `recovery-exhausted`）。 |
| `exit-before-commit`、`exit-after-commit`、`rollback`、`held-write-lock` | （无） | 认领在 SQLite 的一个事务里，由 adk-session 负责；进程退出在第 25 章的 `disk` 记录里演示过。 |
| `system-clock` | 全部工作者场景 | 工作者场景本来就用真实时钟。 |
| `clock-regression`、`invalid-input`、`duplicate-id`、`task-limit`、`corrupt-store`、`schema-version`、`missing-store` | （无） | 输入校验、表结构与幂等入队由框架负责（第 25 章）；本章没有演示。 |
| 25 个场景、12 项测试 | 8 个场景、5 项测试（含 1 个起子进程的集成测试） | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、5 项 Rust 测试和离线构建；摘要和 7 条详细轨迹各连跑两次必须逐字节相同，`disk` 记录由独立进程逐条生成，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R17
python3 scripts/generate-learn-agent-rust-figures.py --lesson R17
python3 scripts/verify-agent-longrun-adk.py --lesson R17 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| 原子认领，认领时纪元加一；心跳续租；租约过期后别的进程接管。 | 让所有工作者共用持久的运行队列、会话和动作账本；选租约时长。 |
| 运行队列的写都带纪元；Agent 运行每次模型调用、工具调用前后检查租约，过期就丢下这次尝试。 | 工具对外部世界的写，框架看不到，要在写入端处理；慢的同步工作放进 `spawn_blocking`，别让心跳停下。 |
| 接管时把没结果的非幂等调用答成 `outcome_unknown`，不重做。 | 结果未知之后的核对：报告到底写没写、要不要重做。 |
| `LeaseStore`：给任意资源名授予租约，纪元单调递增，旧持有者续租被拒。 | 写入端记下最大纪元并拒绝旧纪元；每一次写都带上纪元；把工具的写接到租约上。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的认领、心跳续租、接管、卡住的执行者被挡住，以及应用资源的租约，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 认领一次、执行到底 | [`adk-server/src/background/worker.rs` · `DurableWorker::run_next`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L881-L895) | 认领一个运行并执行完这次尝试；没得认领、或者中途丢了租约，都返回 `None` |
| 卡住的执行者 | [`adk-server/src/background/worker.rs` 第 48 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L48) | 运行队列的每次写入都带纪元；Agent 运行还在每次模型调用、工具调用前后检查租约，过期就不再往下走 |
| 租约栅栏 | [`adk-server/src/background/worker.rs` · `LeaseState::fence`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L2168-L2174) | 最后一次成功发出的心跳离现在超过租约时长，就把租约标成丢失并永远不返回，工作者丢下这次尝试 |
| 接管时回答没结果的调用 | [`adk-server/src/background/worker.rs` 第 1567 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/worker.rs#L1567) | 接管的工作者按动作账本把上一个进程没有结果的非幂等调用答成 `outcome_unknown`，再接着原来的会话 |
| 应用资源的租约 | [`adk-core/src/lease.rs` · `LeaseStore`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/lease.rs#L71-L97) | 获取、续租、释放与当前持有者；每次授予纪元加一，同一个所有者再获取也加一 |
| SQLite 里的获取 | [`adk-session/src/lease.rs` · `ACQUIRE`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/lease.rs#L44-L53) | 一条 `INSERT ... ON CONFLICT DO UPDATE ... WHERE` 语句：空闲、过期、已释放或者本来就是自己，才授予 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为“查到空闲再标记”可以分两步。** 两个进程会同时查到空闲；查和标记必须是一次原子操作，交给运行队列。
- **把租约设得比最长的活还长。** 不必：心跳会续租。租约长短决定的是执行者死掉以后别人要等多久。但工具不能同步阻塞线程，否则心跳也停了。
- **以为接管就是从头重做。** 接管方接着原来的会话做，没结果的写操作答成结果未知，不会再执行一次。
- **以为框架挡住了旧执行者的所有写。** 它挡得住运行队列和会话事件；工具已经发出去的外部写入，要靠写入端认纪元。
- **以为租约过期就作废。** 没人获取的过期租约还能续；只有纪元变了（别人获取或同一个所有者重新获取）或自己释放，旧租约才作废。
:::

<!-- transfer-thinking:start -->

## 迁移思考：所有权必须在写入处生效

工作者卡住、租约过期、别人已经接管，它醒来以后还能写进什么？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

运行队列按纪元检查：旧纪元的结束、心跳被拒；框架还在每次模型调用和工具调用前后检查租约，过期就丢下这次尝试，会话里一条也写不进。但工具里已经开始的文件写入不经过这些检查，醒来的那一刻就落了地。要挡住它，写入端自己得认纪元：记下见过的最大纪元，比它小的一律拒绝。

分布式锁、主备切换、定时任务的领导者都一样：持有者以为自己还持有不算数，资源那一端能验证的纪元才算数。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

几个工作者进程各跑一个 `DurableWorker`，共用 SQLite 里的运行队列、会话和动作账本：认领是原子的，一次只给一个进程；活着的执行者靠心跳续租；被杀或卡住的执行者租约过期后，别的进程接管，接着原来的会话做，没结果的写操作答成结果未知。卡住的旧执行者醒来，会话事件写不进去，运行队列也只认新纪元，但它在工具里已经发出的外部写入照样落地。框架的纪元只管经过它的写；应用自己的资源要用 `LeaseStore` 的纪元，在写入端拒绝旧持有者。本章的租约场景单独演示了这一半，把它接到工具上是下一步。

## 检查理解

1. `race` 里四个进程为什么只有一个认领到？

   <details><summary>参考答案</summary>

   认领是运行队列的一次原子操作：查出可认领的运行和把它标成执行中、纪元加一在同一个事务里，SQLite 同一时刻只有一个写者。后来的进程查到的已经是执行中、租约未过期的运行，认领不到。

   </details>

2. `kill-takeover` 里 worker-b 第一次为什么认领不到？

   <details><summary>参考答案</summary>

   worker-a 的租约还没过期。框架无从知道它是死了还是只是慢，只能等租约到期；租约越长，执行者死掉以后别人等得越久。

   </details>

3. `stall-fenced` 里醒来的 worker-a 为什么能写报告文件，却写不进会话？

   <details><summary>参考答案</summary>

   报告是工具内部直接写的，发生在栅栏检查之前；会话事件要经过框架，框架在工具返回以后检查租约，发现最后一次心跳已经太久，就丢下这次尝试，不再写任何事件。它要是走到了结束运行那一步，这次写入带着旧纪元，也会被运行队列拒绝（本场景没有走到）。

   </details>

4. `lease-same-owner` 里旧的那次启动第一次写报告为什么被接受了？

   <details><summary>参考答案</summary>

   写入端只认见过的最大纪元。新的那次启动（纪元 2）还没写过，写入端只见过 0，纪元 1 不比它小。等纪元 2 写过以后，纪元 1 再写就被拒绝了。

   </details>

5. 过期 15 秒的租约为什么还能续？

   <details><summary>参考答案</summary>

   过期以后没有人获取，资源的纪元还是 1，原持有者手里的租约纪元和存储里的一致（虽然过期期间 `current()` 查不到持有者），续租就成功。只有纪元变了（别人获取、或者同一个所有者重新获取）或者自己释放，旧租约才作废。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：`DurableWorker` 的租约栅栏、`SqliteRunStore` 的认领、`LeaseStore` 与 SQLite 实现。
- [Martin Kleppmann：How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)：用递增的令牌（本章的纪元）在存储端挡住停顿后醒来的旧持有者。
- [专题 2：外部操作的可靠性](./side-effect-reliability.md)：结果未知以后的核对与业务去重。

接下来阅读[第 31 章：工作区隔离](./worktree-isolation.md)，让并发代码任务拥有明确的文件与变更归属。
