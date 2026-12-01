//! 替身浏览器：一个只在 127.0.0.1 上监听、讲 W3C WebDriver 协议（HTTP + JSON）的小服务。
//!
//! adk-browser 通过 thirtyfour 发出的就是发给 chromedriver 的同一种请求；这里不渲染网页、不执行
//! JavaScript、不联网，“网页”是一张表：网址 → 标题、正文、可以按 CSS 选择器找到的元素、可选的跳转。
//! 它把收到的每次导航、每次输入都记下来，主控据此判断“浏览器真的去过哪里、真的收到过什么”。

use std::{
    collections::BTreeMap,
    sync::{Arc, Mutex},
};

use serde_json::{Value, json};
use tokio::{
    io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader},
    net::{TcpListener, TcpStream},
};

const ELEMENT_KEY: &str = "element-6066-11e4-a52e-4f735466cecf";

// region pages
/// 一张“网页”：标题、正文、可以找到的元素（CSS 选择器 → 文字），以及可选的跳转目标。
#[derive(Clone, Default)]
pub struct Page {
    pub title: String,
    pub text: String,
    pub elements: Vec<(String, String)>,
    pub redirect: Option<String>,
}

impl Page {
    pub fn new(title: &str, text: &str) -> Self {
        Self {
            title: title.into(),
            text: text.into(),
            ..Self::default()
        }
    }

    pub fn element(mut self, selector: &str, text: &str) -> Self {
        self.elements.push((selector.into(), text.into()));
        self
    }

    pub fn redirect_to(url: &str) -> Self {
        Self {
            redirect: Some(url.into()),
            ..Self::default()
        }
    }
}
// endregion pages

/// 替身浏览器的状态：当前页、去过的网址、收到的输入。
#[derive(Default)]
pub struct State {
    pub pages: BTreeMap<String, Page>,
    pub current: String,
    pub visits: Vec<String>,
    pub typed: Vec<(String, String)>,
    pub sessions: u32,
    /// 设为 true 时，当前会话的请求一律按“会话已失效”回答（模拟浏览器崩溃），直到新建会话
    pub crashed: bool,
    elements: Vec<String>,
}

pub struct FakeBrowser {
    pub url: String,
    pub state: Arc<Mutex<State>>,
}

impl FakeBrowser {
    pub async fn start(pages: BTreeMap<String, Page>) -> std::io::Result<Self> {
        let listener = TcpListener::bind("127.0.0.1:0").await?;
        let url = format!("http://{}", listener.local_addr()?);
        let state = Arc::new(Mutex::new(State {
            pages,
            current: "about:blank".into(),
            ..State::default()
        }));
        let shared = state.clone();
        tokio::spawn(async move {
            while let Ok((socket, _)) = listener.accept().await {
                tokio::spawn(serve(socket, shared.clone()));
            }
        });
        Ok(Self { url, state })
    }

    pub fn visits(&self) -> Vec<String> {
        self.state.lock().unwrap().visits.clone()
    }

    pub fn typed(&self) -> Vec<(String, String)> {
        self.state.lock().unwrap().typed.clone()
    }
}

/// 一条连接上可以有多次请求（keep-alive）；每次读请求行、头、按 Content-Length 读正文。
async fn serve(socket: TcpStream, state: Arc<Mutex<State>>) {
    let (read, mut write) = socket.into_split();
    let mut reader = BufReader::new(read);
    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).await.unwrap_or(0) == 0 {
            return;
        }
        let mut parts = line.split_whitespace();
        let (method, path) = (
            parts.next().unwrap_or("").to_string(),
            parts.next().unwrap_or("").to_string(),
        );
        let mut length = 0usize;
        loop {
            let mut header = String::new();
            if reader.read_line(&mut header).await.unwrap_or(0) == 0 {
                return;
            }
            let header = header.trim_end();
            if header.is_empty() {
                break;
            }
            if let Some((name, value)) = header.split_once(':')
                && name.eq_ignore_ascii_case("content-length")
            {
                length = value.trim().parse().unwrap_or(0);
            }
        }
        let mut body = vec![0; length];
        if reader.read_exact(&mut body).await.is_err() {
            return;
        }
        let body: Value = serde_json::from_slice(&body).unwrap_or(Value::Null);
        let (status, value) = handle(&state, &method, &path, &body);
        let text = json!({ "value": value }).to_string();
        let response = format!(
            "HTTP/1.1 {status}\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: {}\r\n\r\n{text}",
            text.len()
        );
        if write.write_all(response.as_bytes()).await.is_err() {
            return;
        }
    }
}

fn error(status: &'static str, kind: &str, message: &str) -> (&'static str, Value) {
    (status, json!({ "error": kind, "message": message }))
}

// region protocol
/// 按 W3C WebDriver 的路径回答；只实现本章用到的那几条。
fn handle(state: &Mutex<State>, method: &str, path: &str, body: &Value) -> (&'static str, Value) {
    let mut s = state.lock().unwrap();
    let segments: Vec<&str> = path.trim_matches('/').split('/').collect();
    if method == "POST" && segments == ["session"] {
        s.sessions += 1;
        s.crashed = false;
        s.current = "about:blank".into();
        let id = format!("fake-{}", s.sessions);
        return (
            "200 OK",
            json!({ "sessionId": id, "capabilities": { "browserName": "fake" } }),
        );
    }
    let ["session", id, rest @ ..] = segments.as_slice() else {
        return error("404 Not Found", "unknown command", path);
    };
    if *id != format!("fake-{}", s.sessions) || s.crashed {
        return error(
            "404 Not Found",
            "invalid session id",
            "the browser has gone away",
        );
    }
    match (method, rest) {
        ("DELETE", []) => ("200 OK", Value::Null),
        ("POST", ["timeouts"]) => ("200 OK", Value::Null),
        ("POST", ["window", "rect"]) => (
            "200 OK",
            json!({ "x": 0, "y": 0, "width": body["width"], "height": body["height"] }),
        ),
        ("GET", ["title"]) => {
            let title = s
                .pages
                .get(&s.current)
                .map(|p| p.title.clone())
                .unwrap_or_default();
            ("200 OK", json!(title))
        }
        ("GET", ["url"]) => ("200 OK", json!(s.current)),
        ("POST", ["url"]) => {
            // 导航：记下这次访问；页面要跳转就接着去目标网址（像真实浏览器跟随重定向一样）
            let mut url = body["url"].as_str().unwrap_or_default().to_string();
            s.visits.push(url.clone());
            while let Some(target) = s.pages.get(&url).and_then(|p| p.redirect.clone()) {
                s.visits.push(target.clone());
                url = target;
            }
            s.current = url;
            ("200 OK", Value::Null)
        }
        ("POST", ["execute", "sync"]) => {
            // 只认 adk-browser 取页面正文的那一段脚本；别的脚本一律返回 null
            let script = body["script"].as_str().unwrap_or_default();
            if script.contains("innerText") {
                let text = s
                    .pages
                    .get(&s.current)
                    .map(|p| p.text.clone())
                    .unwrap_or_default();
                ("200 OK", json!(text))
            } else {
                ("200 OK", Value::Null)
            }
        }
        ("POST", ["element"]) | ("POST", ["elements"]) => {
            let selector = body["value"].as_str().unwrap_or_default().to_string();
            let found: Vec<String> = s
                .pages
                .get(&s.current)
                .map(|p| {
                    p.elements
                        .iter()
                        .filter(|(css, _)| *css == selector)
                        .map(|(css, _)| css.clone())
                        .collect()
                })
                .unwrap_or_default();
            let handles: Vec<Value> = found
                .iter()
                .map(|css| {
                    s.elements.push(css.clone());
                    let mut handle = serde_json::Map::new();
                    handle.insert(
                        ELEMENT_KEY.into(),
                        json!(format!("e{}", s.elements.len() - 1)),
                    );
                    Value::Object(handle)
                })
                .collect();
            if rest == ["elements"] {
                ("200 OK", json!(handles))
            } else if let Some(first) = handles.into_iter().next() {
                ("200 OK", first)
            } else {
                error("404 Not Found", "no such element", &selector)
            }
        }
        ("GET", ["element", element, "text"]) => {
            let css = element_css(&s, element);
            let text = s
                .pages
                .get(&s.current)
                .and_then(|p| p.elements.iter().find(|(c, _)| Some(c) == css.as_ref()))
                .map(|(_, t)| t.clone())
                .unwrap_or_default();
            ("200 OK", json!(text))
        }
        ("POST", ["element", element, "value"]) => {
            let css = element_css(&s, element).unwrap_or_default();
            let text = body["text"].as_str().unwrap_or_default().to_string();
            s.typed.push((css, text));
            ("200 OK", Value::Null)
        }
        ("POST", ["element", _, "clear"]) => ("200 OK", Value::Null),
        _ => error("404 Not Found", "unknown command", path),
    }
}
// endregion protocol

fn element_css(s: &State, element: &str) -> Option<String> {
    element
        .strip_prefix('e')
        .and_then(|n| n.parse::<usize>().ok())
        .and_then(|n| s.elements.get(n).cloned())
}
