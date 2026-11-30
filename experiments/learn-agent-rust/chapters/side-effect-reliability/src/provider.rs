//! 外部工单服务的替身：自己的 SQLite 文件（provider.sqlite），和 Agent 的数据库分开。
//!
//! `key` 模式按操作身份去重：键、工单和回执在同一个 `BEGIN IMMEDIATE` 事务里保存，
//! 键保留 100 个逻辑时刻；`none` 模式每次都新建工单。查询按操作身份查业务记录，不依赖键。

use std::path::Path;

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use sqlx::{Row, sqlite::SqlitePool};

use crate::stores::{Result, sqlite_pool};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Receipt {
    pub ticket: String,
    pub operation_id: String,
    pub title: String,
    pub digest: String,
}

/// 请求内容的摘要：操作身份加标题。同一身份换了标题，摘要就不同。
pub fn digest(operation_id: &str, title: &str) -> String {
    let hash = Sha256::digest(format!("course|{operation_id}|{title}"));
    hash.iter().take(8).map(|b| format!("{b:02x}")).collect()
}

pub struct Provider {
    pool: SqlitePool,
}

impl Provider {
    pub async fn open(dir: &Path) -> Result<Self> {
        let pool = sqlite_pool(&dir.join("provider.sqlite")).await?;
        for statement in [
            "CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT, \
             operation_id TEXT NOT NULL, title TEXT NOT NULL, digest TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS keys(operation_id TEXT PRIMARY KEY, digest TEXT NOT NULL, \
             receipt TEXT NOT NULL, expires_at INTEGER NOT NULL)",
            "CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, action TEXT NOT NULL)",
        ] {
            sqlx::query(statement).execute(&pool).await?;
        }
        Ok(Self { pool })
    }

    // region provider-transaction
    /// 创建工单。`Err` 里是服务的拒绝原因（例如 `idempotency_conflict`）。
    pub async fn apply(
        &self,
        operation_id: &str,
        title: &str,
        keyed: bool,
        now: i64,
        exit_after_commit: bool,
    ) -> Result<std::result::Result<Receipt, String>> {
        let digest = digest(operation_id, title);
        // 查键、建工单、存回执放在一个写事务里：并发的同键请求排队，第二个看到第一个的键
        let mut tx = self.pool.begin_with("BEGIN IMMEDIATE").await?;
        sqlx::query("INSERT INTO calls(action) VALUES('apply')")
            .execute(&mut *tx)
            .await?;
        if keyed {
            let saved =
                sqlx::query("SELECT digest, receipt, expires_at FROM keys WHERE operation_id = ?1")
                    .bind(operation_id)
                    .fetch_optional(&mut *tx)
                    .await?;
            if let Some(row) = saved {
                let (original, receipt, expires_at): (String, String, i64) =
                    (row.get(0), row.get(1), row.get(2));
                if now < expires_at {
                    tx.commit().await?;
                    return Ok(if original == digest {
                        Ok(serde_json::from_str(&receipt)?)
                    } else {
                        Err("idempotency_conflict".into())
                    });
                }
                // 键过期：服务已经忘了这个身份
                sqlx::query("DELETE FROM keys WHERE operation_id = ?1")
                    .bind(operation_id)
                    .execute(&mut *tx)
                    .await?;
            }
        }
        let id = sqlx::query("INSERT INTO tickets(operation_id, title, digest) VALUES(?1, ?2, ?3)")
            .bind(operation_id)
            .bind(title)
            .bind(&digest)
            .execute(&mut *tx)
            .await?
            .last_insert_rowid();
        let receipt = Receipt {
            ticket: format!("T-{id}"),
            operation_id: operation_id.into(),
            title: title.into(),
            digest,
        };
        if keyed {
            sqlx::query("INSERT INTO keys VALUES(?1, ?2, ?3, ?4)")
                .bind(operation_id)
                .bind(&receipt.digest)
                .bind(serde_json::to_string(&receipt)?)
                .bind(now + 100)
                .execute(&mut *tx)
                .await?;
        }
        tx.commit().await?;
        if exit_after_commit {
            // 服务已经提交，回执还没回到调用方：调用方的进程在这里消失
            std::process::exit(82);
        }
        Ok(Ok(receipt))
    }
    // endregion provider-transaction

    // region reconciliation-query
    /// 对账查询：按操作身份查业务记录（不是查键），键过期以后也查得到。
    pub async fn query(&self, operation_id: &str) -> Result<Vec<Receipt>> {
        sqlx::query("INSERT INTO calls(action) VALUES('query')")
            .execute(&self.pool)
            .await?;
        let rows = sqlx::query(
            "SELECT id, title, digest FROM tickets WHERE operation_id = ?1 ORDER BY id",
        )
        .bind(operation_id)
        .fetch_all(&self.pool)
        .await?;
        Ok(rows
            .iter()
            .map(|row| Receipt {
                ticket: format!("T-{}", row.get::<i64, _>(0)),
                operation_id: operation_id.into(),
                title: row.get(1),
                digest: row.get(2),
            })
            .collect())
    }
    // endregion reconciliation-query

    /// 清理过期的键（`expires_at <= now`）。
    pub async fn expire(&self, now: i64) -> Result<u64> {
        Ok(sqlx::query("DELETE FROM keys WHERE expires_at <= ?1")
            .bind(now)
            .execute(&self.pool)
            .await?
            .rows_affected())
    }

    /// 工单数、提交了的 apply 次数、查询次数。
    pub async fn counts(&self) -> Result<(i64, i64, i64)> {
        let count = |sql: &'static str| {
            let pool = self.pool.clone();
            async move { sqlx::query_scalar::<_, i64>(sql).fetch_one(&pool).await }
        };
        Ok((
            count("SELECT count(*) FROM tickets").await?,
            count("SELECT count(*) FROM calls WHERE action = 'apply'").await?,
            count("SELECT count(*) FROM calls WHERE action = 'query'").await?,
        ))
    }
}
