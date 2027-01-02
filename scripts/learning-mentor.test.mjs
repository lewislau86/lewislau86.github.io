import test from 'node:test'
import assert from 'node:assert/strict'
import { parseHistory, weaknesses, variant, validateReview } from '../docs/.vitepress/theme/quant/mentor.ts'
const input = {
  student: {
    hypothesis: '假设提高成本将降低净收益。',
    risk: '净收益为4，但不能证明未来有效。',
    plan: '冻结参数后用未观察数据验证。',
  },
  report: { net: 4, wins: 2, rounds: 3 },
}
const response = () => ({
  version: 1,
  criteria: [
    {
      id: 'hypothesis',
      score: 4,
      max: 5,
      quote: '提高成本将降低净收益',
      evidence: [{ field: 'net', value: 4 }],
      reason: '假设可证伪。',
    },
    {
      id: 'evidence',
      score: 7,
      max: 10,
      quote: '净收益为4',
      evidence: [{ field: 'net', value: 4 }],
      reason: '数据口径准确，但反例不足。',
    },
    {
      id: 'validation',
      score: 4,
      max: 5,
      quote: '冻结参数后用未观察数据验证',
      evidence: [{ field: 'rounds', value: 3 }],
      reason: '仍需指定时间段。',
    },
  ],
  followup: '你准备冻结哪个参数？',
})
test('history rejects malformed entries and bounds memory without storing raw student text', () => {
  assert.deepEqual(
    parseHistory([0, null, { lesson: 8, item: 0, correct: true, source: 'course', at: 1 }]),
    [],
  )
  const record = { lesson: 1, item: 0, correct: false, source: 'course', at: 1 }
  assert.equal(parseHistory(Array(600).fill(record)).length, 500)
  assert.deepEqual(parseHistory([{ ...record, rawAnswer: 'private' }]), [record])
  assert.deepEqual(parseHistory([100, 50, 0]), []) // legacy scores are independent
})
test('diagnosis prioritizes actual errors, then consolidation follows two recent successes', () => {
  const make = (correct) => ({ lesson: 0, item: 1, correct, source: 'practice', at: 1 })
  assert.equal(weaknesses([make(false)], 0)[0].item, 1)
  const weak = weaknesses([make(false), make(true), make(true)], 0)
  assert.equal(weak.find((x) => x.item === 1).mastered, true)
  assert.equal(weak[0].item, 0)
})
test('all seven lessons generate finite one-step variants; numerical scenarios vary', () => {
  for (let lesson = 0; lesson < 7; lesson++)
    for (let item = 0; item < 2; item++) {
      const a = variant(lesson, item, 0),
        b = variant(lesson, item, 3)
      assert.ok(a.prompt && a.hint && a.topic && Number.isFinite(a.answer))
      assert.notEqual(a.prompt, b.prompt)
    }
  assert.equal(variant(1, 1, 0).answer, 5.5)
  assert.equal(variant(6, 0, 0).answer, 11004)
})
test('valid argument review has traceable quotes and exact report evidence', () => {
  assert.deepEqual(validateReview(JSON.stringify(response()), input), response())
})
test('review fails closed on fabricated quotations, data, invalid grading, missing criteria and multiple questions', () => {
  const changes = [
    (x) => (x.criteria[0].quote = '不在学生作答里'),
    (x) => (x.criteria[0].evidence[0].value = 99),
    (x) => (x.criteria[0].evidence[0].field = 'invented'),
    (x) => (x.criteria[0].score = 6),
    (x) => (x.criteria[0].score = 1.5),
    (x) => (x.criteria[0].evidence = []),
    (x) => x.criteria.pop(),
    (x) => (x.criteria[0].id = 'validation'),
    (x) => (x.followup = '为什么？怎么办？'),
    (x) => (x.criteria[0].quote = ''),
  ]
  for (const change of changes) {
    const r = response()
    change(r)
    assert.throws(() => validateReview(JSON.stringify(r), input))
  }
  assert.throws(() => validateReview('unavailable', input))
})
test('review no longer validates after student editing or changed report', () => {
  assert.throws(() =>
    validateReview(JSON.stringify(response()), { ...input, report: { ...input.report, net: 2 } }),
  )
  assert.throws(() =>
    validateReview(JSON.stringify(response()), {
      ...input,
      student: { ...input.student, hypothesis: '另一个假设' },
    }),
  )
})
