---
title: "上下文压缩：保留、摘要与后台预计算"
description: "理解压缩触发与保留策略，追踪后台摘要的复用或失效，并区分任务延续、长期记忆和 RSI。"
pageClass: opencode-book
---

# 上下文压缩：保留、摘要与后台预计算

[全书总览](./index.md) · [上一篇](./session-search.md) · [下一篇](./source-index.md)

::: tip 本章学习目标
理解压缩触发与保留策略，追踪后台摘要的复用或失效，并区分任务延续、长期记忆和 RSI。
:::

<OpenCodeMap active="context-compaction" />

::: info 源码基线与证据范围
固定官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)（2026-12-28）。以下解释来自固定源码；贯穿示例是人工构造的教学材料，未调用模型验证记忆提炼效果。[版本与运行验证范围](./version-guide.md)。
:::

## 历史还在，为什么模型可能没看到？

长会话不能无限增长。对话持久化回答“发生过什么”，本轮上下文回答“这一次发给模型什么”。OpenCode 通过压缩边界重建活动历史，让摘要与必要保留内容承接当前工作；原始消息仍可由历史读取工具回读。

贯穿示例中，如果摘要只留下“改用 pnpm”，没有保留 demo-web 和“其他项目照旧”，后续模型可能错误推广。压缩机制可以保证某条消息和某个窗口怎样替换，却不能单靠状态机保证摘要保留了所有语义限定。

[![原始历史持续保留；接近阈值时先后台概括旧前缀并暂存，真正压缩时校验锚点和尾部预算，有效才使用，否则回到常规压缩；落地后形成新的活动上下文。](/opencode-source/figures/context-compaction.svg)](/opencode-source/figures/context-compaction.svg)

读图：后台摘要完成与正式压缩落地是两个时点，期间对话可以继续。原始历史、暂存摘要和当前模型输入并不相同。[打开原图](/opencode-source/figures/context-compaction.svg)。

## 何时触发：窗口、余量与设置一起决定

固定源码默认 `auto: true`、`keep: 15000`、`background: true`，但插件或配置可以调整。这里的 keep 是保留策略中的 token 预算，不能与上一章维护文本的字符串限制混用，也不保证恰好保留同样长度的逐字消息。

压缩入口区分手动、估算自动和模型溢出等情况。关闭 auto 会跳过自动与溢出处理的压缩路径，手动入口仍可用。自动判断使用估算与模型窗口，不是统一的“达到某个固定 token 数就压缩”。

`inputWindow` 在 input 和 context 均已知时取较小值，否则取可用值。`calculateCeiling` 先看 buffer 是否有效；没有显式覆盖时，预留窗口的 15%，窗口足够大时至少预留 16,000。窗口未知则返回无穷大，不靠未知上限估算出自动触发点。

这些数字来自本书固定版本，解释的是代码默认值。真实请求还受工具定义、系统指令、媒体与模型协议影响，不能只数用户可见文字就推断触发时刻。

## 常规压缩：摘要和保留区共同延续任务

文本压缩把较早内容汇总为摘要，并通过 keepID 等元数据让历史重建取回保留消息。在下一轮，活动历史从压缩边界恢复，随后加入新发生的消息。保留的是任务延续所需信息，不应把摘要理解为独立的永久用户画像。

支持原生压缩的 provider 则可能返回可重放的原生消息窗口。该窗口与普通文本摘要的表示及跨模型重放条件不同，历史读取逻辑会判断当前模型能否使用。切换模型时，不能假设每种 provider 的压缩产物都具有相同格式和可移植性。

对 demo-web，合格的教学摘要应保留“本项目 pnpm、其他项目仍按默认 npm”，并列出当前修改目标、已完成验证与待办。这是评测要求示意，**不是本次模型已经生成并通过核对的输出**。

## 后台预计算：先做准备，不提前替换当前上下文

当估算接近压缩阈值，且启用 auto 与 background、当前模型不走原生压缩时，`precompute` 有机会提前生成摘要。源码使用提前量和本轮剩余空间计算启动区间，而不是每一轮固定摘要。

它寻找当前模型最近有实际用量记录的助手消息作为锚点，检查模型与 variant、缓存年龄等条件，然后只摘要锚点之前的旧前缀。摘要运行在 fiber 中，暂存在进程内 Map；当前对话继续使用原有前缀，不立刻替换，以保留提示缓存的复用机会。

真正需要压缩时，`usePrecomputed` 再检查：

| 校验 | 若条件不满足 |
| --- | --- |
| 原历史起点与 keepID 仍对应当前历史 | 丢弃该结果，走常规压缩 |
| 锚点之后的尾部仍在预算内 | 尾部太长时不用旧摘要 |
| 当前没有切到原生压缩路径 | 改走原生路径 |
| 后台 fiber 成功完成 | 失败则回退；未完成时可能等待 |

后台过程还会因历史改变、失败或跟不上尾部增长而替换候选，失败次数有界。取消未完成任务会中断摘要，已经完成的候选可以保留供下次使用。暂存 Map 本身不是跨进程持久队列，不能假定应用重启后未落地的预计算仍然存在。

这种设计降低的是前台等待的机会。没有实际性能测量时，不能给出“延迟降低多少”或“每次都无感压缩”的结论。

## 未完成子任务：在落地时收集状态

后台摘要开始后，可能又启动了子 Agent 或后台工作。源码在 `publish` 正式落地压缩时重新收集 `subagents` 和 `background` 元数据，避免只记录摘要启动时的旧状态。

`compaction-background.ts` 负责整理当前会话运行中的后台工作列表，`compaction-subagents.ts` 负责子 Agent 状态。前者名字中的 background 指工作记录，不是前一节的摘要预计算函数。

这些元数据帮助后续上下文知道还有哪些工作在运行，但不是重新执行那些工作的命令，也不自动回滚已经发生的副作用。任务恢复还要依赖 Job、会话事件和相应工具的实际状态，详见[调度与后台任务](./scheduler.md)。

## 经验复用离 RSI 还差什么？ {#rsi-boundary}

这里用 RSI 指递归自我改进，即系统持续修改自身可复用能力，并用反馈决定哪些改动被保留。这个词并不是本书固定源码中一个已完整实现的功能模块。

| 环节 | 当前源码能说明的内容 | 完整改进闭环还需设计什么 |
| --- | --- | --- |
| 保存经验 | Home Memory、原始会话与检索 | 对事实来源、范围和过期条件做一致约束 |
| 修改流程 | 维护提示要求修复或创建 Skill | 对候选变更做版本管理与审阅 |
| 后续使用 | 按需加载笔记与技能 | 固定任务集与失败案例评测 |
| 判断收益 | 本专题未找到与该维护链配套的完整自动晋升机制 | 成功率、成本、时延、安全和回归判据 |
| 接受或撤销 | 文件修改由工具执行 | 晋升门槛、灰度策略、回退与审计 |

因此可以说固定版本具备“经验整理与技能复用”的基础路径，不能由此称它已经完成原生 RSI。上下文压缩更不等于 RSI：它改变的是本轮表示，主要目标是让当前任务继续。

## 怎样验收压缩后的正确性

先检查机制：触发事件、摘要或原生窗口、keepID、保留消息和任务元数据是否吻合。再检查语义：本项目 pnpm 的范围、已完成操作和未完成任务是否保留。最后在新请求中检查行为；若发现遗漏，就通过 [session.read](./session-search.md) 回到原始来源。

上游离线测试可以验证分支和状态，不自动证明真实模型摘要不遗漏。真实模型实验应固定模型、合成对话及判据，保存摘要、请求与失败案例；本轮没有将这类效果计为已验证。

::: warning 常见误区
压缩不等于删除原始历史；后台摘要完成不等于已经应用；任务元数据不等于副作用重放；会写技能不等于完整 RSI；有保留预算不等于语义零损失。
:::

## 本章结论

压缩把长历史变成可继续工作的当前上下文。后台预计算先准备候选，在真正应用时校验并补齐当前任务状态；长期记忆、原始回读和独立评测共同补足摘要的语义边界。

## 检查理解

后台摘要已经写好后又启动了一个任务，正式压缩会只记得旧的任务列表吗？

<details><summary>参考答案</summary>

源码在 publish 落地时重新收集子 Agent 与后台工作元数据，因此可以补上这时的运行状态。但这不等于重新执行任务，也不保证摘要正文覆盖了所有新语义，仍需核对保留区与后续消息。

</details>

## 参考资料

以下链接均固定到同一源码提交。机制测试的实际执行范围另见[版本与验证记录](./version-guide.md#memory-validation)。

- [默认设置与压缩入口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L271-L345) · `packages/core/src/session/compaction.ts`
- [后台摘要与锚点](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L359-L437) · `packages/core/src/session/compaction.ts`
- [取消、复用与失效处理](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L439-L490) · `packages/core/src/session/compaction.ts`
- [落地时收集任务元数据](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L965-L1008) · `packages/core/src/session/compaction.ts`
- [窗口与预留阈值](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L1270-L1308) · `packages/core/src/session/compaction.ts`
- [活动历史的压缩边界](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/history.ts#L280-L307) · `packages/core/src/session/history.ts`
- [保留消息的重建](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/history.ts#L330-L397) · `packages/core/src/session/history.ts`
- [后台工作检查点](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction-background.ts#L10-L50) · `packages/core/src/session/compaction-background.ts`
- [技能维护目标及其范围](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L52-L69) · `packages/core/src/plugin/home-memory.ts`

- [默认预留比例与最小值](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L125-L145) · `packages/core/src/session/compaction.ts`

- [摘要与保留区的表示](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L501-L532) · `packages/core/src/session/compaction.ts`

- [原生压缩替换窗口](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L603-L620) · `packages/core/src/session/compaction.ts`

- [keep 预算与消息选择](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L1090-L1130) · `packages/core/src/session/compaction.ts`

[逐章源码核对索引](./source-index.md) · [下一篇 →](./source-index.md)
