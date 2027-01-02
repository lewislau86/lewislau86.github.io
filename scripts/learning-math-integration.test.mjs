import test from 'node:test'
import assert from 'node:assert/strict'
import { mathConcepts } from '../docs/.vitepress/theme/learning/mathConcepts.ts'
import { mathRoutes, mathRouteConcepts } from '../docs/.vitepress/theme/learning/mathRoutes.ts'
import {
  allConcepts,
  mathTrack,
  replayTrack,
  attentionTrack,
  trackFor,
} from '../docs/.vitepress/theme/learning/tracks.ts'
import { questions } from '../docs/.vitepress/theme/learning/questions.ts'
import {
  CONCEPT_IDS,
  emptyProgress,
  recordAttempt,
  recordLab,
  parseProgress,
  levelOf,
  stateOf,
} from '../docs/.vitepress/theme/learning/mastery.ts'
import { emptyStudy, parseStudy, mergeStudy } from '../docs/.vitepress/theme/reader/study.ts'
import { plan } from '../docs/.vitepress/theme/learning/path.ts'

const attempt = (id, level = 1, extra = {}) => ({
  conceptId: id,
  questionId: id + '-l' + level + (level <= 3 ? '-v0' : ''),
  level,
  correct: true,
  hinted: false,
  ...extra,
})

test('math goal routes include each target and its complete prerequisite closure in book order', () => {
  for (const route of mathRoutes) {
    const selected = mathRouteConcepts(route.id, mathConcepts)
    const ids = selected.map((c) => c.id)
    assert.equal(new Set(ids).size, ids.length)
    for (const target of route.targets) assert.ok(ids.includes(target), route.id + ': ' + target)
    for (const c of selected) {
      for (const prereq of c.prerequisites) {
        assert.ok(ids.includes(prereq), route.id + ': missing ' + prereq)
        assert.ok(ids.indexOf(prereq) < ids.indexOf(c.id))
      }
    }
    assert.deepEqual(
      ids,
      mathConcepts.filter((c) => ids.includes(c.id)).map((c) => c.id),
    )
    const steps = plan(emptyProgress(), 1000, selected)
    assert.deepEqual(
      steps.map((s) => s.id),
      ids,
    )
  }
  assert.equal(mathRouteConcepts('all', mathConcepts), mathConcepts)
  assert.equal(mathRouteConcepts('unknown', mathConcepts), mathConcepts)
  assert.ok(mathRouteConcepts('attention', mathConcepts).length < mathConcepts.length)
})

test('math track, progress whitelist and question bank agree without changing existing tracks', () => {
  assert.equal(trackFor('math-for-llms/attention'), mathTrack)
  assert.equal(trackFor('math-for-llms/notebooks/attention'), mathTrack)
  assert.equal(trackFor('nautilus-trader/overview'), replayTrack)
  assert.equal(trackFor('tinyllm/attention'), attentionTrack)
  assert.equal(mathTrack.projectKey, 'mathAt')
  assert.equal(replayTrack.projectKey, 'replayAt')
  assert.equal(attentionTrack.projectKey, 'projectAt')
  assert.equal(new Set(CONCEPT_IDS).size, 45)
  assert.deepEqual(new Set(CONCEPT_IDS), new Set(allConcepts.map((c) => c.id)))
  const mathBank = questions.filter((q) => q.conceptId.startsWith('mf-'))
  assert.equal(mathBank.length, 200)
  assert.equal(new Set(questions.map((q) => q.id)).size, questions.length)
  for (const concept of mathConcepts) {
    assert.deepEqual(
      new Set(mathBank.filter((q) => q.conceptId === concept.id).map((q) => q.level)),
      new Set([1, 2, 3, 4, 5]),
    )
  }
})

test('legacy study records roundtrip and math completion remains independent', () => {
  const old = { ...emptyStudy(), projectAt: 1000, replayAt: 2000 }
  assert.deepEqual(parseStudy(JSON.stringify(old)), old)
  const current = { ...old, mathAt: 3000 }
  assert.deepEqual(parseStudy(JSON.stringify(current)), current)
  for (const invalid of [-1, 0, 1.5, '3000', 8640000000000000, null]) {
    const cleaned = parseStudy(JSON.stringify({ ...old, mathAt: invalid }))
    assert.equal(cleaned.mathAt, undefined)
    assert.equal(cleaned.projectAt, 1000)
    assert.equal(cleaned.replayAt, 2000)
  }
})

test('merging exported records preserves all three tracks and does not mutate its inputs', () => {
  let p = emptyProgress()
  p = recordAttempt(p, attempt('dot-product'), 1000)
  p = recordAttempt(p, attempt('nt-time'), 2000)
  let m = recordAttempt(emptyProgress(), attempt('mf-vectors'), 3000)
  m = recordLab(m, 'mf-vectors', 4000)
  const a = { ...emptyStudy(), progress: p, projectAt: 9000, replayAt: 7000 }
  const b = { ...emptyStudy(), progress: m, mathAt: 8000, projectAt: 5000 }
  const before = JSON.stringify([a, b])
  const merged = parseStudy(JSON.stringify(mergeStudy(a, b)))
  assert.equal(JSON.stringify([a, b]), before)
  assert.equal(merged.projectAt, 9000)
  assert.equal(merged.replayAt, 7000)
  assert.equal(merged.mathAt, 8000)
  assert.deepEqual(
    Object.keys(merged.progress.concepts).sort(),
    ['dot-product', 'nt-time', 'mf-vectors'].sort(),
  )
  assert.equal(merged.progress.concepts['mf-vectors'].labAt, 4000)
  assert.deepEqual(mergeStudy(merged, merged), merged)
})

test('math mastery requires objective answers and spaced practice; invalid cross-concept attempts are removed', () => {
  const id = 'mf-vectors'
  let p = recordAttempt(emptyProgress(), attempt(id, 5, { selfAssessed: true }), 1000)
  assert.equal(levelOf(p, id), 1)
  p = recordLab(p, id, 2000)
  assert.notEqual(stateOf(p, id), 'mastered')
  for (const level of [1, 2, 3]) p = recordAttempt(p, attempt(id, level), 3000 + level)
  assert.equal(levelOf(p, id), 5)
  assert.notEqual(stateOf(p, id), 'mastered')
  p = recordAttempt(p, attempt(id), 86400000 + 4000)
  assert.equal(stateOf(p, id), 'mastered')
  assert.deepEqual(parseProgress(JSON.parse(JSON.stringify(p))), p)
  const dirty = structuredClone(p)
  dirty.concepts[id].attempts.push({ ...attempt('mf-svd'), at: 90000000 })
  dirty.concepts[id].attempts.push({ ...attempt(id), questionId: 'mf-svd-l1-v0', at: 90000000 })
  assert.deepEqual(parseProgress(dirty), p)
})

test('weak math target schedules its prerequisite inside the selected route', () => {
  const selected = mathRouteConcepts('attention', mathConcepts)
  const target = selected.find((c) => c.id === 'mf-attention')
  const p = recordAttempt(emptyProgress(), attempt(target.id, 2, { correct: false }), 1000)
  const steps = plan(p, 2000, selected)
  const prerequisiteStep = steps.find((s) => target.prerequisites.includes(s.id))
  assert.ok(prerequisiteStep)
  assert.equal(prerequisiteStep.action, 'lesson')
  assert.match(prerequisiteStep.reason, /前置知识/)
  assert.ok(steps.every((s) => selected.some((c) => c.id === s.id)))
})
