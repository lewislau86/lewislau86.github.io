"""Run pinned upstream memory/context tests using its isolated official runner.

Usage: python3 scripts/verify-opencode-memory.py --source /tmp/opencode --bun /path/to/bun
No live-model experiment or user memory is used by this wrapper. The official
runner creates temporary HOME/XDG directories and filters credential env vars.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/public/opencode-source/outputs/memory'
GROUPS = {
    'home-memory': ['test/plugin/home-memory.test.ts'],
    'maintenance-branches': ['test/book-memory-maintenance.test.ts'],
    'session-search': ['test/session-search-index.test.ts', 'test/session-search-build.test.ts',
                       'test/session-search.test.ts', 'test/tool-session-search.test.ts',
                       'test/config/session-search.test.ts'],
    'context-compaction': ['test/session-compaction.test.ts', 'test/session-native-compaction.test.ts',
                           'test/session-compaction-transport.test.ts', 'test/config/compaction.test.ts'],
}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--bun', type=Path, required=True)
    args = ap.parse_args()
    source = args.source.resolve()
    bun = args.bun.resolve()
    lock = json.loads((ROOT / 'scripts/data/opencode-source-lock.json').read_text())
    revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run(['git', '-C', str(source), 'diff', '--quiet', 'HEAD'], check=True)
    if revision != lock['revision']:
        raise SystemExit('Source HEAD differs from the book baseline')
    fixture = ROOT / 'docs/public/opencode-source/code/memory-maintenance-fixture.test.ts'
    temporary = source / 'packages/core/test/book-memory-maintenance.test.ts'
    if temporary.exists(): raise SystemExit('Refusing to overwrite an existing upstream file')
    test_paths = [p for group, files in GROUPS.items() if group != 'maintenance-branches' for p in files]
    evidence = ['packages/core/script/test.ts', 'packages/core/test/preload.ts'] + ['packages/core/' + p for p in test_paths]
    for path in evidence:
        expected = subprocess.check_output(['git', '-C', str(source), 'show', f'{revision}:{path}'])
        if (source / path).read_bytes() != expected:
            raise SystemExit(f'Upstream evidence file changed: {path}')
    OUT.mkdir(parents=True, exist_ok=True)
    runtime = subprocess.check_output([str(bun), '--version'], text=True).strip()
    expected_runtime = json.loads((source/'package.json').read_text())['packageManager'].removeprefix('bun@')
    if runtime != expected_runtime: raise SystemExit('Bun version differs from the pinned packageManager')
    sqlite = subprocess.check_output([str(bun), '-e', 'import {Database} from "bun:sqlite"; const d=new Database(":memory:"); console.log(d.query("select sqlite_version() as v").get().v); d.close()'], text=True).strip()
    report = dict(revision=revision, runtime=dict(name='bun', version=runtime, sqlite=sqlite),
                  dependency_lock_sha256=sha256((source/'bun.lock').read_bytes()).hexdigest(),
                  platform=subprocess.check_output(['uname', '-sm'], text=True).strip(),
                  checked_at=datetime.now(timezone.utc).isoformat(),
                  scope='Pinned upstream offline mechanism tests with synthetic fixtures. No live model quality evaluation.',
                  isolation='Official packages/core/script/test.ts temp HOME/XDG, credential filtering and test preload.',
                  tests=[], live_model='not_run',
                  fixture=dict(source='docs/public/opencode-source/code/memory-maintenance-fixture.test.ts', sha256=sha256(fixture.read_bytes()).hexdigest(), installation='Temporary test file, removed after its group'),
                  evidence_sha256={p: sha256((source/p).read_bytes()).hexdigest() for p in evidence})
    for group, files in GROUPS.items():
        command = [str(bun), 'script/test.ts', *files]
        if group == 'maintenance-branches': temporary.write_bytes(fixture.read_bytes())
        try:
            result = subprocess.run(command, cwd=source/'packages/core', text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
            output = re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
            code = result.returncode
        except subprocess.TimeoutExpired as exc:
            output = (exc.stdout or b'')
            if isinstance(output, bytes): output = output.decode(errors='replace')
            output += '\nWrapper timeout after 600 seconds.\n'
            code = 124
        finally:
            if group == 'maintenance-branches': temporary.unlink(missing_ok=True)
        (OUT/f'{group}.txt').write_text(output)
        counts = {k: int(m.group(1)) if (m := re.search(r'(\d+) '+k+r'\b', output)) else None for k in ['pass','fail','skip']}
        row = dict(group=group, cwd='packages/core', command=['bun','script/test.ts',*files],
                   exit_code=code, status='passed' if code == 0 and (counts['pass'] or 0)>0 else 'failed_or_blocked',
                   counts=counts, output=f'{group}.txt', sha256=sha256(output.encode()).hexdigest())
        report['tests'].append(row)
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(f"{group}: {row['status']}, exit={code}, {counts}", flush=True)
    if any(row['status'] != 'passed' for row in report['tests']): raise SystemExit(1)

if __name__ == '__main__': main()
