---
title: "第 27 章：定时调度"
description: "用 ADK-Rust 3.0 的调度存储和 DurableScheduler 让运行按时入队：带时区的 cron、错过触发时补几次、夏令时缺失与重复的时刻、暂停与并发键，以及入队后推进前崩溃、两个副本争着推进、重启时再注册都不会多入队或漏掉。"
pageClass: learn-agent-rust-course
prev:
  text: 第 26 章 · 后台任务
  link: /learn-agent-rust/background-tasks
next:
  text: 第 28 章 · Agent 团队
  link: /learn-agent-rust/agent-teams
---

# 第 27 章：定时调度

[课程总览](./index.md) · [上一章](./background-tasks.md) · [学习路径](./learning-path.md#r14) · [下一章](./agent-teams.md)

::: tip 本章学习目标
- 把“每天早上 9 点生成日报”写成一个调度：cron 表达式加具名时区，到点由调度器把运行放进第 25 章的运行队列。
- 说清错过触发以后补几次：`Skip`、`FireOnce`、`CatchUp(n)` 各自的选择，以及暂停、夏令时缺失和重复的时刻怎样处理。
- 验证调度器不会多入队、也不会漏掉：入队后推进前崩溃、两个副本争着推进、每次启动都再注册一遍。

**前置：** [第 25 章：持久化任务系统](./task-system.md)、[第 26 章：后台任务](./background-tasks.md)。

**实践方式：** 下载<a href="/learn-agent-rust/scheduling.zip" download>完整 scheduling.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥，SQLite 随工程编译（需要 C 编译工具）。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用 rusqlite 自己写调度器：每日“时区 + 时分”的规则、扫描游标、`(游标, 现在]` 的区间、夏令时映射、任务与游标在同一个事务里提交，以及两个进程退出点的演练，可从 git 标签 `learn-agent-rust-v1` 取得。新版的规则、规划和推进都交给 ADK-Rust：adk-core 的调度定义与 `plan_fires`，adk-session 的 `SqliteScheduleStore`，adk-server 的 `DurableScheduler`。[对应表](#old-scenarios)列出了场景的变化。
:::

用户说：“每天早上 9 点给我一份项目日报。”

第 26 章的后台工作者能把一次运行做完，可是谁在 9 点把这次运行放进队列？如果交给模型“记得到点检查”，下一轮对话什么时候发生都说不准。服务在 8 点半停机、9 点 05 分才重启，今天的日报还补不补？停了三天，是补三份还是一份？夏令时开始那天没有 2 点 30 分，结束那天 1 点 30 分出现两次，各触发几次？两个副本同时在跑调度器，会不会出两份日报？

这一章把“什么时候”交给调度：调度存着规则和下一次触发时刻；调度器每隔一会儿做一轮检查（tick），找出到期的调度，按策略挑出要触发的时刻，每个时刻向运行队列入队一个运行，再把调度推进到下一次。执行仍是第 26 章工作者的事。

<LearnAgentRustMap active="scheduling" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#scheduling)下载；解压后进入 `chapters/scheduling/`，或在代码库根目录运行 `python3 run.py run R14`。

<!-- experiment-library:end -->

::: info 本章实验状态
`SqliteScheduleStore`、`SqliteRunStore`、`DurableScheduler` 的 tick、`plan_fires` 和 cron 的时区计算都是 ADK-Rust 的真实实现，调度和运行在临时目录的同一个 SQLite 文件里。时间由命令行注入（`--at 时刻`，一个 `ManualClock`），不必等到真正的 9 点。场景里每一步都重新打开 SQLite 文件；`disk` 记录里每条命令是一个独立进程，崩溃是进程主动退出。两个副本的竞争在一个进程里用两次读写模拟。本章只入队，不执行。
:::

## 1. 先运行：十四个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd scheduling
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告（上游固定 Rust 1.95.0，本课程用 1.99.1），不影响运行和检查。adk-server 会带进 axum 等依赖，第一次编译要多等一会儿。

<<< @/public/learn-agent-rust/outputs/r14-summary.txt

每行是一个场景结束时的状态：`fired` 是运行队列里这个调度入队过的运行，按触发时刻列出；`next` 是调度存着的下一次触发时刻，`none` 表示不会再触发，`-` 表示调度没有注册上。时刻都写成纽约当地时间，`-05:00` 是冬令时，`-04:00` 是夏令时。

## 2. 注册一个调度

<<< @/public/learn-agent-rust/code/scheduling/src/main.rs#register

一个调度（`Schedule`）有五样东西：

| 部分 | 本章的值 | 作用 |
| --- | --- | --- |
| 规则 `ScheduleSpec` | `Cron { "0 9 * * *", "America/New_York" }` | 每天 9:00，按纽约的钟表；也可以是一次性的 `At(时刻)` 或固定间隔的 `Every` |
| 运行模板 `NewRun` | 队列 `default`，目标 `reporter`，输入“生成今天的日报” | 每次触发按它入队一个运行 |
| 错过触发的策略 | `Skip`（默认）、`FireOnce`、`CatchUp(2)` | 晚了、停机了，补几次（第 4 节） |
| 下一次触发时刻 | 注册时用 `spec.next_after(now)` 算 | 调度器只看这个时刻判断是否到期；到了这个时刻就叫“到期” |
| 修订号 | 存储分配，插入时为 1，每次修改加一 | 推进时比较（第 6 节） |

cron 表达式要应用自己先校验：存储的 upsert 只检查 ID、间隔和 `CatchUp` 的次数，不解析 cron；本章的 `register` 先调用 `next_after`，`invalid-cron` 写了 `0 25 * * *`（第二个字段是小时，没有 25 点），`next_after` 返回 `schedule.invalid`，调度就不存。不先校验的话，坏的 cron 会被存进去，调度器第一次 tick 规划失败时把它暂停。`one-shot` 用 `At`：触发一次以后下一次触发时刻是 `none`，之后的 tick 不再看它。

注册代码里有一段“已有同样的调度就沿用存着的下一次触发时刻”。原因在 `re-register` 里：

<<< @/public/learn-agent-rust/outputs/r14-re-register.txt

服务 8:30 停机，9:05 重启，启动代码照例注册一遍。如果每次都从“现在”重算，下一次就成了明天 9:00，今天这一次被悄悄跳过，策略写的 `FireOnce` 根本没有机会生效。本章的注册沿用存着的下一次触发时刻和暂停标记（不沿用暂停标记的话，重启会悄悄恢复一个暂停的调度），于是 upsert（有则更新、无则插入）的定义——规则、模板、策略、暂停标记、下一次触发时刻——和存着的完全相同，存储什么都不改，修订号还是 1；随后的 tick 按策略补上了今天 9:00 那一次。

定义完全相同时不改修订号，多个副本启动时各自注册一遍，也不会打断别人正在做的推进。但本章的注册是先读再写两步：如果读完以后另一个副本恰好推进了，这次 upsert 会把旧的下一次触发时刻写回去，调度重新到期。这不会多出运行（同一时刻的幂等键已经有运行了，入队只会拿到已有的），只是多一轮规划。

## 3. 一次 tick

<<< @/public/learn-agent-rust/code/scheduling/src/main.rs#tick

`DurableScheduler::tick` 用注入的时钟取“现在”，向调度存储要到期（没有暂停、下一次触发时刻不晚于现在）的调度，每次最多取 `batch` 个（默认 100），对每一个做三步：

1. **规划**：`plan_fires` 从存着的下一次触发时刻到现在，按错过触发的策略挑出要触发的时刻，并算出之后的下一次。
2. **入队**：每个时刻用 `run_for` 生成一个运行，幂等键是 `schedule:daily_report:{触发时刻}`，时刻写成 UTC，例如纽约 3 月 2 日 9:00 是 `schedule:daily_report:2026-03-02T14:00:00Z`（第 6 节的 `disk` 记录里可以看到）。新建的记为 `enqueued`，已经存在的记为 `existing`，被并发键拒绝的记为 `rejected`。
3. **推进**：拿读到的修订号调用 `advance`，存储里的修订号还相同才写下一次触发时刻，成功记为 `advanced`，否则记为 `lost_race`。

<<< @/public/learn-agent-rust/outputs/r14-daily.txt

8:59 不到期，什么都不做；9:00 入队一个运行，推进到 3 月 3 日；同一时刻再 tick 一次，调度已经不到期了；3 月 3 日 9:00 再入队一个。

`late-within-grace` 的调度器晚了 45 秒才 tick（`09:00:45`）。这仍在 60 秒宽限内，`Skip` 照样触发 9:00 这一次。宽限是给“调度器本来就每隔几秒 tick 一次”留的余地，本章写明 60 秒，和框架的默认值 `DEFAULT_MISFIRE_GRACE` 相同。

## 4. 错过了，补几次

停机三天：调度存着的下一次是 3 月 2 日 9:00，调度器直到 3 月 5 日 9:30 才 tick。这时 2、3、4、5 日的 9:00 都已经过了。三个场景只改策略：

| 场景 | 策略 | 入队的触发时刻 | 下一次 |
| --- | --- | --- | --- |
| `missed-skip` | `Skip`：最近一次不晚于宽限才触发 | 无（最近的 5 日 9:00 晚了 30 分钟） | 3 月 6 日 |
| `missed-fire-once` | `FireOnce`：最近一次，晚多少都触发 | 5 日 9:00 | 3 月 6 日 |
| `missed-catch-up` | `CatchUp(2)`：最近的两次，从早到晚 | 4 日 9:00、5 日 9:00 | 3 月 6 日 |

<<< @/public/learn-agent-rust/outputs/r14-missed-catch-up.txt

三种策略都会推进：`Skip` 一个都没入队，调度照样推进到 3 月 6 日，下次不再反复看这几天。补几次是业务的决定：日报只关心“现在的状态”，补最近一次就够；对账单每天一份不能少，要 `CatchUp`，并且 n 不能少于停机期间错过的次数（这里停了三天，错过的是 4 次），否则更早的几次还是丢了。没有“全部补上”的选项，只能给一个上限 n。

**暂停。** `paused` 在 3 月 2 日 8:00 暂停调度：之后 2 日、3 日 9:00 的 tick 都不看它，也不推进，下一次触发时刻停在 2 日 9:00。4 日 9:00 恢复并 tick，规划从 2 日 9:00 算到现在，按 `Skip` 只触发了准点的 4 日 9:00。恢复以后补不补，和停机一样由策略决定。

## 5. 夏令时

cron 规则按纽约的钟表计算。2026 年 3 月 8 日夏令时开始，2:00 直接跳到 3:00；11 月 1 日夏令时结束，1:00 到 2:00 走两遍。

<<< @/public/learn-agent-rust/outputs/r14-dst-gap.txt

每天 2:30 的调度：3 月 7 日 2:30 触发后，下一次直接是 3 月 9 日 2:30（`-04:00`）。3 月 8 日没有 2:30，那天不触发，8 日 4:00 的 tick 也没有东西到期。

<<< @/public/learn-agent-rust/outputs/r14-dst-fold.txt

每天 1:30 的调度：11 月 1 日第一次 1:30（`-04:00`）触发，下一次推进到 11 月 2 日；一小时后第二次走到 1:30（`-05:00`），调度已经不到期。重复的当地时刻只触发第一次。

这两条规则是框架定的：跳过的当地时刻不触发，重复的只取第一次。日报这样做没问题；如果业务要求“每天必须有一次”，就避开 2:00–3:00 这一小时（春季缺失的那一段），或者改用 UTC 时区。也要注意，相邻两次触发的间隔不是固定的 24 小时：按日历推算，3 月 7 日 9:00 到 8 日 9:00 只有 23 小时（本章场景没有单独演示这一点）。

## 6. 为什么不会多入队、也不漏

**入队后、推进前崩溃。** 一次 tick 的入队和推进是两次独立的写，中间可能崩溃。验证脚本把它拆成几个独立进程：

<<< @/public/learn-agent-rust/outputs/r14-disk.txt

`tick-crash` 手动走了 tick 的前两步（规划、入队；它直接按 ID 读调度，没有像 tick 那样先筛到期的），打印出入队用的幂等键，在推进之前退出（退出码 9）。新进程 `show` 看到：运行已经入队，调度还停在修订号 1、下一次 3 月 2 日 9:00，仍然到期。下一次 `tick` 重新规划出同一个时刻、同一个幂等键，入队拿到的是已有的运行（`existing=1`），只做推进。最后队列里只有一个 9:00 的运行。

这和旧版的做法不同：旧版把任务和游标放进一个事务，要么都在、要么都不在；新版不用事务，入队可以重复做，因为身份是由规则推出来的“调度 + 触发时刻”，不随 tick 的时间变化。反过来如果先推进再入队，推进后崩溃这一次就丢了，所以框架的顺序是先入队、后推进。

**两个副本争着推进。** `lost-race` 里副本 A 读到调度（修订号 1），副本 B 抢先完成了一次 tick（入队并推进到修订号 2）。A 接着手动走 tick 的三步：规划出同一个 9:00，入队拿到 B 建好的运行（`existing`），拿修订号 1 推进，比较失败（`advanced=false`），A 放弃。`DurableScheduler` 里这一步失败会记为 `lost_race`；本章是手动走的三步，没有经过它的计数。

<<< @/public/learn-agent-rust/outputs/r14-lost-race.txt

**上一次还没做完。** `overlap` 的运行模板带了并发键（`OnConflict::Reject`）。本章没有工作者，3 月 2 日的运行一直排着；3 月 3 日 9:00 触发时，并发键拒绝了这一次（`rejected=1`），调度照样推进到 3 月 4 日。日报这类任务，上一份还没出来就不必再排一份；如果每一次都不能少，就用默认的 `Enqueue` 让它排在后面（第 25 章）。

![左边是 DurableScheduler 的一次 tick：按错过触发的策略规划要触发的时刻，每个时刻用“调度 + 时刻”的幂等键入队一个运行，再按修订号推进调度；右边是入队后推进前崩溃、两个副本争着推进、重启时再注册、夏令时缺失与重复的时刻这几种情形下，为什么不会多入队、也不会漏掉。](/learn-agent-rust/figures/r14-scheduler-tick.svg)

左边是一次 tick 的三步，右边是几种容易出错的情形；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- r14-results:start -->

| 场景 | 入队的触发时刻（纽约时间） | 下一次触发 |
| --- | --- | --- |
| `daily` | `[03-02T09:00-05:00,03-03T09:00-05:00]` | `03-04T09:00-05:00` |
| `late-within-grace` | `[03-02T09:00-05:00]` | `03-03T09:00-05:00` |
| `missed-skip` | `[]` | `03-06T09:00-05:00` |
| `missed-fire-once` | `[03-05T09:00-05:00]` | `03-06T09:00-05:00` |
| `missed-catch-up` | `[03-04T09:00-05:00,03-05T09:00-05:00]` | `03-06T09:00-05:00` |
| `dst-gap` | `[03-07T02:30-05:00,03-09T02:30-04:00]` | `03-10T02:30-04:00` |
| `dst-fold` | `[11-01T01:30-04:00,11-02T01:30-05:00]` | `11-03T01:30-05:00` |
| `crash-before-advance` | `[03-02T09:00-05:00]` | `03-03T09:00-05:00` |
| `lost-race` | `[03-02T09:00-05:00]` | `03-03T09:00-05:00` |
| `re-register` | `[03-02T09:00-05:00]` | `03-03T09:00-05:00` |
| `paused` | `[03-04T09:00-05:00]` | `03-05T09:00-05:00` |
| `overlap` | `[03-02T09:00-05:00]` | `03-04T09:00-05:00` |
| `invalid-cron` | `[]` | `-` |
| `one-shot` | `[03-02T09:00-05:00]` | `none` |

<!-- r14-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（rusqlite 自写调度器） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `normal`、`not-due` | `daily` | 到期由下一次触发时刻判断，不再有扫描游标。 |
| `restart` | `re-register`、`disk` 记录 | 每条命令一个进程；重启时再注册不改变存着的调度。 |
| `coalesce` | `missed-fire-once` | 旧版的“合并为最近一次”就是 `FireOnce`。 |
| `skip`、`grace-expired` | `missed-skip` | — |
| `grace` | `late-within-grace` | 宽限同为 60 秒。 |
| （无） | `missed-catch-up` | 新增：补最近的 n 次。 |
| `dst-gap`、`dst-fold` | `dst-gap`、`dst-fold` | 规则相同：跳过的不触发，重复的只取第一次；现在由框架的 cron 计算。 |
| `rollback`、`rollback-all`、`exit-before-commit`、`exit-after-commit`、`duplicate-identity` | `crash-before-advance`、`disk` 记录 | 入队和推进不在一个事务里，靠幂等键让重复入队无害。 |
| `busy` | `lost-race` | 并发写由修订号比较处理，不再立即返回 `store_busy`。 |
| `duplicate-schedule` | `re-register` | 旧版拒绝重复 ID；新版 upsert，相同定义什么都不改。 |
| `invalid-config`、`invalid-time` | `invalid-cron` | — |
| （无） | `paused`、`overlap`、`one-shot` | 新增：暂停与恢复、并发键拒绝重叠、一次性调度。 |
| `clock-regression`、`window-limit`、`queue-limit` | （无） | 新版没有游标和扫描窗口；时钟回拨时调度只是还没到期；每次 tick 最多处理 `batch` 个调度，`CatchUp(n)` 最多补 n 次。本章都没有演示。 |
| `missing`、`corrupt`、`schema`、`invalid-cursor`、`invalid-cli` | （无） | 存储文件和表结构由 adk-session 管理（`migrate`），本章没有演示损坏文件和命令行错误。 |
| `real-clock-poll` | （无） | `DurableScheduler::spawn` 按 `tick_interval`（默认 1 秒）循环 tick，本章没有演示。 |
| 27 个场景、10 项测试 | 14 个场景、4 项测试 | — |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、4 项 Rust 测试和离线构建；摘要和 14 条详细轨迹各连跑两次必须逐字节相同，`disk` 记录由独立进程逐条生成，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-longrun-adk.py --lesson R14
python3 scripts/generate-learn-agent-rust-figures.py --lesson R14
python3 scripts/verify-agent-longrun-adk.py --lesson R14 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| cron 按具名时区计算，跳过的当地时刻不触发，重复的只取第一次。 | 注册前用 `next_after` 校验 cron；选时区和时刻，“每天必须一次”的任务避开春季缺失的那一小时。 |
| 按策略规划错过的触发：`Skip` 带宽限、`FireOnce`、`CatchUp(n)`。 | 决定补几次；`CatchUp` 的 n 不能少于停机期间错过的次数。 |
| 每次触发用“调度 + 触发时刻”的幂等键入队，先入队、后推进，推进比较修订号。 | 启动时注册要沿用存着的下一次触发时刻和暂停标记，不要从“现在”重算。 |
| 暂停的调度不到期；并发键拒绝的触发只计数，调度照样推进。 | 选并发键的冲突处理；让工作者消费队列（第 26 章）。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章的调度定义、错过触发的策略、夏令时、触发身份与修订号推进，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 调度的定义 | [`adk-core/src/schedule.rs` · `Schedule`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L284-L300) | 规则（cron 加时区、`At`、`Every`）、要入队的运行模板、错过触发的策略、暂停标记、下一次触发时刻和修订号 |
| 错过了补几次 | [`adk-core/src/schedule.rs` · `plan_fires`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L455-L506) | 从到期时刻到现在之间按策略挑：`Skip` 只在宽限内补最近一次，`FireOnce` 补最近一次，`CatchUp(n)` 补最近的 n 次 |
| 夏令时重复的时刻 | [`adk-core/src/schedule.rs` · `is_repeat`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L640-L642) | 回拨那天重复的当地时刻只取第一次；跳过的当地时刻在 cron 里本来就不存在，当天不触发 |
| 每次触发的身份 | [`adk-core/src/schedule.rs` · `firing_idempotency_key`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L401-L403) | `schedule:{id}:{触发时刻（UTC）}`：重新规划、多个副本算出的同一时刻得到同一个幂等键 |
| 相同定义不改修订号 | [`adk-core/src/schedule.rs` 第 711 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L711) | 规则、模板、策略、暂停标记、下一次触发时刻都相同的 upsert 什么都不改；cron 语法不在这里校验，要先调 `next_after` |
| 按修订号推进 | [`adk-core/src/schedule.rs` 第 750 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/schedule.rs#L750) | 存着的修订号等于读到的才写下一次触发时刻，否则返回 `false` |
| 一次 tick | [`adk-server/src/background/scheduler.rs` · `DurableScheduler::tick`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-server/src/background/scheduler.rs#L192-L208) | 取到期的调度，规划、逐个入队（已存在、被并发键拒绝都计数），最后推进；入队后推进前崩溃，下次 tick 重算出同样的时刻 |
| SQLite 里的推进 | [`adk-session/src/schedule.rs` · `ADVANCE`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/schedule.rs#L66-L68) | 一条带修订号条件的 `UPDATE`，改到一行才算推进成功 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **用 sleep 或“每隔 86400 秒”表示每天 9 点。** 跨夏令时那天间隔是 23 或 25 小时；按当地钟表的规则要用带时区的 cron。
- **以为补触发就是把历史全补上。** `Skip` 一个都不补，`FireOnce` 只补一次，`CatchUp(n)` 最多 n 次。
- **启动时从“现在”重算下一次触发时刻。** 到期还没触发的这一次会被悄悄跳过。
- **怕重复入队，于是先推进再入队。** 推进后崩溃这一次就丢了；先入队、后推进，重复入队由幂等键挡住。
- **以为入队了就是做了。** 调度只负责按时入队；没有工作者，运行就一直排着。
:::

<!-- transfer-thinking:start -->

## 迁移思考：时间事件需要稳定身份

服务停机错过了三天的日报，恢复以后应该补几份？又怎样保证不会补成两份？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

补几份是业务决定，写成错过触发的策略：Skip 只在宽限内补最近一次，FireOnce 补最近一次，CatchUp(n) 补最近的 n 次。不会补成两份靠的是身份：每次触发按“调度 + 触发时刻”入队，崩溃后重新规划、两个副本争着处理同一次触发，算出的都是同一个时刻、同一个幂等键，第二次入队只会拿到已有的运行；推进调度按修订号比较，晚到的副本推进失败。

账单出账、数据同步、定时提醒都一样：先说清错过了怎么办，再给每一次触发一个由规则推出来、不随扫描时间变化的身份。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

定时调度把“什么时候”从对话里拿出来，存成调度：规则、运行模板、错过触发的策略、下一次触发时刻和修订号。`DurableScheduler` 每次 tick 按策略规划要触发的时刻，每个时刻用“调度 + 触发时刻”的幂等键入队，再按修订号推进。所以入队后推进前崩溃、两个副本争着推进都不会多出一个运行；启动时沿用存着的下一次触发时刻，停机期间到期的那一次也不会被悄悄跳过。cron 按具名时区计算，夏令时跳过的时刻不触发，重复的只触发一次。调度只入队，执行交给第 26 章的工作者。

## 检查理解

1. 为什么幂等键用“调度 + 触发时刻”，而不是“这次 tick 的时间”？

   <details><summary>参考答案</summary>

   同一次触发可能被崩溃后的下一次 tick、另一个副本，或者晚了几秒的 tick 再规划一遍。tick 的时间每次都不同，由规则推出来的触发时刻是相同的，才能让重复的入队拿到同一个运行。

   </details>

2. `missed-skip` 一个运行都没入队，调度为什么还要推进到 3 月 6 日？

   <details><summary>参考答案</summary>

   这几次触发已经按策略决定不补了。不推进的话，调度一直到期，每次 tick 都要重新规划同一段时间。

   </details>

3. `crash-before-advance` 里，第二次 tick 为什么只推进、不入队？

   <details><summary>参考答案</summary>

   第一次进程入队以后、推进以前退出，调度仍停在 9:00、仍然到期。第二次 tick 规划出同一个时刻、同一个幂等键，入队返回已有的运行（`existing=1`），然后推进。

   </details>

4. 重启时如果从“现在”重算下一次触发时刻，`re-register` 会发生什么？

   <details><summary>参考答案</summary>

   9:05 重算出来是明天 9:00，今天 9:00 那一次再也不会到期，`FireOnce` 补不上。沿用存着的时刻，upsert 什么都不改，tick 按策略补上了今天这一次。

   </details>

5. 每天 1:30 的调度，在 11 月 1 日触发几次？每天 2:30 的，在 3 月 8 日呢？

   <details><summary>参考答案</summary>

   11 月 1 日 1:30 出现两次，只在第一次触发；3 月 8 日没有 2:30，不触发。这是框架的规则，必须每天一次的任务要避开这段时间或改用 UTC。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：调度定义、`plan_fires`、`DurableScheduler` 与 SQLite 调度存储的实现。
- [Chrono-TZ 0.10](https://docs.rs/chrono-tz/0.10.4/chrono_tz/)：IANA 时区数据；时区规则会随政策更新，升级依赖后要重跑夏令时场景。

下一章是[第 28 章：Agent 团队](./agent-teams.md)：当多个执行者都能接收工作时，各自的会话、邮箱与生命周期。
