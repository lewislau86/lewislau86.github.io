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
