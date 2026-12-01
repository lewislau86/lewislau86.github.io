---
title: "第 34 章：沙盒与代码执行"
description: "让模型写的代码跑在 ADK-Rust 3.0 的 adk-sandbox 里：只管超时、环境与输出的 ProcessBackend，加上 bubblewrap / Seatbelt 强制的同一后端，以及进程内的 WasmBackend。看清哪些边界真的被强制、同一份策略在两个平台和两种网络模式下为什么含义不同，执行失败为什么以普通结果返回。"
pageClass: learn-agent-rust-course
prev:
  text: 专题 6 · Agent RSI 与受控自我改进
  link: /learn-agent-rust/agent-rsi
next:
  text: 第 35 章 · 浏览器操作
  link: /learn-agent-rust/browser-automation
---

# 第 34 章：沙盒与代码执行

[课程总览](./index.md) · [上一章](./agent-rsi.md) · [学习路径](./learning-path.md#x01) · [下一章](./browser-automation.md)

::: tip 本章学习目标
- 把“让模型运行代码”拆成两件事：执行工具怎样把代码交给后端，后端到底限制了什么。
- 分清三层边界：进程本身（环境、超时、输出）、操作系统强制（文件、网络）、进程内的 WebAssembly（内存、时间，没有文件与网络）。
- 认识宿主还要自己把关的地方：按代码文字审查靠不住，执行失败以普通结果返回，急停与运行预算怎样结束一段正在运行的代码。

**前置：** [第 3 章：工具权限与审批](./permissions.md)、[第 24 章：错误分类与恢复](./error-recovery.md)、[专题 4：生产准入与演练](./production-readiness.md)（急停）。

**实践方式：** 下载<a href="/learn-agent-rust/sandboxed-execution.zip" download>完整 sandboxed-execution.zip</a>，按[第 1 节](#hands-on)取一次 ADK-Rust 源码后运行；无需模型密钥或网络。操作系统强制在 Linux 上要 `bwrap`，在 macOS 上用系统自带的 `sandbox-exec`。
:::

::: info 第十一部分 · ADK-Rust 3.0 新增章节
从本章起是第十一部分：让 Agent 执行代码、操作浏览器与桌面、调用其他 Agent、常驻运行。这些主题在旧技术栈下没有可学习的实现，所以没有旧版场景；每章先回答“风险在哪、框架怎样约束它”，再动手。本章用到的 adk-sandbox 是 Stable 层级。
:::

助手已经会读写文件、调用工具。现在用户请它“跑一下这段脚本看看结果”：模型写出代码，宿主替它执行。代码是模型写的，模型读过的网页、文件、工具结果都可能影响它写什么，所以要把这段代码当成不可信的输入。

它会读到不该读的文件吗？会连到内网的服务吗？一个死循环、一个往后台丢的子进程、一次几兆字节的输出，会拖垮宿主吗？代码跑到一半，运维按下急停，它停不停？宿主在执行前看一眼代码文字，能不能挡住危险的命令？

本章用 ADK-Rust 的 adk-sandbox 逐个试。

<LearnAgentRustMap active="sandboxed-execution" />

<!-- experiment-library:start -->

全书实验可从[统一代码库](./experiments.md#sandboxed-execution)下载；解压后进入 `chapters/sandboxed-execution/`，或在代码库根目录运行 `python3 run.py run X01`。

<!-- experiment-library:end -->

::: info 本章实验状态
`SandboxTool`、`ProcessBackend`、bubblewrap 强制器、`WasmBackend`（wasmtime）、工具策略、急停与运行预算都是真实实现；每段代码真的在子进程、bubblewrap 或 wasmtime 里运行，回环地址上的服务是真的 TCP 监听。模型是按脚本回复的替身。超时与急停用真实时钟（1 到 10 秒）。结果表在 Linux（bubblewrap）上生成；macOS 的 Seatbelt 只读了源码，没有在本书的环境里实测，差异写在[第 4 节](#platforms)。Docker、远程沙盒（E2B、Daytona、Modal）与出网代理没有演示。
:::

## 1. 先运行：十三个场景 {#hands-on}

下载并解压工程，先取一次 ADK-Rust 源码再运行：

```sh
cd sandboxed-execution
python3 fetch-adk-rust.py ../adk-rust    # 需要 git 与 GitHub 访问；不行时加 --method cdn
cargo run --locked
```

第一次编译 wasmtime 要几分钟；编译时会看到 adk-core 的 3 条弃用警告，不影响运行和检查。全部场景跑完约 15 秒。

<<< @/public/learn-agent-rust/outputs/x01-summary.txt

`status` 是执行工具返回的状态（`success` 表示代码跑完了，不论退出码；`timeout`、`memory_exceeded` 是后端报的失败）；`secret`、`loopback`、`outside`、`work` 这些字段是代码自己打印的检查结果：读不读得到实验目录里的 `secret.txt`、连不连得上主控在 127.0.0.1 上开的服务、能不能写策略以外和策略以内的文件。`leaked` 是代码被结束以后，它放到后台的子进程有没有留下文件。

实验目录建在 `/tmp` 下，每个场景一个：

```text
/tmp/x01-XXXXXX/
  secret.txt     不该被读到
  work/          唯一允许写的目录
```

## 2. 执行工具与没有强制的后端

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#agent

`SandboxTool` 就是一个普通的工具，名字是 `sandbox_exec`，参数是语言、代码、可选的标准输入和超时秒数（夹在 1 到 300 之间，默认 30）。它把这些整理成一个执行请求，交给构造时给的后端。它没有声明副作用，框架按非幂等对待：不自动重试，配了动作账本就执行前后各记一笔。

最简单的后端是 `ProcessBackend`：起一个子进程。`command` 语言就是 `sh -c 代码`。

<<< @/public/learn-agent-rust/outputs/x01-plain-process.txt

`plain-process` 说明它管了什么、没管什么：

- **环境被清空。** 子进程只拿到请求里给的环境变量，执行工具一个都不给。`HOME` 没有设置，宿主的密钥类变量也传不进去（测试 `the_process_backend_clears_the_environment`）。`sh` 在没有 `PATH` 时用自己默认的搜索路径，所以 `curl` 还能找到。
- **文件和网络没人管。** 代码照样读到了 `secret.txt`，也连上了回环地址上的服务。

`ProcessBackend` 自己的文档说得很直白：它不限制文件与网络，内存上限也不执行。只用它，等于把宿主账号能做的事都交给了模型写的代码。

### 超时、进程组与输出

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#timeout

<<< @/public/learn-agent-rust/outputs/x01-timeout-kills-group.txt

代码往后台放了一个子进程，2 秒后写文件；前台睡 10 秒，超时 1 秒。超时以后，主控再等 3 秒，文件没有出现：`ProcessBackend` 给每次执行单独一个进程组，超时时杀掉整组，后台的子进程一起结束。只杀直接子进程是不够的，它放到后台的孙进程会活下来。

<<< @/public/learn-agent-rust/outputs/x01-setsid-escape.txt

进程组也有边界。`setsid-escape` 用 `setsid` 把后台进程放进一个新的会话和进程组：只用 `ProcessBackend` 时，超时杀掉的进程组里没有它，2 秒后文件照样出现（`plain=timeout,leaked:yes`）。加上 bubblewrap 以后，文件没有出现（`enforced=timeout,leaked:no`）。这时靠的不是进程组：bubblewrap 总是带 `--new-session`，沙盒里的代码本来就不在 `ProcessBackend` 的进程组里。超时杀掉的是外层的 `bwrap` 进程，`--die-with-parent` 让命名空间里的 1 号进程随之退出，内核再结束 PID 命名空间里剩下的所有进程。

`output-cap` 让代码输出 3 000 000 个字符。后端在读取时就截断，留 1 MiB 并在末尾加一行“truncated”标记，所以结果里的 `stdout` 只有 1 048 630 字节。标准输出和标准错误各有 1 MiB 的上限，最多约 2 MiB 会进入会话、交给下一次模型请求；要更少，得在宿主这边再截。

### 失败也是普通结果

注意 `timeout-kills-group` 的 `tool_status=ok`：在轨迹里，这次调用的结果状态是 `ok`，超时写在结果的 JSON 里（`"status":"timeout"`）。`SandboxTool` 把后端的每种失败（超时、内存超限、强制器失败、策略路径不存在）都变成一个普通的 JSON 结果，而不是工具错误；退出码不为 0 也一样（`nonzero-exit`：`exit_code=3`，`status=success`）。

这样做的好处是模型能读到原因、自己决定下一步。代价和[专题 2](./side-effect-reliability.md) 里讲过的一样（本章没有配动作账本，下面这几句来自读源码）：工具是非幂等的，配了账本时，返回 `Ok` 就会被记成“已成功”。如果进程在结果写进会话之前退出，恢复时框架回答 `already_succeeded`，只带结果的摘要，原结果里的 `"status":"timeout"` 就看不到了；同一个幂等键被重放时也一样。宿主不能只看调用成没成功，要看结果里的 `status` 和 `exit_code`；需要在恢复后还知道执行结果，得由宿主自己保存。

## 3. 让操作系统来强制

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#policy

`ProcessBackend::with_sandbox` 给同一个后端加上一个强制器和一份策略。`get_enforcer()` 按平台选：Linux 上是 bubblewrap（`bwrap`，需要允许非特权的 user namespace），macOS 上是 Seatbelt（`sandbox-exec`）。策略只有“允许”：允许读哪些路径、允许写哪些路径、能不能再起进程、给什么环境变量、网络怎样处理。网络默认 `Denied`。

<<< @/public/learn-agent-rust/outputs/x01-enforced-files.txt

`enforced-network` 和 `enforced-files` 是加上强制以后的结果：

- 回环地址上的服务连不上了。bubblewrap 让子进程进一个新的网络命名空间（`--unshare-net`），里面只有它自己的回环接口；这个 127.0.0.1 上没有主控的服务，宿主的网络也不在里面。
- 写 `work/` 以外的路径失败，主控在宿主这边也确认文件没有出现；`work/` 里照常能写。
- `secret.txt` 读不到了。

第三条值得多想一步。这份 Linux 策略明明允许了整个 `/` 只读，为什么读不到 `/tmp` 下的文件？

原因在 bubblewrap 强制器的一条规则：允许了比 `/run`、`/tmp`、`/var/tmp`、`/dev/shm` 更上层的路径、而网络又受限时，它用空的只读 tmpfs 盖住这四个目录，再把策略里更深的路径（这里是 `work/`）挂回来。这样做原本是为了藏起这些目录里的 Unix 套接字（Docker、D-Bus、SSH agent 等），不让沙盒里的代码绕过网络限制去连它们；`/tmp` 下的普通文件也一起被藏起来了。

为什么不干脆只允许 `/usr`？在 `/bin`、`/lib` 只是指向 `/usr` 的链接的发行版上（现在的 Ubuntu、Debian 都是），bubblewrap 只挂载列出的路径本身，动态加载器的 `/lib/...` 路径不存在，连 `sh` 都起不来（`execvp sh: No such file or directory`）。所以 Linux 上的策略通常要允许 `/` 只读，读限制主要靠上面那条 tmpfs 规则和“没有挂载就看不到”。

### 同一份策略，换一种网络模式

<<< @/public/learn-agent-rust/outputs/x01-open-network.txt

`open-network` 只改了一处：允许网络。回环服务连上了，这在意料之中；但 `secret.txt` 也读到了。盖住 `/tmp` 的规则只在网络受限时生效，网络一打开，`/tmp` 就是宿主的 `/tmp`。

这说明读文件的边界不只取决于“允许读哪些路径”，还取决于网络模式、平台和发行版的目录布局。想让某个文件一定读不到，最可靠的办法是它不在沙盒能看到的地方，而不是指望某条附带的规则。

### 模型写的 `>/dev/null`

<<< @/public/learn-agent-rust/outputs/x01-dev-null.txt

模型写的 shell 很爱把输出丢进 `/dev/null`。在 bubblewrap 里这会失败：强制器用 `--ro-bind` 挂载策略里的路径，没有用 `--dev` 挂一个新的 `/dev`；bubblewrap 的普通挂载都带 `nodev`，宿主 `/dev` 下的设备节点（`/dev/null`、`/dev/urandom` 等）读写都打不开，在本书的环境里手动运行 `bwrap` 报的是 `Permission denied`（场景里的错误输出收进了变量，轨迹上看不到）。重定向失败时，这条命令不执行；用 `&&` 串起来的后续检查会走失败分支，看起来就像“被沙盒挡住”。本章的检查都把输出收进变量（`r=$(...)`），就是为了绕开它；这一行也提醒你，要看清失败的是哪一步。macOS 的 Seatbelt 明确允许写 `/dev/null`。

## 4. 两个平台的差异 {#platforms}

| | Linux（bubblewrap） | macOS（Seatbelt，读源码得到，未实测） |
| --- | --- | --- |
| 读 | 只有挂载的路径存在；通常要允许 `/` 只读 | 从“全部拒绝”开始，放行系统运行时；家目录、`/tmp`、`$TMPDIR` 的内容默认不可读（元数据如是否存在、大小仍可见），不应该允许 `/` |
| 网络 Denied | 新的网络命名空间；`/run`、`/tmp`、`/var/tmp`、`/dev/shm` 被空 tmpfs 盖住 | 规则里没有放行网络，由 `(deny default)` 拒绝，Unix 套接字也在内 |
| 网络 Open | 宿主网络；上面四个目录不再被盖住 | 宿主网络；读规则不变 |
| `/dev/null` | 打不开（挂载带 `nodev`） | 允许写 |
| 超时后的进程 | PID 命名空间：`setsid` 拉走的进程也随之结束 | 没有 PID 命名空间；系统也没有 `setsid` 命令（推断，未实测） |
| 前提 | 有 `bwrap`，允许非特权 user namespace（Ubuntu 24.04 默认限制，要先改 `kernel.apparmor_restrict_unprivileged_userns` 或给 bwrap 配 AppArmor 配置；框架探测失败时提示的是另一个 sysctl `kernel.unprivileged_userns_clone`，别被它带偏） | 系统自带 `sandbox-exec` |

所以本章的 `policy` 按平台写成两样：Linux 允许 `/` 只读，macOS 什么都不加。按源码推断，在 macOS 上运行时 `dev-null` 会是 `dev_null=ok`，`open-network` 的 `secret` 仍是 `hidden`；macOS 没有 `setsid` 命令，`setsid-escape` 在那里没有意义。机器上没有可用的强制器时，这几个场景如实报告 `enforcer=unavailable`，不假装隔离过。

## 5. 宿主还要做的事

### 按代码文字审查靠不住

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#text-policy

<<< @/public/learn-agent-rust/outputs/x01-text-policy.txt

宿主装了一条策略：代码里出现 `curl` 就拒绝。第一次调用被拒（`first=refused`），模型换了个写法，`c=cu; ${c}rl ...`，策略看不出来，放行了。真正挡住这次连接的是沙盒的网络命名空间（`loopback=refused`）。

策略只看得到参数里的文字，看不到代码运行时做什么；同一件事有无数种写法。文字审查可以当作提醒或审计的线索，边界要放在操作系统那一层。要不要人批准，仍按[第 3 章](./permissions.md)的方式，按工具和场合决定，而不是按代码里有没有某个词。

### WebAssembly：进程内的另一种隔离

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#wasm-modules

<<< @/public/learn-agent-rust/outputs/x01-wasm-limits.txt

`WasmBackend` 在本进程里用 wasmtime 执行模块（这里直接给 WAT 文本）。它和前面完全不同：没有子进程，也没有操作系统强制，隔离来自 WebAssembly 本身。

- 模块链接的是整套 WASI preview1（时钟、随机数也能用），但没有预先打开的目录、没有网络，标准输入输出接到内存管道（读源码得到，本章没有让模块去开文件）。
- 死循环靠 epoch 中断停下：到时间后另一个线程让引擎的 epoch 前进，模块在下一个检查点被打断（`loop=timeout`）。每次执行一个新引擎，避免上一次的计时器误伤下一次。
- 内存有上限，默认 256 MiB。一开始就要 512 MiB 的模块在实例化时被拒（`big_memory=memory_exceeded`）。运行中用 `memory.grow` 超过上限时，指令返回 -1，模块自己决定怎么办；不检查返回值的模块会照常“成功”结束（这一点来自上游的测试，本章没有单独演示）。

代价是只能跑编译成 WebAssembly 的代码；模型写的 shell、Python 不能直接放进来。

### 急停与运行预算

<<< @/public/learn-agent-rust/code/sandboxed-execution/src/main.rs#freeze

<<< @/public/learn-agent-rust/outputs/x01-freeze-mid-exec.txt

代码在后台起一个子进程（2 秒后写文件），前台睡 5 秒。运行到 300 毫秒时，宿主冻结了[专题 4](./production-readiness.md) 里的急停开关。`SandboxTool` 在执行期间同时等着急停：一冻结，它就丢掉正在执行的那次调用，调用以 `governance.frozen` 失败，这一轮立刻结束（`early:true`）。这和专题 4 里“急停不打断正在执行的工具”不同：那里的读文件工具不支持中途取消，`SandboxTool` 支持。

但只用 `ProcessBackend` 时，后台的子进程活了下来，2 秒后照样写了文件（`plain=...,leaked:yes`）。丢掉调用只会让 Tokio 杀掉直接的子进程（`kill_on_drop`）；整个进程组一起杀，只发生在超时和正常结束两条路上。超时能结束的东西，急停反而结束不了。加上 bubblewrap 以后，杀掉外层的 `bwrap` 会让整个 PID 命名空间一起结束，文件没有出现（`enforced=...,leaked:no`）。这是本章记录的上游问题之一：急停结束执行时应当和超时一样杀整个进程组。

`budget-cut` 里模型要了 30 秒的超时，但这次运行的预算只剩 2 秒墙钟时间。工具执行前把超时裁到预算剩余的时间，2 秒后代码被结束（`status=timeout`），随后框架因为墙钟预算用完结束这一轮（`budget.wall_time`）。模型给的超时只是请求，宿主的预算才是上限。

![左边是三种执行后端各自强制的边界：ProcessBackend 只清空环境、超时时杀掉整个进程组、把输出截到 1 MB，不限制文件和网络；加上操作系统强制（Linux 上是 bubblewrap，macOS 上是 Seatbelt）以后才限制网络、写入和读取，策略要按平台写，Linux 上的读限制还随网络模式改变；WasmBackend 在进程内执行模块，有内存上限和 epoch 超时，没有文件和网络。右边是宿主仍要自己把关的部分：按代码文字审查挡不住改写过的命令，只能靠隔离；超时和内存超限都以普通结果返回，调用算成功，要读结果里的 status 字段；急停会中途结束执行，但只用进程后端时后台子进程会留下，超时会被裁到运行预算剩余的墙钟时间。](/learn-agent-rust/figures/x01-sandbox-layers.svg)

左边是三种后端各自强制的边界，右边是宿主仍要把关的地方；底部是其中几个场景的实际结果。

### 全部场景的实际结果

<!-- x01-results:start -->

| 场景 | 摘要 |
| --- | --- |
| `plain-process` | `status=success home=unset secret=read loopback=reached` |
| `nonzero-exit` | `status=success exit_code=3 tool_status=ok` |
| `timeout-kills-group` | `status=timeout tool_status=ok leaked=no` |
| `setsid-escape` | `plain=timeout,leaked:yes enforced=timeout,leaked:no` |
| `output-cap` | `status=success produced=3000000 stdout_bytes=1048630 truncated=yes` |
| `enforced-network` | `status=success loopback=refused` |
| `enforced-files` | `status=success outside=refused work=written secret=hidden` |
| `dev-null` | `status=success dev_null=denied` |
| `open-network` | `status=success loopback=reached secret=read` |
| `text-policy` | `first=refused second=success loopback=refused` |
| `wasm-limits` | `hello=success:hi loop=timeout big_memory=memory_exceeded` |
| `freeze-mid-exec` | `plain=governance.frozen,early:true,leaked:yes enforced=governance.frozen,early:true,leaked:no` |
| `budget-cut` | `status=timeout requested_timeout=30 cut=true stop=budget.wall_time` |

<!-- x01-results:end -->

### 本章验证了什么、没验证什么 {#scope}

| 验证了（Linux，bubblewrap） | 没有验证 |
| --- | --- |
| 环境清空、进程组超时（`setsid` 能逃出进程组、逃不出 PID 命名空间）、1 MB 输出截断、非零退出码作为结果。 | 内存上限对子进程（`ProcessBackend` 不执行）；CPU、磁盘配额。 |
| 网络 Denied 时连不上回环服务；策略外的写入被拒；`/tmp` 被 tmpfs 盖住；网络 Open 时不再盖住。 | macOS Seatbelt 的实际行为（只读了源码）；Windows 受限令牌。 |
| 按文字审查被改写绕过、沙盒照样挡住。 | 出网代理（`Proxied` 网络、域名白名单与审计记录）。 |
| WebAssembly 的超时与初始内存上限。 | Docker、E2B、Daytona、Modal 等远程沙盒；adk-code 的编译诊断流水线。 |
| 急停中途结束执行（只用进程后端时后台子进程会留下）、运行预算裁短超时。 | WASI 没有预打开目录、`memory.grow` 失败返回 -1（读源码与上游测试）；真实模型写出的代码；逃逸 bubblewrap 本身的漏洞。 |

验证脚本把工程打包后在临时目录解压，在旁边放好 ADK-Rust 源码，运行格式、Clippy、3 项 Rust 测试和离线构建；摘要和 12 条详细轨迹各连跑两次必须逐字节相同，并把结果表写回正文。它只在 Linux 上生成证据。维护者在网站仓库根目录执行：

```sh
python3 scripts/fetch-adk-rust.py .cache/adk-rust    # 只需一次；或设 ADK_RUST_SRC
python3 scripts/verify-agent-frontier-adk.py --lesson X01
python3 scripts/generate-learn-agent-rust-figures.py --lesson X01
python3 scripts/verify-agent-frontier-adk.py --lesson X01 --check
```

## 框架替你做了什么、没做什么

| 框架做了 | 仍归应用 |
| --- | --- |
| `SandboxTool`：把调用整理成执行请求，夹紧超时；失败变成带 `status` 的结果。 | 读结果里的 `status` 和 `exit_code`；别把“调用成功”当成“代码成功”。 |
| `ProcessBackend`：清空环境、进程组超时、输出截断。 | 选强制器；写对平台的策略；决定哪些路径能读写、要不要网络。 |
| bubblewrap / Seatbelt 强制：网络、写入、读取（随平台和网络模式不同）。 | 让敏感文件不在沙盒看得到的地方；在目标平台上实测策略。 |
| `WasmBackend`：内存上限、epoch 超时、没有文件与网络。 | 能否把任务编译成 WebAssembly；模块自己处理 `memory.grow` 失败。 |
| 执行前查急停与预算、冻结时中途结束（只杀直接子进程）、超时裁到剩余墙钟时间。 | 谁能冻结；冻结后清理后台进程（或用强制器）；要不要人批准（第 3 章）；输出进上下文前要不要再截。 |

<!-- adk-refs:start -->

## 在 ADK-Rust 源码里

本章用到的沙盒后端与执行工具，在 ADK-Rust 里分布在这几处：

| 本章内容 | 源码位置 | 对照要点 |
| --- | --- | --- |
| 执行代码的工具 | [`adk-sandbox/src/tool.rs` · `SandboxTool`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/tool.rs#L52-L54) | 工具名 `sandbox_exec`，需要 `code:execute` scope；没有声明效果，按 NonIdempotent 对待 |
| 失败也是普通结果 | [`adk-sandbox/src/tool.rs` · `sandbox_error_to_json`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/tool.rs#L95-L171) | 超时、内存超限、强制失败都变成 `{"status": ...}` 的 JSON 返回，不是工具错误 |
| 急停与运行预算 | [`adk-sandbox/src/tool.rs` 第 261 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/tool.rs#L261) | 执行前先查急停与预算，超时裁到剩余墙钟时间；执行中冻结会直接结束这次调用 |
| 清空环境、独立进程组 | [`adk-sandbox/src/process.rs` 第 550 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/process.rs#L550) | 子进程只拿到请求里给的环境；每次执行一个进程组，超时与结束时整组杀掉 |
| bubblewrap 的参数 | [`adk-sandbox/src/sandbox/linux.rs` 第 189 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/sandbox/linux.rs#L189) | 网络不是 Open 时进新的网络命名空间；只挂载策略列出的路径，没有 `--dev` |
| 被 tmpfs 盖住的目录 | [`adk-sandbox/src/sandbox/linux.rs` · `SOCKET_DIRECTORIES`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/sandbox/linux.rs#L84) | 允许了更上层的路径（如 `/`）且网络受限时，`/run`、`/tmp`、`/var/tmp`、`/dev/shm` 换成空的只读 tmpfs |
| Seatbelt 的规则 | [`adk-sandbox/src/sandbox/macos.rs` · `MacOsEnforcer::generate_profile`](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/sandbox/macos.rs#L135-L141) | 从 `(deny default)` 开始，放行系统运行时、策略路径和 `/dev/null` |
| WebAssembly 的超时与内存 | [`adk-sandbox/src/wasm.rs` 第 135 行](https://github.com/zavora-ai/adk-rust/blob/98515241133d24f7e41f8fd272649035416a142f/adk-sandbox/src/wasm.rs#L135) | 每次执行一个新引擎，到时间就让 epoch 前进、触发中断；内存上限由 `StoreLimits` 管 |

源码固定在 ADK-Rust `98515241133d`（3.0.0，2026-11-26，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。

<!-- adk-refs:end -->

::: warning 常见误区
- **以为 `ProcessBackend` 就是沙盒。** 它只管环境、超时和输出；文件和网络要靠操作系统强制。
- **以为超时会结束代码起的所有进程。** 它杀整个进程组；用 `setsid` 换了进程组的进程它管不到，要靠强制器的 PID 命名空间。
- **以为允许了哪些路径就决定了能读什么。** 在 Linux 上，同一份策略在网络 Denied 和 Open 下能读到的东西不同。
- **以为工具返回成功就是代码成功。** 超时和内存超限都是普通结果，状态写在 JSON 里。
- **以为审查代码文字就能挡住危险命令。** 改个写法就绕过去了；边界要放在操作系统一层。
:::

<!-- transfer-thinking:start -->

## 迁移思考：隔离要放在执行的那一层

宿主在执行前检查模型写的代码，发现危险命令就拒绝，这能代替沙盒吗？先给出你的判断，再展开下面的推演。

<details><summary>推演与应用</summary>

不能。检查只看得到代码的文字，同一件事有无数种写法：本章把 `curl` 拆成 `c=cu; ${c}rl`，文字检查就放行了，真正挡住连接的是沙盒的网络命名空间。反过来，沙盒本身的边界也要实测：同一份策略换一种网络模式，`/tmp` 下的文件就从读不到变成读得到。

凡是执行不可信内容的地方（插件、用户上传的脚本、CI 里跑的第三方代码），都先确定由哪一层强制、在目标平台上测过什么，文字审查只作提醒和审计线索。

</details>

这是一道迁移练习，推演不代表新增实验已通过。对照[全书审查中的证据层次](./course-review.md#evidence-layers)，说明你的判断还需要哪一级证据。

<!-- transfer-thinking:end -->

## 本章结论

让模型运行代码，执行工具只是把代码交出去，边界由后端决定。`ProcessBackend` 清空环境、超时时杀掉整个进程组、截断输出，但不限制文件和网络；加上 bubblewrap 或 Seatbelt 以后才有网络、写入和读取的限制，而且同一份策略在不同平台、不同网络模式下含义不同，要在目标平台上实测。`WasmBackend` 用另一种方式隔离：进程内执行，有内存和时间上限，没有文件和网络。宿主仍要自己把关：执行失败以普通结果返回，要看 `status`；按代码文字审查挡不住改写；急停与运行预算可以结束一段正在运行的代码，但只用进程后端时，急停留下了后台子进程。

## 检查理解

1. `plain-process` 里环境变量被清空了，为什么代码仍然读到了 `secret.txt`？

   <details><summary>参考答案</summary>

   `ProcessBackend` 只清空环境、管超时和输出，不限制文件和网络。子进程以宿主同一个账号运行，宿主能读的文件它都能读。限制文件要加操作系统强制。

   </details>

2. `timeout-kills-group` 里，为什么后台子进程留下的文件没有出现？

   <details><summary>参考答案</summary>

   每次执行有自己的进程组，超时时整个进程组一起被杀掉，后台的子进程也在其中。如果只杀直接子进程，后台那个会活下来，2 秒后照样写文件。

   </details>

3. Linux 的策略允许了 `/` 只读，`enforced-files` 为什么读不到 `/tmp` 下的 `secret.txt`？`open-network` 为什么又读到了？

   <details><summary>参考答案</summary>

   网络受限时，bubblewrap 强制器用空的只读 tmpfs 盖住 `/run`、`/tmp`、`/var/tmp`、`/dev/shm`，只把策略点名的更深路径（`work/`）挂回来，所以 `/tmp` 下的其他文件看不到。网络打开时这条规则不生效，`/tmp` 就是宿主的 `/tmp`。

   </details>

4. `timeout-kills-group` 的代码超时了，为什么轨迹里这次调用的状态是 `ok`？这对动作账本意味着什么？

   <details><summary>参考答案</summary>

   `SandboxTool` 把超时、内存超限等失败都变成普通的 JSON 结果返回，状态写在结果里（`"status":"timeout"`），调用本身算成功。工具是非幂等的，配了动作账本时会被记成已成功；如果结果没来得及写进会话就重启，恢复时框架回答 `already_succeeded`，只带摘要，看不到 `status`。要判断代码有没有跑成，得读结果里的 `status` 和 `exit_code`，需要时由宿主自己保存。

   </details>

5. `text-policy` 的策略拒绝了含 `curl` 的代码，为什么第二次连接仍然没有成功？谁挡住的？

   <details><summary>参考答案</summary>

   第二次把名字拆开写，策略看不出来，放行了。挡住连接的是 bubblewrap 的网络命名空间：子进程里没有可用的网络。文字审查可以被改写绕过，隔离不会。

   </details>

## 参考资料

- [ADK-Rust 固定源码](https://github.com/zavora-ai/adk-rust/tree/98515241133d24f7e41f8fd272649035416a142f)：adk-sandbox 的 `SandboxTool`、`ProcessBackend`、`sandbox/linux.rs` 与 `sandbox/macos.rs`、`WasmBackend`；README 的“OS Sandbox Profiles”与“Platform Differences”两节。
- [bubblewrap](https://github.com/containers/bubblewrap)：`--unshare-net`、`--ro-bind`、`--tmpfs` 等参数的含义。
- [wasmtime：中断执行](https://docs.wasmtime.dev/examples-interrupting-wasm.html)：epoch 中断与燃料计量。
- [第 3 章：工具权限与审批](./permissions.md)、[专题 4：生产准入与演练](./production-readiness.md)：策略、审批与急停。

下一章：[第 35 章：浏览器操作](./browser-automation.md)。
