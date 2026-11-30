# R16 · 团队协作协议（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/team-protocols

lead 让队友 core 修复 `src/lib.rs` 里没检查空的 `values[0]`。两层约定：

- 框架这一层写在 adk-agent `TeamSpec` 的委派边上：委派要人批准（`approval: required`，审批记录用
  `InMemoryApprovalStore`）、失败重试再换备用队友（`retryThenFallback`）、超时（`timeoutMs`）、熔断（`circuitBreaker`）。
- 应用这一层是本章自己写的协议（`Protocol`）：core 提交带编号的计划请求，进入 lead 的有界邮箱；
  lead 的回复要对上编号、要由请求指定的人发出；core 写文件时，写入点检查“有一份没用过的批准、批准的正是现在的计划、还没过期”，一次批准只能写一次。
  收发身份取自框架给工具的 `ToolContext::agent_name()`，模型改不了。

`approval-from-lead` 记录了一个上游问题：第二轮 Runner 把用户的话直接交给上一轮最后发言的 lead，
而等待审批的委派记在第一轮起点（团队的根）的执行身份下，从 lead 恢复会被拒绝。其余审批场景用一个外壳 Agent（`FromTheTop`）让每一轮从同一个起点开始。

模型是按规则回复的替身；暂停的 Tokio 时钟，协议的时间由程序注入。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 14 个场景的摘要
cargo run --locked -- changed-plan     # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 协议表、邮箱都在进程内存里；跨进程要换成持久存储（第 25 章的运行队列、第 30 章的租约）。
- 身份只来自框架给工具的调用者名字，没有外部认证。
- 旧版的关闭握手针对常驻的队友任务；ADK-Rust 的队友每次被委派时才运行，本章不再演示。
