//! 本章的存储：一个 SQLite 文件里放会话事件、动作账本和应用自己的 Outbox。
//! 和专题 1 的 `stores.rs` 同一个形状，那里是 PostgreSQL 版本。

use std::{path::Path, str::FromStr, sync::Arc, time::Duration};

use adk_core::{ActionLedger, InMemoryActionLedger};
use adk_session::{SqliteActionLedger, SqliteSessionService};
use sqlx::sqlite::{SqliteConnectOptions, SqliteJournalMode, SqlitePool, SqliteSynchronous};

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

/// 打开一个 SQLite 文件：WAL、完全同步、忙时最多等 5 秒（几个进程会同时写同一个文件）。
pub async fn sqlite_pool(path: &Path) -> Result<SqlitePool> {
    let options = SqliteConnectOptions::from_str(&format!("sqlite:{}", path.display()))?
        .create_if_missing(true)
        .journal_mode(SqliteJournalMode::Wal)
        .synchronous(SqliteSynchronous::Full)
        .busy_timeout(Duration::from_secs(5));
    Ok(SqlitePool::connect_with(options).await?)
}

// region stores
pub struct Stores {
    pub pool: SqlitePool,
    pub sessions: Arc<SqliteSessionService>,
    pub ledger: Arc<dyn ActionLedger>,
}

impl Stores {
    /// `durable_ledger = false` 是对照组：账本只在这个进程的内存里，进程退出就没了。
    pub async fn open(path: &Path, durable_ledger: bool) -> Result<Self> {
        let pool = sqlite_pool(path).await?;
        let sessions = Arc::new(SqliteSessionService::from_pool(pool.clone()));
        sessions.migrate().await?;
        let ledger: Arc<dyn ActionLedger> = if durable_ledger {
            let ledger = SqliteActionLedger::from_pool(pool.clone());
            ledger.migrate().await?;
            Arc::new(ledger)
        } else {
            Arc::new(InMemoryActionLedger::new())
        };
        Ok(Self {
            pool,
            sessions,
            ledger,
        })
    }
}
// endregion stores
