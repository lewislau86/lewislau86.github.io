---
title: "第 36 章：Computer Use：受控桌面操作"
description: "用 ADK-Rust 3.0 的 adk-computer-use 参考图操作一个假桌面：并行观察、预览、批准绑定动作与策略的摘要、控制租约、只执行一次、独立核对。看清“已提交”不等于“已生效”，以及批准、预览、租约、回执各在哪一步被重新核对。"
pageClass: learn-agent-rust-course
prev:
  text: 第 35 章 · 浏览器操作
  link: /learn-agent-rust/browser-automation
next:
  text: 第 37 章 · Agent 间协议：A2A 与 ACP
  link: /learn-agent-rust/agent-protocols
---

# 第 36 章：Computer Use：受控桌面操作

[课程总览](./index.md) · [上一章](./browser-automation.md) · [学习路径](./learning-path.md#x03) · [下一章](./agent-protocols.md)

::: tip 本章学习目标
- 看懂一条受控的桌面动作流程：观察、预览、批准、租约、执行、核对，以及为什么整张图只有一个节点调用执行。
- 理解批准为什么要绑定摘要：批准的是“这一个动作在这一版策略下”，换一个动作、换一份预览，批准就不再有效。
- 分清三种结局：已核对、已提交但没核对、核对失败；以及执行之后才发现的问题（回执对不上）为什么撤不回。

**前置：** [第 6 章：图暂停、检查点与恢复](./graph-pause-resume.md)、[第 22 章：人工介入](./human-in-the-loop.md)、[专题 2：外部操作的可靠性](./side-effect-reliability.md)。

**实践方式：** 下载<a href="/learn-agent-rust/computer-use.zip" download>完整 computer-use.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需桌面权限、模型密钥或网络。
:::

::: info 第十一部分 · ADK-Rust 3.0 新增章节
本章没有旧版场景。adk-computer-use 是 **Beta** 层级，跟随 `computer-use-mcp` 的线上合同变化（D-6）。
:::

浏览器之外，助手还想替用户操作整个桌面：在笔记里记一行、在邮件客户端里发一封信、整理文件。桌面上的动作比网页更难撤回：发出去的邮件收不回来，删掉的文件可能找不回来；而且“点了发送”和“邮件真的发出去了”是两回事。

一个动作应当在什么时候被拒绝？人批准了一封邮件，助手能不能顺手发另一封？批准以后过了很久才执行，还算数吗？执行时桌面说“好了”，就真的好了吗？

本章用 adk-computer-use 的参考图对着一个假桌面逐个试。

<LearnAgentRustMap active="computer-use" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#computer-use)下载；解压后进入 `chapters/computer-use/`，或在代码库根目录运行 `python3 run.py run X03`。

<!-- experiment-library:end -->

::: info 本章实验状态
参考图（`build_reference_graph_with_checkpointer`）、它的各项核对、`ScopeAuthorizer`、adk-graph 的检查点与恢复都是真实实现。桌面是本章自己写的 `ComputerUseRuntime`：一个笔记应用、一个邮件应用、几个文件，全在内存里；预览时的策略（打字直接做、发邮件要批准、删文件拒绝）也是它给的，生产中这些由 `computer-use-mcp` 决定。没有模型：每个场景直接给出一个“提议的动作”。`approval-expired` 用真实时钟等 1.5 秒。真实桌面、`ComputerUseToolset`、`McpComputerActuator`、目标预约与评估回执没有演示。
:::

## 1. 先运行：十二个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd computer-use
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。全部场景跑完约 2 秒。

<<< @/public/learn-agent-rust/outputs/x03-summary.txt

`ending` 是这次图调用怎样结束：`completed`、`interrupted`（停在批准处），或 `refused@节点`（在哪个节点被拒）；`status` 是图最后给出的结果状态；`executions` 是假桌面真正执行了几次动作，这是判断“拒绝发生在动手之前还是之后”的依据。

## 2. 一条固定的流程

<<< @/public/learn-agent-rust/code/computer-use/src/main.rs#graph

`build_reference_graph` 是一张固定的 adk-graph 图：

1. **观察**：能力、截图、无障碍树三路并行，全部到齐才往下走。
2. **预览**：把提议的动作交给 runtime，得到一个“信封”（动作 ID、会话、主体、动作类别、执行模式、有效期、参数摘要、执行后的预期状态）和一个策略决定。
3. **分路**：可以直接执行、要批准、被拒绝三条路。
4. **批准**：图在这里中断，把预览交给批准人；批准人回填的批准必须带回动作摘要和策略摘要。
5. **预约与租约**：先预约目标（多个 Agent 抢同一个窗口时用；本章的 runtime 不建模，返回空），再向 runtime 要一个只供这一个写者使用的控制租约。
6. **执行**：整张图里唯一调用 `execute_action` 的节点，执行前再核对一遍有效期、租约、批准、权限范围。（预览、预约、租约也会访问 runtime，并在对方那里留下租约、预约这样的状态；“预览不改变桌面”是对 runtime 的信任。）
7. **核对**：由 runtime 的 `verify` 判断预期状态有没有出现，图只把结果如实分成三种。本章的假桌面重新读笔记来判断；生产中的 `ComputerUseMcpRuntime` 比对的是 `computer-use-mcp` 在回执里给的观察摘要，也就是对方自报的证据。

<<< @/public/learn-agent-rust/code/computer-use/src/main.rs#preview

预览时的策略由桌面一方给出（本章是假桌面里按工具名写死的 `classify`，生产中是 `computer-use-mcp`）：在笔记里打字可以直接做，发邮件属于“对外通信”要人批准，删文件属于“破坏性”直接拒绝。参数摘要绑定了动作的全部参数，换一个收件人就是另一个摘要。摘要也是 runtime 算的，图不会拿提议的动作重算一遍；绑定能不能成立，取决于 runtime 是否诚实。

## 3. 提交与生效是两回事

<<< @/public/learn-agent-rust/code/computer-use/src/main.rs#verify

<<< @/public/learn-agent-rust/outputs/x03-effect-missing.txt

- `allowed-verified`：打字、执行一次、重新读笔记，内容和预期的摘要一致，结果是 `completed`。
- `committed-unverified`：同样的动作，但预览没有声明执行后的预期状态。桌面说“已提交”，图如实报告 `committed_unverified`：没有可以核对的东西，就不声称已经生效。
- `effect-missing`：桌面说“已提交”，可笔记应用丢了这次输入。核对时内容对不上，结果是 `verification_failed`，桌面确实执行了一次（`executions=1`）。

这和[专题 2](./side-effect-reliability.md) 的教训一样：对方的回执说明它接受并做了这个动作，不说明预期的效果出现了。图把“已提交”和“已核对”分成两个字段（`committed`、`verified`），调用方不该把前者当成后者。还要注意：核对失败时 `committed` 也是 `false`，但动作可能已经发生（`effect-missing` 里桌面确实执行了一次）；判断有没有动手，要看回执，而不是这个字段。

## 4. 批准绑定在摘要上

<<< @/public/learn-agent-rust/code/computer-use/src/main.rs#approval

<<< @/public/learn-agent-rust/outputs/x03-approval-resume.txt

- `approval-interrupt`：发邮件的预览要批准，图在批准节点中断，带着预览和检查点，一次都没有执行。
- `approval-resume`：批准人看过预览，回填动作摘要、策略摘要和授权 ID，图从检查点恢复，取租约、执行一次、核对。这封邮件没有声明预期状态，所以结果是“已提交，未核对”。
- `approval-wrong-digest`：批准人回填的是另一封邮件（收件人不同）的摘要，批准节点拒绝，一次都没有执行。
- `preview-swap`：恢复时调用方塞进一份改过的预览，并按改过的摘要批准。`preview` 这个通道本身可以被覆盖，但图另外记了一条只能追加的预览历史，并在批准、预约、执行三处检查“历史恰好一条、而且和当前预览相同”。恢复时多出了第二条，图拒绝继续：批准只能针对图自己从 runtime 得到的那一份预览。
- `approval-expired`：预览的有效期只有 1 秒，批准人 1.5 秒后才批。批准节点不查有效期，放行了；租约也拿到了；执行节点再查有效期时拒绝，没有执行。批准不会让一个过期的动作重新有效。有效期按 ADK 所在机器的墙钟与 runtime 签发的时间比较，生产中两台机器的时钟偏差会直接影响判定。

[第 22 章](./human-in-the-loop.md)的审批绑定的是工具调用的指纹；这里绑定的是动作与策略的摘要，并且在执行前再核对一遍。两者的意思一样：人批准的是一个具体的动作，不是一张空白支票。

## 5. 执行前后的核对

<<< @/public/learn-agent-rust/outputs/x03-receipt-mismatch.txt

- `blocked`：删文件被策略拒绝，走“拒绝”这条路，没有执行。
- `lease-mismatch`：runtime 给的租约属于另一个主体，取租约的节点拒绝，没有执行。
- `missing-scope`：授权方只有 `computer:plan`，没有后台执行需要的 `computer:execute:background`，执行节点拒绝。权限范围由宿主构造图时交给的 `ScopeAuthorizer` 决定，不来自模型输出或图的状态。本章只演示了按范围检查；要按经过认证的主体和租户绑定，用 `ScopeAuthorizer::from_verified_identity`（接 adk-auth）。注意权限只在执行节点检查：权限不够的请求也先拿到了租约。
- `receipt-mismatch`：runtime 执行了动作，回执却说的是另一个动作。执行节点发现对不上，拒绝保存这份回执，图以失败结束，可桌面已经执行了一次（`executions=1`）。

最后一个场景值得多想：核对能拒绝一份对不上的回执，撤不回已经发生的动作。执行之后才发现的问题，要靠对账（专题 2）和人工处理；所以凡是能在执行前核对的（有效期、租约、批准、权限），参考图都放在执行之前。

还有一个代价：`ComputerUseRuntime` 没有释放租约的方法，`approval-expired`、`missing-scope`、`receipt-mismatch` 都在拿到租约以后失败，各自留下了一个占用中的单写者租约，只能等它过期或额度用完。图只在出错时释放目标预约。

### 用 Agent 驱动：ComputerUseToolset

参考图适合“一个动作一个流程”的场景。要让模型像使用 Claude 的 computer use 工具那样一步步点、输入、截图，adk-computer-use 还提供 `ComputerUseToolset`：它把 `computer.left_click`、`computer.screenshot` 等动作变成走受控工具路径的工具调用，执行者是你提供的 `ComputerActuator`（比如第 35 章 adk-browser 的 `WebDriverComputer`，或通过 `computer-use-mcp` 操作真实桌面的 `McpComputerActuator`）；工具策略、审批、急停、预算与动作账本决定每一个动作，一个动作被拒或失败，模型这一批里剩下的动作都不再执行。本章没有演示这一条路。写作时 `computer-use-mcp` 还没有发布参考图需要的受控工具（预览、执行、租约、预约），所以参考图只能对着自己写的 runtime 跑。

![左边是参考图的固定流程：能力、截图、无障碍树三路并行观察，汇合后预览，按策略分成直接执行、要批准、拒绝三条路；批准处中断并交出预览，批准人回填动作摘要与策略摘要；之后取控制租约，唯一的执行节点在动手前再核对有效期、租约、批准与权限范围，最后重新观察核对预期状态。右边是几种结局：预期状态对得上是已核对，没有声明是已提交未核对，对不上是核对失败；摘要不符、预览被换、过期、租约不属于自己、缺少权限都在执行前被拒；回执对不上在执行之后才发现，动作已经发生。](/learn-agent-rust/figures/x03-governed-desktop.svg)

左边是参考图的流程，右边是各种结局；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- x03-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `allowed-verified` | `ending=completed status=completed executions=1` |
| `committed-unverified` | `ending=completed status=committed_unverified executions=1` |
| `effect-missing` | `ending=completed status=verification_failed executions=1` |
| `blocked` | `ending=completed status=blocked executions=0` |
| `approval-interrupt` | `ending=interrupted class=communicate_external executions=0` |
| `approval-resume` | `ending=completed executions=1 outbox=1` |
| `approval-wrong-digest` | `ending=refused@request_approval executions=0 outbox=0` |
| `preview-swap` | `ending=refused@request_approval executions=0` |
| `approval-expired` | `ending=refused@execute executions=0 outbox=0` |
| `lease-mismatch` | `ending=refused@acquire_lease status=- executions=0` |
| `receipt-mismatch` | `ending=refused@execute status=- executions=1` |
| `missing-scope` | `ending=refused@execute status=- executions=0` |

<!-- x03-results:end -->

### 本章验证了什么、没验证什么 {#scope}

| 验证了（参考图 + 假桌面） | 没有验证 |
| --- | --- |
| 三条路（直接执行、批准、拒绝）；批准中断与从检查点恢复。 | 真实桌面、`computer-use-mcp`、坐标空间与设备像素比。 |
| 批准绑定动作摘要（摘要不符时在批准节点拒绝）；预览被换时拒绝。 | 策略变更后的批准失效（本章的策略摘要是常量）；执行节点里对批准的复核（本章的批准失败都停在批准节点）。 |
| （同上） | 目标预约（多 Agent 抢同一个窗口）与预约的清理；租约的释放（接口里没有）。 |
| 执行前核对有效期、租约、权限范围；执行后核对回执。 | `ComputerUseToolset` 与受控工具路径、取消桥（`CancellationBridge`）。 |
| 已核对、已提交未核对、核对失败三种结局。 | 评估器（`ComputerUseEvaluator`）与防篡改的评估回执。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 12 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-frontier-adk.py --lesson X03
python3 scripts/generate-learn-agent-rust-figures.py --lesson X03
python3 scripts/verify-agent-frontier-adk.py --lesson X03 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用（或桌面一方） |
| --- | --- |
| 固定的流程：并行观察、预览、分路、批准中断、租约、唯一的执行节点、核对。 | 预览时的策略决定（生产中由 `computer-use-mcp` 给出）；动作的类别与有效期。 |
| 批准绑定动作摘要（摘要不符时拒绝）；换掉预览会被预览历史发现。 | 批准人看懂预览；授权 ID 的签发与保管。 |
| 执行前再核对有效期、租约、批准与权限范围；执行后核对回执。 | 执行之后才发现的问题怎样对账与补救。 |
| 如实区分已核对、已提交未核对、核对失败。 | 声明可以核对的预期状态；读结果时不把“已提交”当“已生效”。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的受控桌面流程，在 ADK-Rust 里分布在这几处（adk-computer-use 为 Beta）：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 参考图 | [`adk-computer-use/src/graph.rs` · `build_reference_graph_with_checkpointer`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/graph.rs#L203-L575) | 观察、预览、分路、批准、租约、执行、核对的固定流程；只有执行节点改变桌面 |
| 批准绑定摘要 | [`adk-computer-use/src/graph.rs` · `validate_execution_approval`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/graph.rs#L67-L133) | 执行前再核对：分路没变、批准带回的动作与策略摘要和预览一致、授权 ID 没变 |
| 预览只能追加 | [`adk-computer-use/src/graph.rs` · `validate_preview_history`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/graph.rs#L41-L65) | 恢复时多出一份预览就拒绝继续 |
| 有效期 | [`adk-computer-use/src/runtime/binding.rs` · `validate_envelope_freshness`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/runtime/binding.rs#L26-L57) | 信封过期就拒绝；预览和执行时各查一次 |
| 租约与回执 | [`adk-computer-use/src/runtime/binding.rs` · `validate_lease`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/runtime/binding.rs#L110-L198) | 租约必须属于同一会话与主体、处于活动状态、还有动作额度、没有过期 |
| 权限范围 | [`adk-computer-use/src/auth.rs` · `ScopeAuthorizer::authorize`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/auth.rs#L94-L108) | 按执行模式要求 `computer:plan` / `computer:execute:background` / `computer:execute:foreground` |
| 运行时接口 | [`adk-computer-use/src/runtime/mod.rs` · `ComputerUseRuntime`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-computer-use/src/runtime/mod.rs#L99-L175) | 观察、预览、预约、租约、执行、核对；`verify` 区分已核对、已提交未核对、失败 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为执行成功就是效果出现了。** 回执说的是“做了”；预期状态对上了才算“生效”。
- **以为批准了就能执行任何类似的动作。** 批准绑定这一个动作的摘要和这一版策略的摘要。
- **以为恢复时可以换一份预览。** 预览历史只能追加，多出一份图就拒绝继续。
- **以为“已提交”字段为假就是没动手。** 核对失败时它也是假，动作可能已经发生。
- **以为批准会让过期的动作重新有效。** 执行前还会再查有效期。
- **以为核对能撤销错误。** 回执对不上是在执行之后发现的，动作已经发生了。
:::

<!-- transfer-thinking:start -->

## 迁移思考：批准的是一个动作，不是一类动作

人批准了助手发一封邮件，助手能否据此再发第二封、或者改一下收件人再发？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不能。本章的批准带着动作摘要和策略摘要，摘要绑定了全部参数：换一个收件人就是另一个摘要，批准节点直接拒绝；恢复时塞进另一份预览也会被拒；批准晚到、预览过期了，执行节点还会再查一次。批准的含义被收窄到“这一个动作、这一版策略、在有效期内”，所以人看到的就是将要执行的。

凡是要人批准的高风险操作（转账、发布、删除数据），批准记录都应当绑定操作的完整内容与当时的规则版本，并在执行前重新核对，而不是记一个“已批准”的布尔值。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

adk-computer-use 的参考图把每个桌面动作放进同一条固定流程：观察、预览、按策略分路、批准、租约、唯一的执行节点、核对。批准绑定动作与策略的摘要，换掉预览会被只能追加的预览历史发现；执行前再核对有效期、租约、批准和权限范围，所以摘要不符、预览被换、过期、租约不属于自己、缺少权限都在动手之前被拒。执行之后，图如实区分已核对、已提交未核对和核对失败；回执对不上能被发现，但动作已经发生，要靠对账补救。

## 检查理解

1. `effect-missing` 的桌面说“已提交”，为什么结果是 `verification_failed`？

   <details><summary>参考答案</summary>

   核对由 runtime 的 `verify` 完成：本章的假桌面重新读笔记的内容，和预览时声明的预期状态（内容的摘要）比较，对不上。回执只说明桌面接受并执行了动作，不说明效果出现了。

   </details>

2. `approval-wrong-digest` 的批准人确实批准了“发一封邮件”，为什么还是被拒？

   <details><summary>参考答案</summary>

   批准回填的动作摘要必须和中断时交出的预览的摘要一致。批准人批准的那封邮件收件人不同，摘要不同，批准节点拒绝，没有执行。

   </details>

3. `approval-expired` 的批准节点放行了，为什么最后没有执行？

   <details><summary>参考答案</summary>

   批准节点不查有效期；执行节点在动手前再查信封的有效期，发现已经过期，拒绝执行。租约虽然已经拿到，但执行前的核对不止看租约。

   </details>

4. `receipt-mismatch` 的图以失败结束，为什么 `executions=1`？

   <details><summary>参考答案</summary>

   回执的核对发生在执行之后。runtime 已经执行了动作，返回的回执说的却是另一个动作，图拒绝保存它并报错，但动作已经发生了。执行后才发现的问题要靠对账补救。

   </details>

5. 为什么 `missing-scope` 的权限来自 `ScopeAuthorizer`，而不是图的状态？

   <details><summary>参考答案</summary>

   图的状态可以在恢复时由调用方写入，也可能受模型输出影响。权限范围由宿主构造图时交给的授权器决定（生产中用 `from_verified_identity` 绑定经过认证的身份），在执行节点里检查；这样提示词或恢复时的输入改不了“你是谁、能做什么”。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-computer-use 的 `graph.rs`（参考图）、`runtime/mod.rs`（`ComputerUseRuntime`）、`runtime/binding.rs`（各项核对）、`auth.rs`。
- [computer-use-mcp](https://github.com/zavora-ai/computer-use-mcp)：生产中负责策略、目标校验、控制租约与幂等执行的桌面服务。
- [第 6 章：图暂停、检查点与恢复](./graph-pause-resume.md)、[专题 2：外部操作的可靠性](./side-effect-reliability.md)。

下一章：[第 37 章：Agent 间协议：A2A 与 ACP](./agent-protocols.md)。
