---
title: "历史检索：从关键词命中到原始证据"
description: "理解 FTS5 索引、范围过滤、search 与 read 的分工，利用锚点和翻页回读压缩前的消息。"
pageClass: opencode-book
---

# 历史检索：从关键词命中到原始证据

[全书总览](./index.md) · [上一篇](./memory-maintenance.md) · [下一篇](./context-compaction.md)

::: tip 本章学习目标
理解 FTS5 索引、范围过滤、search 与 read 的分工，利用锚点和翻页回读压缩前的消息。
:::

<OpenCodeMap active="session-search" />

::: info 源码基线与证据范围
固定官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)（2026-12-28）。以下解释来自固定源码；贯穿示例是人工构造的教学材料，未调用模型验证记忆提炼效果。[版本与运行验证范围](./version-guide.md)。
:::

## 先定位，再展开上下文

新会话要确认 demo-web 是否改用 pnpm，最快的路径通常不是读遍数据库，而是搜索 `pnpm`，核对命中会话的目录，再围绕消息展开前后文。只有看到“这个项目”和“其他项目照旧”，才能解释更正的范围。

OpenCode 把这两步提供为 `opencode.session.search` 与 `opencode.session.read`。前者返回会话与命中片段，后者从原始消息表读取指定窗口，能回读压缩之前的历史。两者都不是把整库自动注入当前模型。

[![原始消息经触发器与后台回填建立 FTS5 索引，search 在范围内定位命中，read 用 sessionID 与 messageID 回读原始消息，再将必要证据用于本轮。](/opencode-source/figures/memory-retrieval.svg)](/opencode-source/figures/memory-retrieval.svg)

读图：搜索使用派生索引，回读查询原始消息；锚点与游标负责定位，项目范围负责缩小候选。[打开原图](/opencode-source/figures/memory-retrieval.svg)。

## 索引什么，没索引什么？

索引覆盖会话标题、用户文本、助手文本及完成的 compaction 摘要。`system`、`synthetic`、`skill`、`shell` 等消息类型不作为索引文本，工具输出也不是完整的可检索语料库。某次工具输出中出现 pnpm，不保证关键词搜索能找到它，但命中邻近消息后可以用 read 查看调用细节。

实现采用 SQLite FTS5，tokenizer 为 `porter unicode61 remove_diacritics 2`，还会归一化部分特殊字母。它是词法全文检索，并没有在这里生成向量或调用 embedding 模型。因此 `package manager` 不必然召回只写了 `pnpm` 的消息；中文分词效果也不能从英文 tokenizer 名称推定，应按实际输入测试。

相关性排序使用 BM25，标题、摘要、用户文本、助手文本的权重分别为 3、2、1.5、1。这些数字是固定源码的配置，不是检索准确率。`sort: "recent"` 改按匹配消息的新近程度排序，也不意味着最近消息必然有效。

## 索引的生命期与工具开关不同

某个加载的 location 开启 `sqlite_fts` 后，配置插件启动全局后台构建服务。`ensure` 检查 SQLite 能力、索引版本及必需对象，建立视图和触发器，并按持久游标分块回填已有历史；遇到锁忙可重试，遇到坏行会缩小处理范围，并保留失败状态。

后续源表变化由 SQLite 触发器更新索引。较新 SQLite 可采用 contentless 的 `compact` 布局，较老版本使用保留必要文本的 `text` 布局，以支持删除索引项。缺对象时可以重建；不同布局是兼容策略，不是不同的搜索语义模型。

关闭 `sqlite_fts` 会影响工具贡献，但已建立的触发器仍可继续维护索引。不能把“工具从可用列表消失”理解为“索引被删除，后续不再存储派生文本”。构建期间返回 `partial: true` 时，未命中只表示当前结果不完整，不能当作“用户从没说过”。

## 范围是查询条件，需要主动核对

| 输入 | 作用 | 容易忽略的地方 |
| --- | --- | --- |
| `scope: "all"` | 默认跨数据库会话检索 | 不会自动只查当前项目 |
| `scope: "project"` | 工具包装层传入当前 projectID | 显式 sessionID 或 directory 会取代项目筛选 |
| `directory` | 指定目录及其下级 | 是位置筛选，不是权限隔离 |
| `sessionID` | 精确限定一个会话 | 可用于确认某条来源 |
| `subagents` | 是否包含子会话 | 有 query 搜索默认包含；无 query 列表默认不包含 |

无 query 时走会话列表路径，limit、offset 等默认值与全文搜索不同。不要把两种模式的分页语义混为一谈。

下面是**工具参数示意**，不是本次已执行的真实搜索输出；完整工具定义见章末固定源码：

```json
{ "query": "pnpm", "scope": "project", "sort": "recent" }
```

多个词要求同时匹配；带引号可查短语，末尾星号可查词前缀。若完整自然语言句子没有命中，可换成辨识度高的关键词，再通过 read 判断上下文。标题命中可能没有 messageID，此时先读取该会话的近期窗口或调整查询定位具体消息。

## read 怎样回到更正发生的位置

拿到命中的 `sessionID`、`messageID` 后，用默认 `around` 查看锚点前后的消息。实现检查锚点确实属于该会话，再按顺序读取。默认不指定锚点时，`around` 和 `before` 从最新位置开始，`after` 从最早位置开始。

继续读旧消息时，把返回的 `older` 作为 messageID，方向设为 `before`；继续读新消息时用 `newer` 和 `after`。单侧读取排除锚点，避免每页重复同一条。游标是消息 ID，不是能随意挪到另一个会话的通用页码。

默认 read 把工具调用简述成单行；`full: true` 可展开工具输入、输出和错误，并包含 system 消息。应只在核对证据需要时扩大窗口，避免用大量无关日志挤占当前上下文。

对贯穿示例，核对顺序是：命中 pnpm → 确认 demo-web 目录 → read 看到原话 → 需要时向前找到 npm 的旧要求 → 判断全局默认与局部更正 → 才整理笔记或选择命令。检索负责找到证据，模型仍需解释适用范围。

::: warning 常见误区
FTS5 不是语义向量检索；partial 阶段无结果不证明历史不存在；项目过滤不建立访问隔离；搜索到旧偏好不代表它尚未被更正。要读来源和前后文。
:::

## 本章结论

search 压缩定位成本，read 恢复证据上下文。两步结合，才能让长期笔记中的结论可追溯，也能在上下文压缩漏掉限定时找回原始信息。

## 检查理解

搜索命中“示例使用 npm”，能否直接在 demo-web 执行 npm install？

<details><summary>参考答案</summary>

不能。先确认命中会话的项目与时间，再查 pnpm 更正和附近消息。旧要求可能只是全局默认，项目例外仍优先适用于 demo-web；检索排序不能代替有效性判断。

</details>

## 参考资料

以下链接均固定到同一源码提交。机制测试的实际执行范围另见[版本与验证记录](./version-guide.md#memory-validation)。

- [FTS 布局与索引类型](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-index.ts#L10-L46) · `packages/core/src/session/search-index.ts`
- [版本、对象检查与重建](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-index.ts#L65-L130) · `packages/core/src/session/search-index.ts`
- [后台构建启动与重试口径](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-build.ts#L10-L35) · `packages/core/src/session/search-build.ts`
- [分块回填与失败恢复](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-build.ts#L45-L116) · `packages/core/src/session/search-build.ts`
- [工具参数与项目包装层](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/session-search.ts#L11-L101) · `packages/core/src/tool/plugin/session-search.ts`
- [范围、partial 与 BM25](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search.ts#L216-L269) · `packages/core/src/session/search.ts`
- [锚点验证与翻页](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search.ts#L349-L431) · `packages/core/src/session/search.ts`
- [工具关闭与触发器更新的区别](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/flag.ts#L31-L45) · `packages/schema/src/config/flag.ts`

- [Tokenizer 与字符归一化](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-index.ts#L208-L238) · `packages/core/src/session/search-index.ts`

- [按 location 开关启动全局回填](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config/plugin/session-search.ts#L8-L22) · `packages/core/src/config/plugin/session-search.ts`

[逐章源码核对索引](./source-index.md) · [下一篇 →](./context-compaction.md)
