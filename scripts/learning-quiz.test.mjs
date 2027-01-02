import test from 'node:test'
import assert from 'node:assert/strict'
import { build } from 'esbuild'
async function load(file) {
  const b = await build({
    entryPoints: [new URL(`../docs/.vitepress/theme/learning/${file}`, import.meta.url).pathname],
    bundle: true,
    write: false,
    format: 'esm',
    platform: 'node',
  })
  return import(`data:text/javascript;base64,${Buffer.from(b.outputFiles[0].text).toString('base64')}`)
}
const m = await load('mastery.ts'),
  q = await load('questions.ts')
const day = 86400000,
  id = 'softmax'
const attempt = (level, extra = {}) => ({
  conceptId: id,
  questionId: `softmax-l${level}-v0`,
  level,
  correct: true,
  hinted: false,
  ...extra,
})
test('all reviewed concepts have five levels, objective retries and explicit open rubrics', () => {
  for (const id of m.CONCEPT_IDS)
    for (let l = 1; l <= 5; l++) {
      const x = q.questionFor(id, l)
      assert.ok(x)
      if (l <= 3) {
        const answer = x.numeric ?? x.answer
        assert.equal(q.grade(x, answer), true)
        assert.equal(q.grade(x, '0'), false)
        assert.equal(q.grade(x, answer + 123), false)
        const retry = q.questionFor(id, l, 1)
        if (l === 3) {
          assert.notEqual(retry.prompt, x.prompt)
          assert.equal(q.grade(x, answer + 0.00001), true)
        } else assert.notEqual(retry.prompt, x.prompt)
        assert.equal(q.grade(retry, retry.numeric ?? retry.answer), true)
      } else {
        assert.equal(q.grade(x, 'arbitrary code'), null)
        assert.ok(x.rubric.length >= 3)
      }
    }
})
test('reading alone, hints, and self-assessment cannot produce independent mastery', () => {
  assert.equal(m.stateOf(m.emptyProgress(), id), 'new')
  let p = m.emptyProgress()
  for (let l = 1; l <= 3; l++) p = m.recordAttempt(p, attempt(l, { hinted: true }), day)
  p = m.recordLab(p, id, day)
  assert.equal(m.stateOf(p, id), 'learning')
  assert.equal(m.levelOf(p, id), 1)
  for (let l = 1; l <= 3; l++) p = m.recordAttempt(p, attempt(l), day + 1)
  assert.equal(m.levelOf(p, id), 1, 'immediate retry after a hint is not independent evidence')
  for (let l = 1; l <= 3; l++) p = m.recordAttempt(p, attempt(l, { selfAssessed: true }), day)
  assert.equal(m.levelOf(p, id), 1)
})
test('mastery requires levels, lab, and independent spaced review', () => {
  let p = m.emptyProgress()
  for (let l = 1; l <= 3; l++) p = m.recordAttempt(p, attempt(l), day)
  assert.equal(m.levelOf(p, id), 4)
  assert.equal(m.hasLab(p, id), false)
  p = m.recordLab(p, id, day)
  assert.equal(m.levelOf(p, id), 5)
  assert.equal(m.stateOf(p, id), 'learning')
  const before = m.dueAt(p, id)
  p = m.recordAttempt(p, attempt(3), day + 100)
  assert.ok(m.dueAt(p, id) < before + 1000, 'same-day repetitions do not multiply spacing')
  p = m.recordAttempt(p, attempt(2), day * 2)
  assert.equal(m.stateOf(p, id), 'mastered')
  p = m.recordAttempt(p, attempt(2, { correct: false }), day * 3)
  assert.equal(m.stateOf(p, id), 'weak')
  assert.equal(m.isDue(p, id, day * 4), true)
})
test('import rejects malformed attempts and unsafe timestamps; merge is stable and immutable', () => {
  const bad = {
    version: 1,
    concepts: {
      softmax: {
        attempts: [
          attempt(1, { at: Infinity }),
          attempt(1, { at: 1e30 }),
          attempt(1, { at: 1, questionId: 'x'.repeat(121) }),
          attempt(8, { at: 1 }),
        ],
      },
    },
  }
  assert.equal(m.parseProgress(bad).concepts.softmax.attempts.length, 0)
  assert.deepEqual(m.parseProgress({ version: 2 }), m.emptyProgress())
  const a = m.recordAttempt(m.emptyProgress(), attempt(1), day),
    b = m.recordLab(a, id, day * 2)
  const merged = m.mergeProgress(a, b)
  assert.equal(merged.concepts[id].attempts.length, 1)
  assert.equal(m.hasLab(a, id), false)
  assert.equal(m.hasLab(merged, id), true)
  assert.deepEqual(m.mergeProgress(a, b), m.mergeProgress(b, a))
})
test('adaptive entry reviews objective evidence and alternates content from history', () => {
  let p = m.emptyProgress()
  assert.deepEqual(m.practiceStart(p, id), { level: 1, variant: 0 })
  for (let l = 1; l <= 3; l++) p = m.recordAttempt(p, attempt(l), day)
  p = m.recordLab(p, id, day)
  assert.deepEqual(m.practiceStart(p, id), { level: 3, variant: 1 })
  p = m.recordAttempt(p, attempt(3, { correct: false }), day * 2)
  assert.equal(m.practiceStart(p, id).level, 2)
  assert.equal(m.practiceStart(p, id, true).level, 2)
})
test('hints do not reveal worked answers and prerequisite recommendations match graph', async () => {
  const { allConcepts: concepts } = await load('tracks.ts')
  for (const question of q.questions) {
    const prerequisites = concepts.find((c) => c.id === question.conceptId).prerequisites
    assert.equal(question.prerequisite, prerequisites[0] || question.conceptId)
    assert.equal(question.hints.length, 2)
    assert.notEqual(question.hint, question.explanation)
  }
})
