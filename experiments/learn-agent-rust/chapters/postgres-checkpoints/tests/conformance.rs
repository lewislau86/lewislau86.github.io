//! 上游的一致性测试套件，对着真实的 PostgreSQL 跑本章用到的四种存储：动作账本、租约、
//! 运行队列、图检查点。每次 `open` 都是一个新连接池，就像重启后的进程或另一个进程。
//!
//! 需要数据库，默认忽略：
//!
//!   P01_PG_BIN=… cargo run --locked -- with-cluster cargo test --locked -- --ignored
use std::sync::Arc;

use adk_core::conformance::{ActionLedgerHarness, LeaseStoreHarness, RunStoreHarness};
use adk_core::{ActionLedger, Clock, DurableRunStore, LeaseStore};
use adk_graph::PostgresCheckpointer;
use adk_graph::checkpoint::Checkpointer;
use adk_graph::conformance::CheckpointerHarness;
use adk_session::{PostgresActionLedger, PostgresLeaseStore, PostgresRunStore};
use async_trait::async_trait;
use sqlx::postgres::{PgPool, PgPoolOptions};

struct Postgres;

impl Postgres {
    async fn pool(&self) -> PgPool {
        let url = std::env::var("DATABASE_URL").expect("DATABASE_URL (use with-cluster)");
        PgPoolOptions::new()
            .max_connections(4)
            .connect(&url)
            .await
            .expect("connect to postgres")
    }
}

#[async_trait]
impl ActionLedgerHarness for Postgres {
    async fn open(&self) -> Arc<dyn ActionLedger> {
        let ledger = PostgresActionLedger::from_pool(self.pool().await);
        ledger.migrate().await.expect("ledger schema");
        Arc::new(ledger)
    }
}

#[async_trait]
impl LeaseStoreHarness for Postgres {
    async fn open(&self, clock: Arc<dyn Clock>) -> Arc<dyn LeaseStore> {
        let store = PostgresLeaseStore::from_pool(self.pool().await).with_clock(clock);
        store.migrate().await.expect("lease schema");
        Arc::new(store)
    }
}

#[async_trait]
impl RunStoreHarness for Postgres {
    async fn open(&self, clock: Arc<dyn Clock>) -> Arc<dyn DurableRunStore> {
        let store = PostgresRunStore::from_pool(self.pool().await).with_clock(clock);
        store.migrate().await.expect("run schema");
        Arc::new(store)
    }
}

#[async_trait]
impl CheckpointerHarness for Postgres {
    async fn open(&self) -> Arc<dyn Checkpointer> {
        let checkpointer = PostgresCheckpointer::from_pool(self.pool().await);
        checkpointer.migrate().await.expect("checkpoint schema");
        Arc::new(checkpointer)
    }
}

mod actions {
    adk_core::action_ledger_conformance_tests!(
        #[ignore = "needs PostgreSQL at DATABASE_URL"]
        harness = super::Postgres,
    );
}

mod leases {
    adk_core::lease_store_conformance_tests!(
        #[ignore = "needs PostgreSQL at DATABASE_URL"]
        harness = super::Postgres,
    );
}

mod runs {
    adk_core::run_store_conformance_tests!(
        #[ignore = "needs PostgreSQL at DATABASE_URL"]
        harness = super::Postgres,
    );
}

mod checkpoints {
    adk_graph::checkpointer_conformance_tests!(
        #[ignore = "needs PostgreSQL at DATABASE_URL"]
        harness = super::Postgres,
    );
}
