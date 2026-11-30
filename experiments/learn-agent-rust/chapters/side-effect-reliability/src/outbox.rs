//! 应用自己的 Outbox：和会话放在同一个 SQLite 文件里，一行是一件“要在外部完成的事”。
//!
//! 状态：`pending`（意图已保存，还没发）→ `unknown`（发之前先写下，结果不明）→ `acked`
//! （回执到手、核对过）→ `completed`（本地检查点：这件事算完了）。

use sqlx::{Row, sqlite::SqlitePool};

use crate::provider::{Provider, Receipt, digest};
use crate::stores::Result;

/// 最多发三次，从准备意图起 100 个逻辑时刻内可以发（服务的键保留 100 个时刻）。
const MAX_ATTEMPTS: i64 = 3;
const SEND_WINDOW: i64 = 100;

pub struct Outbox {
    pool: SqlitePool,
}

#[derive(Debug)]
pub struct Intent {
    pub operation_id: String,
    pub title: String,
    pub state: String,
    pub attempts: i64,
    pub safe_until: i64,
    pub receipt: Option<Receipt>,
}

impl Outbox {
    pub async fn open(pool: SqlitePool) -> Result<Self> {
        sqlx::query(
            "CREATE TABLE IF NOT EXISTS outbox(operation_id TEXT PRIMARY KEY, title TEXT NOT NULL, \
             digest TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL, \
             safe_until INTEGER NOT NULL, receipt TEXT)",
        )
        .execute(&pool)
        .await?;
        Ok(Self { pool })
    }

    // region prepare
    /// 保存意图：操作身份在这里定下，之后发送、查询、恢复都用它。
    /// 同一身份同一内容再准备一次，返回已有的那一行，不刷新发送期限；内容不同就拒绝。
    pub async fn prepare(
        &self,
        operation_id: &str,
        title: &str,
        now: i64,
    ) -> Result<std::result::Result<(), String>> {
        let digest = digest(operation_id, title);
        let mut tx = self.pool.begin_with("BEGIN IMMEDIATE").await?;
        let existing: Option<String> =
            sqlx::query_scalar("SELECT digest FROM outbox WHERE operation_id = ?1")
                .bind(operation_id)
                .fetch_optional(&mut *tx)
                .await?;
        let verdict = match existing {
            Some(saved) if saved == digest => Ok(()),
            Some(_) => Err("intent_conflict".to_string()),
            None => {
                sqlx::query("INSERT INTO outbox VALUES(?1, ?2, ?3, 'pending', 0, ?4, NULL)")
                    .bind(operation_id)
                    .bind(title)
                    .bind(&digest)
                    .bind(now + SEND_WINDOW)
                    .execute(&mut *tx)
                    .await?;
                Ok(())
            }
        };
        tx.commit().await?;
        Ok(verdict)
    }
    // endregion prepare

    /// 这个标题对应的、还没完成的意图。
    pub async fn open_intent(&self, title: &str) -> Result<Option<Intent>> {
        Ok(self
            .rows()
            .await?
            .into_iter()
            .find(|r| r.title == title && r.state != "completed"))
    }

    // region before-send
    /// 发送之前：先提交 `unknown` 和次数加一。之后无论在哪里退出，重启都看到“结果不明”。
    /// 检查和写入是同一条带条件的 UPDATE：两个进程同时发送，也不会越过次数和期限。
    pub async fn before_send(
        &self,
        operation_id: &str,
        now: i64,
    ) -> Result<std::result::Result<(), String>> {
        let claimed = sqlx::query(
            "UPDATE outbox SET state = 'unknown', attempts = attempts + 1 \
             WHERE operation_id = ?1 AND state IN ('pending', 'unknown') \
             AND attempts < ?2 AND ?3 < safe_until",
        )
        .bind(operation_id)
        .bind(MAX_ATTEMPTS)
        .bind(now)
        .execute(&self.pool)
        .await?
        .rows_affected();
        if claimed == 1 {
            return Ok(Ok(()));
        }
        // 没有更新：读出这一行，说明是哪个条件不满足
        let row = self.row(operation_id).await?.ok_or("no such intent")?;
        Ok(Err(if row.attempts >= MAX_ATTEMPTS {
            "retry_budget".into()
        } else if now >= row.safe_until {
            "send_window_closed".into()
        } else {
            format!("already_{}", row.state)
        }))
    }
    // endregion before-send

    // region ack
    /// 回执到手：核对身份、标题和摘要，再保存。对不上的回执不保存，状态保持不变。
    pub async fn ack(&self, receipt: &Receipt) -> Result<std::result::Result<(), String>> {
        let row = self
            .row(&receipt.operation_id)
            .await?
            .ok_or("no such intent")?;
        if receipt.title != row.title || receipt.digest != digest(&row.operation_id, &row.title) {
            return Ok(Err("receipt_mismatch".into()));
        }
        sqlx::query("UPDATE outbox SET state = 'acked', receipt = ?2 WHERE operation_id = ?1")
            .bind(&receipt.operation_id)
            .bind(serde_json::to_string(receipt)?)
            .execute(&self.pool)
            .await?;
        Ok(Ok(()))
    }

    /// 本地检查点：回执已经保存的事，标成完成。
    pub async fn complete_acked(&self) -> Result<u64> {
        Ok(
            sqlx::query("UPDATE outbox SET state = 'completed' WHERE state = 'acked'")
                .execute(&self.pool)
                .await?
                .rows_affected(),
        )
    }
    // endregion ack

    // region reconcile
    /// 对账：回执已在本地的直接完成；结果不明的去服务那里按操作身份查。
    /// 唯一且对得上就保存回执；查不到、查到多张、对不上，都保持 unknown，交给调用方决定。
    pub async fn reconcile(&self, provider: &Provider) -> Result<Vec<String>> {
        let mut notes = Vec::new();
        for row in self.rows().await? {
            match row.state.as_str() {
                "acked" => notes.push(format!(
                    "{}: receipt already saved locally",
                    row.operation_id
                )),
                "unknown" => {
                    let found = provider.query(&row.operation_id).await?;
                    let note = match found.as_slice() {
                        [one] => match self.ack(one).await? {
                            Ok(()) => format!("found {}", one.ticket),
                            Err(reason) => reason,
                        },
                        [] => "not_found".into(),
                        _ => format!("ambiguous ({} tickets)", found.len()),
                    };
                    notes.push(format!("{}: {note}", row.operation_id));
                }
                _ => {}
            }
        }
        self.complete_acked().await?;
        Ok(notes)
    }
    // endregion reconcile

    async fn row(&self, operation_id: &str) -> Result<Option<Intent>> {
        Ok(self
            .rows()
            .await?
            .into_iter()
            .find(|r| r.operation_id == operation_id))
    }

    pub async fn rows(&self) -> Result<Vec<Intent>> {
        let rows = sqlx::query(
            "SELECT operation_id, title, state, attempts, safe_until, receipt FROM outbox ORDER BY operation_id",
        )
        .fetch_all(&self.pool)
        .await?;
        rows.iter()
            .map(|r| {
                Ok(Intent {
                    operation_id: r.get(0),
                    title: r.get(1),
                    state: r.get(2),
                    attempts: r.get(3),
                    safe_until: r.get(4),
                    receipt: r
                        .get::<Option<String>, _>(5)
                        .map(|s| serde_json::from_str(&s))
                        .transpose()?,
                })
            })
            .collect()
    }
}
