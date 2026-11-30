# R18 · 工作区隔离（ADK-Rust 3.0，adk-devtools 为 Beta）

教程：https://lewislau86.github.io/learn-agent-rust/worktree-isolation

两项任务 alpha、beta 要改同一个仓库。应用的 worktree 管理器（真实 git）给每项任务开一个 worktree，
绑定“任务 → 目录 → 分支 → 租约”（adk-core 的 `LeaseStore`）；每项任务的 Agent 只拿到限定在自己目录里的
adk-devtools `DevToolset`（路径与符号链接越界、只读、过期编辑都被拒绝，bash 关闭），写文件前由工具策略
核对它的租约纪元还是不是当前的。任务结束后按检查决定回收还是保留：有没提交的改动、提交了还没合入都保留；
已经在 main 里才删目录，分支保留。

每个场景只在临时目录里建一个专用仓库，git 命令清空继承的环境变量（只留 PATH），使用空的全局配置、
不读系统配置、没有钩子、固定的提交时间。模型是按规则回复的替身；需要本机有 git。

adk-devtools 在 ADK-Rust 3.0 里标为 Beta，接口可能变化。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                     # 全部 12 个场景的摘要
cargo run --locked -- stale-lease      # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- bash 关闭：打开以后，命令能碰到数据库、端口、缓存、凭据，目录隔离管不到。
- 租约核对在工具调用之前，不是在写入端；核对和写入之间仍有很短的窗口。过期而没人获取的租约，策略会先替它续租。
- 回收前先放下租约，保留下来的目录此时没有持有者。
- 提交与合入由应用代替 Agent 完成（Agent 没有 git）；评审、测试与发布是另外的步骤。
- 符号链接场景只在类 Unix 系统上运行，其他系统上跳过。
