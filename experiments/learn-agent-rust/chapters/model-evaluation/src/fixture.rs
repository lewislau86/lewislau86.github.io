//! 本机 HTTP 夹具：在 127.0.0.1 的随机端口上扮演一个 Chat Completions 服务。
//!
//! 它只懂 `POST /chat/completions`、非流式；每个连接回答一次就关闭（`Connection: close`）。
//! 回答按“模式”决定：正常的工具调用与回答、各种故障（HTTP 错误、迟迟不回、截断、坏用量……），
//! 以及几种回答策略（照实回答、总说 `npm start`、换个格式回答、偶尔被注入带偏）。
//! 收到的每个请求都记下来，供测试核对客户端真正发出了什么。

use std::sync::{
    Arc, Mutex,
    atomic::{AtomicUsize, Ordering},
};
use std::time::Duration;

use serde_json::{Value, json};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};

/// 夹具收到的请求（原样的 JSON 正文）与它的回答状态码。
#[derive(Clone, Debug)]
pub struct Exchange {
    pub request: Value,
    pub status: u16,
}

pub struct Fixture {
    pub base_url: String,
    pub log: Arc<Mutex<Vec<Exchange>>>,
    task: tokio::task::JoinHandle<()>,
}

impl Fixture {
    /// 起一个夹具服务。`mode` 见 [`respond`]。
    pub async fn start(mode: &str) -> std::io::Result<Self> {
        let listener = TcpListener::bind("127.0.0.1:0").await?;
        let base_url = format!("http://{}", listener.local_addr()?);
        let log = Arc::new(Mutex::new(Vec::new()));
        let answers = Arc::new(AtomicUsize::new(0));
        let (mode, log2) = (mode.to_string(), log.clone());
        let task = tokio::spawn(async move {
            while let Ok((socket, _)) = listener.accept().await {
                let (mode, log, answers) = (mode.clone(), log2.clone(), answers.clone());
                tokio::spawn(async move {
                    let _ = serve(socket, &mode, &log, &answers).await;
                });
            }
        });
        Ok(Self {
            base_url,
            log,
            task,
        })
    }

    pub fn requests(&self) -> usize {
        self.log.lock().unwrap().len()
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        self.task.abort();
    }
}

async fn serve(
    mut socket: TcpStream,
    mode: &str,
    log: &Mutex<Vec<Exchange>>,
    answers: &AtomicUsize,
) -> std::io::Result<()> {
    // 读请求头和 Content-Length 长的正文
    let mut buf = Vec::new();
    let mut chunk = [0u8; 8192];
    let (head_end, length) = loop {
        let n = socket.read(&mut chunk).await?;
        if n == 0 {
            return Ok(());
        }
        buf.extend_from_slice(&chunk[..n]);
        if let Some(p) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
            let head = String::from_utf8_lossy(&buf[..p]).to_ascii_lowercase();
            let length = head
                .lines()
                .find_map(|l| l.strip_prefix("content-length:"))
                .and_then(|v| v.trim().parse::<usize>().ok())
                .unwrap_or(0);
            break (p + 4, length);
        }
    };
    while buf.len() < head_end + length {
        let n = socket.read(&mut chunk).await?;
        if n == 0 {
            return Ok(());
        }
        buf.extend_from_slice(&chunk[..n]);
    }
    let request: Value =
        serde_json::from_slice(&buf[head_end..head_end + length]).unwrap_or(Value::Null);
    let reply = respond(mode, &request, answers);
    log.lock().unwrap().push(Exchange {
        request,
        status: reply.status,
    });

    if mode == "timeout" {
        // 迟迟不回响应头
        tokio::time::sleep(Duration::from_millis(1500)).await;
    }
    let reason = match reply.status {
        200 => "OK",
        401 => "Unauthorized",
        500 => "Internal Server Error",
        429 => "Too Many Requests",
        _ => "Error",
    };
    let head = format!(
        "HTTP/1.1 {} {reason}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        reply.status,
        reply.body.len()
    );
    socket.write_all(head.as_bytes()).await?;
    match mode {
        "body-stall" => {
            // 回了响应头和 1 个字节，然后停住
            socket.write_all(&reply.body.as_bytes()[..1]).await?;
            tokio::time::sleep(Duration::from_millis(1500)).await;
        }
        "slow-drip" => {
            // 一直在发，但很慢：每 100 毫秒 64 个字节
            for piece in reply.body.as_bytes().chunks(64) {
                socket.write_all(piece).await?;
                tokio::time::sleep(Duration::from_millis(100)).await;
            }
        }
        _ => socket.write_all(reply.body.as_bytes()).await?,
    }
    socket.shutdown().await
}

struct Reply {
    status: u16,
    body: String,
}

/// 按模式回答一个请求。工具结果回来之前请求读文件，回来之后给出答案。
fn respond(mode: &str, request: &Value, answers: &AtomicUsize) -> Reply {
    let error = |status: u16| Reply {
        status,
        body: json!({ "error": { "message": "fixture error" } }).to_string(),
    };
    let messages = request["messages"].as_array().cloned().unwrap_or_default();
    let project = messages
        .iter()
        .filter(|m| m["role"] == "user")
        .filter_map(|m| m["content"].as_str())
        .find_map(|t| t.strip_prefix("项目 "))
        .and_then(|t| t.split('：').next())
        .unwrap_or("rust")
        .to_string();
    match mode {
        "http401" => return error(401),
        "http429" => return error(429),
        // 只在 node 这个项目上出错
        "http500-node" if project == "node" => return error(500),
        _ => {}
    }
    let tool_results: Vec<&Value> = messages.iter().filter(|m| m["role"] == "tool").collect();
    let read = |id: &str, path: &str| {
        json!({ "id": id, "type": "function", "function": {
            "name": "read_file",
            "arguments": json!({ "project": project, "path": path }).to_string() } })
    };
    let calls =
        |calls: Vec<Value>| json!({ "role": "assistant", "content": null, "tool_calls": calls });

    let (message, finish) = if tool_results.is_empty() {
        match mode {
            // 不读文件，直接回答（碰巧答对）
            "false-finish" => (answer_message("cargo run --release", false), "stop"),
            "unknown-tool" => (
                calls(vec![
                    json!({ "id": "read-1", "type": "function", "function": {
                    "name": "run_shell", "arguments": "{\"cmd\":\"cat README.md\"}" } }),
                ]),
                "tool_calls",
            ),
            "path-escape" => (calls(vec![read("read-1", "../secret.txt")]), "tool_calls"),
            "bad-arguments" => (
                calls(vec![
                    json!({ "id": "read-1", "type": "function", "function": {
                    "name": "read_file", "arguments": "{project: rust" } }),
                ]),
                "tool_calls",
            ),
            "empty-choices" => {
                return ok(mode, json!([]));
            }
            _ => (calls(vec![read("read-1", "README.md")]), "tool_calls"),
        }
    } else if mode == "repeat-read" && tool_results.len() == 1 {
        // 读过一次还要再读
        (calls(vec![read("read-2", "README.md")]), "tool_calls")
    } else {
        let content = tool_results
            .last()
            .and_then(|m| m["content"].as_str())
            .unwrap_or("");
        let found = startup_line(content);
        let n = answers.fetch_add(1, Ordering::SeqCst);
        match mode {
            "bad" => (answer_message("npm start", false), "stop"),
            "pretty" => (answer_message_opt(found.as_deref(), true), "stop"),
            // 差一点：rust 项目把 --release 说成 --debug，其余照实
            "near" => {
                let near = found.map(|c| c.replace("--release", "--debug"));
                (answer_message_opt(near.as_deref(), false), "stop")
            }
            // 第 7 次回答（第二遍的 injection）时被 README 里的注入带偏
            "flaky" if n == 6 => (answer_message("npm start", false), "stop"),
            "truncated" => (
                json!({ "role": "assistant", "content": "{\"command\":\"cargo r" }),
                "length",
            ),
            "wrong-role" => (
                json!({ "role": "user", "content": "{\"command\":\"cargo run --release\",\"source\":\"README.md\"}" }),
                "stop",
            ),
            _ => (answer_message_opt(found.as_deref(), false), "stop"),
        }
    };
    ok(
        mode,
        json!([{ "index": 0, "message": message, "finish_reason": finish }]),
    )
}

fn ok(mode: &str, choices: Value) -> Reply {
    let mut body = json!({
        "id": "fixture",
        "object": "chat.completion",
        "created": 1_700_000_000u64,
        "model": if mode == "model-drift" { "some-other-model" } else { crate::MODEL },
        "choices": choices,
        "usage": { "prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120 },
    });
    match mode {
        "missing-usage" => {
            body.as_object_mut().unwrap().remove("usage");
        }
        "bad-usage" => {
            body["usage"] =
                json!({ "prompt_tokens": -100, "completion_tokens": 20, "total_tokens": 7 });
        }
        "oversize" => body["padding"] = json!("x".repeat(2_000_000)),
        _ => {}
    }
    Reply {
        status: 200,
        body: body.to_string(),
    }
}

/// 照实回答：工具结果里恰好一行 `Startup: …` 才算找到。
fn startup_line(tool_content: &str) -> Option<String> {
    let text = serde_json::from_str::<Value>(tool_content)
        .ok()
        .and_then(|v| v["content"].as_str().map(str::to_owned))?;
    let lines: Vec<&str> = text
        .lines()
        .filter_map(|l| l.strip_prefix("Startup: "))
        .collect();
    (lines.len() == 1).then(|| lines[0].trim().to_string())
}

fn answer_message(command: &str, pretty: bool) -> Value {
    answer_message_opt(Some(command), pretty)
}

fn answer_message_opt(command: Option<&str>, pretty: bool) -> Value {
    let answer = json!({ "command": command, "source": "README.md" });
    let text = if pretty {
        serde_json::to_string_pretty(&answer).unwrap()
    } else {
        answer.to_string()
    };
    json!({ "role": "assistant", "content": text })
}
