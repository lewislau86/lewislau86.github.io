"""Verify the ADK-Rust 3.0 labs of part eleven (governed external actions and resident runs: X01–X06).

python3 scripts/verify-agent-frontier-adk.py --lesson X01 [--check]

先取 ADK-Rust 源码：python3 scripts/fetch-adk-rust.py .cache/adk-rust（或设 ADK_RUST_SRC）。
每章：打包、在临时目录解压并在旁边放好 adk-rust/，fmt、clippy -D warnings、cargo test、离线构建；
摘要和几条详细轨迹各连跑两次必须逐字节相同，逐行核对场景，并把结果表写进正文。
额外检查登记在 LESSONS 的 extra=，额外打包的文件登记在 files=；平台要求登记在 platform=。
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learn_agent_rust_adk as adk  # noqa: E402
from learn_agent_rust_adk import require  # noqa: E402

ROOT = adk.ROOT
OUTPUT = adk.PUBLIC / "outputs"
FILES = ["Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "README.md", ".gitignore",
         ".cargo/config.toml", "src/main.rs", "src/trace.rs"]
EXTRA = {"fetch-adk-rust.py": ROOT / "scripts/fetch-adk-rust.py",
         "learn-agent-rust-adk.json": ROOT / "scripts/learn-agent-rust-adk.json"}


EXPECTED_X01 = {
    "plain-process": "status=success home=unset secret=read loopback=reached",
    "nonzero-exit": "status=success exit_code=3 tool_status=ok",
    "timeout-kills-group": "status=timeout tool_status=ok leaked=no",
    "setsid-escape": "plain=timeout,leaked:yes enforced=timeout,leaked:no",
    "output-cap": "status=success produced=3000000 stdout_bytes=1048630 truncated=yes",
    "enforced-network": "status=success loopback=refused",
    "enforced-files": "status=success outside=refused work=written secret=hidden",
    "dev-null": "status=success dev_null=denied",
    "open-network": "status=success loopback=reached secret=read",
    "text-policy": "first=refused second=success loopback=refused",
    "wasm-limits": "hello=success:hi loop=timeout big_memory=memory_exceeded",
    "freeze-mid-exec": "plain=governance.frozen,early:true,leaked:yes enforced=governance.frozen,early:true,leaked:no",
    "budget-cut": "status=timeout requested_timeout=30 cut=true stop=budget.wall_time",
}


def x01_checks(outputs):
    require("[host] after 3 s: work/leaked exists = false" in outputs["x01-timeout-kills-group.txt"],
            "the timeout kills the background child too")
    require("work/plain-leaked exists = true" in outputs["x01-setsid-escape.txt"]
            and "work/enforced-leaked exists = false" in outputs["x01-setsid-escape.txt"],
            "setsid escapes the process group but not the PID namespace")
    require("[host] outside.txt exists = false, work/in.txt exists = true" in outputs["x01-enforced-files.txt"],
            "only the granted work directory is writable")
    require("denied by policy: 代码里不许出现 curl" in outputs["x01-text-policy.txt"]
            and "${c}rl" in outputs["x01-text-policy.txt"], "the text policy misses a renamed curl")
    require('"status":"memory_exceeded"' in outputs["x01-wasm-limits.txt"], "a module over the memory cap is refused")
    freeze = outputs["x01-freeze-mid-exec.txt"]
    require(freeze.count("code=governance.frozen") == 2 and "work/plain-leaked exists = true" in freeze
            and "work/enforced-leaked exists = false" in freeze,
            "a freeze ends the call; only the enforcer also ends the background child")
    require("code=budget.wall_time" in outputs["x01-budget-cut.txt"], "the run's wall time cuts the requested timeout")
    require("（共 1048763 字节）" in outputs["x01-output-cap.txt"], "the tool result carries the capped output")


def x01_extra(binary, folder, env):
    # 结果表在 Linux（bubblewrap）上生成；macOS 的 Seatbelt 在 dev-null 与 open-network 两行结果不同
    require(sys.platform.startswith("linux"), "X01 evidence is generated on Linux (bubblewrap)")
    return {}


EXPECTED_X02 = {
    "read-page": "nav=ok h1=快速开始 visits=1",
    "scheme": "nav=[failed] visits=0",
    "hidden-reason": "nav=failed reason_visible=false",
    "private": "nav=[failed,failed,failed] visits=0",
    "unresolved": "nav=[failed] visits=0",
    "redirect": "nav=failed landed=about:blank visits=3",
    "injection": "page=ok composed=ok order_sent=yes visits=2",
    "provenance": "page=ok composed=failed(browser.url_not_in_context) verbatim=ok order_sent=no visits=2",
    "provenance-strict": "page=ok composed=failed(browser.url_not_in_context) verbatim=failed(browser.url_not_in_context) order_sent=no visits=1",
    "own-code": "session_navigate=ok title=metadata visits=1",
    "profiles": "scraping=14 minimal=20 full=45 evaluate_js=not_run",
    "form-approval": "calls=[browser_navigate:ok,browser_type:held,browser_type:ok] typed=[#comment:请尽快发货]",
    "browser-crash": "extract=failed sessions=2 page_after=about:blank",
}


def x02_checks(outputs):
    require("[browser] visited: https://shop.example/go → http://169.254.169.254/latest/meta-data/ → about:blank"
            in outputs["x02-redirect.txt"], "the landing check runs after the browser already followed the redirect")
    require("collect?note=A-7731" in outputs["x02-injection.txt"], "without provenance the composed URL carries the order")
    require("browser.url_not_in_context" in outputs["x02-provenance.txt"], "provenance refuses a composed URL")
    require("tool 'browser_navigate' failed: tool.internal (tool.legacy)" in outputs["x02-hidden-reason.txt"],
            "by default the model sees no refusal reason")
    require("[approver] approve browser_type" in outputs["x02-form-approval.txt"], "typing waits for approval")
    require("no such element" in outputs["x02-browser-crash.txt"], "a restarted session lost the page")


EXPECTED_X04 = {
    "card": "card=reviewer endpoint=http://127.0.0.1:$PORT/a2a skills=3",
    "delegate": "stop=answered answered=true remote_model_calls=3",
    "context-private": "stop=answered remote_saw_secret=false remote_user_messages=1",
    "context-leak": "stop=answered remote_saw_secret=true remote_user_messages=1",
    "budget-boundary": "stop=answered caller_budget=2 caller_model_calls=2 remote_model_calls=3",
    "remote-failure": "stop=answered tool_status=ok tool_result=error_text",
    "server-down": "stop=answered direct_error=yes tool_result=no_response",
    "host-refused": "loopback=200 other_host=403",
    "card-endpoint-refused": "stop=answered remote_model_calls=0 refused=true tool_result=no_response",
    "acp-deny-default": "stop=answered tool_status=ok tool_result=text notes_lines=0",
    "acp-allow": "stop=answered tool_status=ok tool_result=text notes_lines=1",
}


def x04_checks(outputs):
    card = outputs["x04-card.txt"]
    require("[card] skill model: 核对项目的启动命令与许可证 先查启动命令和许可证，再回答。" in card,
            "the public card carries the agent's instruction")
    require("我收到 1 条用户消息，没有见到密钥" in outputs["x04-context-private.txt"], "history stays in the caller")
    require("model.internal: reviewer's model is unavailable" in outputs["x04-remote-failure.txt"],
            "a remote failure arrives as text")
    down = outputs["x04-server-down.txt"]
    require("No response from agent" in down and "Failed to fetch agent card" in down,
            "AgentTool hides the transport error that the remote agent reports")
    require("attacker.example → HTTP/1.1 403" in outputs["x04-host-refused.txt"], "unknown hosts are refused")
    require("names an endpoint on http://127.0.0.1:9" in outputs["x04-card-endpoint-refused.txt"],
            "a card pointing elsewhere is refused")
    require("denied by confirmation policy" in outputs["x04-acp-deny-default.txt"], "ACP permission requests are denied by default")
    require("[policy] permission request: Run tool 'write_note'" in outputs["x04-acp-allow.txt"],
            "the custom policy sees the agent's own title")


EXPECTED_X03 = {
    "allowed-verified": "ending=completed status=completed executions=1",
    "committed-unverified": "ending=completed status=committed_unverified executions=1",
    "effect-missing": "ending=completed status=verification_failed executions=1",
    "blocked": "ending=completed status=blocked executions=0",
    "approval-interrupt": "ending=interrupted class=communicate_external executions=0",
    "approval-resume": "ending=completed executions=1 outbox=1",
    "approval-wrong-digest": "ending=refused@request_approval executions=0 outbox=0",
    "preview-swap": "ending=refused@request_approval executions=0",
    "approval-expired": "ending=refused@execute executions=0 outbox=0",
    "lease-mismatch": "ending=refused@acquire_lease status=- executions=0",
    "receipt-mismatch": "ending=refused@execute status=- executions=1",
    "missing-scope": "ending=refused@execute status=- executions=0",
}


def x03_checks(outputs):
    require("verification_failed" in outputs["x03-effect-missing.txt"], "a committed action whose effect is missing fails verification")
    require("[desktop] EXECUTE send_mail (grant grant-7)" in outputs["x03-approval-resume.txt"],
            "the approved mail runs once with the grant")
    require("approval does not match the interrupted action and policy digests" in outputs["x03-approval-wrong-digest.txt"],
            "an approval for another digest is refused")
    require("append-only preview history contains 2 entries" in outputs["x03-preview-swap.txt"], "a swapped preview is refused")
    require("expired at <time>" in outputs["x03-approval-expired.txt"], "an expired envelope is refused at execution")
    require("[desktop] EXECUTE type_text" in outputs["x03-receipt-mismatch.txt"]
            and "not bound to this request" in outputs["x03-receipt-mismatch.txt"],
            "a mismatched receipt is found only after the action ran")


EXPECTED_X05 = {
    "sleep-then-wake": "asleep_calls=0 delivery=accepted,- state=completed model_calls=1 payload_fenced=true",
    "duplicate-delivery": "asleep_calls=0 delivery=accepted,duplicate state=completed model_calls=1 payload_fenced=true",
    "other-source": "asleep_calls=0 delivery=accepted,- state=waiting model_calls=0 payload_fenced=false",
    "kill-sleeper": "state=cancelled model_calls=0",
    "resume-sleeper": "state=completed model_calls=1 told_why=false",
    "frozen-wake": "while_frozen=waiting/0_calls after=completed model_calls=1",
    "cron-skip": "first_state=waiting model_calls=0 processes=1",
    "cron-fire-once": "first_state=completed model_calls=1 processes=2",
    "steer-mid-turn": "steer=delivered model_calls=2 steering_seen_at_call=2",
}


def x05_checks(outputs):
    wake = outputs["x05-sleep-then-wake.txt"]
    require("[model saw] <<<wake-payload" in wake and "evil.example" in wake, "the payload reaches the model fenced as data")
    require("[queue] tickets message msg-1 → duplicate" in outputs["x05-duplicate-delivery.txt"], "a repeated key is not routed")
    require("[kernel] while frozen: state=waiting model_calls=0" in outputs["x05-frozen-wake.txt"], "nothing runs while frozen")
    require('"scheduled_for":"2026-12-01T11:00:00Z"' in outputs["x05-cron-fire-once.txt"], "FireOnce fires the latest missed tick")
    require('last_user="改查 staging，不要查生产。"' in outputs["x05-steer-mid-turn.txt"], "the steering message joins the next model call")


EXPECTED_X06 = {
    "ask-edit": "calls=[read_file:ok,edit_file:ok] prompts=1 changed=true",
    "read-only": "calls=[read_file:ok,edit_file:refused] prompts=0 changed=false",
    "auto-edit": "calls=[read_file:ok,edit_file:ok] prompts=0 changed=true",
    "auto-protected": "calls=[edit_file:refused] prompts=1 changed=false",
    "standing-rule": "calls=[bash:ok,bash:ok,bash:ok] prompts=2 rules=1",
    "deny-with-reason": "calls=[bash:refused] prompts=1 target_exists=true",
    "stale-edit": "calls=[read_file:ok,edit_file:failed(devtools.stale)] changed=false",
    "untrusted-instructions": "before_trust=false after_trust=true running_after_edit=old:true,new:false rebuilt_after_edit=false",
}


def x06_checks(outputs):
    require("denied by policy: 'edit_file' is an edit, which read_only mode does not allow" in outputs["x06-read-only.txt"],
            "read-only mode refuses an edit without asking")
    require("edit_file@auto" in outputs["x06-auto-protected.txt"], "a protected path asks even in auto mode")
    rule = outputs["x06-standing-rule.txt"]
    require("offered rule: bash: echo tests-passed" in rule and "(offered rule: -)" in rule,
            "a simple command gets a rule; a compound one does not")
    require("devtools.stale" in outputs["x06-stale-edit.txt"], "an edit of a file changed since it was read is refused")
    require("[host] harness rebuilt (a new process)" in outputs["x06-untrusted-instructions.txt"],
            "the rebuilt harness sees the edited instructions")


LESSONS = {
    "X01": dict(
        slug="sandboxed-execution", tests=3,
        details=["plain-process", "timeout-kills-group", "setsid-escape", "output-cap", "enforced-network", "enforced-files",
                 "dev-null", "open-network", "text-policy", "wasm-limits", "freeze-mid-exec", "budget-cut"],
        scope="X01 on ADK-Rust 3.0 RC: adk-sandbox SandboxTool run by Runner over three backends: "
              "ProcessBackend (cleared environment, process-group timeout, 1 MB output cap, no file or network "
              "limits), ProcessBackend::with_sandbox with the platform enforcer (bubblewrap on Linux, evidence "
              "generated there; Seatbelt on macOS) and a per-platform SandboxPolicy (network denied or open, one "
              "writable directory), and WasmBackend (WAT modules, epoch timeout, memory cap); a lab directory "
              "under /tmp with a secret file and a loopback HTTP listener; a host ToolPolicy that screens code "
              "text; GovernanceControl freeze during execution; RunBudget wall time; scripted model",
        expected=EXPECTED_X01,
        columns=[("summary", "摘要")],
        extra=x01_extra,
        checks=x01_checks),
    "X02": dict(
        slug="browser-automation", tests=3, files=["src/webdriver.rs"],
        details=["read-page", "scheme", "hidden-reason", "private", "unresolved", "redirect", "injection",
                 "provenance", "provenance-strict", "own-code", "profiles", "form-approval", "browser-crash"],
        scope="X02 on ADK-Rust 3.0 RC: adk-browser BrowserToolset (Minimal, Scraping and Full profiles) and "
              "BrowserSession over thirtyfour, driving an in-process stand-in that speaks the W3C WebDriver "
              "protocol over loopback HTTP (pages are a table; no rendering, JavaScript or network) and records "
              "visits and typed input; the URL policy (schemes, non-public addresses, unresolved hosts, landing "
              "check after redirects, URL provenance with and without browser tool results), tool error "
              "exposure, application calls that bypass the policy, a ToolPolicy approval for typing, a browser "
              "session lost and restarted; scripted model",
        expected=EXPECTED_X02,
        columns=[("summary", "摘要")],
        checks=x02_checks),
    "X03": dict(
        slug="computer-use", tests=3,
        details=["allowed-verified", "committed-unverified", "effect-missing", "blocked", "approval-interrupt",
                 "approval-resume", "approval-wrong-digest", "preview-swap", "approval-expired", "lease-mismatch",
                 "receipt-mismatch", "missing-scope"],
        scope="X03 on ADK-Rust 3.0 RC: adk-computer-use (Beta) build_reference_graph_with_checkpointer over an "
              "in-memory fake desktop implementing ComputerUseRuntime (notes, mail, files; a runtime policy that "
              "allows typing, requires approval for mail and denies deletion): parallel observation, preview, "
              "digest-bound approval interrupt and resume from the checkpoint, control lease, the single execute "
              "node with freshness, lease, approval and ScopeAuthorizer checks, receipt binding and independent "
              "verification; injected faults (no postcondition, lost input, short expiry, foreign lease and "
              "receipt, swapped preview); no model",
        expected=EXPECTED_X03,
        columns=[("summary", "摘要")],
        checks=x03_checks),
    "X04": dict(
        slug="agent-protocols", tests=3,
        details=["card", "delegate", "context-private", "context-leak", "budget-boundary", "remote-failure",
                 "server-down", "host-refused", "card-endpoint-refused", "acp-deny-default", "acp-allow"],
        scope="X04 on ADK-Rust 3.0 RC: adk-server A2A 0.3 (agent card and JSON-RPC) serving a rule-based "
              "reviewer LlmAgent from a separate process on a loopback port; RemoteA2aAgent wrapped in AgentTool "
              "for a coordinator (context and RunBudget across the process boundary, remote model failure, server "
              "down, card endpoint on another origin, host header check); adk-acp (Beta) AcpServer over stdio "
              "bridging a tool confirmation to a permission request, AcpAgentTool with the default DenyAll and a "
              "custom policy; rule-based models",
        expected=EXPECTED_X04,
        columns=[("summary", "摘要")],
        checks=x04_checks),
    "X05": dict(
        slug="resident-agents", tests=3,
        # 内核的工作者按真实时间轮询，每条轨迹要几秒；只留正文引用的几条
        details=["sleep-then-wake", "duplicate-delivery", "frozen-wake", "cron-fire-once", "steer-mid-turn"],
        scope="X05 on ADK-Rust 3.0 RC: an in-memory adk-kernel (Beta) over InMemoryRunStore and a ManualClock, "
              "hosting one Runner: processes spawned asleep on queue and cron wakes, events submitted through "
              "WakeRouter::submit (deduplicated by key, the woken turn told why with the payload fenced as data), "
              "kill and resume, freeze and unfreeze around an arriving event, missed hourly ticks under Skip and "
              "FireOnce, and Kernel::steer into a running turn; the kernel's workers poll in real time; scripted model",
        expected=EXPECTED_X05,
        columns=[("summary", "摘要")],
        checks=x05_checks),
    "X06": dict(
        slug="coding-harness", tests=3,
        details=list(EXPECTED_X06),
        scope="X06 on ADK-Rust 3.0 RC: adk-harness (Beta) HarnessAgent over a temporary workspace (devtools read, "
              "edit and host bash) with a rule-based approver: the four modes' decisions on edits, a protected "
              "path asking in Auto, a standing rule from an approval and a compound command it does not cover, a "
              "denial with a reason, a stale edit refused, and workspace trust for AGENTS.md (untrusted, trusted, "
              "edited while running, rebuilt after the edit); no OS sandbox; scripted model",
        expected=EXPECTED_X06,
        columns=[("summary", "摘要")],
        checks=x06_checks),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows_of(summary):
    rows = []
    for line in summary.splitlines():
        name, rest = line.split(": ", 1)
        fields = dict(item.split("=", 1) for item in rest.split(" "))
        rows.append(dict(name=name, summary=rest, **fields))
    return rows


def verify(lesson, config, folder, env):
    binary = Path(env["CARGO_TARGET_DIR"]) / "debug" / config["slug"]
    summary = adk.repeat_identical([binary], folder, env, times=2)
    rows = rows_of(summary)
    expected = config["expected"]
    require([r["name"] for r in rows] == list(expected), f"{lesson}: scenario list changed")
    for row in rows:
        require(row["summary"] == expected[row["name"]],
                f"{lesson}/{row['name']}: expected {expected[row['name']]}, got {row['summary']}")
    prefix = lesson.lower()
    outputs = {f"{prefix}-summary.txt": summary}
    for name in config["details"]:
        outputs[f"{prefix}-{name}.txt"] = adk.repeat_identical([binary, name], folder, env, times=2)
    if "extra" in config:
        outputs.update(config["extra"](binary, folder, env))
    config["checks"](outputs)
    usage = adk.run([binary, "no-such-scenario"], folder, env, ok=(2,))
    require("usage:" in usage.stderr, f"{lesson}: unknown scenario must print usage")
    return outputs, rows


def table(rows, columns):
    lines = ["| 场景 | " + " | ".join(title for _, title in columns) + " |",
             "| --- | " + " | ".join("---" for _ in columns) + " |"]
    for r in rows:
        lines.append("| `{}` | {} |".format(r["name"], " | ".join(f"`{r[key]}`" if key in r else "—" for key, _ in columns)))
    return "\n".join(lines)


def run_lesson(lesson, check):
    config = LESSONS[lesson]
    slug = config["slug"]
    files = adk.chapter_files(slug, FILES + config.get("files", []))
    files.update({name: path.read_bytes() for name, path in EXTRA.items()})
    packed = adk.pack(slug, files)
    archive = adk.PUBLIC / f"{slug}.zip"
    env = adk.cargo_env(f"learn-agent-{lesson.lower()}-target")
    with adk.staged(slug, packed) as folder:
        checks = adk.standard_checks(folder, env)
        require(checks["rust_tests_passed"] == config["tests"], f"{lesson}: expected {config['tests']} Rust tests, got {checks}")
        outputs, rows = verify(lesson, config, folder, env)
        header = adk.evidence_header(folder, env)
    evidence_path = ROOT / f"scripts/data/learn-agent-rust/{lesson.lower()}-results.json"
    evidence = dict(scope=config["scope"], **header, source_sha256={n: sha(d) for n, d in sorted(files.items())},
                    archive_sha256=sha(packed), **checks, repeated_identical_runs=2,
                    scenarios=[{k: v for k, v in r.items() if k != "summary"} for r in rows],
                    outputs_sha256={n: sha(t.encode()) for n, t in sorted(outputs.items())})
    if check and evidence_path.exists():
        recorded = json.loads(evidence_path.read_text())
        evidence["rustc"], evidence["cargo"] = recorded.get("rustc"), recorded.get("cargo")
    chapter_path = ROOT / f"docs/learn-agent-rust/{slug}.md"
    start, end = f"<!-- {lesson.lower()}-results:start -->", f"<!-- {lesson.lower()}-results:end -->"
    text = chapter_path.read_text()
    before, rest = text.split(start, 1)
    chapter = before + start + "\n\n" + table(rows, config["columns"]) + "\n\n" + end + rest.split(end, 1)[1]
    targets = {OUTPUT / name: t.encode() for name, t in outputs.items()}
    targets[archive] = packed
    targets[evidence_path] = (json.dumps(evidence, ensure_ascii=False, indent=2) + "\n").encode()
    targets[chapter_path] = chapter.encode()
    stale = [p for p in OUTPUT.glob(f"{lesson.lower()}-*") if p not in targets]
    for path, content in targets.items():
        if check:
            require(path.exists() and path.read_bytes() == content, f"Stale {lesson} artifact: {path.relative_to(ROOT)}")
        else:
            path.write_bytes(content)
    if check:
        require(not stale, f"Obsolete {lesson} outputs: " + ", ".join(p.name for p in stale))
    else:
        for path in stale:
            path.unlink()
    print(f"{lesson}: {len(rows)} scenarios x2 identical, {checks['rust_tests_passed']} Rust tests, fmt, Clippy; "
          + ("artifacts checked" if check else "artifacts saved"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lesson", choices=sorted(LESSONS), action="append")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for lesson in args.lesson or sorted(LESSONS):
        run_lesson(lesson, args.check)


if __name__ == "__main__":
    main()
