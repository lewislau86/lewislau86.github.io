import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import examples from '../scripts/data/nautilus-quotes.json' with { type: 'json' }
import {
  defaults,
  readBars,
  pricesCsv,
  tradesCsv,
  simulate,
  capital,
} from '../docs/.vitepress/theme/quant/engine.ts'

test('quant lab matches standalone Python for each fill and close, including costs and gaps', () => {
  const input = examples.flatMap((_, i) =>
    ['ma', 'breakout', 'hold'].flatMap((strategy) => [
      [i, { ...defaults, strategy }],
      [i, { ...defaults, strategy, fast: 2, slow: 11, fee: 0, slip: 0, exposure: 100 }],
      [i, { ...defaults, strategy, fast: 13, slow: 31, fee: 55, slip: 100, exposure: 37 }],
    ]),
  )
  const ref = spawnSync(
    'python3',
    [
      '-c',
      `
import json,runpy,sys
m=runpy.run_path("docs/public/nautilus-trader/code/quant_lab.py")
data=m["samples"]()
print(json.dumps([data,[m["simulate"](data[i]["bars"], **s) for i,s in json.load(sys.stdin)]]))
`,
    ],
    { encoding: 'utf8', input: JSON.stringify(input) },
  )
  assert.equal(ref.status, 0, ref.stderr)
  const [sets, results] = JSON.parse(ref.stdout)
  assert.deepEqual(examples, sets)
  input.forEach(([i, s], j) => {
    const bars = examples[i].bars
    const r = simulate(bars, s),
      oracle = results[j]
    assert.deepEqual(
      r.points.map((p) => p.equity),
      oracle.equity,
    )
    assert.deepEqual(
      r.orders.map((o) => [o.index, o.side, o.qty, o.price, o.commission, o.cash]),
      oracle.orders,
    )
    assert.equal(r.fees, oracle.fee)
    assert.equal(r.worst, -oracle.drawdown || 0)
    assert.equal(r.last.qty, oracle.qty)
    assert.equal(r.last.cash, oracle.cash)
    assert.ok(r.points.every((p) => p.qty >= 0 && p.cash >= 0))
    assert.equal(tradesCsv(bars, r).split('\n').length, r.orders.length + 1)
  })
})
const csv = 'date,open,high,low,close\n2025-01-01,10,11,9,10\n2025-01-02,11,14,10,12\n2025-01-03,20,22,8,9'
test('prior close signals only trade on next open, last signals stay unfilled and future prices cannot change history', () => {
  const bars = readBars(csv),
    s = { ...defaults, fast: 1, slow: 2, fee: 0, slip: 0, exposure: 100 }
  const r = simulate(bars, s)
  assert.equal(r.points[1].signal, 'buy')
  assert.equal(r.points[1].equity, capital)
  assert.deepEqual(
    r.orders.map((o) => [o.index, o.price, o.qty]),
    [[2, 2000, 5000]],
  )
  assert.equal(r.last.signal, 'sell')
  assert.equal(r.last.equity, 4500000)
  const other = readBars(csv.replace('20,22,8,9', '11,15,10,14'))
  assert.deepEqual(simulate(other, s).points.slice(0, 2), r.points.slice(0, 2))
  const cost = simulate(bars, { ...s, fee: 100, slip: 100 })
  assert.equal(cost.orders[0].price, 2020)
  assert.equal(cost.orders[0].commission, 99000)
  assert.equal(cost.orders[0].qty, 4901)
})
test('CSV validates dates and price envelopes, rejects invalid settings and preserves cents', () => {
  for (const { bars } of examples) assert.deepEqual(readBars(pricesCsv(bars)), bars)
  for (const bad of ['date', '2025-01-01', '2025-02-29', '2025-01-2x', '2025-13-30', '=1+1'])
    assert.throws(() => readBars(csv.replace('2025-01-03', bad)))
  for (const bad of ['-1', '0', '10.005', 'NaN', '23', '7', '=1+2'])
    assert.throws(() => readBars(csv.replace('20,22', bad + ',22')))
  for (const bad of [
    { fast: 2, slow: 2 },
    { fee: -1 },
    { exposure: 110 },
    { slow: 2111 },
    { fast: 1.5 },
    { slip: 'a' },
  ])
    assert.throws(() => simulate(examples[0].bars, { ...defaults, ...bad }))
})

import { replayLabs } from '../docs/.vitepress/theme/learning/replayLabs.ts'
import { replayConcepts } from '../docs/.vitepress/theme/learning/tracks.ts'
import { emptyStudy, parseStudy, mergeStudy, record } from '../docs/.vitepress/theme/reader/study.ts'
import { emptyProgress, recordLab } from '../docs/.vitepress/theme/learning/mastery.ts'

test('each replay concept has a runnable challenge for every setting, and a working final project', () => {
  assert.equal(replayConcepts.length, 10)
  assert.deepEqual(
    Object.keys(replayLabs),
    replayConcepts.map((c) => c.id),
  )
  for (const lab of Object.values(replayLabs)) {
    assert.ok(lab.values.length > 1)
    for (const n of lab.values) {
      const o = lab.run(n)
      assert.ok(Number.isFinite(o.answer) && o.challenge && o.rows.length)
      assert.doesNotMatch(JSON.stringify(o.rows), /undefined|NaN|Infinity/)
    }
  }
  const project = spawnSync('python3', ['docs/public/learning/order_replay.py'], { encoding: 'utf8' })
  assert.equal(project.status, 0, project.stderr)
  assert.match(project.stdout, /全部通过 · 订单回放/)
})
test('review, labs and independent project times survive export and merge in both directions', () => {
  const a = { ...emptyStudy(), projectAt: 200, progress: recordLab(emptyProgress(), 'softmax', 150) }
  const b = { ...emptyStudy(), replayAt: 300, progress: recordLab(emptyProgress(), 'nt-fill', 250) }
  for (const [profile, slug] of [
    [a, 'tinyllm/self-attention'],
    [b, 'nautilus-trader/execution-engine'],
  ]) {
    record(profile, slug, 'f'.repeat(24), 'good')
  }
  const restored = parseStudy(JSON.stringify(mergeStudy(a, b)))
  assert.deepEqual(restored, mergeStudy(b, a))
  assert.equal(restored.progress.concepts['nt-fill'].labAt, 250)
  assert.equal(restored.progress.concepts.softmax.labAt, 150)
  assert.equal(Object.keys(restored.reviews).length, 2)
  assert.equal(restored.replayAt, 300)
  assert.equal(restored.projectAt, 200)
  assert.equal(mergeStudy(restored, { ...emptyStudy(), replayAt: 100 }).replayAt, 300)
})
