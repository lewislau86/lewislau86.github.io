import test from 'node:test'
import assert from 'node:assert/strict'
import { tutorPayload, chat } from '../docs/.vitepress/theme/reader/readerAi.ts'
test('the browser only sends a separately opted-in summary', () => {
  assert.deepEqual(tutorPayload(), {})
  assert.deepEqual(tutorPayload({ mode: 'guide', learningHint: '秘密' }), { tutorMode: 'guide' })
  assert.deepEqual(tutorPayload({ mode: 'guide', learningHint: '公开摘要', shareLearningHint: true }),
    { tutorMode: 'guide', shareLearningHint: true, learningHint: '公开摘要' })
  assert.throws(() => tutorPayload({ mode: 'invalid' }))
})
test('teaching cannot invoke a private paid session', async () => {
  let called = false
  await assert.rejects(chat({}, '问题', [], { ask() { called = true } }, new AbortController().signal,
    () => {}, undefined, { mode: 'lab' }), /免费模型/)
  assert.equal(called, false)
})
