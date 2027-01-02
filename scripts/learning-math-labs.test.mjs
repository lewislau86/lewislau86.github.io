import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { createMarkdownRenderer } from 'vitepress'
import {
  mathLabs,
  mathLabsForConcept,
  mathLabForConcept,
  checkMathAnswer,
} from '../docs/.vitepress/theme/learning/mathLabs.ts'

const root = new URL('../', import.meta.url)
const source = new URL('docs/public/math-for-llms/code/tutor-lab.py', root)
const generated = JSON.parse(
  readFileSync(new URL('scripts/data/math-tutor-labs.json', root), 'utf8'),
)
const labs = Object.fromEntries(mathLabs.map((lab) => [lab.id, lab]))
const answers = (id) => labs[id].cases.map((item) => item.answer)
const near = (actual, expected, tolerance = 1e-12) =>
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    actual + ' vs ' + expected,
  )

test('Python source regenerates the exact published material and is independently runnable', () => {
  assert.equal(generated.schema, 'math-tutor-labs/1')
  assert.equal(
    generated.sha256,
    createHash('sha256').update(readFileSync(source)).digest('hex'),
  )
  const result = spawnSync('python3', [source.pathname, '--json'], {
    encoding: 'utf8',
  })
  assert.equal(result.status, 0, result.stderr)
  assert.deepEqual(JSON.parse(result.stdout), mathLabs)
  const check = spawnSync(
    'python3',
    ['scripts/build-math-tutor.py', '--check'],
    { encoding: 'utf8', cwd: root },
  )
  assert.equal(check.status, 0, check.stderr)
  const invalid = spawnSync('python3', [source.pathname, '--lab', 'unknown'], {
    encoding: 'utf8',
  })
  assert.notEqual(invalid.status, 0)
})

test('all 12 micro experiments have three finite, tightly scoped scenarios and actual chapter anchors', async () => {
  assert.equal(mathLabs.length, 12)
  assert.equal(new Set(mathLabs.map((item) => item.id)).size, 12)
  const md = await createMarkdownRenderer(new URL('docs/', root).pathname)
  for (const lab of mathLabs) {
    assert.equal(lab.cases.length, 3)
    assert.equal(new Set(lab.cases.map((item) => item.id)).size, 3)
    assert.ok(
      existsSync(
        new URL('docs' + lab.notebook.replace(/\.html$/, '.md'), root),
      ),
    )
    assert.ok(
      existsSync(
        new URL(
          'docs/public' + lab.notebook.replace(/\.html$/, '.ipynb'),
          root,
        ),
      ),
    )
    for (const lesson of lab.lessons) {
      const [path, fragment] = lesson.url.split('#')
      const file = new URL('docs' + path.replace(/\.html$/, '.md'), root)
      const tokens = md.parse(readFileSync(file, 'utf8'), {
        path: file.pathname,
        relativePath: path.slice(1),
      })
      assert.ok(
        tokens.some(
          (t) =>
            t.type === 'heading_open' &&
            t.attrGet('id') === decodeURIComponent(fragment),
        ),
        lesson.url,
      )
    }
    for (const item of lab.cases) {
      assert.ok(item.input && item.prediction.includes('？'))
      assert.ok(item.assumption && item.explanation && item.steps.length >= 2)
      assert.ok(Number.isFinite(item.answer) && item.tolerance >= 0)
      assert.ok(
        checkMathAnswer(String(item.answer), item.answer, item.tolerance),
      )
      assert.ok(checkMathAnswer(item.result, item.answer, item.tolerance))
      assert.ok(
        !checkMathAnswer(String(item.answer + 1), item.answer, item.tolerance),
      )
      assert.ok(!/NaN|Infinity/.test(JSON.stringify(item)))
    }
  }
})

test('dot products, exact rank, discarded singular value and chain derivatives are computed correctly', () => {
  assert.deepEqual(answers('dot-product'), [4, 2, 0])
  assert.deepEqual(answers('matrix-rank'), [1, 2, 2])
  assert.deepEqual(answers('svd'), [0.5, 1, 2])
  assert.deepEqual(answers('backpropagation'), [-4, 4, 20])
})

test('Bayesian normalization, exact independent enumeration and one-step descent retain their assumptions', () => {
  answers('bayesian-inference').forEach((value, i) =>
    near(value, [4 / 13, 0.5, 0.8][i]),
  )
  assert.deepEqual(answers('expectation-and-moments'), [2, 4, 8])
  assert.deepEqual(answers('gradient-descent'), [1.125, 0, 4.5])
  assert.ok(labs['gradient-descent'].cases[2].answer > 2)
})

test('logarithm units, positive temperature, masked output and epsilon denominator are correct', () => {
  answers('cross-entropy').forEach((value, i) =>
    near(value, -Math.log([0.25, 0.5, 0.75][i])),
  )
  const temperature = answers('attention-temperature')
  assert.ok(
    temperature[0] > temperature[1] &&
      temperature[1] > temperature[2] &&
      temperature[2] > 0.5,
  )
  near(temperature[1], Math.E / (1 + Math.E))
  for (const value of answers('causal-mask'))
    near(value, (2 + 4 * Math.E) / (1 + Math.E))
  answers('normalization-techniques').forEach((value, i) =>
    near(value, -1 / Math.sqrt(1 + [0, 0.00001, 1][i])),
  )
})

test('binary16 rounds each writeback, including updates lost below half an ulp', () => {
  assert.deepEqual(
    answers('floating-point-arithmetic'),
    [1, 1.09765625, 1.09765625],
  )
  assert.notEqual(answers('floating-point-arithmetic')[1], 1.05)
})

test('strict numeric checks reject nondecimal, empty, nonfinite and out-of-tolerance answers', () => {
  for (const raw of [
    '',
    ' ',
    '0x0',
    '1/2',
    'NaN',
    'Infinity',
    '1e999',
    '1,0',
    '1abc',
  ])
    assert.equal(checkMathAnswer(raw, 0, 0.000001), false, raw)
  assert.ok(checkMathAnswer(' -.5 ', -0.5, 0))
  assert.ok(checkMathAnswer('1e-2', 0.01, 0))
  assert.equal(checkMathAnswer('0.5', 0.5, -1), false)
  assert.equal(checkMathAnswer('0.5', 0.5, Infinity), false)
  assert.equal(checkMathAnswer('0.5', NaN, 0.1), false)
})

test('concepts use reviewed micro experiment mappings and unrelated concepts have no fallback', () => {
  assert.equal(mathLabForConcept('mf-vectors').id, 'dot-product')
  assert.equal(mathLabForConcept('mf-attention').id, 'attention-temperature')
  assert.equal(mathLabForConcept('mf-svd').id, 'svd')
  assert.deepEqual(
    mathLabsForConcept('mf-attention').map((item) => item.id),
    ['attention-temperature', 'causal-mask'],
  )
  assert.equal(mathLabForConcept('mf-networks').id, 'normalization-techniques')
  assert.equal(mathLabForConcept('mf-kernels'), undefined)
  assert.equal(mathLabForConcept('unknown'), undefined)
})
