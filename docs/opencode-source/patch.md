---
title: "Patch：解析补丁与受控文件变更"
description: "将补丁语法解析、目标环境解析和真正写入分开跟读。"
pageClass: opencode-book
---

<!-- 本站校订正文，直接在 docs/opencode-source/ 维护；不要用原书导入器覆盖。 -->

# Patch：解析补丁与受控文件变更

[全书总览](./index.md) · [上一篇](./snapshot.md) · [下一篇](./worktree.md)

::: tip 本章学习目标
将补丁语法解析、目标环境解析和真正写入分开跟读。
:::

<OpenCodeMap active="patch" />

::: info 源码基线
按官方 `dev` 的 [`657986a`](https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7) 校订，提交于 **2026 年 12 月 28 日**。本章为源码静态研读；[版本、原书归档与验证范围](./version-guide.md)。
:::

## 公共解析与模型工具已分开

补丁语法和应用辅助逻辑在 `packages/util/src/patch.ts`，模型可调用入口在 `core/src/tool/plugin/patch.ts`，工具描述与语法材料放在 `tool/patch.txt` 和 `patch-grammar.txt`。

学习补丁时先区分“输入能解析”与“每个目标都允许修改”。增加、删除、更新、移动等操作涉及的路径，应按 FileAccess 的目标环境和权限规则处理，不能只验证补丁头部。

## 修改前后都需要明确状态

工具需处理原内容匹配、目标存在性、路径解析、写入及结果描述。不同工具之间的语义也不同：Edit 是定点文本替换，Write 是写入内容，Patch 是带操作语法的变更描述。

远程路径与本地路径不能统一交给本机 fs；当前实现为环境目标安排专门处理。读 `tool-patch-target-environment.test.ts` 可以看到上游如何表达这类边界，但本次没有运行上游测试。

## 补丁成功之后

工具执行成功只说明其文件变更已按实现完成。代码语法、类型、测试与用户需求仍需各自验证。Session 的快照与 diff 可以帮助展示和撤销文件变化，不能使外部副作用自动可逆。

::: warning 常见误区
补丁解析成功不代表写入被允许，也不代表改后的项目通过编译与测试。
:::

## 本章结论

将补丁语法解析、目标环境解析和真正写入分开跟读。继续阅读时，以本页固定提交链接追踪实际调用者，并将注册、执行与状态结算分别核对。

## 检查理解

为什么移动文件的补丁不能只检查源路径权限？

<details><summary>参考答案</summary>

移动还改变目标路径和可能的覆盖状态，所有实际受影响资源都需要按执行路径检查。

</details>

## 参考资料

以下链接全部固定到本书源码基线。测试链接用于说明上游验证意图；本次仅运行[专题范围内的离线机制测试](./version-guide.md#memory-validation)，不代表本章所有模块已运行验收。

- [补丁辅助逻辑](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/util/src/patch.ts#L6-L71) · `packages/util/src/patch.ts`
- [模型补丁工具](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/tool/plugin/patch.ts#L53-L118) · `packages/core/src/tool/plugin/patch.ts`
- [文件变更服务](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/src/file-mutation.ts#L37-L102) · `packages/core/src/file-mutation.ts`
- [上游环境目标测试](https://github.com/anomalyco/opencode/blob/657986ab28c2a3155d851cc989a58fa7706734d7/packages/core/test/tool-patch-target-environment.test.ts#L95-L160) · `packages/core/test/tool-patch-target-environment.test.ts`

[查看逐章源码核对索引](./source-index.md)

[下一篇：Worktree · 工作区隔离 →](./worktree.md)
