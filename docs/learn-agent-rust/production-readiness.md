---
title: "专题 4：生产准入与演练"
description: "上线前要能停、能留痕、能升级、能恢复：用 ADK-Rust 3.0 的跨进程急停开关、签名审计日志，加上 PostgreSQL 的启动时版本检查、迁移回滚与备份恢复演练，验证每一项在故障时怎样表现。"
pageClass: learn-agent-rust-course
prev:
  text: 专题 3 · 模型协议与质量评估
  link: /learn-agent-rust/model-evaluation
next:
  text: 专题 5 · 固定工作流与目标控制
  link: /learn-agent-rust/workflow-and-goal-control
---

# 专题 4：生产准入与演练

[课程总览](./index.md) · [学习路径](./learning-path.md#p04) · [课程架构](./architecture.md)

::: tip 本章学习目标
- 把“准许上线”拆成能在故障时检验的几件事：能不能立刻停下、动作有没有留痕、留痕能不能被改、升级和回退会不会读坏数据、备份能恢复多少。
- 用 ADK-Rust 的跨进程急停开关与签名审计日志，看清它们在控制面失联、审计存储不可用、记录被篡改时怎样表现。
- 在真实 PostgreSQL 上演练：旧程序遇到新表结构、迁移中途失败、备份恢复到另一个集群、损坏的备份。

**前置：** [专题 1：PostgreSQL 检查点](./postgres-checkpoints.md)、[专题 2：外部操作的可靠性](./side-effect-reliability.md)、[专题 3：模型协议与质量评估](./model-evaluation.md)。

**实践方式：** 下载<a href="/learn-agent-rust/production-readiness.zip" download>完整 production-readiness.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码，并准备 PostgreSQL 的服务端工具（`initdb`、`pg_ctl`、`postgres`、`pg_dump`、`pg_restore`，任意较新的主版本）。实验自己建两个临时集群，不需要常驻数据库，也不需要模型密钥。
:::

::: info 本章已迁移到 ADK-Rust 3.0
旧版用同步的 postgres 驱动自己写了一套应用层演练：固定身份的租户授权与审批、格式 1 / 2 的会话迁移与读者兼容矩阵、容量准入、readiness、租约 fencing、备份恢复，24 个场景由 Python 驱动，可从 git 标签 `learn-agent-rust-v1` 取得。新版的第一部分换成 ADK-Rust 自带的止损与留痕机制（`GovernanceControl`、`AuditTrail`、adk-auth 的签名审计日志）；第二部分保留 PostgreSQL 演练，迁移、启动时的版本检查与备份恢复对着 ADK 的表做。[对应表](#old-scenarios)列出了场景的变化。
:::

助手已经能重启续跑，工具重试也不会重复产生业务结果。现在业务方要把它开放出去，并在周五升级程序。上线评审会问几个问题：出了事，能不能一个命令让所有实例都停下？停的时候正在跑的工具怎么办？谁做了什么，有没有记录、记录能不能被改？升级以后旧程序还在跑会怎样？备份真的能恢复吗，恢复以后少了什么？

这一章不回答“能不能上线”，而是把这些问题变成可以在故障时检验的实验。

<LearnAgentRustMap active="production-readiness" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#production-readiness)下载；解压后进入 `chapters/production-readiness/`，或在代码库根目录运行 `python3 run.py run P04`。

<!-- experiment-library:end -->

::: info 本章实验状态
`GovernanceControl`（镜像模式）、`PostgresGovernanceStateStore`、`AuditTrail`、adk-auth 的 `AuditLog` / `AuditExport` / `Ed25519Signer`、`PostgresAuditLogStore`、`PostgresSessionService` 都是 ADK-Rust 的真实实现；两个 PostgreSQL 集群、`pg_ctl -m immediate`、`pg_dump` / `pg_restore` 真实运行；每一步是一个独立进程。模型是按脚本回复的替身；“审计存储不可用”用一个总是失败的记录器模拟。签名用固定种子的 Ed25519 密钥，只为让实验可以复现。没有真实身份认证、流量切换、告警或跨地域灾备。
:::

## 1. 先运行：九个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码，再指定 PostgreSQL 服务端工具所在的目录：

```sh
cd production-readiness
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
export P04_PG_BIN=/opt/homebrew/opt/postgresql@18/bin    # 或专题 1 的 P01_PG_BIN
cargo run --locked
```

程序建两个临时集群：**数据面**放会话事件与审计日志，**控制面**放急停开关的状态，也用作恢复演练的目标。把开关状态放在另一个集群，是为了能单独让控制面失联。编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。

<<< @/public/learn-agent-rust/outputs/p04-summary.txt

`runs` / `run` 是 Agent 回合怎样结束（`ok`，或者 `refused(错误码)`），`reads` 是工具一共真正读了几次文件。其他字段在各节解释。

## 2. 急停：一个命令，所有实例都停

<<< @/public/learn-agent-rust/code/production-readiness/src/main.rs#kill-switch

`GovernanceControl::mirrored` 让每个进程的控制对象镜像一份共享的状态（这里存在控制面的 PostgreSQL 里），每 100 毫秒读一次。运维进程调用 `freeze_replicated` 写入“冻结”，所有镜像它的进程在下一次读取后都冻结；`unfreeze_replicated` 解除。运行配置挂上它（`RunConfig::builder().governance(control)`）以后，**每次模型调用和每次工具调用之前**都检查一次。

<<< @/public/learn-agent-rust/outputs/p04-kill-switch.txt

`kill-switch`：冻结之前的回合正常完成；冻结期间的回合一开始就被拒（第一次模型调用之前，`governance.frozen`），一次文件都没读；解冻以后照常。

### 工具正在跑的时候按下急停

<<< @/public/learn-agent-rust/outputs/p04-freeze-mid-run.txt

`freeze-mid-run` 让工具停在半路，这时另一个进程冻结，等 300 毫秒（镜像至少读到一次）再让工具返回。工具**跑完了**，结果也进了会话；下一次模型调用之前被拒。急停不会打断正在执行的工具：已经开始的外部动作会做完。要能中途停下，工具自己要支持取消（[第 26 章](./background-tasks.md)），或者在动作之前就检查。

### 控制面失联

`control-plane-lost` 在工具停在半路时把控制面的数据库立即停掉，等 800 毫秒再让工具返回（轨迹里主控的 `[lab]` 行印在子进程输出之前，因为子进程的输出要等它结束才收集；实际顺序是工具先开始、数据库后停）。镜像超过 `max_staleness`（这里 500 毫秒，默认 30 秒）读不到开关状态，`check` 就**失败即关闭**：下一次模型调用被拒（`governance.stale`）。控制面恢复以后，新的回合照常运行。

这是一个取舍：控制面一抖动，所有实例都会停。`fail_open: true` 可以改成“读不到就照常跑”，代价是失联期间按下的急停不起作用。默认关闭是因为急停最需要的时候，往往正是系统不正常的时候。

## 3. 审计：写不进去就不做，写进去的不能改

<<< @/public/learn-agent-rust/code/production-readiness/src/main.rs#audit

运行配置挂上 `AuditTrail` 以后，受控路径上的每一次工具调用都会先写一条“决定”记录（允许、拒绝、等待批准），恢复时结果不明的调用也会记录。急停的冻结与解冻要另外用 `GovernanceControl::attach_audit` 把同一条审计链挂到控制对象上才会记录，而且是在后台写、不按 `Block` 阻塞（要等记录写下再生效，用 `freeze_recorded` / `unfreeze_recorded`）；本章没有挂，冻结只在控制面里留下状态。`AuditFailureMode` 决定写不进去时怎么办：

| 场景 | 模式 | 结果 |
| --- | --- | --- |
| `audit-block` 第一回合 | `Block`（默认） | 工具调用被拒（`audit.record_failed`），文件没有读，整个回合以错误结束（退出码 3） |
| `audit-block` 第二回合 | `Warn` | 记一条警告，工具照常执行 |

`Block` 的意思是“没有记录的动作不发生”。对读文件这种动作也许过严，对付款、发邮件则正好；两者可以用不同的运行配置分开。

### 签名审计日志

adk-auth 的 `AuditLog` 是一份签名的、Merkle 哈希链接的日志：每条记录的哈希接在前一条后面，检查点用 Ed25519 签名。记录存在数据面的 `PostgresAuditLogStore` 里；本程序在每个回合结束后（包括以错误结束的回合）调用 `checkpoint()` 签一个检查点，之前的记录都能离线验证。

<<< @/public/learn-agent-rust/outputs/p04-audit-verify.txt

`audit-verify` 跑两个回合，导出日志、用受信任的公钥验证：2 条记录都在签名范围内，验证通过。然后直接在数据库里把第一条记录里的 `read_file` 改成 `send_mail`，再验证：叶子哈希对不上、哈希链断了、根哈希和签名的检查点对不上，验证失败。能改数据库的人改得了记录，但伪造不了签名；验证要用不在数据库里的公钥。

这个验证只对着数据库里的内容做，所以有两个它发现不了的删除。一是最后一个检查点之后、还没签名的记录（验证报告里有 `unsigned_tail` 字段，本章没有打印）被删掉。二是把最新的检查点连同它覆盖的记录一起删掉：剩下的是一条更短、但每一处都签名正确的日志。要发现这两种删除，必须把检查点同时写到数据库之外（外部锚点 `CheckpointAnchor`，比如一个只能追加的文件或时间戳服务），验证时和数据库里的最新检查点对比。私钥应放在 KMS / HSM 里，本章固定种子只为复现。

## 4. 升级：旧程序遇到新表结构

<<< @/public/learn-agent-rust/outputs/p04-schema-ahead.txt

ADK 的每个 PostgreSQL 存储都在注册表里记着已应用的迁移版本。`schema-ahead` 模拟“新版程序已经把会话表升到了 99 版”，再启动本章这一版：`migrate()` 发现数据库比自己知道的更新，拒绝启动（`schema version mismatch: database is at v99 but code only knows up to v3`）。

这个保护只在启动时调用 `migrate()` 才生效；读写路径本身不检查版本。所以每个实例启动时都应先调用它，失败就不接流量。它也说明了回退的方向性：如果新版的升级在注册表里写下了旧版不认识的迁移版本，直接换回旧二进制就起不来；要么继续用能读新格式的版本，要么另写并演练反向迁移。

### 应用自己的迁移

<<< @/public/learn-agent-rust/code/production-readiness/src/main.rs#app-migration

`app-migration` 把应用自己的一张表从格式 1 升到格式 2：加一列、回填、记版本，放在一个事务里。第一次在提交之前注入错误：程序捕获这个错误、报告“迁移失败”后正常退出（所以 `failed_exit=0`，失败看的是输出和表的状态），事务丢弃，PostgreSQL 连同 `ALTER TABLE` 一起回滚，格式仍是 1、两行数据都在、没有新列。去掉故障再跑一次升到格式 2；再跑一次发现已经是 2，不重复修改。

PostgreSQL 的 DDL 可以放进事务回滚，这是它的特点，不是所有数据库都这样。大表上的 DDL 会长时间持锁，不停机的升级要分成“扩展兼容读写 → 回填 → 切换 → 退役旧写者”几步，各自演练；本章没有做。

## 5. 备份要恢复到另一处

<<< @/public/learn-agent-rust/code/production-readiness/src/cluster.rs#backup

<<< @/public/learn-agent-rust/outputs/p04-backup-restore.txt

`backup-restore` 的顺序：会话 s1 跑一个带签名审计的回合 → `pg_dump` 导出数据面的数据库 → 会话 s2 又跑了一个回合（备份之后的提交）→ 立即停掉源数据库 → 把备份 `pg_restore` 到控制面集群里的一个新数据库（整体一个事务，出错就中止）→ 新进程对着恢复出来的库读会话、验证审计日志。

结果：s1 的 4 个事件都在，s2 不存在，审计日志验证通过。备份之后的那次提交丢了，这就是这次恢复的数据缺口：按提交数说是 1 个回合，不能说成“没有丢数据”。

`corrupt-backup` 把备份文件截掉一半再恢复：`pg_restore` 失败，目标库里一张表都没有（`--single-transaction` 让失败的恢复不留半截数据）。

`pg_dump` 导出的是一个数据库的一致逻辑快照，不含集群级的角色等全局对象；生产上的持续备份要按需求选文件系统备份、基础备份加 WAL 归档（PITR）。本章只测了“能恢复、恢复了什么、少了什么”，没有测完整事故的 RTO：发现故障、人工判断、准备环境、外部对账、流量切换都不在里面。

![左边是运行时的止损与留痕：急停开关的状态在控制面数据库里，每个进程每 100 毫秒镜像一次，冻结在下一次模型调用前生效，正在跑的工具会做完，控制面失联超过 500 毫秒失败即关闭；审计写不进去时 Block 模式拒绝动作，签名审计日志被改一条，离线验证就失败。右边是数据库演练：旧程序遇到更新的表结构拒绝启动，应用迁移在提交前失败整体回滚，备份恢复到另一个集群后备份之后的提交缺失，截断的备份恢复失败、目标库为空。](/learn-agent-rust/figures/p04-stop-trace-recover.svg)

左边是运行时的止损与留痕，右边是数据库演练；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- p04-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `kill-switch` | `runs=[ok,refused(governance.frozen),ok] reads=2` |
| `freeze-mid-run` | `run=refused(governance.frozen) reads=1` |
| `control-plane-lost` | `run=refused(governance.stale) then=ok reads=2` |
| `audit-block` | `block=refused(audit.record_failed) reads_after_block=0 warn=ok reads=1` |
| `audit-verify` | `records=2 clean_valid=true tampered_valid=false` |
| `schema-ahead` | `old_build_exit=4` |
| `app-migration` | `failed_exit=0 after_failure=[format=1,rows=2,status_column=0] after=[format=2,rows=2,status_column=1]` |
| `backup-restore` | `s1=4_events s2=missing audit_valid=true` |
| `corrupt-backup` | `restore=failed tables_in_target=0` |

<!-- p04-results:end -->

### 与旧版场景的对应 {#old-scenarios}

| 旧版（应用层演练） | 新版（ADK-Rust） | 变化 |
| --- | --- | --- |
| `untrusted-identity`、`tenant-isolation`、`approval-role`、`approval-tenant`、`approval-revision`、`approval-once` | （无） | 身份、权限与审批见[第 3 章](./permissions.md)、[第 22 章](./human-in-the-loop.md)；本章不再演示。 |
| `old-reader-rejected`、`future-version` | `schema-ahead` | 版本检查由 ADK 的迁移注册表在启动时做。 |
| `old-session`、`new-reader-old-session` | （无） | 新版程序遇到旧表结构时，`migrate()` 向前升级；本章没有单独演示。 |
| `migration-unsupported`、`migration-rollback`、`migration-forward`、`migration-replay` | `app-migration` | 应用自己的表；失败回滚、成功、重复都在一个场景里。 |
| `readiness-gates`、`load-burst`、`duplicate-admission`、`drain-and-finish` | `kill-switch`、`freeze-mid-run`、`control-plane-lost` | 停止接单换成框架的跨进程急停；容量准入见[第 25 章](./task-system.md)的运行队列。 |
| `worker-death-takeover`、`stale-worker-fenced` | （无） | 租约与纪元见[第 30 章](./autonomous-workers.md)。 |
| `database-outage` | `control-plane-lost` | 只演示了控制面失联时失败即关闭；数据面数据库在一轮中途停掉见[专题 1](./postgres-checkpoints.md)的 `restart-mid-turn`。 |
| `backup-snapshot`、`restore-separate-cluster`、`corrupt-backup` | `backup-restore`、`corrupt-backup` | 恢复的是 ADK 的会话与审计表。 |
| （无） | `audit-block`、`audit-verify` | 新增：审计写不进去时拒绝动作；签名日志的篡改检测。 |
| 24 个场景，Python 驱动 | 9 个场景、3 项测试 | 主控就是本程序自己。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 9 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
export P04_PG_BIN=…                                  # PostgreSQL 服务端工具所在目录
python3 scripts/verify-agent-capstone-adk.py --lesson P04
python3 scripts/generate-learn-agent-rust-figures.py --lesson P04
python3 scripts/verify-agent-capstone-adk.py --lesson P04 --check
```

### 把演练结果变成发布记录

| 发布阶段 | 本章已有证据 | 真正发布前仍需填入的内容 |
| --- | --- | --- |
| 冻结候选版本 | `Cargo.lock`、固定的 ADK 提交、启动时的表结构版本检查。 | 部署镜像与配置摘要、模型与工具协议标识（专题 3）、数据规模与拓扑。 |
| 准入前核对 | 迁移失败整体回滚；旧程序拒绝新表结构。 | 真实认证与权限、停机或在线升级方案、反向迁移或继续前进的决定。 |
| 运行中止损 | 急停在下一次模型调用前生效；控制面失联失败即关闭。 | 谁有权按下急停、怎样通知、正在跑的外部动作怎样对账（专题 2）。 |
| 留痕 | 审计写不进去时拒绝动作；签名日志能发现对已签名记录的修改。 | 私钥保管、外部锚点、审计保留期与查阅权限。 |
| 故障与恢复 | 恢复到另一个集群，报告备份之后缺失的提交。 | 持续备份、完整 RTO / RPO、外部业务结果的对账、流量切换。 |

没有运行的项要明确写“未验证”，不能把总状态改成绿色来消除它们。

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| `GovernanceControl`：跨进程镜像的急停开关，每次模型与工具调用前检查；读不到状态超时失败即关闭。 | 谁能冻结；工具怎样中途取消；正在跑的外部动作怎样对账。 |
| `AuditTrail`：受控路径上的每个决定都记录；`Block` 时写不进去就不做。 | 哪些动作用 `Block`、哪些用 `Warn`；审计存储的可用性。 |
| adk-auth `AuditLog`：哈希链、Ed25519 签名检查点、离线验证。 | 私钥放在哪；外部锚点；谁来验证、多久验证一次。 |
| 每个存储的 `migrate()`：并发安全，遇到更新的表结构拒绝。 | 启动时调用它；升级与回退方案；应用自己的迁移。 |
| （无） | 备份策略与恢复演练；恢复后的缺口与外部对账。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的急停、审计与迁移，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 急停开关 | [`adk-core/src/governance.rs` · `GovernanceControl`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/governance.rs#L148-L150) | 进程内或镜像共享状态；`check` 在每次模型与工具调用前执行 |
| 镜像的读取与过期 | [`adk-core/src/governance.rs` · `GovernanceMirrorConfig`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/governance.rs#L221-L234) | 默认每 2 秒读一次、30 秒读不到就失败即关闭；`fail_open` 改成照常运行 |
| 跨进程冻结 | [`adk-core/src/governance.rs` · `freeze_replicated`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/governance.rs#L742-L751) | 比较并交换写入共享状态，再在本地生效 |
| 审计失败时怎么办 | [`adk-core/src/audit_log.rs` · `AuditFailureMode`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/audit_log.rs#L901-L907) | `Block`（默认）：记录写不进去的动作不发生；`Warn`：记警告后继续 |
| 受控路径上的决定记录 | [`adk-core/src/governance.rs` 第 2482 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-core/src/governance.rs#L2482) | 允许执行之前先写一条记录，写不进去（Block）就返回错误 |
| 签名审计日志 | [`adk-auth/src/signed_audit/log.rs` · `AuditLog`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-auth/src/signed_audit/log.rs#L192-L201) | 哈希链接的记录、Merkle 树、Ed25519 签名检查点 |
| 离线验证 | [`adk-auth/src/signed_audit/verify.rs` · `verify`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-auth/src/signed_audit/verify.rs#L184-L428) | 核对顺序、叶子哈希、哈希链和签名检查点；最后一个检查点之后的记录不受签名保护 |
| 版本更新的数据库 | [`adk-session/src/migration.rs` 第 161 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-session/src/migration.rs#L161) | 注册表里的版本比这一版知道的新，`migrate()` 拒绝 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为急停会打断正在执行的工具。** 它在下一次模型或工具调用前生效；已经开始的动作会做完。
- **以为控制面失联时急停照常起作用。** 默认失败即关闭，所有实例都停；改成失败即开放，失联期间的急停就无效。
- **以为审计记录在数据库里就不能改。** 能改数据库的人改得了记录；签名让修改能被发现，删除最新的检查点和记录要靠外部锚点才能发现。
- **以为表结构版本在每次读写时都检查。** 只在启动时调用 `migrate()` 才检查。
- **以为恢复成功就是没有丢数据。** 备份之后的提交缺失；外部业务结果也不会随数据库回滚。
:::

<!-- transfer-thinking:start -->

## 迁移思考：恢复演练要闭合业务链

数据库恢复成功，能否宣布事故 RTO 已达标？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不能。本章的恢复只覆盖了事故链的一段：备份能恢复、恢复后会话与审计日志可读、缺了备份之后的一个回合。还要继续核对认证、流量切换、积压任务、外部回执与业务验收；只恢复数据库只覆盖事故链的一段。

准入结论必须写明版本、负载、故障和恢复终点，才有可复用的工程意义。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

准入要写成能在故障时检验的条件：急停能让所有实例在下一次调用前停下，控制面失联时宁可停；没有审计记录的动作不发生，记录被改能被发现；旧程序遇到新表结构拒绝启动，迁移失败整体回滚；备份能恢复到另一处，并说清少了什么。框架给了急停、审计、签名和迁移注册表；什么时候按、谁来验证、怎样升级、怎样恢复与对账，仍是团队自己的流程。

## 检查理解

1. `freeze-mid-run` 里急停按下时工具正在跑，为什么文件还是被读了？

   <details><summary>参考答案</summary>

   急停在每次模型调用和工具调用**之前**检查，不打断已经开始的工具。工具跑完、结果进了会话，下一次模型调用之前才被拒。

   </details>

2. `control-plane-lost` 里没有人按急停，为什么回合也被拒了？

   <details><summary>参考答案</summary>

   镜像超过 500 毫秒读不到开关状态，框架默认失败即关闭，按“可能已冻结”处理，错误码是 `governance.stale`。

   </details>

3. 篡改审计记录的人也能改数据库里的签名吗？为什么验证仍然失败？

   <details><summary>参考答案</summary>

   他能改数据库里的任何字段，但没有私钥，伪造不了新的签名；验证用的是不在数据库里的公钥，改过的记录哈希对不上已签名的检查点。

   </details>

4. 升级成功以后能直接换回旧二进制吗？

   <details><summary>参考答案</summary>

   如果升级在迁移注册表里写下了旧版不认识的版本，就不能：旧二进制启动时 `migrate()` 发现数据库比自己知道的更新，拒绝启动。要么继续用能读新格式的版本，要么另写并演练反向迁移。升级没有改动 ADK 的表结构时，旧二进制仍能启动，但它是否读得懂应用自己的新格式，要另外检查。

   </details>

5. `backup-restore` 能报告 RPO=0 吗？

   <details><summary>参考答案</summary>

   不能。备份之后的那一次回合在恢复出来的库里不存在；本章按提交数报告缺口，没有测时间口径的 RPO，也没有测完整事故的 RTO。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-core 的 `GovernanceControl` 与 `AuditTrail`、adk-auth 的签名审计日志、adk-session 的 PostgreSQL 存储与迁移注册表。
- [PostgreSQL：pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html)、[pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html)、[备份与恢复](https://www.postgresql.org/docs/current/backup.html)。
- [Transparent Logs for Skeptical Clients](https://research.swtch.com/tlog)：签名检查点与 Merkle 树日志的思路。
- [专题 1](./postgres-checkpoints.md)、[专题 2](./side-effect-reliability.md)、[专题 3](./model-evaluation.md)：本章准入判断的基础。

下一专题是[固定工作流与目标控制](./workflow-and-goal-control.md)：将固定业务路径与有上限的继续策略连接起来，区分正常返回和目标完成。
