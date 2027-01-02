import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { concepts } from '../docs/.vitepress/theme/learning/concepts.ts'
import { allConcepts } from '../docs/.vitepress/theme/learning/tracks.ts'
import { conceptLevels } from '../docs/.vitepress/theme/learning/graph.ts'
import {
  learningEntries,
  buildLearningData,
  validateConceptLinks,
  validatePrerequisiteCycles,
} from './build-learning-data.mjs'

test('ten reviewed Attention concepts are topological and have cross-book sources', () => {
  assert.deepEqual(
    concepts.map((c) => c.id),
    [
      'dot-product',
      'matrix-multiply',
      'variance',
      'softmax',
      'qkv',
      'attention-scaling',
      'causal-mask',
      'multi-head',
      'kv-cache',
      'flash-attention',
    ],
  )
  const seen = new Set()
  for (const c of concepts) {
    c.prerequisites.forEach((id) => assert.ok(seen.has(id)))
    assert.ok(c.lessons.some((l) => l.url.startsWith('/math-for-llms/')))
    assert.ok(c.lessons.length >= 2)
    seen.add(c.id)
  }
  assert.equal(conceptLevels(concepts).get('dot-product'), 0)
})
test('DAG rejects unknown IDs, duplicate IDs and cycles', () => {
  assert.throws(
    () => conceptLevels([{ id: 'a', prerequisites: ['missing'] }]),
    /Unknown/,
  )
  assert.throws(
    () =>
      conceptLevels([
        { id: 'a', prerequisites: [] },
        { id: 'a', prerequisites: [] },
      ]),
    /Duplicate/,
  )
  assert.throws(
    () =>
      conceptLevels([
        { id: 'a', prerequisites: ['b'] },
        { id: 'b', prerequisites: ['a'] },
      ]),
    /cycle/,
  )
})
test('recommendations use same-book earlier explicit prerequisites and preserve chapter order', () => {
  const manifest = [
    { slug: 'a', book: 'X', prerequisites: ['b'], count: 1 },
    { slug: 'z', book: 'Y' },
    { slug: 'b', book: 'X', prerequisites: ['a', 'z'] },
  ]
  const entries = learningEntries(manifest, [])
  assert.deepEqual(
    entries.map((e) => e.slug),
    ['a', 'z', 'b'],
  )
  assert.deepEqual(entries[0].prerequisites, [])
  assert.deepEqual(entries[2].prerequisites, ['a'])
  assert.equal(entries[0].next, 'b')
  assert.equal(entries[1].next, undefined)
  assert.throws(
    () =>
      validatePrerequisiteCycles([
        { slug: 'a', prerequisites: ['b'] },
        { slug: 'b', prerequisites: ['a'] },
      ]),
    /cycle/,
  )
})
test('reviewed lesson anchors must actually occur in indexed chapter content', () => {
  assert.throws(
    () =>
      validateConceptLinks(
        [{ slug: 'a' }],
        () => ({ parts: [{ anchor: 'real' }] }),
        [{ lessons: [{ url: '/a.html#invented' }] }],
      ),
    /anchor/,
  )
})
test('all site entries and pilot anchors align with actual generated RAG', () => {
  const dir = new URL('../docs/public/reader-rag/', import.meta.url)
  const entries = buildLearningData(dir.pathname)
  const manifest = JSON.parse(
    readFileSync(new URL('manifest.json', dir), 'utf8'),
  )
  assert.equal(entries.length, manifest.length)
  assert.deepEqual(
    entries.map((e) => e.slug),
    manifest.map((e) => e.slug),
  )
  assert.deepEqual(
    entries.find((e) => e.slug === 'math-for-llms/attention').conceptIds,
    [
      'matrix-multiply',
      'variance',
      'softmax',
      'qkv',
      'attention-scaling',
      'causal-mask',
      'multi-head',
      'kv-cache',
      'flash-attention',
      'mf-attention',
    ],
  )
  assert.deepEqual(
    entries.find((e) => e.slug === 'tinyllm/self-attention').conceptIds,
    [
      'dot-product',
      'qkv',
      'attention-scaling',
      'causal-mask',
      'multi-head',
      'flash-attention',
    ],
  )
  assert.deepEqual(
    entries.find((e) => e.slug === 'mini-redis/tokio-server')?.conceptIds ?? [],
    [],
  )
})

test('preset tutor grounds each concept in its reviewed sections before lexical matches', async () => {
  const { candidates, lessonSources } =
    await import('../docs/.vitepress/theme/reader/readerSearch.ts')
  const dir = new URL('../docs/public/reader-rag/', import.meta.url)
  const read = (name) =>
    JSON.parse(readFileSync(new URL(name + '.json', dir), 'utf8'))
  const manifest = read('manifest')
  for (const c of allConcepts) {
    const query = {
      question: '请指导我学习' + c.name,
      quote: c.summary,
      path: '/',
      lessons: c.lessons.map((l) => l.url),
    }
    const chapters = candidates(manifest, query).map((e) => ({
      ...read(e.hash),
      hash: e.hash,
    }))
    const ids = lessonSources(chapters, query)
    assert.ok(ids.length <= 3)
    const urls = ids.map((id) => {
      const [hash, i] = id.split(':')
      const doc = chapters.find((e) => e.hash === hash)
      return '/' + doc.slug + '.html#' + encodeURIComponent(doc.parts[i].anchor)
    })
    assert.deepEqual(urls.slice(0, c.lessons.length), query.lessons)
  }
})
