# P01 · PostgreSQL 检查点（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/postgres-checkpoints

一个小 Agent（读 README、在 audit.log 记一行交付、回答）和一个审批图的全部运行状态都放进 PostgreSQL：

- `src/stores.rs`：一个连接池，五个 ADK-Rust 自带的存储——`PostgresSessionService`（会话事件）、
  `PostgresActionLedger`（动作账本）、`PostgresRunStore`（运行队列）、`PostgresLeaseStore`（租约）、
  adk-graph 的 `PostgresCheckpointer`（图检查点）。
- `src/cluster.rs`：在临时目录里 `initdb` 一个集群，只监听 127.0.0.1 的空闲端口，用完删除。
- `src/main.rs`：主控与 `step …` 子命令。每个场景的每一步都是本程序的一个独立子进程。
- `tests/conformance.rs`：上游的一致性测试（动作账本、租约、运行队列、检查点），对着临时集群跑。

模型是按脚本回复的替身，不需要模型密钥。

## 准备

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
export P01_PG_BIN=/opt/homebrew/opt/postgresql@18/bin   # initdb、pg_ctl、postgres 所在目录
```

Debian / Ubuntu 一般是 `/usr/lib/postgresql/<版本>/bin`。不要求某个主版本。以普通用户运行（`initdb` 拒绝 root）。
不操作已经安装的常驻数据库服务。下面的命令都要在本目录里运行。

## 运行

```sh
cargo run --locked                        # 全部 11 个场景的摘要（约 10 秒）
cargo run --locked -- crash-in-tool       # 某个场景的完整轨迹
cargo test --locked                       # 单元测试（不需要数据库）
cargo run --locked -- with-cluster cargo test --locked -- --ignored   # 37 项一致性测试
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- 临时集群保持 fsync、full_page_writes、synchronous_commit 的默认值；没有做物理断电、磁盘损坏、
  主从切换或远程网络故障实验。
- 连接只走本机 TCP，信任认证，不加密；远程连接的 TLS、认证与租户隔离要另外配置。
- 恢复前应确认原来的进程已经停下；本章的主控等子进程退出以后才恢复。
