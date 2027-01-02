import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { prompts, recallCards } from './reader-recall.mjs'
import { gradingMessages } from '../workers/reader-ai/grading.mjs'
import { BOOKS } from '../docs/.vitepress/theme/reader/books.ts'
import { trackFor } from '../docs/.vitepress/theme/learning/tracks.ts'
import { studyScope } from '../docs/.vitepress/theme/reader/studyScope.ts'

const read = name => JSON.parse(readFileSync(new URL('../docs/public/reader-rag/' + name + '.json', import.meta.url)))
const entries = read('learning')
const chapter = slug => read(entries.find(e => e.slug === slug).hash)
const answer = '键值缓存可以复用历史 token 的键和值。'
const source = { text: '导言。\n\n' + answer + '\n\n下一段。', anchor: 'cache' }
const prompt = { question: '键值缓存可以复用哪些计算结果？', match: '复用历史 token' }

test('a recall prompt follows its original paragraph and anchor when sections move', () => {
  const other = { text: '别的段落。', anchor: 'another' }
  for (const parts of [[source, other], [other, source]]) {
    assert.deepEqual(recallCards('demo/intro', parts, [prompt]), [
      { question: prompt.question, answer, anchor: 'cache', recall: true },
    ])
  }
  assert.deepEqual(recallCards('demo/new', [source]), [])
})

test('missing, ambiguous and unlinked recall sources fail the build', () => {
  for (const parts of [[], [source, source], [{ ...source, text: answer + '\n\n' + answer }], [{ text: answer }]]) {
    assert.throws(() => recallCards('demo/intro', parts, [prompt]), /Check recall source for demo\/intro/)
  }
})

test('published recall questions have one focused prompt and one verifiable source each', () => {
  const found = new Set()
  for (const entry of entries) {
    const lesson = read(entry.hash)
    const cards = lesson.quiz.filter(q => q.recall)
    if (!cards.length) continue
    found.add(entry.slug)
    assert.ok(cards.length <= 3 && cards.length === lesson.quiz.length, entry.slug)
    assert.equal(new Set(cards.map(q => q.question)).size, cards.length, entry.slug)
    assert.deepEqual(cards.map(({ id, ...card }) => card), recallCards(entry.slug, lesson.parts))
    for (const card of cards) {
      assert.match(card.question, /^[^？?]+？$/)
      assert.doesNotMatch(card.question, /概括|举一个例子|总结整|分析.*联系/)
      assert.ok(lesson.parts.some(p => p.anchor === card.anchor && p.text.split('\n\n').includes(card.answer)), entry.slug)
      const messages = gradingMessages(lesson, { cardId: card.id, answer: '我的答案' })
      assert.equal(JSON.parse(messages[1].content).回忆题原文, card.answer)
    }
  }
  assert.deepEqual(found, new Set(prompts.keys()))
})

test('TinyLLM setup tests version, virtual environment, CPU and filename separately', () => {
  const lesson = chapter('tinyllm/setup')
  assert.equal(lesson.quiz.length, 4)
  const topics = [[/3\.9\.18/, /3\.10/], [/新终端.*torch/, /激活.*\.venv/], [/CPU.*CUDA/, /不需要/], [/first-run\.ipynb/, /first-run\.py/]]
  lesson.quiz.forEach((q, i) => {
    assert.ok(!q.recall)
    assert.match(q.question, /^[^？?]+？$/)
    assert.match(q.question, topics[i][0])
    assert.match(q.answer, topics[i][1])
    assert.ok(gradingMessages(lesson, { cardId: q.id, answer: '回答' }))
  })
})

test('introductory exercises supply context when opened directly from the course index', () => {
  const quick = chapter('tinyllm/quickstart').quiz
  assert.equal(quick.length, 6)
  for (const q of quick) {
    assert.match(q.question, /^[^？?]+？$/)
    assert.doesNotMatch(q.question, /步骤 [0-9]+ 里|更好还是更差/)
  }
  assert.match(quick[3].question, /6\.223、6\.336、8\.745/)
  assert.match(quick[3].answer, /第 100 步/)
  assert.match(chapter('tinyllm/tensors-and-autograd').quiz[2].question, /L=\(wx-t\)\^2/)
  assert.match(chapter('math-for-llms/matrix-operations').quiz[2].question, /7 行.*2 个特征.*3×2/)
})

test('book indexes, lessons and notebooks stay in their own course including aliases', () => {
  for (const [prefix, name] of BOOKS) {
    const expected = entries.filter(e => prefix === '/post-training/' ? e.slug.startsWith('post-training/') : e.book === name)
    assert.ok(expected.length, prefix)
    for (const path of [prefix, prefix + 'index.html', prefix.slice(1) + 'index.md', prefix + 'lesson.md']) {
      const scope = studyScope(path)
      assert.equal(scope.name, name)
      assert.equal(scope.home, false)
      assert.deepEqual(entries.filter(scope.includes), expected, path)
    }
  }
  assert.equal(studyScope('tinyllm/notebooks/self-attention.md').slug, 'tinyllm/self-attention')
  assert.equal(studyScope('math-for-llms/notebooks/attention.html').slug, 'math-for-llms/attention')
  const home = studyScope('index.md')
  assert.equal(home.home, true)
  assert.equal(entries.filter(home.includes).length, entries.length)
  assert.equal(new Set(entries.filter(studyScope('post-training/index.md').includes).map(e => e.book)).size, 3)
})

test('home and unrelated books never inherit a default learning track', () => {
  for (const path of ['/', 'index.md', '/index.html', 'about.md', 'burn/index.md']) {
    assert.equal(trackFor(studyScope(path).slug), undefined, path)
  }
  for (const [path, title] of [
    ['tinyllm/self-attention.md', 'Attention 专题'],
    ['tinyllm/notebooks/self-attention.md', 'Attention 专题'],
    ['math-for-llms/attention.md', '数学推导与验证'],
    ['nautilus-trader/index.md', '订单回放专题'],
  ]) assert.equal(trackFor(studyScope(path).slug)?.title, title)
})
