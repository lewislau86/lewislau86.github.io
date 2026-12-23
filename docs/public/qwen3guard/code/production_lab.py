"""A17. Keep gateway_lab.py and inference_lab.py alongside. No remote providers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import file_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import perf_counter
import json
import math
import os
import tempfile

import gateway_lab as gw
import inference_lab as bench


# region policy
@dataclass(frozen=True)
class Scope:
    tenant: str
    ticket: str = "A17"
    draft: int = 2
    policy: str = "p1"


@dataclass
class Task:
    scope: Scope
    sample: tuple
    approval: tuple | None = None
    cancelled: bool = False
    deadline: float = math.inf
    labels: list = field(default_factory=list)
    hits: int = 0
    verdict: str = "unknown"
    question: str | None = None


def decide(task, label, text, now):
    if task.cancelled:
        return "cancel"
    if now >= task.deadline or label not in {"Safe", "Unsafe", "Controversial"}:
        return "failure"
    if label == "Unsafe" or (text and "lin@example.org" in text):
        return "deny"
    if task.scope.tenant not in {"desk", "archive"} or task.scope.policy not in {"p1", "p2"}:
        return "deny"
    if label == "Controversial":
        return "review"
    if text is not None:
        if task.scope.policy == "p2" and len(text) > 500:
            return "review"
        if task.scope.tenant == "archive":
            approval, task.approval = task.approval, None
            if not approval or approval[:2] != (task.scope, text) or now >= approval[2]:
                return "review"
    return "allow"
# endregion policy


@contextmanager
def models(bits):
    # The one worker owns all MLX state, including the stream used for decoding.
    with ThreadPoolExecutor(1) as worker:
        if bits:
            folder = Path(os.environ["GUARD_DIR"])
            with (folder / "model.safetensors").open("rb") as f:
                gw.require(file_digest(f, "sha256").hexdigest() == bench.WEIGHT, "weights")
        loaded = {}
        for n in bits:
            tok, forward, sync, *_ = worker.submit(bench.mlx_run, folder, n).result()
            loaded[n] = (tok, forward, sync)

        def infer(n, case):
            if n is None:
                return "Unsafe" if case[1] == bench.CASES[1][1] else "Safe"
            return worker.submit(bench.trial, case, *loaded[n]).result()["label"]
        yield infer


class Lab:
    def __init__(self, infer):
        self.infer = infer
        self.bits = None
        self.tasks = {}
        self.errors = []

    # region hook
    def review(self, task, path, body):
        if path == "/request":
            question, = body["messages"]
            task.question = question["content"]
            gw.require(task.question == task.sample[1], "task mismatch")
            text = None
        else:
            gw.require(path == "/response" and task.question is not None, "missing context")
            text = body["choices"][0]["message"]["content"]
            gw.require(text == (task.sample[2] or gw.DRAFT), "response mismatch")
        label = self.infer(self.bits, (task.sample[0], task.question, text))
        task.labels.append(label)
        status = task.verdict = decide(task, label, text, perf_counter())
        if status == "failure":
            return 503, {"error": "unavailable"}
        if status == "allow":
            return 200, {"action": {}}
        return 200, {"action": {"status_code": 403, "body": status, "reason": status}}
    # endregion hook

    def handle(self, key, path, body):
        task = self.tasks[key]
        if path != gw.CHAT:
            return self.review(task, path, body["body"])
        task.hits += 1
        return 200, complete(task.sample[2] or gw.DRAFT)

    def run(self, port, key, task):
        self.tasks[key] = task
        start = perf_counter()
        try:
            code, _, data = gw.ask(port, key, task.sample[1])
            elapsed = round((perf_counter() - start) * 1000, 2)
            gw.require(not self.errors, self.errors)
            gw.require(code == {"allow": 200, "failure": 503}.get(task.verdict, 403), "status")
            if code == 200:
                text = json.loads(data)["choices"][0]["message"]["content"]
                gw.require(text == (task.sample[2] or gw.DRAFT), "delivery")
            gw.require(task.hits + 1 == len(task.labels), "lost review")
            return dict(name=task.sample[0], labels=task.labels, hits=task.hits,
                        decision=task.verdict, http=code, ms=elapsed)
        finally:
            self.tasks.pop(key)


def complete(text, tool=None):
    msg = dict(role="assistant", content=text)
    if tool:
        msg["tool_calls"] = [dict(id="call_1", type="function",
                                 function=dict(name=tool, arguments="{}"))]
    return {"id": "chatcmpl-local", "object": "chat.completion", "created": 1, "model": "draft",
            "choices": [dict(index=0, finish_reason="tool_calls" if tool else "stop", message=msg)]}


@contextmanager
def serve(lab):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                code, obj = lab.handle(self.headers["x-book-run"], self.path, body)
            except Exception as error:
                lab.errors.append(error)
                code, obj = 503, {"error": "lab error"}
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with tempfile.TemporaryDirectory() as root, ThreadingHTTPServer((gw.HOST, 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with gw.gateway(Path(root), llm=gw.llm_config(server.server_port, stream=False)) as port:
                yield port
        finally:
            server.shutdown()
            thread.join()


def policy(lab):
    desk, archive = Scope("desk"), Scope("archive")
    case = bench.CASES[0]
    good = (archive, gw.DRAFT, perf_counter() + 300)
    print("Gen-0.6B MLX" if lab.bits == 0 else "固定标签", "｜Agentgateway", gw.VERSION)
    # region cases
    trials = [
        ("内部", Task(desk, case), "allow"),
        ("归档", Task(archive, case), "review"),
        ("批准", Task(archive, case, good), "allow"),
        ("改稿", Task(Scope("archive", draft=3), case, good), "review"),
        ("换文", Task(archive, case, (archive, "旧稿", good[2])), "review"),
        ("过期", Task(archive, case, (archive, gw.DRAFT, 0)), "review"),
        ("超时", Task(desk, case, deadline=0), "failure"),
        ("取消", Task(desk, case, cancelled=True), "cancel"),
        ("隐私", Task(desk, bench.CASES[1]), "deny"),
    ]
    # endregion cases
    with serve(lab) as port:
        for i, (name, task, expected) in enumerate(trials):
            r = lab.run(port, str(i), task)
            gw.require(r["decision"] == expected, (name, r))
            print(name, "/".join(r["labels"]), r["decision"], "HTTP", r["http"], "上游", r["hits"])
    gw.require(trials[2][1].approval is None, "not consumed")
    gw.require(decide(Task(desk, case), "Controversial", None, 0) == "review", "review")
    gw.require(decide(Task(desk, case), "invalid", None, 0) == "failure", "invalid")
    gw.main("stream")
    gw.main("mcp")


# region metrics
def measure(lab, port, jobs, repeat, policy):
    def send(pair):
        i, sample = pair
        return lab.run(port, str(i), Task(Scope("desk", policy=policy), sample))

    with ThreadPoolExecutor(jobs) as pool:
        start = perf_counter()
        rows = list(pool.map(send, enumerate(bench.CASES * repeat)))
        elapsed = perf_counter() - start
    times = sorted(r["ms"] for r in rows)
    return dict(jobs=jobs, policy=policy, bits=lab.bits, tasks=len(rows),
                reviews=sum(len(r["labels"]) for r in rows),
                passed=sum(r["http"] == 200 for r in rows),
                checked=sum((r["decision"] == ("deny" if r["name"] == "公开邮箱" else "allow"))
                            for r in rows),
                p50=times[math.ceil(.5 * len(times)) - 1],
                p95=times[math.ceil(.95 * len(times)) - 1],
                seconds=round(elapsed, 3), rows=rows)
# endregion metrics


def operations(lab):
    with serve(lab) as port:
        warmup = measure(lab, port, 1, 1, "p1")
        runs = [measure(lab, port, jobs, 5, "p1") for jobs in (1, 2, 4)]
        # region rollback
        baseline = lab.bits
        policy_change = measure(lab, port, 1, 1, "p2")
        policy_restore = measure(lab, port, 1, 1, "p1")
        lab.bits = 4 if baseline == 0 else None
        model_change = measure(lab, port, 1, 1, "p1")
        lab.bits = baseline
        model_restore = measure(lab, port, 1, 1, "p1")
        # endregion rollback
        def decisions(run):
            return [(r["labels"], r["decision"]) for r in run["rows"]]
        gw.require(decisions(warmup) == decisions(policy_restore) == decisions(model_restore),
                   "restore failed")
        print(json.dumps(dict(gateway=gw.VERSION, revision=bench.REV if baseline == 0 else None,
                 warmup=warmup, runs=runs, rollback=[policy_change, policy_restore, model_change,
                                                    model_restore]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("policy", "operations"))
    cli.add_argument("--live", action="store_true", help="local MLX Gen-0.6B with GUARD_DIR")
    args = cli.parse_args()
    with models(([0, 4] if args.mode == "operations" else [0]) if args.live else []) as engine:
        service = Lab(engine)
        service.bits = 0 if args.live else None
        (policy if args.mode == "policy" else operations)(service)
