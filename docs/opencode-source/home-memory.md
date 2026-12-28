---
title: "Home Memory：共享工作区与按需读取"
description: "追踪个人工作区的目录、Reference 注册和读取时点，区分项目组织、运行环境与功能开关。"
pageClass: opencode-book
---

# Home Memory：共享工作区与按需读取

[全书总览](./index.md) · [上一篇](./memory-overview.md) · [下一篇](./memory-maintenance.md)

::: tip 本章学习目标
追踪个人工作区的目录、Reference 注册和读取时点，区分项目组织、运行环境与功能开关。
:::

<OpenCodeMap active="home-memory" />

::: info 源码基线与证据范围
固定官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)（2026-12-28）。以下解释来自固定源码；贯穿示例是人工构造的教学材料，未调用模型验证记忆提炼效果。[版本与运行验证范围](./version-guide.md)。
:::

## 它首先是一组文件目录

Home Memory 是内置插件 `opencode.home-memory`。启用后，它为用户准备共享工作区，并向当前 location 注册一个可发现的 Reference。它没有先把所有对话向量化，也没有定义一张统一的“用户事实表”。

源码用 `path.join(global.data, "files")` 得到工作区，用 `path.join(global.config, "skills")` 得到个人技能目录。`global.data`、`global.config` 的实际位置由运行时环境决定，下面画的是源码关系，不假定每台机器都使用同一个绝对路径。

[![global.data 下的 files 包含 memory、projects、docs 和 scripts，技能位于独立的 global.config/skills；files Reference 公告目录，工具按需读取正文。](/opencode-source/figures/memory-workspace.svg)](/opencode-source/figures/memory-workspace.svg)

读图：技能目录与 `files` 是不同位置。Reference 提供发现入口，文件读取和技能加载是后续动作。[打开原图](/opencode-source/figures/memory-workspace.svg)。

| 源码位置 | 组织用途 | 如何理解边界 |
| --- | --- | --- |
| `global.data/files/memory/` | 用户偏好、事实、决定与更正 | 文件格式与名称由 Agent 整理 |
| `memory/projects/<name>/` | 只适用于某个项目的笔记 | 按项目命名的约定，不是访问隔离 |
| `files/docs/` | 为用户编写或管理的文档 | 不限于摘要或事实条目 |
| `files/scripts/` | 重复任务可复用脚本 | 保存脚本不等于已经执行或验证 |
| `global.config/skills/<name>/SKILL.md` | 可跨会话发现的工作流程 | 技能发现、正文加载、工具授权仍分层 |

## 插件怎样出现，又何时退出

插件先检查 `home_memory`，再检查 Environment。若存在非本地 Environment，就直接返回；不存在该服务或属于本地环境时，才继续准备目录与注册 Reference。创建目录失败会记警告，不能把“进入注册逻辑”当成目录已可写。

`home_memory` 和 `sqlite_fts` 都属于实验开关。固定源码中普通开关在 `local`、`dev` 构建默认开启，发布渠道默认关闭；显式环境覆盖优先于单项配置，之后才看 `all_flags` 与渠道默认值。这个描述针对当前 dev 提交，不能据此断言某个已发布安装包必然具有完全相同的机制。

阅读时可以按“渠道 → 生效配置 → Environment → Reference”依次排查。只看到磁盘目录存在，无法证明当前 location 已启用插件；目录也可能是更早会话留下的。

## Reference 自动加载的是什么？

`ReferenceInstructions.load()` 列出有说明的条目，按名称排序，把 `name`、`path`、`description` 渲染成可用 Reference 清单。它还会处理后续增加、修改与删除公告。

Home Memory 的 description 明确告诉模型：工作区跨项目和会话持久存在，里面的内容不会自动加载；在重复询问或重做工作之前，应先寻找已有资料。这是一条导航指令，和“本轮已经读取所有笔记”有本质区别。

因此本例可以分成如下动作：

1. 当前请求得到 `files` 的位置和用途说明。
2. Agent 检查 `memory/` 及 `memory/projects/demo-web/` 中的相关资料。
3. 读取人工示意的包管理器笔记，必要时回读原会话，确认更正范围。
4. 对照当前仓库的锁文件、贡献规范及用户本次要求，决定实际命令。

第二到第四步不是 Reference 注册函数自动完成的。要验证实际行为，应查看读文件、搜索与操作轨迹，而不是只截图可用 Reference 列表。

## 项目目录表达适用范围，不建立租户边界

“demo-web 使用 pnpm”应放在项目笔记中；“默认示例用 npm”可以留作共享偏好。这种组织帮助模型检索和判断适用范围，但所有项目笔记仍位于同一个个人共享工作区。

源码没有因为目录叫 `projects/demo-web` 就为它建立独立身份和授权域。项目检索过滤也只是查询条件。政企或多人部署若需要隔离用户、组织和项目，应另行设计身份、存储与工具权限边界，不能把个人目录命名当作隔离机制。

## 不必等到每日维护才能更正

description 允许 Agent 在有帮助时读取、写入、重组与删除资料。也就是说，用户当场更正包管理器时，正常会话就可以整理记忆；[周期维护](./memory-maintenance.md)是另一条补充路径。

对项目共同规则，源码提示应写入该项目的 `AGENTS.md`。个人记忆适合保存用户背景与例外，不应悄悄把个人偏好变成每位贡献者的强制规范。若两个来源冲突，先确认当前用户指令、项目规则与证据的新旧关系，再更新过时笔记。

::: warning 常见误区
共享工作区不代表所有文件每轮自动注入；项目子目录不代表独立安全域；维护提示中的路径范围也不等于底层沙箱。实际副作用依赖工具、Environment 和权限检查。
:::

## 本章结论

Home Memory 提供可持续整理的个人文件工作区和发现入口。它解决“资料可以放在哪里、怎样提示 Agent 去找”，实际读取、适用性判断和文件质量需要在运行轨迹中单独核对。

## 检查理解

demo-web 和另一个项目看到相同 files 路径，是共享记忆生效，还是项目隔离失效？

<details><summary>参考答案</summary>

这符合个人共享工作区的设计。项目笔记通过子目录表达适用范围；若业务要求强隔离，应在身份、存储和工具权限层另外实现，不能从目录命名推出隔离承诺。

</details>

## 参考资料

以下链接均固定到同一源码提交。机制测试的实际执行范围另见[版本与验证记录](./version-guide.md#memory-validation)。

- [目录、说明与环境门控](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L42-L103) · `packages/core/src/plugin/home-memory.ts`
- [内置插件注册](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/internal.ts#L225-L242) · `packages/core/src/plugin/internal.ts`
- [Reference 清单与变更指令](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/reference/instructions.ts#L49-L82) · `packages/core/src/reference/instructions.ts`
- [上下文加载 Reference 指令](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/context.ts#L240-L264) · `packages/core/src/session/context.ts`
- [实验开关登记与渠道说明](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/flag.ts#L1-L45) · `packages/schema/src/config/flag.ts`
- [覆盖顺序与默认渠道](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/flag/resolve.ts#L20-L64) · `packages/core/src/flag/resolve.ts`

[逐章源码核对索引](./source-index.md) · [下一篇 →](./memory-maintenance.md)
