# X02 · 浏览器操作（ADK-Rust 3.0）

教程：https://lewislau86.github.io/learn-agent-rust/browser-automation

adk-browser 的 `BrowserToolset` 把浏览器操作变成 Agent 的工具（导航、读正文、按选择器取文字、输入……），
通过 WebDriver 协议（thirtyfour）驱动浏览器。

- `src/webdriver.rs`：替身浏览器。一个只在 127.0.0.1 上监听、讲 W3C WebDriver 协议的小服务；网页是一张表，
  不渲染、不执行 JavaScript、不联网，记下它真的去过的网址和收到的输入。
- `src/main.rs`：工具集配置、网址策略、规则模型与 13 个场景。

网址都用保留的 `.example` 域名，在任何机器上都解析不到。模型是按脚本回复的替身；不需要浏览器、
chromedriver、模型密钥或网络。

## 准备 ADK-Rust 源码

```sh
python3 fetch-adk-rust.py ../adk-rust     # 需要 git 与 GitHub 访问；不行时加 --method cdn
```

下面的命令都要在本目录里运行（cargo 只读取当前目录及上级目录的 `.cargo/config.toml`）。

## 运行

```sh
cargo run --locked                        # 全部 13 个场景的摘要
cargo run --locked -- injection           # 某个场景的完整轨迹
cargo test --locked -- --test-threads=1
```

## 换成真实浏览器

替身只验证 adk-browser 的工具层与网址策略。要接真实浏览器，先启动 chromedriver（`chromedriver --port=4444`），
把 `Lab::new` 里的 `webdriver_url` 换成 `http://localhost:4444`，再把场景里的网址换成真实网站；
真实网页的内容、跳转与时序都会不同，结果不再固定。
