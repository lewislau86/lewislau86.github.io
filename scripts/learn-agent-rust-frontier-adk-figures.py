"""Part eleven (governed external actions and resident runs, X01–X06) diagrams for chapters on ADK-Rust 3.0,
generated from verified evidence (scripts/data/learn-agent-rust/<lesson>-results.json)."""
import hashlib
import json

SLUGS = {"X01": "sandboxed-execution"}


def evidence(root, lesson):
    data = json.loads((root / f"scripts/data/learn-agent-rust/{lesson.lower()}-results.json").read_text())
    package = root / "docs/public/learn-agent-rust/code" / SLUGS[lesson]
    for filename, expected in data["source_sha256"].items():
        source = package / filename if (package / filename).exists() else root / "scripts" / filename
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Stale {lesson} evidence; run verify-agent-frontier-adk.py --lesson {lesson}")
    return {r["name"]: r for r in data["scenarios"]}


def x01(root, text, panel, arrow, save):
    rows = evidence(root, "X01")
    left = [
        ("ProcessBackend", ["管：清空环境、超时杀整个进程组、输出截到 1 MB", "不管：文件和网络"], "#2563eb"),
        ("加上操作系统强制", ["bubblewrap / Seatbelt：网络、写入、读取", "策略按平台写；Linux 上读限制随网络模式变"], "#0f766e"),
        ("WasmBackend", ["进程内执行：内存上限、epoch 超时", "没有 WASI 文件与网络"], "#7c3aed"),
    ]
    body = text(240, 72, "后端决定代码碰得到什么", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "plain-process：密钥 " + rows["plain-process"]["secret"] + "，回环 " + rows["plain-process"]["loopback"], 15, "#475569")
    body += text(240, 512, "enforced-files：写外面 " + rows["enforced-files"]["outside"] + "，密钥 " + rows["enforced-files"]["secret"], 15, "#475569")
    right = [
        ("按文字审查代码", ["出现 curl 就拒绝", "把名字拆开就看不出来，只能靠隔离"], "#b45309"),
        ("失败也是普通结果", ["超时、内存超限都以 Ok(JSON) 返回", "调用算成功，要读结果里的 status"], "#b91c1c"),
        ("急停与运行预算", ["冻结时中途结束，后台子进程可能留下", "超时裁到预算剩余的墙钟时间"], "#0f766e"),
    ]
    body += text(720, 72, "宿主仍要自己把关", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "text-policy：第一次 " + rows["text-policy"]["first"] + "，改写后回环 " + rows["text-policy"]["loopback"], 15, "#475569")
    body += text(720, 512, "timeout-kills-group：工具状态 " + rows["timeout-kills-group"]["tool_status"] + "，后台文件 " + rows["timeout-kills-group"]["leaked"], 15, "#475569")
    save("x01-sandbox-layers.svg", "后端决定代码碰得到什么，宿主仍要自己把关",
         "左边是三种执行后端各自强制的边界：ProcessBackend 只清空环境、超时时杀掉整个进程组、把输出截到 1 MB，不限制文件和网络；加上操作系统强制（Linux 上是 bubblewrap，macOS 上是 Seatbelt）以后才限制网络、写入和读取，策略要按平台写，Linux 上的读限制还随网络模式改变；WasmBackend 在进程内执行模块，有内存上限和 epoch 超时，没有文件和网络。右边是宿主仍要自己把关的部分：按代码文字审查挡不住改写过的命令，只能靠隔离；超时和内存超限都以普通结果返回，调用算成功，要读结果里的 status 字段；急停会中途结束执行，但只用进程后端时后台子进程会留下，超时会被裁到运行预算剩余的墙钟时间。", 540, body)


def generate(root, text, panel, arrow, save, lesson=None):
    for name, draw in {"X01": x01}.items():
        if lesson in (None, name):
            draw(root, text, panel, arrow, save)
