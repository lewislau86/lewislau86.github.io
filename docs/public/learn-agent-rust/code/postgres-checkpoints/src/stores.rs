//! 一个连接池，五个存储：会话事件、动作账本、运行队列、租约、图检查点。
//! 全部是 ADK-Rust 3.0 自带的 PostgreSQL 实现；表结构由各自的 `migrate()` 建立。

use std::sync::Arc;

use adk_graph::PostgresCheckpointer;
use adk_session::{
    PostgresActionLedger, PostgresLeaseStore, PostgresRunStore, PostgresSessionService,
};
use sqlx::postgres::{PgPool, PgPoolOptions};

use crate::cluster::Result;

// region stores
pub struct Stores {
    pub pool: PgPool,
    pub sessions: Arc<PostgresSessionService>,
    pub ledger: Arc<PostgresActionLedger>,
    pub runs: Arc<PostgresRunStore>,
    pub leases: Arc<PostgresLeaseStore>,
    pub checkpointer: PostgresCheckpointer,
}

impl Stores {
    /// 打开同一个数据库上的全部存储。每个进程各自打开一次，进程之间只共享数据库。
    pub async fn open(url: &str) -> Result<Self> {
        let pool = PgPoolOptions::new()
            .max_connections(4)
            .acquire_timeout(std::time::Duration::from_secs(2))
            .connect(url)
            .await?;
        Ok(Self {
            sessions: Arc::new(PostgresSessionService::from_pool(pool.clone())),
            ledger: Arc::new(PostgresActionLedger::from_pool(pool.clone())),
            runs: Arc::new(PostgresRunStore::from_pool(pool.clone())),
            leases: Arc::new(PostgresLeaseStore::from_pool(pool.clone())),
            checkpointer: PostgresCheckpointer::from_pool(pool.clone()),
            pool,
        })
    }

    /// 建表。每个 `migrate()` 都先取一把 PostgreSQL 咨询锁（advisory lock），
    /// 几个进程同时启动、同时调用也只有一个真正执行，其余等它提交后发现已是最新。
    pub async fn migrate(&self) -> Result<()> {
        self.sessions.migrate().await?;
        self.ledger.migrate().await?;
        self.runs.migrate().await?;
        self.leases.migrate().await?;
        self.checkpointer.migrate().await?;
        Ok(())
    }
}
// endregion stores
