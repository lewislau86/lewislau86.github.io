# P04 · 生产准入与演练（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/production-readiness

两个临时 PostgreSQL 集群：数据面放会话事件（`PostgresSessionService`）与签名审计日志
（`PostgresAuditLogStore` + adk-auth 的 `AuditLog`），控制面放急停开关的状态
（`PostgresGovernanceStateStore`），也用作恢复演练的目标。每一步是本程序的一个独立子进程。

- 急停：`GovernanceControl::mirrored`，跨进程冻结 / 解冻、工具正在跑时冻结、控制面失联时失败即关闭。
- 审计：`AuditTrail` 的 `Block` / `Warn`；签名日志的离线验证与篡改检测（固定种子的 Ed25519 密钥，只为复现）。
- 数据库演练：旧程序遇到更新的表结构拒绝启动、应用迁移提交前失败回滚、`pg_dump` / `pg_restore`
  到另一个集群、截断的备份。

模型是按脚本回复的替身，不需要模型密钥。

## 准备

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
export P04_PG_BIN=/opt/homebrew/opt/postgresql@18/bin   # initdb、pg_ctl、postgres、pg_dump、pg_restore 所在目录
```

没有设 `P04_PG_BIN` 时用专题 1 的 `P01_PG_BIN`。不要求某个主版本；以普通用户运行（`initdb` 拒绝 root）。

## 运行

```sh
cargo run --locked                        # 全部 9 个场景的摘要（约 5 秒）
cargo run --locked -- freeze-mid-run      # 某个场景的完整轨迹
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

`rust-toolchain.toml` 固定 Rust 1.99.1；`Cargo.lock` 固定全部依赖。
编译时会看到 adk-core 的 3 条 `fetch_update` 弃用警告（上游固定 1.95.0），不影响本章代码的检查。

## 实验边界

- “审计存储不可用”用一个总是失败的记录器模拟；没有真实的身份认证、告警、流量切换或跨地域灾备。
- 恢复演练只说明“能恢复、恢复了什么、少了什么”，不是完整事故的 RTO / RPO。
