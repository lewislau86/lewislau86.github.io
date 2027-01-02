import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import {
  nextTool,
  veto,
  synthesis,
  readProposal,
  jobKey,
  modelInput,
  importedSnapshot,
  entry,
} from '../docs/.vitepress/theme/quant/advisor.ts'
import { validQuantTask } from '../workers/reader-ai/quant.mjs'
const { job, rows } = JSON.parse(
  execFileSync(
    'python3',
    [
      '-c',
      `
import sys,json
sys.path.insert(0,'skills/nautilus-lab/scripts')
import advisor, study
job={'kind':'single','args':study.new_job(study.market('eth'),dict(advisor.DEFAULTS),'eth')}
print(json.dumps(dict(job=job,rows={a:advisor.run(job,a) for a in advisor.ACTIONS})))
`,
    ],
    { encoding: 'utf8' },
  ),
)
const { baseline, fee } = rows
const snapshot = importedSnapshot(job, 1096)
test('snapshot identity crosses Python / JS and stale results veto the bounded loop', async () => {
  assert.equal(await jobKey(job), baseline.jobId)
  const changed = structuredClone(job)
  changed.args.bars[12].close++
  assert.notEqual(await jobKey(changed), baseline.jobId)
  const seen = {}
  for (let i = 0; i < 6; i++) {
    const step = nextTool(seen)
    assert(step && !seen[step])
    seen[step] = rows[step]
  }
  assert.equal(nextTool(seen), undefined)
  assert.equal(nextTool({ baseline }, 'risk'), 'risk')
  for (const v of [
    { ...fee, jobId: 'stale' },
    { ...fee, verified: false },
  ]) {
    assert(veto({ baseline, fee: v }))
    assert.match(synthesis({ baseline, fee: v }), /否决/)
    assert.equal(nextTool({ baseline, fee: v }), undefined)
  }
  assert.equal(entry(rows.verify, snapshot, rows).next.length, 0)
})
test('planner excludes private or imported data and exposes only coarse chart state by consent', () => {
  assert.equal(modelInput(snapshot, 'auto', { baseline }), undefined)
  const ctx = {
    cursor: { index: 5, date: 'private' },
    account: { qty: 12, drawdown: -0.2, cash: 123 },
    fill: { side: 'buy', reason: 'private' },
  }
  const task = modelInput({ ...snapshot, source: 'public' }, 'auto', { baseline }, ctx)
  assert.deepEqual(task.chart, {
    bar: 6,
    holding: true,
    drawdown: -20,
    event: 'buy',
    signal: 'none',
    last: false,
  })
  assert(validQuantTask(task))
  assert(!validQuantTask({ ...task, chart: { ...task.chart, code: 'private' } }))
  assert(!JSON.stringify(task).includes('private'))
  assert.equal(
    modelInput({ ...snapshot, source: 'public', strategy: 'custom' }, 'auto', { baseline }),
    undefined,
  )
  assert.equal(modelInput({ ...snapshot, source: 'public' }, 'auto', rows), undefined)
})
test('a model may select only one allowed, untried tool without supplying parameters', () => {
  const plan = { version: 1, action: 'risk', hypothesis: '回撤超过阈值。', reason: '检查风险。' }
  assert.equal(readProposal(JSON.stringify(plan), 'auto', { baseline }).action, 'risk')
  for (const change of [
    { action: 'shell' },
    { params: {} },
    { action: 'fee' },
    { action: 'verify' },
    { reason: '<b>' },
    { reason: '' },
  ]) {
    assert.throws(() => readProposal(JSON.stringify({ ...plan, ...change }), 'auto', { baseline, fee }))
  }
})
