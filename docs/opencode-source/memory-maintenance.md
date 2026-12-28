---
title: "后台整理：材料、水位与技能维护"
description: "沿状态机解释维护调度、文本裁剪、pending 重试与入队水位，并区分经验整理和完整改进闭环。"
pageClass: opencode-book
---

# 后台整理：材料、水位与技能维护

[全书总览](./index.md) · [上一篇](./home-memory.md) · [下一篇](./session-search.md)

::: tip 本章学习目标
沿状态机解释维护调度、文本裁剪、pending 重试与入队水位，并区分经验整理和完整改进闭环。
:::

<OpenCodeMap active="memory-maintenance" />

::: info 源码基线与证据范围
固定官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)（2026-12-28）。以下解释来自固定源码；贯穿示例是人工构造的教学材料，未调用模型验证记忆提炼效果。[版本与运行验证范围](./version-guide.md)。
:::

## “每日整理”是活动进程中的周期检查

正常会话可以主动修正记忆，Home Memory 还启动周期维护：插件激活后检查一次，再睡眠一小时，循环运行。代码注释说明 location 闲置会卸载，因此它不是应用关闭后仍执行的系统 cron，也不是每天固定时刻必定完成一次。

持久状态放在插件存储的 `state/global`，主要包含 `last`、最近维护 `session` 和待提交 `pending`。只有距离 `last` 至少 24 小时，才进入材料收集。首次运行没有状态时只写 `last = now`，不会立刻回填所有过去对话。

[![维护先初始化或检查间隔，到期后收集文本，没有材料则推进水位；有材料先保存 pending，再提交队列，接纳后推进水位，失败保留旧水位供重试。](/opencode-source/figures/memory-maintenance.svg)](/opencode-source/figures/memory-maintenance.svg)

读图：图底部单独列出后续执行。水位提交发生在请求接纳之后，实际改文件还在后续会话执行中。[打开原图](/opencode-source/figures/memory-maintenance.svg)。

## 材料来自近期会话的活动上下文

`collect` 先查询最多 100 个顶层会话，再筛选 `updated > last`，排除前一次维护会话与带 `homeMemoryMaintenance: true` 的会话。它不按每条消息的时间游标逐条消费，因此不能叫严格的逐消息增量处理；同一会话更新后，较早内容可能再次进入材料。

每个候选会话调用 `session.context`。该入口走 `SessionStore.context` 和 `SessionHistory.load(..., "latest")`，会受压缩边界影响，并不等于遍历原始消息表的全部历史。随后 `transcript` 只取用户文本与助手的文本部分，不收集完整工具输出、推理过程或全部附件。

| 固定源码限制 | 精确含义 | 对示例的影响 |
| --- | --- | --- |
| 单消息长度 4,000 | 超长时取开头 1,500 和末尾 2,500，中间插入标记 | 位于中部的项目限定可能丢失 |
| 单会话正文 40,000 | 超长时仅保留尾部 | 早期 npm 偏好可能不再出现 |
| 合并上限 200,000 | 累加时跳过使预算超限的会话段 | 不是保证遍历所有候选后完整覆盖 |
| 会话查询上限 100 | 先限量取会话，再按水位筛选 | 更新密集时不能声称历史无遗漏 |

前三项按 JavaScript `length` / `slice` 计算，是字符串的 UTF-16 代码单元口径，**不是 token 数**。截断标记、会话包裹与分隔符还要另计，不能把这些数字当作模型输入的精确 token 上限。

本例中，“这个项目改用 pnpm”应连同会话目录和“其他项目照旧”一起理解。如果裁剪、摘要或候选上限遗漏了限定，维护模型可能得到不完整证据。稳妥的笔记应保留来源线索，下一次不确定时仍能回读。

## 提示让模型整理，不是确定性事实合并器

维护提示要求模型提取值得记住的偏好、事实、决定、更正与重复任务；更新错误内容，删除过时信息，合并重复文件，拆分过大的文件，并修复技能步骤、路径和命令。

这些是模型的执行目标。源码没有在这里实现一个基于事实 ID 的冲突消解器，也没有自动断言“npm 全局偏好保留、demo-web 例外更新成功”。提示中的“只在工作区与技能目录操作”同样不构成独立的执行沙箱。

人工示意的合格结果是：保留默认 npm 的适用范围，在 demo-web 项目笔记中登记 pnpm 更正，避免把同一句话复制到多个互相矛盾的位置。是否真的得到这样的结果，要核对执行后的文件差异和新会话行为。

## pending 和 last 分别承诺什么？

有材料时，代码优先复用仍存在的 `pending` 会话，否则创建带维护标签的会话，位于 `global.home`，并将其归档。归档只是会话状态，不表示没有执行。

提交之前先把会话 ID 存到 `pending`。随后调用 `session.prompt({ delivery: "queue" })`。只有这个调用成功返回，才把状态写成 `{ session, last: now }`，清掉 pending。提交失败时水位不前进，下次可以复用已有待提交会话，避免每次失败都遗留一个新会话。

| 观察结果 | 可以确认什么 | 仍不能确认什么 |
| --- | --- | --- |
| 首次仅有 last | 起始水位已初始化 | 旧对话已被整理 |
| 到期但无材料，last 更新 | 本轮没有可用整理文本 | 数据库完全没有相关历史 |
| pending 存在，prompt 失败 | 会话可供重试，旧水位保留 | 请求已被执行 |
| prompt 接纳，last 更新 | 维护输入已提交到会话队列 | 笔记已写入、语义正确、技能可用 |
| 文件实际变化 | 发生了整理副作用 | 新会话一定正确复用 |

锁是模块中的 `Map<string, Semaphore>`，以工作区路径为键，协调同一进程内多个活跃 location。它不提供跨进程互斥或 exactly-once 交付保证。插件 setup 不持有该锁，避免维护触发冷 Home 激活时产生循环等待。

## 本次离线运行怎样核对状态机

上游 Home Memory 的 6 项测试和本书补充的 3 项分支测试均已运行通过。补充 fixture 使用可控时钟，直接调用固定源码的 `runMaintenance`，断言初始化不回填、23 小时不收集、25 小时无材料只推进水位；没有启动模型或写入个人记忆。

[查看完整 fixture](/opencode-source/code/memory-maintenance-fixture.test.ts) · [补充分支输出](/opencode-source/outputs/memory/maintenance-branches.txt) · [运行环境与完整范围](./version-guide.md#memory-validation)。这些结果验证分支行为，不能替代维护模型的文件差异与语义评测。

## 从记忆到技能：已有的是复用链路

[![对话经验可被整理为笔记或技能并在后续任务读取；评价、回归、版本晋升和回退属于需要额外设计的闭环，不能视作现有完整 RSI。](/opencode-source/figures/memory-skill-feedback.svg)](/opencode-source/figures/memory-skill-feedback.svg)

读图：蓝绿部分描述源码已有的组织与复用路径，橙色部分是本书提出的工程扩展。[打开原图](/opencode-source/figures/memory-skill-feedback.svg)。

对包管理器的选择适合写成事实笔记；“改完依赖后执行安装、检查锁文件、运行测试”的重复流程适合沉淀成 Skill。维护提示允许修复和编写技能，但没有因此形成自动衡量收益、晋升版本并回退失败改动的完整 RSI。具体差距见[压缩章的对照](./context-compaction.md#rsi-boundary)。

::: warning 常见误区
“每日”不等于固定 cron；水位提交不等于文件事务完成；进程内信号量不等于跨进程锁；维护模型收到要求不等于结果已经通过质量评测。
:::

## 本章结论

维护状态机确保材料收集、失败重试与请求接纳有清晰的顺序。它优化经验整理的机会与恢复路径，最终记忆是否正确仍需文件差异、来源核对和后续任务评测。

## 检查理解

维护 prompt 返回成功，last 已更新，但 pnpm 笔记还没变化。是否违反状态机？

<details><summary>参考答案</summary>

不一定。last 在队列接纳后推进，并不等待维护会话的文件副作用和质量评测。应继续检查该会话执行、工具结果与文件差异，不能单靠水位判断整理成功。

</details>

## 参考资料

以下链接均固定到同一源码提交。机制测试的实际执行范围另见[版本与验证记录](./version-guide.md#memory-validation)。

- [限制、状态与维护目标](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L15-L69) · `packages/core/src/plugin/home-memory.ts`
- [活动周期和文本提取](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L105-L133) · `packages/core/src/plugin/home-memory.ts`
- [pending 准备与会话收集](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L139-L184) · `packages/core/src/plugin/home-memory.ts`
- [接纳水位与裁剪](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L188-L220) · `packages/core/src/plugin/home-memory.ts`
- [context 的实际加载边界](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/store.ts#L240-L253) · `packages/core/src/session/store.ts`
- [活动历史重建](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/history.ts#L280-L307) · `packages/core/src/session/history.ts`
- [上游维护测试入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/test/plugin/home-memory.test.ts#L1-L80) · `packages/core/test/plugin/home-memory.test.ts`

[逐章源码核对索引](./source-index.md) · [下一篇 →](./session-search.md)
