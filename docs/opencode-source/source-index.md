---
title: 逐章源码核对索引
description: 每章当前源码位置、固定行号与原书迁移关系。
pageClass: opencode-book
---

<!-- 由 scripts/sync-opencode-source.py 生成；正文校订在各章直接维护。 -->

# 逐章源码核对索引

[全书总览](./index.md) · [版本基线](./version-guide.md)

::: tip 本章学习目标
从主题找到固定源码，并区分原书目录、当前实现与验证范围。
:::

<OpenCodeMap active="source-index" />

所有链接固定到官方 `657986a`。以下索引核对文件存在、行号范围和内容摘要；它不能自动证明正文语义正确，也不等于运行了这些模块。

共 47 篇主题、245 处登记引用、159 个不同源码文件。39 个原书主题均有迁移记录，新增 8 篇主线专题。

## 逐章对应

| 当前章节 | 原书文件 | 当前源码入口 |
| --- | --- | --- |
| [架构总览：从单包到服务与运行时分层](./architecture.md) | `README.md` | [packages/protocol/src/api.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) |
| [Prompt：历史、指令、工具与请求钩子](./prompt-assembly.md) | `PromptContent.md` | [packages/core/src/session/model-request.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/model-request.ts#L144-L209) |
| [Effect 与 Scope：读懂新版服务组装](./effect-runtime.md) | 本站新增 | [packages/util/src/effect/app-node.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/effect/app-node.ts#L3-L14) |
| [Session：输入队列、执行协调与模型步骤](./session.md) | `session/README.md` | [packages/core/src/session.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session.ts#L138-L203) |
| [Tool：注册、请求快照与副作用执行](./tool.md) | `tool/README.md` | [packages/core/src/tool.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool.ts#L72-L137) |
| [Code Mode：把工具组合成一次受控执行](./codemode.md) | 本站新增 | [packages/core/src/tool.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool.ts#L101-L166) |
| [Provider：模型目录、连接与原生协议包](./provider.md) | `provider/README.md` | [packages/core/src/provider.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/provider.ts#L46-L111) |
| [AI 运行时：原生协议、传输与 Rust 工程](./ai-runtime.md) | 本站新增 | [packages/core/src/session/runner/step.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/runner/step.ts#L83-L148) |
| [Agent：行为配置与插件贡献的角色](./agent.md) | `agent/README.md` | [packages/core/src/agent.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/agent.ts#L53-L115) |
| [Permission：规则覆盖、保存授权与组织策略](./permission.md) | `permission/README.md` | [packages/core/src/permission/policy.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/permission/policy.ts#L92-L157) |
| [Question 与 Form：等待答复也是执行状态](./question.md) | `question/README.md` | [packages/core/src/tool/plugin/question.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/question.ts#L49-L114) |
| [Skill：本地目录、虚拟资源与按需读取](./skill.md) | `skill/README.md` | [packages/core/src/skill.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/skill.ts#L75-L140) |
| [Command：终端命令与会话命令是两个入口](./command.md) | `command/README.md` | [packages/core/src/command.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/command.ts#L22-L87) |
| [从 Scheduler 到 Automation、Job 与执行协调](./scheduler.md) | `scheduler/README.md` | [packages/core/src/automation.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/automation.ts#L111-L176) |
| [CLI：命令树、延迟 Handler 与服务连接](./cli.md) | `cli/README.md` | [packages/cli/src/index.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/index.ts#L67-L132) |
| [Server：类型化协议与领域服务之间的适配层](./server.md) | `server/README.md` | [packages/protocol/src/api.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/protocol/src/api.ts#L147-L212) |
| [ACP：客户端协议到会话服务的翻译层](./acp.md) | `acp/README.md` | [packages/cli/src/commands/handlers/acp.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/commands/handlers/acp.ts#L13-L59) |
| [IDE：编辑器扩展、终端与 ACP 的不同接法](./ide.md) | `ide/README.md` | [sdks/vscode/src/extension.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/sdks/vscode/src/extension.ts#L8-L73) |
| [PTY：交互终端、输出游标与连接票据](./pty.md) | `pty/README.md` | [packages/core/src/pty.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/pty.ts#L64-L129) |
| [Shell：目标环境、命令扫描与取消](./shell.md) | `shell/README.md` | [packages/core/src/tool/plugin/shell.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/shell.ts#L394-L459) |
| [Share：保留字段、历史服务与当前导出路径](./share.md) | `share/README.md` | [packages/schema/src/config.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config.ts#L43-L108) |
| [Project、Location 与 Environment：三个不同坐标](./project.md) | `project/README.md` | [packages/core/src/project.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/project.ts#L46-L111) |
| [File：目标解析、访问授权与文件变更](./file.md) | `file/README.md` | [packages/core/src/file-access.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/file-access.ts#L103-L168) |
| [Storage：SQLite、事件日志与消息投影](./storage.md) | `storage/README.md` | [packages/core/src/database/database.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/database/database.ts#L35-L100) |
| [Snapshot：文件树、步骤边界与选择性恢复](./snapshot.md) | `snapshot/README.md` | [packages/core/src/snapshot.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/snapshot.ts#L44-L109) |
| [Patch：解析补丁与受控文件变更](./patch.md) | `patch/README.md` | [packages/util/src/patch.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/patch.ts#L6-L71) |
| [Worktree：策略化代码副本与 Workspace 的边界](./worktree.md) | `worktree/README.md` | [packages/core/src/worktree.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/worktree.ts#L94-L159) |
| [Auth：凭证、集成连接与服务认证](./auth.md) | `auth/README.md` | [packages/core/src/credential.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/credential.ts#L40-L105) |
| [MCP：连接生命周期、工具、资源与能力协商](./mcp.md) | `mcp/README.md` | [packages/core/src/mcp/index.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/mcp/index.ts#L212-L277) |
| [Plugin：Transform、Runtime Hook 与 Scope](./plugin.md) | `plugin/README.md` | [packages/plugin/src/README.md](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/plugin/src/README.md#L12-L77) |
| [LSP：兼容配置与当前实现的核对边界](./lsp.md) | `lsp/README.md` | [packages/schema/src/config/lsp.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/config/lsp.ts#L6-L19) |
| [Formatter：写后格式处理与运行环境限制](./format.md) | `format/README.md` | [packages/core/src/formatter.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/formatter.ts#L57-L108) |
| [Client、SDK 与 Provider SDK：三个不同的 SDK](./provider-sdk.md) | `provider/sdk/openai-compatible/src/README.md` | [packages/client/package.json](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/client/package.json#L18-L64) |
| [Config：多来源加载、迁移与组织策略](./config.md) | `config/README.md` | [packages/core/src/config.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/config.ts#L344-L409) |
| [Bus：瞬时通知、持久事件与重放](./bus.md) | `bus/README.md` | [packages/core/src/bus.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/bus.ts#L121-L186) |
| [Env：进程变量、会话变量与执行环境](./env.md) | `env/README.md` | [packages/core/src/session/environment.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/environment.ts#L18-L33) |
| [Flag：按通道、配置与环境解析实验能力](./flag.md) | `flag/README.md` | [packages/core/src/flag.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/flag.ts#L16-L81) |
| [Global：路径解析、服务注入与运行时差异](./global.md) | `global/README.md` | [packages/util/src/global.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/global.ts#L15-L80) |
| [Installation：版本、通道与更新流程](./installation.md) | `installation/README.md` | [packages/cli/src/version.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/cli/src/version.ts#L8-L28) |
| [Bun 与平台适配：从封装函数到条件导入](./bun.md) | `bun/README.md` | [packages/core/package.json](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/package.json#L36-L101) |
| [ID：有序标识、Schema 类型与用途边界](./id.md) | `id/README.md` | [packages/schema/src/identifier.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/schema/src/identifier.ts#L19-L40) |
| [Util：共享能力、平台服务与纯函数](./util.md) | `util/README.md` | [packages/util/src/path.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/path.ts#L1-L66) |
| [记忆全景：保存、找回与本轮使用](./memory-overview.md) | 本站新增 | [packages/core/src/plugin/home-memory.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L42-L103) |
| [Home Memory：共享工作区与按需读取](./home-memory.md) | 本站新增 | [packages/core/src/plugin/home-memory.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L42-L103) |
| [后台整理：材料、水位与技能维护](./memory-maintenance.md) | 本站新增 | [packages/core/src/plugin/home-memory.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/plugin/home-memory.ts#L15-L69) |
| [历史检索：从关键词命中到原始证据](./session-search.md) | 本站新增 | [packages/core/src/session/search-index.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/search-index.ts#L10-L46) |
| [上下文压缩：保留、摘要与后台预计算](./context-compaction.md) | 本站新增 | [packages/core/src/session/compaction.ts](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/session/compaction.ts#L271-L345) |

## 核对方法与维护

当前正文直接维护在 `docs/opencode-source/`。修改后运行以下命令刷新索引、配图与摘要；`--check` 只比对，不改文件。源码 checkout 必须处于锁定提交，脚本读取 Git 对象，忽略上游未提交文件。

```sh
python3 scripts/sync-opencode-source.py --source /path/to/opencode
python3 scripts/sync-opencode-source.py --source /path/to/opencode --check
npm run docs:build
```

这两条 Python 命令属于本站维护命令，不会启动 OpenCode 或调用模型。原书导入器现在只生成归档和许可，不再覆盖正文。更新到另一个 SHA 时必须重新审阅正文、行号与来源文件，不能只修改版本字符串。

::: warning 常见误区
源码引用校验不是自动语义审稿。上游 test 文件存在不代表本次已运行；专题内实际离线测试见版本页，本书没有声称全仓或真实模型测试通过。
:::

## 本章结论

以固定源码查事实，以正文解释职责，以实际运行验收功能。三个证据范围分别记录。

## 检查理解

索引全部通过后，是否就能声称所有 provider 已可用？

<details><summary>参考答案</summary>

不能。索引只确认源码与文档引用一致，provider 可用性仍需凭证、连接、协议与真实调用验证。

</details>

## 参考资料

[机器可读清单](/opencode-source/manifest.json) · [版本与许可](./version-guide.md) · [返回全书总览](./index.md)
