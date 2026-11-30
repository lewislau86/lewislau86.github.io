"""Verify the ADK-Rust 3.0 labs of parts six and seven (long-running work and teams, R11–R18).

python3 scripts/verify-agent-longrun-adk.py --lesson R11 [--check]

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


def r11_checks(outputs):
    transient = outputs["r11-transient.txt"]
    require(transient.count("[helper] result") == 1 and "实际执行：read_file read_file read_file" in transient,
            "three executions of one call reach the model as one result")
    unknown = outputs["r11-timeout-unknown.txt"]
    require("status=outcome_unknown code=tool.timeout" in unknown and "may have taken effect" in unknown,
            "a timed-out non-idempotent write is reported as outcome_unknown")
    breaker = outputs["r11-circuit-breaker.txt"]
    require(breaker.count("temporarily disabled after 2 consecutive failures") == 2,
            "the breaker opens in each run and resets between runs")
    require("[tools] 实际执行：read_file read_file\n" in outputs["r11-budget.txt"], "a retry is not charged as another tool call")
    refusal = outputs["r11-refusal.txt"]
    require(refusal.index('[helper] text    "这个请求我不能处理。"') < refusal.index("[error]")
            and "model.refusal" in refusal, "the refusal text arrives as an event, then the run fails")


def r12_disk(binary, folder, env):
    """Each command is its own process; two of them exit on purpose half way (exit code 9)."""
    import tempfile
    steps = [("init", "scan;report:scan"), ("advance", "--crash"), ("show",), ("work", "--crash"), ("work", "--at", "10"),
             ("work", "--at", "31"), ("advance", "--at", "31"), ("work", "--at", "31"), ("advance", "--at", "31"), ("show",)]
    transcript = []
    with tempfile.TemporaryDirectory() as work:
        for words in steps:
            ok = (9,) if "--crash" in words else (0,)
            result = adk.run([binary, "disk", work, *words], folder, env, ok=ok)
            shown = " ".join(f'"{w}"' if ";" in w else w for w in words)
            transcript.append(f"$ cargo run --locked -- disk DIR {shown}")
            transcript.append((result.stdout + result.stderr).rstrip())
            if "--crash" in words:
                transcript.append(f"(exit code {result.returncode})")
    return {"r12-disk.txt": "\n".join(transcript) + "\n"}


def r12_checks(outputs):
    disk = outputs["r12-disk.txt"]
    first_show = disk.split("disk DIR show")[1]
    require("[board] scan:pending,report:pending\n[runs] scan:queued@0" in first_show,
            "the enqueue survived the crash; the board was not saved")
    require(disk.count("(exit code 9)") == 2, "two processes exit half way")
    require("[work] nothing claimable" in disk and "claimed scan attempt=2 epoch=2" in disk,
            "a crashed claim is recovered only after its lease expires")
    require(disk.rstrip().endswith("[runs] report:completed@1,scan:completed@2"), "both tasks finish across processes")
    crash = outputs["r12-crash-recovery.txt"]
    require("[late] old worker (epoch 1) finishes while epoch 2 runs: run_store.stale_epoch" in crash,
            "the old epoch is fenced while the new claim is still running")
    require("attempts exhausted: the lease of attempt 2 of 2 expired" in outputs["r12-recovery-exhausted.txt"],
            "recoveries count toward max_attempts")
    require("[submit] scan: existing(completed)" in outputs["r12-redo-after-done.txt"], "a finished task is not redone")
    retry = outputs["r12-retry.txt"]
    require("--- work --at 5\n[work] nothing claimable" in retry, "the backoff keeps the run unclaimable until it passes")
    second = outputs["r12-advance-crash.txt"].split("--- advance\n")[1]
    require("[advance] enqueue" not in second, "the second advance syncs from the queue instead of enqueueing again")
    require("[submit] scan: existing(queued)" in outputs["r12-duplicate-submit.txt"], "a repeated submit returns the same run")
    require("[work] nothing claimable" in outputs["r12-same-repo-enqueue.txt"], "the concurrency key holds the second task")


EXPECTED_R12 = {
    "chain": "board=[scan:done,report:done] runs=[report:completed@1,scan:completed@1] outputs=2",
    "advance-crash": "board=[scan:queued] runs=[scan:queued@0] outputs=0",
    "duplicate-submit": "board=[] runs=[scan:queued@0] outputs=0",
    "cycle": "board=[] runs=[] outputs=0",
    "same-repo-enqueue": "board=[scan:queued,lint:queued] runs=[lint:queued@0,scan:running@1] outputs=0",
    "same-repo-reject": "board=[scan:queued,lint:pending] runs=[scan:queued@0] outputs=0",
    "same-repo-interrupt": "board=[scan:cancelled,lint:queued] runs=[lint:queued@0,scan:cancelled@0] outputs=0",
    "retry": "board=[scan:done] runs=[scan:completed@2] outputs=1",
    "attempts-exhausted": "board=[scan:failed] runs=[scan:failed@2] outputs=0",
    "fatal": "board=[scan:failed] runs=[scan:failed@1] outputs=0",
    "cancel-queued": "board=[scan:cancelled] runs=[scan:cancelled@0] outputs=0",
    "crash-recovery": "board=[scan:done] runs=[scan:completed@2] outputs=1 late_finish=run_store.stale_epoch",
    "recovery-exhausted": "board=[scan:failed] runs=[scan:failed@2] outputs=0",
    "redo-after-done": "board=[scan:done] runs=[scan:completed@1] outputs=1",
}


EXPECTED_R13 = {
    "submit-and-poll": "runs=[completed@1:完成] model_calls=2 scans_started=1 scans_finished=1",
    "cancel-queued": "runs=[cancelled@0:-] model_calls=0 scans_started=0 scans_finished=0",
    "cancel-running": "runs=[cancelled@1:-] model_calls=1 scans_started=1 scans_finished=0",
    "late-cancel": "runs=[completed@1:完成] model_calls=2 scans_started=1 scans_finished=1",
    "capacity": "runs=[completed@1:完成,completed@1:完成,completed@1:完成] model_calls=6 scans_started=3 scans_finished=3 peak=2",
    "tool-failure": "runs=[completed@1:扫描失败] model_calls=2 scans_started=0 scans_finished=0",
    "model-retry": "runs=[completed@2:完成] model_calls=3 scans_started=1 scans_finished=1",
    "shutdown": "runs=[completed@1:完成,queued@0:-] model_calls=2 scans_started=1 scans_finished=1",
    "crash-resume": "runs=[completed@2:结果不确定] model_calls=2 scans_started=1 scans_finished=0",
    "unknown-run": "runs=[] model_calls=0 scans_started=0 scans_finished=0",
}


def r13_checks(outputs):
    poll = outputs["r13-submit-and-poll.txt"]
    require(poll.splitlines()[0].endswith("state=queued attempt=0 answer=-"), "submitting returns before the work is done")
    running = outputs["r13-cancel-running.txt"]
    require("[tool] scan api started" in running and "scan api finished" not in running
            and "the run was cancelled while 'scan_repo' was in flight" in running,
            "a cancelled attempt is interrupted at the tool's await and the call is answered outcome_unknown")
    retry = outputs["r13-model-retry.txt"]
    require("attempt ended → state=queued attempt=1" in retry and '[session] [user] text    ""' in retry,
            "a retryable model failure requeues the run and the next attempt continues the session")
    crash = outputs["r13-crash-resume.txt"]
    require("claim before the lease expires: false" in crash
            and "scan_repo status=outcome_unknown" in crash and crash.count("[tool] scan api started") == 1,
            "the recovering worker answers the unfinished call outcome_unknown instead of running it again")
    shutdown = outputs["r13-shutdown.txt"]
    require(shutdown.index("[host] shutdown") < shutdown.index("[tool] scan api finished")
            and "submitted cli while api is running → state=queued" in shutdown and "scan cli" not in shutdown,
            "shutdown lets the running attempt finish and does not claim the queued run")


EXPECTED_R14 = {
    "daily": "fired=[03-02T09:00-05:00,03-03T09:00-05:00] next=03-04T09:00-05:00",
    "late-within-grace": "fired=[03-02T09:00-05:00] next=03-03T09:00-05:00",
    "missed-skip": "fired=[] next=03-06T09:00-05:00",
    "missed-fire-once": "fired=[03-05T09:00-05:00] next=03-06T09:00-05:00",
    "missed-catch-up": "fired=[03-04T09:00-05:00,03-05T09:00-05:00] next=03-06T09:00-05:00",
    "dst-gap": "fired=[03-07T02:30-05:00,03-09T02:30-04:00] next=03-10T02:30-04:00",
    "dst-fold": "fired=[11-01T01:30-04:00,11-02T01:30-05:00] next=11-03T01:30-05:00",
    "crash-before-advance": "fired=[03-02T09:00-05:00] next=03-03T09:00-05:00",
    "lost-race": "fired=[03-02T09:00-05:00] next=03-03T09:00-05:00",
    "re-register": "fired=[03-02T09:00-05:00] next=03-03T09:00-05:00",
    "paused": "fired=[03-04T09:00-05:00] next=03-05T09:00-05:00",
    "overlap": "fired=[03-02T09:00-05:00] next=03-04T09:00-05:00",
    "invalid-cron": "fired=[] next=-",
    "one-shot": "fired=[03-02T09:00-05:00] next=none",
}


def r14_disk(binary, folder, env):
    """Each command is its own process; tick-crash exits on purpose after enqueueing (exit code 9)."""
    import tempfile
    at = "2026-03-02T09:00:00-05:00"
    steps = [("register", "0 9 * * *", "--at", "2026-03-02T08:00:00-05:00"), ("tick-crash", "--at", at),
             ("show", "--at", at), ("tick", "--at", at), ("show", "--at", at)]
    transcript = []
    with tempfile.TemporaryDirectory() as work:
        for words in steps:
            ok = (9,) if words[0] == "tick-crash" else (0,)
            result = adk.run([binary, "disk", work, *words], folder, env, ok=ok)
            shown = " ".join(f'"{w}"' if " " in w else w for w in words)
            transcript.append(f"$ cargo run --locked -- disk DIR {shown}")
            transcript.append((result.stdout + result.stderr).rstrip())
            if ok == (9,):
                transcript.append(f"(exit code {result.returncode})")
    return {"r14-disk.txt": "\n".join(transcript) + "\n"}


def r14_checks(outputs):
    disk = outputs["r14-disk.txt"]
    require("(exit code 9)" in disk and "rev=1 next=03-02T09:00-05:00 fired=[03-02T09:00-05:00]" in disk,
            "the crashed process enqueued the run but did not advance the schedule")
    require("enqueued=0 existing=1 rejected=0 advanced=1" in disk
            and disk.rstrip().endswith("rev=2 next=03-03T09:00-05:00 fired=[03-02T09:00-05:00]"),
            "the next process finds the run already there and only advances")
    daily = outputs["r14-daily.txt"].split("--- tick")
    require("enqueued=0" in daily[1] and "enqueued=1" in daily[2] and "enqueued=0 existing=0 rejected=0 advanced=0" in daily[3],
            "not due before 9:00; fires at 9:00; a second tick at the same instant finds nothing due")
    require("--- tick @ 03-02T09:00:45-05:00\nenqueued=1" in outputs["r14-late-within-grace.txt"],
            "Skip still fires 45 s late, inside the 60 s grace")
    require("enqueued=0 existing=0 rejected=0 advanced=1" in outputs["r14-missed-skip.txt"],
            "Skip drops a late fire but still advances")
    gap = outputs["r14-dst-gap.txt"]
    require("--- tick @ 03-08T04:00-04:00\nenqueued=0" in gap and "next=03-09T02:30-04:00" in gap,
            "the nonexistent 2:30 on the spring-forward day is skipped")
    require("--- tick @ 11-01T01:30-05:00\nenqueued=0 existing=0 rejected=0 advanced=0" in outputs["r14-dst-fold.txt"],
            "the repeated 1:30 fires only the first time")
    require("enqueued=0 existing=1" in outputs["r14-crash-before-advance.txt"], "re-planning the same fire time creates nothing")
    race = outputs["r14-lost-race.txt"]
    require("--- replica B ticks\nenqueued=1 existing=0 rejected=0 advanced=1" in race
            and "--- replica A enqueues 03-02T09:00-05:00\nexisting" in race and race.count("advanced=false") == 1,
            "the slower replica plans the same fire time, finds the run already there and loses the advance")
    require("schedule:daily_report:2026-03-02T14:00:00Z" in disk, "the idempotency key carries the fire time in UTC")
    require("--- register @ 03-02T09:05-05:00\nregistered, rev=1 next=03-02T09:00-05:00 (kept;" in outputs["r14-re-register.txt"],
            "registering the same schedule again at startup changes nothing, so the due fire is not lost")
    require("--- tick @ 03-02T09:05-05:00\nenqueued=1" in outputs["r14-re-register.txt"], "FireOnce then fires the 9:00 occurrence")
    paused = outputs["r14-paused.txt"]
    require(paused.count("enqueued=0 existing=0 rejected=0 advanced=0 lost_race=0 next=03-02T09:00-05:00") == 2
            and "paused=false next=03-02T09:00-05:00" in paused,
            "a paused schedule neither fires nor advances")
    require("enqueued=0 existing=0 rejected=1 advanced=1" in outputs["r14-overlap.txt"],
            "the concurrency key rejects a fire while the previous run is still queued, and the schedule moves on")
    require("rejected: schedule.invalid" in outputs["r14-invalid-cron.txt"], "an invalid cron expression is rejected at registration")
    one_shot = outputs["r14-one-shot.txt"]
    require(one_shot.rstrip().endswith("next=none")
            and "--- tick @ 03-03T09:00-05:00\nenqueued=0 existing=0 rejected=0 advanced=0" in one_shot,
            "a one-shot schedule has no next fire and later ticks ignore it")


EXPECTED_R17 = {
    "race": "runs=[completed@1:完成] scans=1 reports=1 claimed_by=1",
    "share-queue": "runs=[completed@1:完成×6] scans=6 reports=6",
    "renewal": "runs=[completed@1:完成] scans=1 reports=1",
    "kill-takeover": "runs=[completed@2:结果不确定] scans=1 reports=0",
    "stall-fenced": "runs=[completed@2:结果不确定] scans=1 reports=1 late_write=yes",
    "lease-takeover": "grants=[a:1,b:2,c:3] refused=3 report=b@2",
    "lease-same-owner": "grants=[a:1,a#2:2] refused=2 report=a@2",
    "lease-expired-renew": "grants=[a:1,b:2] refused=1 report=-",
}


def r17_disk(binary, folder, env):
    """The lease-takeover steps again, each step its own process."""
    import tempfile
    steps = [("a", "acquire", "0"), ("b", "acquire", "10"), ("b", "acquire", "31"), ("b", "write", "32"),
             ("a", "renew", "33"), ("a", "write", "33")]
    transcript = []
    with tempfile.TemporaryDirectory() as work:
        for holder, op, at in steps:
            result = adk.run([binary, "lease", work, holder, op, "--at", at], folder, env)
            transcript.append(f"$ cargo run --locked -- lease DIR {holder} {op} --at {at}")
            transcript.append(result.stdout.rstrip())
    return {"r17-disk.txt": "\n".join(transcript) + "\n"}


def r17_checks(outputs):
    require("[host] 1 process ran it, 3 found nothing claimable" in outputs["r17-race.txt"],
            "four processes race for one run and exactly one claims it")
    renewal = outputs["r17-renewal.txt"]
    require("[worker-b] nothing claimable" in renewal and "[worker-a] attempt ended → completed@1" in renewal,
            "heartbeats keep the lease while the slow scan runs")
    kill = outputs["r17-kill-takeover.txt"]
    require("killed (SIGKILL) mid-scan → running@1:- epoch=1" in kill
            and kill.index("[worker-b] nothing claimable") < kill.index("lease has expired")
            and "[worker-b] attempt ended → completed@2:结果不确定 epoch=2" in kill
            and "status=outcome_unknown" in kill and kill.count("started api") == 1,
            "the killed worker's run is taken over only after the lease expires, without rerunning the scan")
    stall = outputs["r17-stall-fenced.txt"]
    require("[worker-b] attempt ended → completed@2:结果不确定 epoch=2" in stall
            and "[worker-a] lease lost mid-attempt" in stall and "[host] session events before/after worker-a woke: 5/5" in stall
            and "reports/api.txt: api: written by worker-a" in stall,
            "the stalled worker writes nothing more to the session, but its in-flight file write still lands")
    takeover = outputs["r17-lease-takeover.txt"]
    require("--- a renew @33s\nrefused: lease.stale_epoch" in takeover
            and "--- a write @33s\nrejected: epoch 1 < 2" in takeover
            and "--- a release @40s\nno-op" in takeover, "the old holder is fenced at the store and at the report")
    same = outputs["r17-lease-same-owner.txt"]
    require("--- a renew @6s\nrefused: lease.stale_epoch" in same and "--- a write @6s\naccepted" in same
            and "--- a write @8s\nrejected: epoch 1 < 2" in same,
            "re-acquiring under the same owner fences the earlier incarnation's renew; the sink rejects it only "
            "after a newer epoch has written")
    expired = outputs["r17-lease-expired-renew.txt"]
    require("--- a renew @45s\nrenewed epoch=1" in expired and "--- a renew @51s\nrefused: lease.stale_epoch" in expired,
            "an expired lease nobody took can be renewed; a released one cannot")
    disk = outputs["r17-disk.txt"]
    require("refused: held by a epoch=1" in disk and "granted epoch=2" in disk and "refused: lease.stale_epoch" in disk
            and "rejected: epoch 1 < 2" in disk, "the same fencing holds across processes")


EXPECTED_R15 = {
    "isolated": "saw=[core:1msg:-] written=[] edges=[core:completed] stop=ok",
    "last-two": "saw=[core:2msg:-] written=[] edges=[core:completed] stop=ok",
    "shared-scoped": "saw=[core:3msg:repo:leaked] written=[] edges=[core:completed] stop=ok",
    "write-scope": "saw=[core:1msg:-,config:1msg:-] written=[finding_config,finding_core,verdict] edges=[core:failed,config:completed] stop=ok",
    "write-scope-guarded": "saw=[core:1msg:-,config:1msg:-] written=[finding_config] edges=[core:failed,config:completed] stop=ok",
    "write-conflict": "saw=[core:1msg:-,config:1msg:-] written=[summary] edges=[core:completed,config:completed] stop=ok",
    "team-budget": "saw=[core:1msg:-,config:1msg:-] written=[] edges=[core:completed,config:completed] stop=error:budget.model_calls",
    "lifecycle": "saw=[core:1msg:-] written=[] edges=[core:completed] stop=ok",
    "blackboard": "saw=[core:1msg,config:2msg] written=[] stop=ok",
}


def r15_checks(outputs):
    require("[core sees] user:审查 src/lib.rs\n" in outputs["r15-isolated.txt"],
            "an isolated delegate sees only the delegation request")
    require("[core sees] model:lead：记下了。 | user:审查 src/lib.rs" in outputs["r15-last-two.txt"],
            "history last 2 keeps the request and the message before it")
    shared = outputs["r15-shared-scoped.txt"]
    require("[core sees] user:背景：令牌 abc-secr" in shared, "a shared delegate gets the history with the secret sentence")
    scope = outputs["r15-write-scope.txt"]
    require("attempted unauthorized state write to 'verdict'" in scope and "[core] state   verdict" in scope,
            "the delegation fails on the unauthorized key, yet the forwarded event carried the write")
    guarded = outputs["r15-write-scope-guarded.txt"]
    require("[core] state" not in guarded and "[lead] state   finding_config" in guarded,
            "with forwarded state stripped, only the merged write of the successful delegation lands")
    conflict = outputs["r15-write-conflict.txt"]
    require(conflict.count("[lead] state   summary") == 2 and "conflicts with a concurrent parent update" not in conflict
            and [l for l in conflict.splitlines() if l.startswith("[lead] state   summary")][-1].startswith(
                '[lead] state   summary = "config：'),
            "two parallel delegations writing the same key both pass RejectConflicts; config, finishing later, wins")
    require("[lead] stop    code=budget.model_calls" in outputs["r15-team-budget.txt"]
            and "lead 汇总" not in outputs["r15-team-budget.txt"],
            "the shared model-call budget stops the coordinator's summary call")
    life = outputs["r15-lifecycle.txt"]
    trail = [l[len("[hook] "):] for l in life.splitlines() if l.startswith("[hook] ")]
    require(trail == ["before member lead", "before edge lead→core", "before member core", "after member core → succeeded",
                      "after edge lead→core → succeeded", "before edge lead→config → terminate",
                      "after edge lead→config → terminated", "after member lead → succeeded"]
            and "status=failed code=agent.team.policy_denied" in life,
            "a lifecycle hook denies one delegation edge; on the second turn the run starts at lead, not the team root")
    board = outputs["r15-blackboard.txt"]
    require("[config sees] user:审查 src/lib.rs 和 config.toml，有线索就写在黑板 | user:For context: below is a transcript" in board
            and "[core] said: <<<BEGIN_QUOTED_AGENT_CONTENT>>> core：线索——" in board
            and board.count("[core] text") == 1 and "[DONE]" in board,
            "config sees core's turn as quoted user-role context, and the marker ends the run in round one")


EXPECTED_R16 = {
    "approval-required": "core_runs=1 approval=approve requests=[] written=no",
    "approval-denied": "core_runs=0 approval=deny requests=[] written=no",
    "approval-from-lead": "core_runs=0 approval=approve requests=[] written=no",
    "retry-fallback": "core_runs=2 approval=- requests=[] written=no",
    "timeout": "core_runs=1 approval=- requests=[] written=no",
    "circuit-breaker": "core_runs=2 approval=- requests=[] written=no",
    "protocol": "core_runs=2 approval=- requests=[req-1:used] written=yes",
    "unapproved": "core_runs=2 approval=- requests=[req-1:pending] written=no",
    "wrong-responder": "core_runs=2 approval=- requests=[req-1:pending] written=no",
    "duplicate-response": "core_runs=2 approval=- requests=[req-1:used] written=yes",
    "changed-plan": "core_runs=3 approval=- requests=[req-1:approved,req-2:pending] written=no",
    "expired": "core_runs=2 approval=- requests=[req-1:approved] written=no",
    "replay-write": "core_runs=3 approval=- requests=[req-1:used] written=yes",
    "mailbox-full": "core_runs=2 approval=- requests=[req-1:pending] written=no",
}


def r16_checks(outputs):
    ok = outputs["r16-approval-required.txt"]
    require("[lead] held    core id=lead-t1-1" in ok and "[approver] decide: approve" in ok and "is resuming it" not in ok
            and '[lead] result  id=lead-t1-1 core status=ok' in ok, "an approved relationship resumes the held delegation")
    require("the approver declined it" in outputs["r16-approval-denied.txt"], "a denied relationship never runs the member")
    require("held for agent 'urn:adk:agent:r16/fix_team', and 'urn:adk:agent:r16/lead' is resuming it. Call it again"
            in outputs["r16-approval-from-lead.txt"],
            "resuming at the member instead of the team root refuses the held delegation")
    require("[core_backup] text" in outputs["r16-retry-fallback.txt"], "two failures fall back to the backup member")
    timeout = outputs["r16-timeout.txt"]
    require("status=outcome_unknown code=tool.timeout" in timeout and "timed out after 1s" in timeout
            and "[core_backup]" not in timeout,
            "a timed-out delegation is answered outcome_unknown, without retry or fallback")
    require("delegation circuit from 'lead' to 'core' is open" in outputs["r16-circuit-breaker.txt"],
            "the third call is short-circuited after two failures")
    require('"status":"written","under":"req-1"' in outputs["r16-protocol.txt"], "the write is tied to the approved request")
    require('"reason":"not_approved"' in outputs["r16-unapproved.txt"], "no approval, no write")
    require('[config] result  id=respond respond status=ok {"reason":"wrong_identity"' in outputs["r16-wrong-responder.txt"],
            "a reply from a member the request was not addressed to is rejected")
    require('"reason":"request_not_pending"' in outputs["r16-duplicate-response.txt"], "a second reply is rejected")
    require('"reason":"plan_changed"' in outputs["r16-changed-plan.txt"], "an approval does not cover a newer plan")
    expired = outputs["r16-expired.txt"]
    require("[host] 61 s later" in expired and '"reason":"expired"' in expired, "the approval expires at the write")
    replay = outputs["r16-replay-write.txt"]
    require(replay.count('"status":"written"') == 1 and replay.rstrip().endswith("requests=[req-1:used] written=yes")
            and '"reason":"not_approved"' in replay, "one approval allows one write")
    require('"reason":"mailbox_full"' in outputs["r16-mailbox-full.txt"], "a full mailbox rejects the request")


EXPECTED_R18 = {
    "parallel": "calls=[write_file:ok,write_file:ok] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "existing-path": "calls=[] retire=- worktrees=[repository] branches=[main] main_readme=unchanged",
    "path-escape": "calls=[write_file:devtools.path_escape,write_file:devtools.path_escape,write_file:ok] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "symlink-escape": "calls=[write_file:devtools.path_escape] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "read-only": "calls=[read_file:ok,write_file:not_run,bash:not_run] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "stale-edit": "calls=[read_file:ok,edit_file:devtools.stale] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "stale-lease": "calls=[write_file:refused] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "expired-renew": "calls=[write_file:ok] retire=- worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "dirty": "calls=[write_file:ok,write_file:ok] retire=kept:dirty worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "unmerged": "calls=[write_file:ok,write_file:ok] retire=kept:unmerged worktrees=[repository,workspaces/alpha,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=unchanged",
    "accepted": "calls=[write_file:ok,write_file:ok] retire=removed worktrees=[repository,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=changed",
    "conflict": "calls=[write_file:ok,write_file:ok] retire=removed worktrees=[repository,workspaces/beta] branches=[main,task/alpha,task/beta] main_readme=changed",
}


def r18_checks(outputs):
    par = outputs["r18-parallel.txt"]
    require("[files] workspaces/alpha/README.md: # demo⏎alpha 改了这一行" in par
            and "[files] workspaces/beta/README.md: # demo⏎beta 改了这一行" in par
            and "[files] repository/README.md: # demo\n" in par, "each task edits its own copy; the main checkout is untouched")
    require("refused: workspaces/alpha already exists" in outputs["r18-existing-path.txt"]
            and "notes.txt: 别人的笔记" in outputs["r18-existing-path.txt"], "an existing directory is never reused or overwritten")
    esc = outputs["r18-path-escape.txt"]
    require(esc.count("code=devtools.path_escape") == 2 and "[files] workspaces/beta/README.md: # demo\n" in esc,
            "relative and absolute escapes are refused; the other worktree is untouched")
    sym = outputs["r18-symlink-escape.txt"]
    require("[host] workspaces/alpha/shared -> workspaces/beta" in sym and "code=devtools.path_escape" in sym
            and "[files] workspaces/beta/README.md: # demo\n" in sym, "a symlink to another worktree is refused")
    ro = outputs["r18-read-only.txt"]
    require("Tool write_file not found" in ro and "Tool bash not found" in ro
            and "[files] workspaces/alpha/README.md: # demo\n" in ro,
            "a read-only workspace does not even offer write tools, and bash is off")
    require("code=devtools.stale" in outputs["r18-stale-edit.txt"]
            and "[files] workspaces/alpha/README.md: # demo⏎有人在旁边改了一行" in outputs["r18-stale-edit.txt"],
            "an edit based on an outdated read is refused and the other change survives")
    lease = outputs["r18-stale-lease.txt"]
    require("runner-9 takes worktree:alpha, epoch=2" in lease and "status=refused" in lease
            and "lease.stale_epoch: worktree:alpha epoch 1" in lease and "[files] workspaces/alpha/README.md: # demo\n" in lease,
            "the old holder's write is denied by the lease gate")
    require("expired-renew: calls=[write_file:ok]" in outputs["r18-expired-renew.txt"]
            and "nobody took worktree:alpha" in outputs["r18-expired-renew.txt"],
            "an expired lease nobody took is renewed at the gate and the write goes through")
    require("kept: uncommitted changes ( M README.md)" in outputs["r18-dirty.txt"], "uncommitted work keeps the worktree")
    require("kept: task/alpha is not merged into main" in outputs["r18-unmerged.txt"], "unmerged work keeps the worktree")
    require("removed workspaces/alpha, branch task/alpha kept" in outputs["r18-accepted.txt"], "merged work frees the directory only")
    require("CONFLICT (content): Merge conflict in README.md; merge aborted" in outputs["r18-conflict.txt"],
            "separate worktrees still conflict at merge time")
    import re
    for name, text in outputs.items():
        require(not re.search(r"/tmp/\.tmp|/private/var|/var/folders", text), f"{name} leaks a temporary path")


LESSONS = {
    "R11": dict(
        slug="error-recovery", tests=4,
        details=["transient", "attempt-limit", "retry-after", "non-idempotent", "timeout-unknown", "circuit-breaker",
                 "budget", "model-fallback", "refusal"],
        scope="R11 on ADK-Rust 3.0 RC: LlmAgent default_retry_budget (RetryBudget 2 retries, 100 ms base), "
              "tool_timeout 1 s, circuit_breaker_threshold 2, RunBudget max_tool_calls, ToolEffect ReadOnly vs "
              "NonIdempotent, outcome_unknown, RetryHint retry_after, FallbackLlm, model.refusal and "
              "model.empty_response; fault-injecting FunctionTools with real files, rule-based models, paused Tokio clock",
        expected={
            "normal": "executions=1 results=[read_file:ok] stop=completed",
            "transient": "executions=3 results=[read_file:ok] stop=completed",
            "attempt-limit": "executions=3 results=[read_file:failed(tool.unavailable)] stop=completed",
            "missing-file": "executions=1 results=[read_file:failed(tool.file_not_found)] stop=completed",
            "retry-after": "executions=2 results=[read_file:ok] stop=completed waited_retry_after=no",
            "timeout-retry": "executions=2 results=[read_file:ok] stop=completed",
            "non-idempotent": "executions=2 results=[read_file:ok,append_log:failed(tool.unavailable)] stop=completed "
                              "log_lines=0",
            "timeout-unknown": "executions=2 results=[read_file:ok,append_log:outcome_unknown(tool.timeout)] "
                               "stop=completed log_lines=1",
            "circuit-breaker": "executions=4 results=[read_file:failed(tool.file_not_found),"
                               "read_file:failed(tool.file_not_found),read_file:not_run,next_run,"
                               "read_file:failed(tool.file_not_found),read_file:failed(tool.file_not_found),"
                               "read_file:not_run] stop=completed",
            "budget": "executions=2 results=[read_file:ok] stop=completed",
            "model-unavailable": "executions=0 results=[] stop=error:model.unavailable primary_calls=1 backup_calls=0",
            "model-fallback": "executions=1 results=[read_file:ok] stop=completed primary_calls=2 backup_calls=2",
            "refusal": "executions=0 results=[] stop=error:model.refusal",
            "empty-answer": "executions=0 results=[] stop=error:model.empty_response",
        },
        columns=[("executions", "工具实际执行"), ("results", "模型收到的工具结果"), ("stop", "运行结束"),
                 ("log_lines", "日志行"), ("waited_retry_after", "等够 Retry-After")],
        checks=r11_checks),
    "R12": dict(
        slug="task-system", tests=4,
        details=["chain", "advance-crash", "duplicate-submit", "same-repo-enqueue", "same-repo-reject", "same-repo-interrupt",
                 "retry", "attempts-exhausted", "cancel-queued", "crash-recovery", "recovery-exhausted", "redo-after-done"],
        scope="R12 on ADK-Rust 3.0 RC: an application task board (tasks.json, dependencies and cycle check, atomic "
              "rename) over adk-session SqliteRunStore (NewRun idempotency key, concurrency key with OnConflict "
              "Enqueue/Reject/Interrupt, max_attempts, retryable failures with backoff, request_cancel, lease expiry "
              "recovery, stale-epoch fencing); time injected with ManualClock; every disk step a separate process",
        expected=EXPECTED_R12,
        columns=[("board", "任务板"), ("runs", "运行（状态@尝试）"), ("outputs", "产物文件"), ("late_finish", "旧纪元结束")],
        extra=r12_disk,
        checks=r12_checks),
    "R13": dict(
        slug="background-tasks", tests=4,
        details=["submit-and-poll", "cancel-queued", "cancel-running", "late-cancel", "capacity", "tool-failure",
                 "model-retry", "shutdown", "crash-resume", "unknown-run"],
        scope="R13 on ADK-Rust 3.0 RC: adk-server background DurableWorker (run_next, spawn/WorkerHandle with wake, "
              "heartbeat_now, shutdown, abort; max_concurrent_runs, lease 30 s, RetryBackoff::none) running an "
              "LlmAgent through its Runner from an InMemoryRunStore with a ManualClock; request_cancel; crash resume "
              "with InMemoryActionLedger (outcome_unknown); rule-based model, real report files, paused Tokio clock",
        expected=EXPECTED_R13,
        columns=[("runs", "运行（状态@尝试:回答）"), ("model_calls", "模型调用"), ("scans_started", "扫描开始"),
                 ("scans_finished", "扫描完成"), ("peak", "同时执行")],
        checks=r13_checks),
    "R14": dict(
        slug="scheduling", tests=4,
        details=["daily", "late-within-grace", "missed-skip", "missed-fire-once", "missed-catch-up", "dst-gap", "dst-fold",
                 "crash-before-advance", "lost-race", "re-register", "paused", "overlap", "invalid-cron", "one-shot"],
        scope="R14 on ADK-Rust 3.0 RC: adk-core schedules (ScheduleSpec Cron with an IANA time zone and At, "
              "MissedFirePolicy Skip/FireOnce/CatchUp, plan_fires, revision compare-and-swap advance, set_paused) in "
              "adk-session SqliteScheduleStore, adk-server DurableScheduler tick with a ManualClock and 60 s grace, "
              "enqueueing into SqliteRunStore with idempotency key schedule:{id}:{fire time} and a concurrency key; "
              "re-registering at startup keeps the stored next fire time (identical upsert); "
              "America/New_York daylight saving gap and fold; every disk step a separate process; enqueue only",
        expected=EXPECTED_R14,
        columns=[("fired", "入队的触发时刻（纽约时间）"), ("next", "下一次触发")],
        extra=r14_disk,
        checks=r14_checks),
    "R15": dict(
        slug="agent-teams", tests=4,
        details=["isolated", "last-two", "shared-scoped", "write-scope", "write-scope-guarded", "write-conflict",
                 "team-budget", "lifecycle", "blackboard"],
        scope="R15 on ADK-Rust 3.0 RC: adk-agent TeamSpec (team-tools) delegate edges with context isolated/shared, "
              "history last n, stateKeys, stateWriteKeys with returnError, RejectConflicts with parallel delegations, "
              "TeamBudget maxModelRequests, TeamLifecycleHook that terminates one edge; BlackboardSpec round robin with "
              "a last-n history and a text marker; an adk-plugin on_event guard that strips state from forwarded "
              "delegate events; rule-based models, one process",
        expected=EXPECTED_R15,
        columns=[("saw", "队友看到（消息数:状态键）"), ("written", "写进 lead 会话的键"), ("edges", "委派结果"),
                 ("stop", "结束")],
        checks=r15_checks),
    "R16": dict(
        slug="team-protocols", tests=4,
        details=["approval-required", "approval-denied", "approval-from-lead", "retry-fallback", "timeout",
                 "circuit-breaker", "protocol", "unapproved", "wrong-responder", "duplicate-response", "changed-plan",
                 "expired", "replay-write", "mailbox-full"],
        scope="R16 on ADK-Rust 3.0 RC: TeamSpec relationship policies (approval required through InMemoryApprovalStore "
              "with the turn started at the team root by a thin wrapper agent, retryThenFallback, timeoutMs, "
              "circuitBreaker) and an application protocol over FunctionTools (numbered plan requests, bounded mailbox, "
              "replies checked against the caller identity from ToolContext::agent_name, plan-bound single-use approval "
              "with a deadline checked at the write); rule-based models, paused Tokio clock",
        expected=EXPECTED_R16,
        columns=[("core_runs", "core 执行次数"), ("approval", "审批"), ("requests", "协议请求"), ("written", "写入文件")],
        checks=r16_checks),
    "R17": dict(
        slug="autonomous-workers", tests=5, files=["tests/workers.rs"],
        details=["race", "renewal", "kill-takeover", "stall-fenced", "lease-takeover", "lease-same-owner",
                 "lease-expired-renew"],
        scope="R17 on ADK-Rust 3.0 RC: several OS processes each running an adk-server DurableWorker (run_next, "
              "lease 2 s, heartbeat every lease/3, lease fence on agent calls) against one SQLite file holding "
              "SqliteRunStore, SqliteSessionService and SqliteActionLedger; real clock; SIGKILL and a blocked "
              "process; takeover answers the unfinished non-idempotent call outcome_unknown; adk-core LeaseStore "
              "(SqliteLeaseStore with a ManualClock) for an application resource, with an epoch-checking report sink",
        expected=EXPECTED_R17,
        columns=[("runs", "运行（状态@尝试:回答）"), ("scans", "扫描开始"), ("reports", "报告写入"),
                 ("grants", "租约（持有者:纪元）"), ("refused", "被拒"), ("report", "报告（持有者@纪元）")],
        extra=r17_disk,
        checks=r17_checks),
    "R18": dict(
        slug="worktree-isolation", tests=4,
        details=["parallel", "existing-path", "path-escape", "symlink-escape", "read-only", "stale-edit", "stale-lease",
                 "expired-renew", "dirty", "unmerged", "accepted", "conflict"],
        scope="R18 on ADK-Rust 3.0 RC (adk-devtools Beta): application worktree manager over real git (isolated "
              "empty config, fixed commit dates) binding task, worktree and an adk-core LeaseStore lease; each task's "
              "LlmAgent gets a DevToolset over its own worktree with bash off (path escape, symlink escape, read-only, "
              "stale edit); a ToolPolicy denies writes whose lease epoch is no longer current and renews an expired "
              "untaken lease; retirement keeps dirty or "
              "unmerged worktrees and removes merged ones, keeping the branch; rule-based models",
        expected=EXPECTED_R18,
        columns=[("calls", "Agent 的工具调用"), ("retire", "回收"), ("worktrees", "仍在的 worktree"), ("main_readme", "主仓库 README")],
        checks=r18_checks),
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
