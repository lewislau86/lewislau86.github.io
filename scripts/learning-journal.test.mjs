import test from 'node:test'
import assert from 'node:assert/strict'
import {
  recordEntry,
  serializeJournal,
  parseJournal,
  filterJournal,
  canResume,
  differences,
  MAX_ENTRIES,
} from '../docs/.vitepress/theme/quant/journal.ts'
const key = 'a'.repeat(64)
const input = () => ({
  key,
  action: 'baseline',
  snapshot: {
    source: 'public',
    symbol: 'eth',
    strategy: 'ma',
    params: { fast: 5, slow: 20, exposure: 90, fee: 5, slip: 3 },
  },
  outcome: 'failed',
  metrics: { net: -0.2, worst: 0.4, fills: 7 },
  failures: ['risk'],
  next: ['risk', 'verify'],
})
const row = () => recordEntry(input(), 1000, 1)
test('record validates exact key and whitelists public summaries without arbitrary text', () => {
  const x = input()
  x.notes = '<script>secret</script>'
  x.snapshot.params.code = 'private code'
  x.metrics.question = 'private question'
  const e = recordEntry(x, 1000)
  assert.ok(e)
  assert.ok(!JSON.stringify(e).includes('secret'))
  assert.ok(!JSON.stringify(e).includes('private'))
  for (const patch of [
    { key: 'a'.repeat(63) },
    { key: key.toUpperCase() },
    { action: '__proto__' },
    { outcome: '<img>' },
    { metrics: { net: Infinity } },
    { failures: ['constructor'] },
    { next: ['execute-code'] },
    { failures: Array(2) },
    { next: Array(2) },
  ])
    assert.equal(recordEntry({ ...input(), ...patch }), null)
  assert.equal(recordEntry({ ...input(), snapshot: { ...input().snapshot, params: { fast: NaN } } }), null)
})
test('saving defaults off, private or custom summaries never persist or export', () => {
  assert.equal(serializeJournal([row()], false), null)
  const rows = ['private', 'custom'].map((source) =>
    recordEntry(
      { ...input(), snapshot: { ...input().snapshot, source } },
      1000,
      source === 'private' ? 2 : 3,
    ),
  )
  const parsed = parseJournal(serializeJournal([row(), ...rows], true))
  assert.equal(parsed.entries.length, 1)
  assert.equal(parsed.entries[0].origin, 'stored')
  assert.equal(parsed.entries[0].evidence, 'recheck-required')
  for (const patch of [{ symbol: 'csv' }, { strategy: 'custom' }])
    assert.equal(
      parseJournal(
        serializeJournal([recordEntry({ ...input(), snapshot: { ...input().snapshot, ...patch } })], true),
      ).entries.length,
      0,
    )
  assert.equal(
    parseJournal(
      serializeJournal(
        [
          recordEntry({
            ...input(),
            snapshot: { ...input().snapshot, source: 'combined', symbol: 'portfolio', strategy: 'combined' },
          }),
        ],
        true,
      ),
    ).entries.length,
    1,
  )
})
test('corruption, oversized data, duplicate ids and injection are rejected atomically', () => {
  for (const raw of [
    '{',
    'x'.repeat(250001),
    JSON.stringify({ schema: 'other', entries: [] }),
    JSON.stringify({ schema: 'research-journal/1', entries: [row(), row()] }),
    JSON.stringify({ schema: 'research-journal/1', entries: [{ ...row(), id: '<script>' }] }),
    JSON.stringify({ schema: 'research-journal/1', entries: Array(MAX_ENTRIES + 1).fill(row()) }),
  ])
    assert.deepEqual(parseJournal(raw), { entries: [], corrupt: true })
  const x = row()
  x.snapshot.source = 'private'
  assert.ok(parseJournal(JSON.stringify({ schema: 'research-journal/1', entries: [x] })).corrupt)
})
test('history and resume require the full key; text search never makes evidence', () => {
  const e = row()
  assert.ok(canResume(e, key))
  assert.ok(!canResume(e, key.slice(0, 10)))
  assert.ok(!canResume(e, 'b'.repeat(64)))
  assert.equal(filterJournal([e], '', '', '', key).length, 1)
  assert.equal(filterJournal([e], '', '', '', key.slice(0, 10)).length, 0)
  assert.equal(filterJournal([e], '风险').length, 1)
  assert.equal(filterJournal([e], '.*').length, 0)
  assert.equal(filterJournal([e], '', 'verify').length, 0)
  assert.equal(e.evidence, 'recheck-required')
})
test('differences retain missing versus zero and warn on different identity', () => {
  const a = row(),
    b = recordEntry({ ...input(), key: 'b'.repeat(64), metrics: { net: 0 } })
  assert.ok(differences(a, b).some((v) => v.includes('指纹不同')))
  assert.ok(differences(a, b).some((v) => v.includes('fills: 7 → 缺失')))
  assert.ok(differences(a, b).some((v) => v.includes('net: -0.2 → 0')))
})
