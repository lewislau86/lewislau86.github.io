"""Replay archived A17 fragments and vary the MCP rule. No remote services."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer

from gateway_lab import HOST, CHAT, gateway, llm_config, mcp_config, handler, send

ROOT = Path(__file__).resolve().parents[1]


# region stream
def run_stream(root):
    source = json.loads((ROOT / "outputs/stream-replay.json").read_text())
    samples = source["cases"][:2]
    prefix = samples[0]["answer"]
    assert samples[1]["answer"].startswith(prefix)
    requests, upstream, windows, errors = [], [], [], []

    class Fixture(handler(type("Log", (), dict(errors=errors)))):
        def upstream(self, body):
            assert body["messages"][0]["content"] == source["task"]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for part in (prefix, sample["answer"][len(prefix):]):
                if not part:
                    continue
                upstream.append(part)
                obj = dict(id="a17", created=1, model="draft", object="chat.completion.chunk",
                           choices=[dict(index=0, delta=dict(content=part), finish_reason=None)])
                self.wfile.write(("data: " + json.dumps(obj) + "\n\n").encode())
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")

        def webhook(self, body):
            if self.path == "/request":
                requests.append(body["messages"])
            else:
                text = body["choices"][0]["message"]["content"]
                windows.append(text)
                if text == prefix:
                    return self.reject()
            self.send_json({"action": {}})

    results = []
    with ThreadingHTTPServer((HOST, 0), Fixture) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with gateway(root, llm=llm_config(server.server_port)) as port:
                for sample in samples:
                    requests.clear()
                    upstream.clear()
                    windows.clear()
                    code, _, raw = send(port, CHAT, dict(model="draft", stream=True,
                        messages=[dict(role="user", content=source["task"])]),
                        {"x-book-run": "a17"})
                    text = "".join(c["delta"].get("content", "")
                         for line in raw.decode().splitlines() if line.startswith("data:")
                         and line[5:].strip() not in ("[DONE]", "")
                         for c in json.loads(line[5:]).get("choices", []))
                    blocked = b"guardrail_blocked" in raw
                    assert not errors and len(requests) == 1 and code == 200
                    assert windows == [sample["answer"]] and "".join(upstream) == sample["answer"]
                    assert blocked == (sample["answer"] == prefix)
                    assert text == ("" if blocked else sample["answer"])
                    results.append(dict(name=sample["sample"], http=code, request=requests[0],
                        parts=upstream.copy(), windows=windows.copy(), blocked=blocked,
                        delivered=text, bytes=len(text.encode())))
        finally:
            server.shutdown()
            thread.join()
    return results
# endregion stream


# region mcp
def run_tool(root, approved):
    receipts = root / "local-events"
    receipts.write_text("")
    config = mcp_config(receipts)
    rule = 'mcp.tool.name == "send_mail"' if approved else 'mcp.tool.name == "save_draft"'
    config["policies"]["mcpAuthorization"]["rules"] = [rule]
    headers = {"Accept": "application/json, text/event-stream"}
    with gateway(root, mcp=config) as port:
        def call(method, params, num=None):
            payload = dict(jsonrpc="2.0", method=method, params=params)
            if num:
                payload["id"] = num
            code, h, raw = send(port, "/mcp", payload, headers)
            if "mcp-session-id" in h:
                headers["Mcp-Session-Id"] = h["mcp-session-id"]
            if not num:
                assert code in (200, 202, 204)
                return
            data = raw.decode()
            return code, json.loads(next((s[5:] for s in data.splitlines() if s.startswith("data:")), data))

        _, init = call("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                          clientInfo=dict(name="book", version="1.0")), 1)
        headers["MCP-Protocol-Version"] = init["result"]["protocolVersion"]
        call("notifications/initialized", {})
        payload = dict(name="send_mail", arguments={})
        code, obj = call("tools/call", payload, 2)
        denied = "error" in obj or obj.get("result", {}).get("isError") is True
        lines = receipts.read_text().splitlines()
        assert denied != approved and lines == (["send_mail"] if approved else [])
        return dict(rule=rule, request=payload, http=code, denied=denied, response=obj, receipts=lines)
# endregion mcp


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory)
        print(json.dumps(dict(stream=run_stream(path), tools=[run_tool(path, b) for b in (False, True)]),
                         indent=2, ensure_ascii=False))
