import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import {
  labs,
  runLab,
  softmax,
  compareScaling,
  onlineAttention,
  checkNumber,
} from '../docs/.vitepress/theme/learning/experiments.ts'
import { concepts } from '../docs/.vitepress/theme/learning/concepts.ts'
import { emptyProgress, recordAttempt, recordLab } from '../docs/.vitepress/theme/learning/mastery.ts'
import { emptyStudy, mergeStudy, parseStudy } from '../docs/.vitepress/theme/reader/study.ts'
import { plan, stats } from '../docs/.vitepress/theme/learning/path.ts'
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-10, a + ' vs ' + b)
test('every reviewed point has a runnable lab with valid notebook links and finite challenges', () => {
  assert.deepEqual(
    Object.keys(labs),
    concepts.map((c) => c.id),
  )
  for (const [id, lab] of Object.entries(labs)) {
    assert.ok(existsSync(new URL('../docs/' + lab.notebook + '.md', import.meta.url)))
    assert.ok(existsSync(new URL('../docs/public/' + lab.notebook + '.ipynb', import.meta.url)))
    for (const value of lab.values) {
      const result = runLab(id, value)
      assert.ok(result.challenge && Number.isFinite(result.answer))
      assert.ok(!/NaN|Infinity/.test(JSON.stringify(result.rows)))
      assert.ok(checkNumber(result.answer.toFixed(4), result.answer))
      assert.ok(!checkNumber(String(result.answer + 1), result.answer))
      if (result.weights)
        close(
          result.weights.reduce((a, b) => a + b),
          1,
        )
    }
  }
  for (const invalid of ['', ' ', '0x0', 'NaN', 'Infinity']) assert.equal(checkNumber(invalid, 0), false)
  assert.throws(() => runLab('flash-attention', 0))
})
test('scaling shares inputs, divides variance by d or d² and measures softmax sensitivity', () => {
  for (const d of labs['attention-scaling'].values) {
    const [plain, root, linear] = compareScaling(d)
    assert.deepEqual(plain.dots, root.dots)
    assert.deepEqual(root.dots, linear.dots)
    close(plain.variance / d, root.variance)
    close(plain.variance / d ** 2, linear.variance)
    assert.ok(root.variance > 0.85 && root.variance < 1.15)
    assert.ok(plain.entropy < root.entropy && root.entropy < linear.entropy)
    assert.ok(plain.gradient < root.gradient && root.gradient < linear.gradient)
  }
})
test('stable softmax, causal masking, cache accounting and exact online rescaling', () => {
  close(softmax([10000, 10000])[0], 0.5)
  for (const n of labs['causal-mask'].values) assert.equal(runLab('causal-mask', n).weights[2], 0)
  assert.equal(runLab('kv-cache', 8).answer, 45 - 9)
  const x = [-1000, 0, 1000, 1001, 992],
    v = [-1, 4, 3, -5, 11]
  const full = softmax(x).reduce((y, p, i) => y + p * v[i], 0)
  for (const n of [1, 2, 3, 4, 5, 8]) close(onlineAttention(x, v, n).value, full)
  assert.throws(() => onlineAttention(x, v, 0))
})
test('Python project accepts the downloadable reference and rejects missing masks or scaling', () => {
  const file = new URL('../docs/public/learning/attention.py', import.meta.url)
  const python = spawnSync('python3', [file.pathname], { encoding: 'utf8' })
  assert.equal(python.status, 0, python.stderr)
  assert.match(python.stdout, /全部通过/)
  const smoke = spawnSync(
    'python3',
    [
      '-c',
      `
import runpy
module = runpy.run_path("docs/public/learning/attention.py")
check, attention = module['check'], module['attention']
for faulty in (
    lambda q,k,v,c: attention(q,k,v,False),
    lambda q,k,v,c: attention([[x*len(row)**.5 for x in row] for row in q],k,v,c)
):
    try:
        check(faulty)
    except AssertionError:
        continue
    raise RuntimeError("Incorrect output accepted")
`,
    ],
    { encoding: 'utf8' },
  )
  assert.equal(smoke.status, 0, smoke.stderr)
})
test('new, remedial, lab, due and merged local-only study paths', () => {
  const id = 'attention-scaling',
    day = 86400000
  const attempt = (level, correct = true) => ({
    conceptId: id,
    questionId: id + '-l' + level + '-v0',
    level,
    correct,
    hinted: false,
  })
  let p = emptyProgress()
  assert.equal(plan(p)[0].id, 'dot-product')
  p = recordAttempt(p, attempt(2, false), day)
  assert.equal(plan(p, day)[0].action, 'lesson')
  assert.equal(stats(p, day).weak, 1)
  for (const l of [1, 2, 3]) p = recordAttempt(p, attempt(l), day + 5)
  assert.equal(plan(p, day + 6)[0].action, 'lab')
  p = recordLab(p, id, day + 7)
  const old = emptyStudy()
  const entry = { ...old, progress: p, projectAt: day }
  const parsed = parseStudy(JSON.stringify({ ...entry, code: 'NEVER_STORE', draft: 'NEVER_STORE' }))
  const merged = mergeStudy(old, parsed)
  assert.equal(merged.projectAt, day)
  assert.equal(stats(merged.progress, day + 8).labs, 1)
  assert.deepEqual(mergeStudy(merged, parsed), merged)
  assert.deepEqual(parseStudy(JSON.stringify(old)), old)
  assert.doesNotMatch(JSON.stringify(merged), /NEVER_STORE/)
  assert.equal(plan(merged.progress, 3 * day)[0].reason, '到期复习')
})

test('all learning components compile as Vue single-file components', async () => {
  const { parse, compileScript, compileTemplate } = await import('vue/compiler-sfc')
  const { globSync, readFileSync } = await import('node:fs')
  for (const filename of globSync('docs/.vitepress/theme/learning/*.vue')) {
    const { descriptor, errors } = parse(readFileSync(filename, 'utf8'), {filename})
    assert.deepEqual(errors, [], filename)
    const id = 'learning'
    const script = compileScript(descriptor, {id})
    const compiled = compileTemplate({filename, id, source:descriptor.template.content, isProd:true,
      compilerOptions:{ bindingMetadata:script.bindings, expressionPlugins:['typescript'] }})
    assert.deepEqual(compiled.errors, [], filename)
  }
})
