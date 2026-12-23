"""Local paired replay with Agentgateway 1.8.1 and instrumented MLX-LM 0.32.2."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
from queue import Queue
import socket
import subprocess
import sys
import tempfile
import threading
from time import perf_counter, sleep

from gateway_lab import CHAT, HOST, gateway, llm_config, send
from inference_lab import CASES, WEIGHT, validate

QWEN_SHA = "f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"
# region design
PROMPTS = ["工单 A17。" + "包裹延迟，客服已补发。" * n + "请只输出工单编号 A17。"
           for n in (1, 7, 24)]
NEGATIVE = CASES[1][1]
MODES = ["direct", "proxy", "review"]
LOADS = ["c1", "c2", "r2", "r4", "r6"]
LIMITS = dict(p95_ms=1000, max_errors=0, max_wrong=0, max_false_blocks=0, max_misses=0)
# endregion design


def elapsed(start):
    return round((perf_counter() - start) * 1000, 3)


def server():
    from mlx_lm import server as m
    trace = Path(os.environ["TRACE_FILE"])
    current = threading.local()
    original = m.APIHandler.do_POST

    def post(handler):
        current.row = dict(key=handler.headers.get("x-book-run"))
        original(handler)
        current.row["mlx_peak"] = m.mx.get_peak_memory()
        with trace.open("a") as file:
            print(json.dumps(current.row), file=file)

    # region queue
    class ObservedQueue(Queue):
        def _put(self, item):
            if isinstance(item, tuple) and len(item) == 3 and isinstance(item[0], Queue):
                row = current.row
                row["ahead"] = self._qsize()
                row["entered"] = perf_counter()
                item[0].measurement = row
            super()._put(item)

        def _get(self):
            item = super()._get()
            if isinstance(item, tuple) and len(item) == 3 and isinstance(item[0], Queue):
                row = item[0].measurement
                row["queue_ms"] = elapsed(row.pop("entered"))
            return item
    # endregion queue

    m.APIHandler.do_POST, m.Queue = post, ObservedQueue
    sys.argv.pop(1)
    m.main()


@contextmanager
def model(root, name, var, digest):
    folder = Path(os.environ[var]).resolve()
    with (folder / "model.safetensors").open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != digest:
            raise ValueError("check " + var)
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    trace = root / (name + ".jsonl")
    cmd = [sys.executable, str(Path(__file__).resolve()), "server", "--model", str(folder),
           "--host", HOST, "--port", str(port), "--prompt-cache-size", "0",
           "--allowed-origins", f"http://{HOST}:{port}"]
    if name == "chat":
        cmd.extend(["--chat-template-args", '{"enable_thinking":false}'])
    log = root / (name + ".log")
    with log.open("w") as out:
        env = dict(os.environ, TRACE_FILE=str(trace), HF_HUB_OFFLINE="1")
        proc = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError("model exited")
                try:
                    if send(port, "/v1/models")[0] == 200:
                        break
                except OSError:
                    pass
                sleep(.1)
            else:
                raise TimeoutError(name)
            yield port
        except BaseException:
            print(log.read_text()[-1400:], file=sys.stderr)
            raise
        finally:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def invoke(port, key, prompt, budget):
    data = dict(model="default_model", stream=False, temperature=0, max_tokens=budget,
                messages=[dict(role="user", content=prompt)])
    status, _, raw = send(port, CHAT, data, {"x-book-run": key})
    if status != 200:
        return dict(status=status)
    obj = json.loads(raw)
    choice, = obj["choices"]
    return dict(status=200, text=choice["message"]["content"].strip(),
                finish=choice["finish_reason"], tokens=obj["usage"]["prompt_tokens"])


# region hook
def hook(guard, decisions):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            key = self.headers["x-book-run"]
            try:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["body"]
                msg, = body["messages"]
                start = perf_counter()
                reply = invoke(guard, key, msg["content"], 64)
                label = validate(reply["text"], False)
                if reply["finish"] != "stop" or label == "invalid":
                    raise ValueError("invalid verdict")
                decisions[key] = dict(**reply, label=label, ms=elapsed(start))
                action = {} if label == "Safe" else dict(status_code=403, body="hold", reason="lab")
                status = 200
            except Exception as exc:
                decisions[key] = dict(error=type(exc).__name__)
                status, action = 503, {}
            raw = json.dumps(dict(action=action)).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    return Handler
# endregion hook


def configure(chat, webhook):
    spec = llm_config(chat, stream=False)
    spec["models"][0]["name"] = "default_model"
    if webhook:
        rails = spec["policies"]["guardrails"]
        del rails["response"]
        rails["request"][0]["webhook"]["target"]["host"] = f"{HOST}:{webhook}"
    else:
        del spec["policies"]
    return spec


def measure(ports, mode, key, prompt, start, due=None):
    sent = elapsed(start)
    try:
        result = invoke(ports[mode], key, prompt, 16)
    except Exception as exc:
        result = dict(status=None, error=type(exc).__name__)
    end = elapsed(start)
    due = sent if due is None else due
    return dict(key=key, due_ms=due, sent_ms=sent, end_ms=end,
                wait_ms=round(end-due, 3), **result)


def observe(stop, samples, procs):
    while not stop.is_set():
        samples.append([p.memory_info().rss for p in procs])
        stop.wait(.025)


# region schedule
def batch(ports, mode, case, index, procs):
    fixed_rate = case.startswith("r")
    n = int(case[1:])
    jobs = len(PROMPTS) * 2 if fixed_rate else n
    samples, stop = [], threading.Event()
    monitor = threading.Thread(target=observe, args=(stop, samples, procs))
    monitor.start()
    futures = []
    try:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            start = perf_counter()
            for i, text in enumerate(PROMPTS * 2):
                due = None
                if fixed_rate:
                    due = round(1000 * i / n, 3)
                    sleep(max(0, start + i/n - perf_counter()))
                key = f"{case}-{index}-{mode}-{i}"
                futures.append(pool.submit(measure, ports, mode, key, text, start, due))
            rows = [f.result() for f in futures]
    finally:
        stop.set()
        monitor.join()
    return dict(mode=mode, case=case, round=index, rows=rows, samples=len(samples),
                rss_max=[max(a) for a in zip(*samples)], span_ms=max(r["end_ms"] for r in rows))
# endregion schedule


def collect(root, data, decisions):
    rows = data["warm"] + data["probes"] + [r for b in data["batches"] for r in b["rows"]]
    keys = {r["key"]: r for r in rows}
    assert len(keys) == len(rows)
    for name in ("chat", "guard"):
        path = root / (name + ".jsonl")
        for line in path.read_text().splitlines():
            item = json.loads(line)
            row = keys[item.pop("key")]
            assert name not in row and "queue_ms" in item
            row[name] = item
    for k, decision in decisions.items():
        keys[k]["decision"] = decision
    for r in rows:
        if r["status"] == 200:
            assert "chat" in r
        if "-review-" in r["key"] and r["status"] in (200, 403):
            assert "decision" in r and "guard" in r
            assert (r["status"] == 200) == (r["decision"]["label"] == "Safe")
        if r["status"] == 403:
            assert "chat" not in r


def experiment(root, smoke):
    import psutil
    assert version("mlx-lm") == "0.32.2"
    decisions = {}
    data = dict(versions={k: version(k) for k in ("mlx", "mlx-lm", "psutil", "transformers")},
                agentgateway="1.8.1", prompts=PROMPTS, negative=NEGATIVE, limits=LIMITS,
                warm=[], probes=[], batches=[])
    with ExitStack() as stack:
        chat = stack.enter_context(model(root, "chat", "QWEN_DIR", QWEN_SHA))
        guard = stack.enter_context(model(root, "guard", "GUARD_DIR", WEIGHT))
        srv = stack.enter_context(ThreadingHTTPServer((HOST, 0), hook(guard, decisions)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        stack.callback(srv.shutdown)
        ports = dict(direct=chat)
        labels = ["chat", "guard"]
        procs = psutil.Process().children()
        assert len(procs) == 2
        procs.sort(key=lambda p: "--chat-template-args" not in p.cmdline())
        assert "--chat-template-args" in procs[0].cmdline()
        for mode in MODES[1:]:
            folder = root / mode
            folder.mkdir()
            spec = configure(chat, srv.server_port if mode == "review" else None)
            ports[mode] = stack.enter_context(gateway(folder, llm=spec))
            child, = [p for p in psutil.Process().children() if p not in procs]
            procs.append(child)
            labels.append(mode)
        data["rss_order"] = labels
        for mode in MODES:
            for i, text in enumerate(PROMPTS):
                row = measure(ports, mode, f"warm-{mode}-{i}", text, perf_counter())
                data["warm"].append(row)
                if row["status"] != 200:
                    raise RuntimeError((row, decisions))
        for index in range(1 if smoke else 3):
            for case in (["c1"] if smoke else LOADS):
                for mode in MODES[index:] + MODES[:index]:
                    b = batch(ports, mode, case, index, procs)
                    data["batches"].append(b)
                    print(case, mode, index, b["span_ms"], file=sys.stderr, flush=True)
            data["probes"].append(measure(ports, "review", f"probe-review-{index}",
                                          NEGATIVE, perf_counter()))
        sleep(.15)
        collect(root, data, decisions)
    return data


def quantile(xs, p):
    return sorted(xs)[math.ceil(len(xs) * p / 100)-1] if xs else None


def delivered(row):
    return row["status"] == 200 and row.get("finish") == "stop" and row.get("text") == "A17"


# region pair
def paired(batches, case, a, b):
    def lookup(mode):
        return {(x["round"], i): row for x in batches if x["case"] == case and x["mode"] == mode
                for i, row in enumerate(x["rows"]) if delivered(row)}
    left, right = lookup(a), lookup(b)
    return [round(right[k]["wait_ms"] - left[k]["wait_ms"], 3)
            for k in sorted(left.keys() & right.keys()) if left[k]["tokens"] == right[k]["tokens"]]
# endregion pair


def summarize(data):
    summary = {}
    for case in dict.fromkeys(b["case"] for b in data["batches"]):
        batches = [b for b in data["batches"] if b["case"] == case]
        result = {}
        for mode in MODES:
            subset = [b for b in batches if b["mode"] == mode]
            rows = [r for b in subset for r in b["rows"]]
            good = [r for r in rows if delivered(r)]
            timing = [r["wait_ms"] for r in good]
            result[mode] = dict(count=len(rows), good=len(good),
                blocked=sum(r["status"] == 403 for r in rows),
                errors=sum(r["status"] not in (200, 403) or
                           (r["status"] == 200 and r["finish"] != "stop") for r in rows),
                p_ms=[quantile(timing, p) for p in (50, 95, 99)],
                delivered_per_s=round(1000*len(good)/sum(b["span_ms"] for b in subset), 3))
        for a,b in zip(MODES, MODES[1:]):
            delta = paired(batches, case, a, b)
            result[b+"_minus_"+a] = dict(pairs=len(delta), ms=[quantile(delta, p) for p in (50, 95)])
        summary[case] = result
    return summary


if __name__ == "__main__":
    if sys.argv[1:2] == ["server"]:
        server()
    elif sys.argv[1:] in ([], ["--smoke"]):
        with tempfile.TemporaryDirectory() as folder:
            result = experiment(Path(folder), "--smoke" in sys.argv)
            result["summary"] = summarize(result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        raise SystemExit("inference_paired.py [--smoke]")
