---
title: 版本基线与新旧结构
description: 从原书 2026 年 1 月快照迁移到官方 dev 657986a，核对全书结构与验证边界。
pageClass: opencode-book
---

# 版本基线与新旧结构

[全书总览](./index.md) · [下一篇：架构总览](./architecture.md)

::: tip 本章学习目标
确认正在读哪份源码，理解旧模块的拆分与兼容边界，并能从固定链接复查正文。
:::

<OpenCodeMap active="version-guide" />

## 本次更新固定到哪里

截至 **2026 年 12 月 28 日（北京时间）**的核对，官方默认分支为 `dev`。本书锁定 [`657986ab28c2a3155d851cc989a58fa7706734d7`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)，提交时间为 **2026-12-28 03:46:54 UTC**，即北京时间 11:46:54。

最新发布版为 [`v2.6.7`](https://github.com/anomalyco/opencode/releases/tag/v2.6.7)，发布于 **2026 年 12 月 22 日**。本书分析的是固定的开发分支提交，不能把它的全部行为承诺给该发布包。后续 dev 继续前进，本书链接仍指向这一 SHA。

| 版本对象 | 固定值 | 含义 |
| --- | --- | --- |
| 本站新版讲解 | 官方 dev `657986a` | 本次所有源码引用的共同基线 |
| 最新发布标签 | v2.6.7 | 核对当日的 release，区别于 dev HEAD |
| 原书文档 | Ubik42 `33c65db`，2026-12-10 | 中文讲解仓库版本 |
| 原书保存的源码 | 作者注明 2026 年 1 月快照 | 原书未提供对应官方 SHA |

## 更新范围：保留目录，重新校订正文

原书的架构、Prompt、36 个模块与 SDK 附录共 39 篇，均保留站内主题地址并重新核对。本站不在过时正文前简单叠加“新版提示”，而是按当前实现重写其主线；SDK 附录改为中文的 Client / SDK / Provider 边界说明。

另外补充 Effect 生命周期、AI 运行时、Code Mode 三章，以及本页和逐章源码索引。全书现在有 **42 篇主题讲解、2 篇版本与核对附录，加总览共 45 页**。原书全部文件仍在归档包中，便于比较。

## 最重要的结构变化

| 旧书入口或观念 | 当前应怎样读 | 章节 |
| --- | --- | --- |
| packages/opencode/src 单包 | cli / protocol / server / core / ai 分包 | [架构](./architecture.md) |
| SessionPrompt / Processor 大循环 | Inbox、Execution、Runner、Step 与事件投影 | [Session](./session.md) |
| 基于路径数组的 JSON Storage | SQLite、KV、事件日志、投影表 | [Storage](./storage.md) |
| 唯一 AI SDK streamText 路径 | 原生 AI 协议包与 AISDK 兼容桥接 | [Provider](./provider.md)、[AI](./ai-runtime.md) |
| 工具注册即决定全部能力 | Transform、请求快照、资源权限与 Code Mode | [Tool](./tool.md) |
| 普通规则的单一覆盖顺序 | override、fallback、组织策略各有语义 | [Permission](./permission.md) |
| 旧 Question 模块 | QuestionTool 与通用 Form | [Question](./question.md) |
| Scheduler | Automation、Job、SessionExecution 分工 | [调度](./scheduler.md) |
| auth.json 作为唯一凭证存储 | Credential / Integration，旧文件用于迁移 | [Auth](./auth.md) |
| lsp 配置意味着运行服务 | 当前保留 Schema，主链路未找到旧等价实现 | [LSP](./lsp.md) |
| share 字段意味着旧分享 API | 区分兼容字段、历史服务与当前会话导出 | [Share](./share.md) |
| 单套 Bun 封装解释所有平台 | 服务注入与 Bun / Node / workerd 条件实现 | [运行时](./bun.md) |

其他章节也逐项改写了当前源码位置、职责和限制，完整对应关系见[逐章源码核对索引](./source-index.md)。这里覆盖原书范围及新增阅读主线，没有声称详解了整个大型仓库的全部桌面、Rust、云端和 UI 功能。

## 哪些已经验证

本书的源码证据来自固定 Git 对象。维护脚本检查引用文件存在、行号有效、摘要匹配、39 个原书主题都有去向，并检查目录、配图与来源清单一致。构建检查负责 Markdown、组件与站内链接；浏览器检查负责页面、图表和阅读入口。

这些检查验证的是文档与来源一致性。本次没有安装上游全部依赖、运行全套 Bun/Rust 测试或调用真实模型，没有将静态研读称为运行验收。正文引用的上游 test 文件只是可继续追踪的验证入口。

## 原书与许可

原书由 [Ubik42](https://github.com/Ubik42/OpencodeSrcChineseDoc/tree/33c65dbaeb347bf53054d1358ff86cfd0cc34d52) 发布，作者注明中文讲解由 Claude Opus 4.5 生成；中文文档采用 [MIT 许可](/opencode-source/LICENSE.txt)。官方 OpenCode 源码采用 [MIT 许可](/opencode-source/LICENSE-opencode.txt)。本站保留署名并注明改编。

[下载原书与 1 月源码归档](/opencode-source/opencode-source-snapshot.zip) · [当前官方固定源码](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) · [来源与文件摘要](/opencode-source/manifest.json) · [改动说明](/opencode-source/NOTICE.txt)

::: warning 常见误区
原书文档提交日期、原书源码快照日期、官方发布版本与当前开发分支提交是四个口径，不能互相代替。“已核对源码”也不等于“已在真实模型与所有平台实测”。
:::

## 本章结论

阅读当前站内正文时统一使用官方 657986a 基线；阅读 zip 时按原书历史快照理解。先确认版本，再追调用链。

## 检查理解

包版本仍写 2.6.7，为什么本书还要固定完整 SHA？

<details><summary>参考答案</summary>

开发分支在发布后仍可增加提交，而暂不修改 package.json 版本。SHA 锁定实际文件内容，release 标签则标识另一份发布基线。

</details>

## 参考资料

- [官方固定源码树](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7)
- [发布版 v2.6.7](https://github.com/anomalyco/opencode/releases/tag/v2.6.7)
- [逐章固定行号与摘要](./source-index.md)

[下一篇：架构总览与调用链 →](./architecture.md)
