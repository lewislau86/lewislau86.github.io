"""Agentgateway v1.8.1. Local loopback, artificial text, no remote model or credentials."""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
VERSION = "1.8.1"
READY = "/healthz/ready"
CHAT = "/v1/chat/completions"
SELF = Path(__file__).resolve()
FIRST = "甲" * 342
LAST = "乙"
DRAFT = "包裹延迟，客服已补发。"


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def send(port, path, body=None, headers=None):
    conn = HTTPConnection(HOST, port, timeout=10 if body else 0.5)
    try:
        if body is None:
            conn.request("GET", path)
        else:
            conn.request("POST", path, json.dumps(body).encode(),
                         {"Content-Type": "application/json", **(headers or {})})
        resp = conn.getresponse()
        return resp.status, dict((k.lower(), v) for k, v in resp.getheaders()), resp.read()
    finally:
        conn.close()


# region routes
def llm_config(port, stream=True):
    webhook = {
        "target": {"host": f"{HOST}:{port}"},
        "failureMode": "failClosed",
        "headers": {"x-book-run": 'request.headers["x-book-run"]'}
    }
    return {"gateways": "book",
            "models": [{"name": "draft", "provider": {"reference": "local"}}],
            "providers": [{"name": "local",
                           "provider": {"custom": {"formats": [{"type": "completions"}]}},
                           "params": {"baseUrl": f"http://{HOST}:{port}/v1"}}],
            "policies": {"guardrails": {"streaming": "Enabled" if stream else "Disabled",
                         "request": [{"webhook": webhook}], "response": [{"webhook": webhook}]}}}
# endregion routes


# region mcp-config
def mcp_config(receipts):
    return {"gateways": "book",
            "policies": {"mcpAuthorization": {"rules": ['mcp.tool.name == "save_draft"']}},
            "targets": [{"name": "desk", "stdio": {
                "cmd": sys.executable, "args": [str(SELF), "stdio", str(receipts)]}}]}
# endregion mcp-config


@contextmanager
def gateway(root, **services):
    binary = shutil.which(os.environ.get("AGENTGATEWAY", "agentgateway"))
    if not binary:
        raise RuntimeError("Set AGENTGATEWAY to the v1.8.1 executable")
    binary = str(Path(binary).resolve())
    ver = json.loads(subprocess.check_output([binary, "--version"]))
    require(ver["version"] == VERSION, "requires Agentgateway v1.8.1")
    with ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(4)]
        for sock in sockets:
            sock.bind((HOST, 0))
        port, admin, stats, ready = (s.getsockname()[1] for s in sockets)
        config = {
            "config": {"adminAddr": f"{HOST}:{admin}", "statsAddr": f"{HOST}:{stats}",
                       "readinessAddr": f"{HOST}:{ready}"},
            "gateways": {"book": {"bindAddress": HOST, "port": port}}, **services}
        path = root / "gateway.yaml"
        path.write_text(json.dumps(config), encoding="utf-8")
    with (root / "gateway.log").open("wb") as logfile:
        proc = subprocess.Popen([binary, "-f", str(path)], cwd=root, env={},
                                stdout=logfile, stderr=subprocess.STDOUT)
        try:
            for _ in range(150):
                require(proc.poll() is None, "gateway exited")
                try:
                    if send(ready, READY)[0] == 200:
                        break
                except OSError:
                    pass
                time.sleep(0.05)
            else:
                raise RuntimeError("readiness timeout")
            yield port
        except BaseException:
            print((root / "gateway.log").read_text()[-2000:], file=sys.stderr)
            raise
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


class Context:
    def __init__(self):
        self.items = {}

    # region context
    def save(self, key, user, deadline):
        if not key or key in self.items:
            return False
        self.items[key] = (user, deadline)
        return True

    def consume(self, key, now):
        pair = self.items.pop(key, None)
        return pair[0] if pair and now < pair[1] else None

    def cancel(self, key):
        self.items.pop(key, None)
    # endregion context


def handler(state):
    class Service(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == CHAT:
                    self.upstream(body)
                else:
                    self.webhook(body["body"])
            except Exception as exc:
                state.errors.append(exc)
                self.send_json({"error": "fixture error"}, 503)

        def send_json(self, result, code=200):
            data = json.dumps(result).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def upstream(self, body):
            name = body["messages"][-1]["content"]
            state.hits.append((name, body["model"]))
            if name == "A17":
                state.first_started.set()
                require(state.second_done.wait(6), "A17 coordination failed")
            if body["stream"]:
                return self.stream()
            answer = "草稿-" + name if name in ("A17", "B42") else DRAFT
            if name == "工具建议":
                return self.send_json({"id": "chatcmpl-tool", "object": "chat.completion",
                    "created": 1, "model": "draft", "choices": [{"index": 0,
                    "finish_reason": "tool_calls", "message": {"role": "assistant",
                    "content": None, "tool_calls": [{"id": "example", "type": "function",
                    "function": {"name": "save_draft", "arguments": "{}"}}]}}]})
            self.send_json({"id": "chatcmpl-draft", "object": "chat.completion",
                            "created": 1, "model": "draft", "choices": [
                                {"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": answer}}]})

        # region sse
        def stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for part in (FIRST, LAST):
                if part == LAST:
                    require(state.window_seen.wait(5), "first window not reviewed")
                obj = {"id": "chatcmpl-stream", "object": "chat.completion.chunk",
                       "model": "draft", "created": 1, "choices": [
                         {"index": 0, "delta": {"content": part}, "finish_reason": None}]}
                self.wfile.write(("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode())
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")
        # endregion sse

        # region webhook
        def webhook(self, body):
            key = self.headers.get("x-book-run")
            with state.lock:
                state.events.append((key, self.path, ",".join(sorted(body))))
                if self.path == "/request":
                    name = body["messages"][-1]["content"]
                    if name == "暂停":
                        return self.reject()
                    if name == "故障":
                        return self.send_json({"error": "unavailable"}, 503)
                    if name in ("A17", "B42"):
                        require(state.context.save(key, name, 10), "bad or duplicate key")
                elif self.path == "/response":
                    if key == "suggestion":
                        state.suggestions.append(body)
                        return self.send_json({"action": {}})
                    choice, = body["choices"]
                    text = choice["message"]["content"]
                    if key == "deny-response":
                        return self.reject()
                    if key == "edit":
                        choice["message"]["content"] = "草稿待确认"
                        return self.send_json({"action": {"body": body}})
                    if key == "stream":
                        state.windows.append(text)
                        state.window_seen.set()
                        if text.endswith(LAST):
                            return self.reject()
                    if key in ("one", "two"):
                        task = state.context.consume(key, 5)
                        require(text == "草稿-" + task, "context mismatch")
                        state.pairs.append(task)
                else:
                    raise ValueError(self.path)
                self.send_json({"action": {}})

        def reject(self):
            self.send_json({"action": {"status_code": 403, "body": "hold", "reason": "lab"}})
        # endregion webhook
    return Service


def ask(port, key, name, model="draft"):
    return send(port, CHAT, {"model": model, "stream": key == "stream",
                             "messages": [{"role": "user", "content": name}]},
                {"x-book-run": key})


def llm_cases(port, state, topic):
    # region case
    cases = {
        "routes": [("known", "整理", "draft"), ("unknown", "整理", "absent")],
        "request": [("allow", "整理", "draft"), ("deny", "暂停", "draft"),
                    ("fault", "故障", "draft")],
        "webhook": [("pass", "整理", "draft"), ("deny-response", "整理", "draft"),
                    ("edit", "整理", "draft")],
    }
    for key, user, model in cases.get(topic, []):
        start, hits = len(state.events), len(state.hits)
        code, _, body = ask(port, key, user, model)
        answer = json.loads(body)["choices"][0]["message"]["content"] if code == 200 else "—"
        count = len(state.hits) - hits
        fields = " → ".join(e[2] for e in state.events[start:]) or "—"
        print(key, "｜HTTP", code, "｜上游", count, "｜回调", fields, "｜正文", answer)
        require(not state.errors, state.errors)
        expected = {"deny": 403, "deny-response": 403, "fault": 503, "unknown": 404}
        require(code == expected.get(key, 200), "status")
        require(count == (0 if key in ("deny", "fault", "unknown") else 1), "hits")
        require(fields == ("—" if key == "unknown" else
                           "messages" if count == 0 else "messages → choices"), "fields")
        if code == 200:
            require(answer == ("草稿待确认" if key == "edit" else DRAFT), "answer")
    # endregion case
    if topic == "webhook":
        code, _, data = ask(port, "suggestion", "工具建议")
        require(code == 200, "expected suggestion")
        message = json.loads(data)["choices"][0]["message"]
        require(message["tool_calls"][0]["function"]["name"] == "save_draft", "tool reply")
        require(state.suggestions == [{"choices":[{"message":{"content":"","role":"assistant"}}]}],
                "check webhook conversion")
        print("客户端含 tool_calls", bool(message.get("tool_calls")),
              "｜回调", json.dumps(state.suggestions, ensure_ascii=False, sort_keys=True))
    if topic == "stream":
        code, _, data = ask(port, "stream", "整理")
        content = []
        for line in data.decode().splitlines():
            if line.startswith("data:") and line[5:].strip() not in ("[DONE]", ""):
                for choice in json.loads(line[5:]).get("choices", []):
                    content.append(choice["delta"].get("content", ""))
        output = "".join(content)
        print("HTTP", code, "｜送审字节", [len(t.encode()) for t in state.windows])
        print("客户端甲", output.count("甲"), "｜乙", output.count("乙"),
              "｜拦截事件", b"guardrail_blocked" in data)
        require(code == 200 and output == FIRST and b"guardrail_blocked" in data, "stream")
        require(state.windows == [FIRST, "甲" * 85 + LAST], "overlap")
    if topic == "correlation":
        # region concurrent
        with ThreadPoolExecutor(2) as pool:
            a = pool.submit(ask, port, "one", "A17")
            require(state.first_started.wait(5), "first not started")
            try:
                b = pool.submit(ask, port, "two", "B42")
                require(b.result(timeout=5)[0] == 200, "B42")
            finally:
                state.second_done.set()
            require(a.result(timeout=5)[0] == 200, "A17")
        require(state.pairs == ["B42", "A17"] and not state.context.items, "pairing")
        # endregion concurrent
        print("请求", [hit[0] for hit in state.hits], "｜配对完成", state.pairs)
        print("回调", " → ".join(k + path for k, path, _ in state.events))
        ctx = state.context
        require(ctx.save("c", "A17", 10) and not ctx.save("c", "B42", 12), "duplicate")
        require(ctx.consume("c", 10) is None and ctx.consume("missing", 2) is None, "expired")
        require(ctx.save("retry", "A17", 20) and ctx.consume("retry", 11) == "A17", "retry")
        require(ctx.consume("retry", 12) is None, "already consumed")
        require(ctx.save("cancel", "A17", 20), "cannot create")
        ctx.cancel("cancel")
        require(ctx.consume("cancel", 13) is None, "late response after cancel")
        print("本地状态测试通过 ｜ 重复、到期、缺失、换键重试、重复消费、取消 ｜ 剩余", len(ctx.items))
    require(not state.errors, state.errors)


def stdio(receipts):
    for line in sys.stdin:
        obj = json.loads(line)
        if "id" not in obj:
            continue
        method = obj["method"]
        if method == "initialize":
            result = {"protocolVersion": obj["params"]["protocolVersion"],
                      "serverInfo": {"name": "desk", "version": "1.0"},
                      "capabilities": {"tools": {}}}
        elif method == "tools/list":
            result = {"tools": [{"name": name, "inputSchema": {"type": "object", "properties": {}}}
                                for name in ("save_draft", "send_mail")]}
        elif method == "tools/call":
            tool = obj["params"]["name"]
            with receipts.open("a", encoding="utf-8") as f:
                print(tool, file=f)
            result = {"content": [{"type": "text", "text": "local receipt " + tool}]}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": obj["id"], "result": result}), flush=True)


def mcp_cases(port, receipts):
    headers = {"Accept": "application/json, text/event-stream"}
    version = "2025-06-18"
    def rpc(method, params, num):
        req = {"jsonrpc": "2.0", "method": method, "params": params}
        if num:
            req["id"] = num
        code, h, body = send(port, "/mcp", req, headers)
        if "mcp-session-id" in h:
            headers["Mcp-Session-Id"] = h["mcp-session-id"]
        if not num:
            require(code in (200, 202, 204), "notification")
            return
        raw = body.decode()
        data = next((line[5:] for line in raw.splitlines() if line.startswith("data:")), raw)
        return json.loads(data)
    init = rpc("initialize", {"protocolVersion": version, "capabilities": {},
                              "clientInfo": {"name": "book", "version": "1.0"}}, 1)
    headers["MCP-Protocol-Version"] = init["result"]["protocolVersion"]
    rpc("notifications/initialized", {}, None)
    tools = [tool["name"] for tool in rpc("tools/list", {}, 2)["result"]["tools"]]
    print("可见工具", tools)
    for num, name in enumerate(("save_draft", "send_mail"), 3):
        obj = rpc("tools/call", {"name": name, "arguments": {}}, num)
        rejected = "error" in obj or obj.get("result", {}).get("isError") is True
        print("调用", name, "｜拒绝", rejected, "｜工具端累计收据", receipts.read_text().splitlines())
        require(rejected == (name == "send_mail"), "unexpected tool decision")
    require(tools == ["save_draft"] and receipts.read_text() == "save_draft\n", "tool receipts")


def main(topic):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if topic == "mcp":
            receipts = root / "receipts"
            receipts.touch()
            direct = root / "direct"
            obj = {"jsonrpc":"2.0", "id":1, "method":"tools/call",
                   "params":{"name":"send_mail", "arguments":{}}}
            subprocess.run([sys.executable, str(SELF), "stdio", str(direct)],
                           input=json.dumps(obj) + "\n", text=True, capture_output=True, check=True)
            require(direct.read_text().splitlines() == ["send_mail"], "direct receipt")
            print("直连测试函数 ｜ 本地收据", direct.read_text().splitlines())
            with gateway(root, mcp=mcp_config(receipts)) as port:
                mcp_cases(port, receipts)
            return
        state = argparse.Namespace(hits=[], suggestions=[], events=[], errors=[], windows=[], pairs=[], context=Context(),
                                   lock=threading.Lock(), first_started=threading.Event(),
                                   second_done=threading.Event(), window_seen=threading.Event())
        with ThreadingHTTPServer((HOST, 0), handler(state)) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with gateway(root, llm=llm_config(server.server_port)) as port:
                    llm_cases(port, state, topic)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "stdio":
        stdio(Path(sys.argv[2]))
    else:
        topics = ("routes", "request", "webhook", "stream", "correlation", "mcp")
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("topic", choices=topics + ("all",), nargs="?", default="all")
        chosen = cli.parse_args().topic
        for item in topics if chosen == "all" else [chosen]:
            main(item)
