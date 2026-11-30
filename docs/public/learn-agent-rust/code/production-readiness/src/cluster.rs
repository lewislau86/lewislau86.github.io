//! 临时的 PostgreSQL 集群：在临时目录里 initdb，只监听 127.0.0.1 的一个空闲端口，用完停掉并删除。
//!
//! 需要 PostgreSQL 的服务端工具（initdb、pg_ctl、postgres）在同一个目录里，用 `P04_PG_BIN` 指定（没有设时用专题 1 的 `P01_PG_BIN`），
//! 例如 macOS Homebrew 的 `/opt/homebrew/opt/postgresql@18/bin`、Debian / Ubuntu 的
//! `/usr/lib/postgresql/18/bin`。不操作已经安装的常驻数据库服务。

use std::{
    net::TcpListener,
    path::PathBuf,
    process::{Command, Stdio},
};

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

pub struct Cluster {
    dir: tempfile::TempDir,
    bin: PathBuf,
    port: u16,
}

impl Cluster {
    // region cluster
    pub fn start() -> Result<Self> {
        let bin = PathBuf::from(
            std::env::var("P04_PG_BIN")
                .or_else(|_| std::env::var("P01_PG_BIN"))
                .map_err(|_| "set P04_PG_BIN to the directory with initdb, pg_ctl and postgres")?,
        );
        let dir = tempfile::Builder::new().prefix("p04-pg-").tempdir()?;
        // 先占一个空闲端口再放开；启动时用它
        let port = TcpListener::bind("127.0.0.1:0")?.local_addr()?.port();
        let cluster = Self { dir, bin, port };
        cluster.run(
            "initdb",
            &[
                "-D",
                &cluster.data(),
                "-A",
                "trust",
                "-U",
                "postgres",
                "-E",
                "UTF8",
            ],
        )?;
        cluster.pg_start()?;
        Ok(cluster)
    }

    fn data(&self) -> String {
        self.dir.path().join("data").display().to_string()
    }

    fn run(&self, tool: &str, args: &[&str]) -> Result<()> {
        let status = Command::new(self.bin.join(tool))
            .args(args)
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()?;
        if status.success() {
            Ok(())
        } else {
            Err(format!("{tool} failed: {status}").into())
        }
    }

    /// 启动（或在 immediate stop 之后重新启动）同一个数据目录。fsync、full_page_writes 与
    /// synchronous_commit 都保持默认的“开”。
    pub fn pg_start(&self) -> Result<()> {
        let options = format!(
            "-k {} -p {} -c listen_addresses=127.0.0.1",
            self.dir.path().display(),
            self.port
        );
        let log = self.dir.path().join("server.log").display().to_string();
        self.run(
            "pg_ctl",
            &[
                "-D",
                &self.data(),
                "-o",
                &options,
                "-l",
                &log,
                "-w",
                "start",
            ],
        )
    }

    /// 立即停止：服务进程不做检查点就退出，下次启动按 WAL 恢复。
    pub fn stop_immediate(&self) -> Result<()> {
        self.run(
            "pg_ctl",
            &["-D", &self.data(), "-m", "immediate", "-w", "stop"],
        )
    }
    // endregion cluster

    pub fn url(&self, database: &str) -> String {
        format!("postgres://postgres@127.0.0.1:{}/{database}", self.port)
    }

    /// 每个场景一个新数据库。
    pub async fn create_database(&self, name: &str) -> Result<String> {
        let admin = sqlx::postgres::PgPool::connect(&self.url("postgres")).await?;
        // 库名由本程序生成（d0、c0、r0……），不来自外部输入
        sqlx::query(sqlx::AssertSqlSafe(format!("CREATE DATABASE {name}")))
            .execute(&admin)
            .await?;
        admin.close().await;
        Ok(self.url(name))
    }

    // region backup
    /// 逻辑备份：`pg_dump --format=custom`，一个数据库的一致快照。
    pub fn dump(&self, database: &str, file: &std::path::Path) -> Result<()> {
        let file = file.display().to_string();
        self.run(
            "pg_dump",
            &[
                "--format=custom",
                "--file",
                &file,
                "--dbname",
                &self.url(database),
            ],
        )
    }

    /// 恢复到这个集群里的一个新数据库，整体一个事务，任何错误都中止。
    pub fn restore(&self, database: &str, file: &std::path::Path) -> Result<()> {
        let file = file.display().to_string();
        self.run(
            "pg_restore",
            &[
                "--exit-on-error",
                "--single-transaction",
                "--dbname",
                &self.url(database),
                &file,
            ],
        )
    }
    // endregion backup

    pub fn version(&self) -> Result<String> {
        let out = Command::new(self.bin.join("postgres"))
            .arg("--version")
            .output()?;
        Ok(String::from_utf8_lossy(&out.stdout).trim().to_string())
    }
}

impl Drop for Cluster {
    fn drop(&mut self) {
        let _ = self.run("pg_ctl", &["-D", &self.data(), "-m", "fast", "-w", "stop"]);
    }
}
