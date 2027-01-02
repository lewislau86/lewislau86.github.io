import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  mathConcepts,
  mathChapterSlugs,
  mathChapterForSlug,
} from '../docs/.vitepress/theme/learning/mathConcepts.ts'
import {
  mathQuestions,
  mathQuestionFor,
} from '../docs/.vitepress/theme/learning/mathQuestions.ts'

const read = (path) =>
  readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const sum = (xs) => xs.reduce((s, x) => s + x, 0)
const dot = (a, b) => sum(a.map((x, i) => x * b[i]))
const norm = (a) => Math.sqrt(dot(a, a))
const mean = (xs) => sum(xs) / xs.length
const variance = (xs) =>
  sum(xs.map((x) => (x - mean(xs)) ** 2)) / (xs.length - 1)
const close = (actual, expected, note) =>
  assert.ok(
    Math.abs(actual - expected) < 1e-9,
    `${note} ${actual} != ${expected}`,
  )
const roundGrid = (x) => {
  const scaled = x / 0.25
  const lo = Math.floor(scaled)
  return (
    (scaled - lo === 0.5 ? (lo % 2 ? lo + 1 : lo) : Math.round(scaled)) * 0.25
  )
}
const entropy = (ps) => -sum(ps.map((p) => (p ? p * Math.log2(p) : 0)))
const dft = (xs, k) => [
  sum(xs.map((x, n) => x * Math.cos((-2 * Math.PI * k * n) / xs.length))),
  sum(xs.map((x, n) => x * Math.sin((-2 * Math.PI * k * n) / xs.length))),
]
const sigmoid = (x) => 1 / (1 + Math.exp(-x))
const brier = (ps, ys) => mean(ps.map((p, i) => (p - ys[i]) ** 2))
const ece = (bins) =>
  sum(bins.map(([n, p, acc]) => n * Math.abs(p - acc))) /
  sum(bins.map(([n]) => n))
const quad = (K, c) =>
  dot(
    c,
    K.map((row) => dot(row, c)),
  )
const finiteGradient = (f, x) => (f(x + 1e-5) - f(x - 1e-5)) / 2e-5
const componentCount = (vertices, edges) => {
  const seen = new Set()
  let count = 0
  for (const v of vertices) {
    if (seen.has(v)) continue
    count++
    const queue = [v]
    while (queue.length) {
      const next = queue.shift()
      if (seen.has(next)) continue
      seen.add(next)
      for (const [a, b] of edges)
        if (a === next || b === next) queue.push(a === next ? b : a)
    }
  }
  return count
}
const relu = (x) => Math.max(0, x)
const xorNet = (x, y) => relu(x + y) - 2 * relu(x + y - 1)
const jac = (a, b) =>
  a.filter((x) => b.includes(x)).length / new Set([...a, ...b]).size
const recover = (old, current) => {
  const compatible = Array.from({ length: 10 }, (_, u) => u).filter(
    (u) => !(u < old),
  )
  return compatible.filter((u) => u < current).length / compatible.length
}
const pureEquilibria = (matrix) => {
  let total = 0
  for (let i = 0; i < matrix.length; i++)
    for (let j = 0; j < matrix[i].length; j++) {
      const [u, v] = matrix[i][j]
      if (
        matrix.every((row) => row[j][0] <= u) &&
        matrix[i].every((cell) => cell[1] <= v)
      )
        total++
    }
  return total
}
const tangent = (x, g) => g.map((v, i) => v - x[i] * dot(x, g))
const circleStep = (eta) => {
  const point = [eta, 1]
  return point[0] / norm(point)
}
const unions = (atoms) =>
  new Set(
    Array.from({ length: 2 ** atoms.length }, (_, mask) =>
      atoms
        .filter((_, i) => (mask >> i) & 1)
        .flat()
        .sort()
        .join(','),
    ),
  ).size

// Recompute the fixed inputs using separate elementary implementations. These
// are teaching checks, not model benchmarks or a second copy of the question bank.
const reference = {
  'mf-numbers': [
    roundGrid(1.06),
    roundGrid(1.21),
    roundGrid(1.125),
    roundGrid(1.375),
    [0.1, 0.1, 0.1].reduce((x, step) => roundGrid(x + step), 1),
    roundGrid(1 + 5 * 0.1),
  ],
  'mf-vectors': [
    norm([3, 4]),
    norm([5, 12]),
    dot([1, 2], [3, 4]),
    dot([2, -1], [1, 4]),
    dot([3, 4], [1, 2]) / dot([1, 2], [1, 2]),
    dot([4, 2], [2, 0]) / dot([2, 0], [2, 0]),
  ],
  'mf-svd': [
    Math.max(4, 1),
    Math.max(5, 2),
    1 ** 2,
    2 ** 2,
    4 ** 2 / (4 ** 2 + 1),
    5 ** 2 / (5 ** 2 + 2 ** 2),
  ],
  'mf-derivatives': [
    finiteGradient((x) => x * x, 3),
    finiteGradient((x) => x * x, -2),
    finiteGradient((x) => (3 * x + 1) ** 2, 1),
    finiteGradient((x) => (3 * x + 1) ** 2, 0),
    (2.1 ** 2 - 1.9 ** 2) / 0.2,
    (3.2 ** 2 - 2.8 ** 2) / 0.4,
  ],
  'mf-backprop': [
    2 * 3,
    4 * 5,
    sum([2, 3]),
    sum([2, 4]),
    finiteGradient((w) => (2 * w) ** 2 + (3 * w) ** 2, 1),
    finiteGradient((w) => (2 * w) ** 2 + (3 * w) ** 2, 2),
  ],
  'mf-probability': [
    0.2 / 0.5,
    0.15 / 0.3,
    0.5 * 0.4,
    0.25 * 0.6,
    (0.8 * 0.25) / (0.8 * 0.25 + 0.2 * 0.75),
    (0.9 * 0.5) / (0.9 * 0.5 + 0.1 * 0.5),
  ],
  'mf-testing': [
    Number(0.03 <= 0.05),
    Number(0.08 <= 0.05),
    0.05 / 5,
    0.05 / 10,
    2 ** -4,
    2 ** -5,
  ],
  'mf-descent': [2 * 3, 4 * 2, 3 - 0.1 * 2 * 3, 2 - 0.25 * 2 * 2, 2 / 4, 2 / 8],
  'mf-entropy': [
    entropy([0.5, 0.5]),
    entropy([0.25, 0.25, 0.25, 0.25]),
    -Math.log2(0.25),
    -Math.log2(0.125),
    entropy([0.25, 0.75]),
    entropy([0.5, 0.5]),
  ],
  'mf-numerics': [
    1 / sum([1, 1]),
    1 / sum([1, 1, 1, 1]),
    Math.log(sum([1, 1])),
    Math.log(sum([1, 1, 1])),
    Math.log(sum([1, Math.exp(-1)])),
    Math.log(sum([1, Math.exp(-2)])),
  ],
  'mf-graphs': [
    2 * 3,
    2 * 4,
    ['A', 'B', 'C', 'D'].length - 1,
    ['A', 'B', 'C', 'D', 'E'].length - 1,
    componentCount(
      ['A', 'B', 'C', 'D', 'E'],
      [
        ['A', 'B'],
        ['C', 'D'],
      ],
    ),
    componentCount(
      ['A', 'B', 'C', 'D', 'E', 'F'],
      [
        ['A', 'B'],
        ['B', 'C'],
        ['D', 'E'],
      ],
    ),
  ],
  'mf-kernels': [
    dot([1, Math.SQRT2, 1], [1, 2 * Math.SQRT2, 4]),
    dot([1, -Math.SQRT2, 1], [1, Math.SQRT2, 1]),
    dot([1, 2 * Math.SQRT2, 4], [1, 2 * Math.SQRT2, 4]),
    dot([1, 3 * Math.SQRT2, 9], [1, 3 * Math.SQRT2, 9]),
    quad(
      [
        [1, 2],
        [2, 1],
      ],
      [1, -1],
    ),
    quad(
      [
        [1, 3],
        [3, 1],
      ],
      [1, -1],
    ),
  ],
  'mf-losses': [
    mean([1, 3].map((x) => x ** 2)),
    mean([2, 4].map((x) => x ** 2)),
    9 / 3,
    10 / 4,
    mean([1, 3, 3, 3]),
    mean([2, 4, 4, 4]),
  ],
  'mf-networks': [
    relu(-2),
    relu(3),
    relu(1 + 1 - 1),
    relu(0 + 1 - 1),
    xorNet(1, 1),
    xorNet(1, 0),
  ],
  'mf-attention': [
    8 / Math.sqrt(4),
    12 / Math.sqrt(16),
    mean([2, 4]),
    mean([1, 2, 6]),
    mean([2, 6]),
    mean([2, 4, 6]),
  ],
  'mf-dedup': [
    jac(['a', 'b', 'c'], ['b', 'c', 'd']),
    jac(['a', 'b', 'c', 'd'], ['b', 'c', 'd', 'e']),
    2 / 4,
    3 / 4,
    3 + 4 - 2,
    4 + 5 - 3,
  ],
  'mf-calibration': [
    ece([[10, 0.8, 0.6]]),
    ece([[10, 0.9, 0.7]]),
    brier([0.8, 0.2], [1, 0]),
    brier([0.9, 0.3], [1, 0]),
    ece([
      [5, 0.8, 0.6],
      [5, 0.2, 0.4],
    ]),
    ece([
      [4, 0.9, 1],
      [6, 0.5, 0.5],
    ]),
  ],
  'mf-preferences': [
    sigmoid(Math.log(3)),
    sigmoid(Math.log(4)),
    8 / 2,
    6 / 3,
    sigmoid(Math.log(2)),
    sigmoid(0.5 * Math.log(9)),
  ],
  'mf-reproducibility': [
    0.3 - 0.2,
    0.2 - 0.5,
    mean([0.1, 0.3]),
    mean([0.2, -0.1]),
    variance([1, 3]),
    variance([2, 6]),
  ],
  'mf-fourier': [
    dft([1, 0, 0, 0], 0)[0],
    dft([2, 0, 0, 0], 0)[0],
    dft([1, 1, 1, 1], 1)[0],
    dft([1, -1, 1, -1], 2)[0],
    dft([1, 0, -1, 0], 1)[0],
    dft([0, 1, 0, -1], 1)[1],
  ],
  'mf-generalization': [
    0.05 / 5,
    0.1 / 20,
    Math.sqrt(Math.log(10 / 0.05) / (2 * 100)),
    Math.sqrt(Math.log(20 / 0.1) / (2 * 200)),
    Math.ceil(Math.log(10 / 0.05) / (2 * 0.1 ** 2)),
    Math.ceil(Math.log(20 / 0.1) / (2 * 0.05 ** 2)),
  ],
  'mf-causal': [
    1 - 0,
    0 - 1,
    0.5 * 0.1 + 0.5 * 0.3,
    0.25 * 0.1 + 0.75 * 0.3,
    recover(2, 5),
    recover(3, 7),
  ],
  'mf-games': [
    Math.max(2, 5),
    Math.max(4, 1),
    5 - 2,
    6 - 4,
    pureEquilibria([
      [
        [2, 2],
        [0, 0],
      ],
      [
        [0, 0],
        [1, 1],
      ],
    ]),
    pureEquilibria([
      [
        [2, 2],
        [0, 3],
      ],
      [
        [3, 0],
        [1, 1],
      ],
    ]),
  ],
  'mf-measure': [
    unions([[0], [1]]),
    unions([[0], [1], [2]]),
    unions([
      ['000', '001', '010', '011'],
      ['100', '101', '110', '111'],
    ]),
    unions([
      ['000', '001'],
      ['010', '011'],
      ['100', '101'],
      ['110', '111'],
    ]),
    unions([[0], [1, 2], [3, 4, 5]]),
    unions([[0], [1], [2, 3], [4, 5, 6, 7]]),
  ],
  'mf-manifolds': [
    norm(tangent([1, 0], [3, 4])),
    norm(tangent([0, 1], [3, 4])),
    circleStep(0.5),
    circleStep(1),
    norm(tangent([-1, 0], [-1, 0])),
    norm(tangent([Math.SQRT1_2, Math.SQRT1_2], [-1, 0])),
  ],
}

test('each of the 25 chapters has a reviewed checkpoint, valid source and acyclic prerequisites', () => {
  assert.equal(mathConcepts.length, 25)
  const ids = new Set(mathConcepts.map((c) => c.id))
  assert.equal(ids.size, 25)
  const done = new Set(),
    pending = new Set()
  const visit = (id) => {
    assert.ok(ids.has(id), `missing ${id}`)
    assert.ok(!pending.has(id), `cycle at ${id}`)
    if (done.has(id)) return
    pending.add(id)
    for (const dep of mathConcepts.find((c) => c.id === id).prerequisites)
      visit(dep)
    pending.delete(id)
    done.add(id)
  }
  for (const concept of mathConcepts) {
    visit(concept.id)
    assert.ok(concept.skills.length >= 2)
    assert.ok(concept.difficulty >= 1 && concept.difficulty <= 3)
    for (const source of concept.lessons) {
      const [slug, anchor] = source.url.slice(1).split('#')
      assert.ok(anchor)
      const markdown = read('docs/' + slug.replace(/\.html$/, '.md'))
      assert.ok(
        markdown
          .split('\n')
          .some(
            (line) =>
              /^#{2,3} /.test(line) &&
              line.includes('{#' + decodeURIComponent(anchor) + '}'),
          ),
        source.url,
      )
    }
  }
})

test('all 145 written sections map to their chapter, including notebook URLs, without leaking to other books', () => {
  const groups = JSON.parse(
    read('docs/.vitepress/math-for-llms-sidebar.json'),
  ).filter((group) => group.text.startsWith('第 '))
  let count = 0
  for (let i = 0; i < groups.length; i++)
    for (const item of groups[i].items) {
      if (!item.link) continue
      count++
      assert.equal(mathChapterSlugs[item.link.slice(1)], mathConcepts[i].id)
      assert.equal(
        mathChapterForSlug(item.link + '.html?draft=1#x')?.id,
        mathConcepts[i].id,
      )
      assert.equal(
        mathChapterForSlug(
          item.link.replace('/math-for-llms/', '/math-for-llms/notebooks/'),
        )?.id,
        mathConcepts[i].id,
      )
    }
  assert.equal(Object.keys(mathChapterSlugs).length, count)
  assert.equal(count, 145)
  for (const value of [
    'tinyllm/self-attention',
    '/math-for-llms/',
    'math-for-llms/glossary',
    'math-for-llms/not-written',
  ])
    assert.equal(mathChapterForSlug(value), undefined)
})

test('150 objective answers match independent calculations and each level has a fresh retry', () => {
  assert.equal(mathQuestions.length, 200)
  assert.equal(new Set(mathQuestions.map((q) => q.id)).size, 200)
  for (const concept of mathConcepts) {
    for (let level = 1; level <= 3; level++) {
      const one = mathQuestionFor(concept.id, level, 0),
        two = mathQuestionFor(concept.id, level, 1)
      assert.notEqual(one.prompt, two.prompt)
      for (const q of [one, two]) {
        assert.equal(q.id, `${concept.id}-l${level}-v${q.variant}`)
        assert.ok(Number.isFinite(q.numeric))
        assert.ok(q.tolerance > 0 && q.tolerance <= 1e-4)
        assert.equal(q.hints.length, 2)
        assert.notEqual(q.hints[0], q.hints[1])
        assert.ok(q.explanation.length >= 6)
        assert.equal(q.prerequisite, concept.prerequisites[0] || concept.id)
        close(
          q.numeric,
          reference[concept.id][(level - 1) * 2 + q.variant],
          q.id,
        )
      }
      assert.equal(mathQuestionFor(concept.id, level, 3), two)
    }
  }
})

test('50 open tasks have specific fixed grading references and accurate hard boundary examples', () => {
  const references = new Set()
  for (const c of mathConcepts)
    for (const level of [4, 5]) {
      const q = mathQuestionFor(c.id, level)
      assert.equal(q.numeric, undefined)
      assert.equal(q.id, `${c.id}-l${level}`)
      assert.equal(q.rubric.length, 3)
      assert.ok(new Set(q.rubric).size === 3)
      assert.ok(q.reference.length >= 100 && q.reference.length <= 800)
      for (const item of q.rubric) assert.ok(q.reference.includes(item))
      references.add(q.reference)
    }
  assert.equal(references.size, 50)
  const game = mathQuestionFor('mf-games', 5)
  assert.equal(
    pureEquilibria([
      [
        [0, 0],
        [0, 0],
      ],
      [
        [0, 0],
        [1, 1],
      ],
    ]),
    2,
  )
  assert.ok(game.reference.includes('仍是纯策略均衡'))
  assert.ok(mathQuestionFor('mf-manifolds', 5).reference.includes('非最优驻点'))
  assert.ok(mathQuestionFor('mf-calibration', 4).reference.includes('0.28'))
  assert.ok(mathQuestionFor('mf-generalization', 4).reference.includes('单侧'))
})

test('invalid ids, grades, and variants cannot resolve to a question', () => {
  for (const id of ['unknown', '__proto__', 'mf-absent'])
    assert.equal(mathQuestionFor(id, 1), undefined)
  for (const level of [0, -1, 1.5, 6, NaN, Infinity])
    assert.equal(mathQuestionFor('mf-vectors', level), undefined)
  for (const variant of [-1, 0.5, NaN, Infinity])
    assert.equal(mathQuestionFor('mf-vectors', 1, variant), undefined)
})
