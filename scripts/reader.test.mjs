import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { candidates, createSearch } from '../docs/.vitepress/theme/reader/readerSearch.ts'
import { checkCitations } from '../docs/.vitepress/theme/reader/readerAi.ts'
import { emptyStudy, parseStudy, record } from '../docs/.vitepress/theme/reader/study.ts'
import { reference } from '../workers/reader-ai/sources.mjs'

const load = file => JSON.parse(readFileSync(new URL('../docs/public/reader-rag/' + file + '.json', import.meta.url)))
const entries = load('manifest')
function retrieve(question, path = '/', quote = '', previous = '') {
  const q = { question, quote, path, previous }
  const chapters = candidates(entries, q).map(e => ({ ...load(e.hash), hash: e.hash }))
  return createSearch(chapters)(q).map(id => reference(id, chapters.find(c => c.hash === id.split(':')[0])))
}

test('spoken math questions lead to the exact derivation, preserving TeX and the implementation', () => {
  const path = '/tinyllm/self-attention.html'
  for (const q of ['为什么 Q 和 K 相乘后要除以根号 d', '根号 d 是干嘛的', '为什么注意力点积要除以 √dₖ，而不是 dₖ？']) {
    const results = retrieve(q, path)
    assert.equal(results[0].url, '/math-for-llms/attention.html#scale')
    assert.match(results[0].text, /\\sqrt\{d_k\}/)
  }
  const prior = '注意力为什么要除以根号 d？'
  const refs = retrieve('再举个例子', path, '', prior)
  assert.equal(refs[0].url, '/math-for-llms/attention.html#scale')
  assert.ok(refs.some(s => s.url.startsWith(path + '#')))
  assert.ok(retrieve('', path, '注意力的因果掩码').length)
})

test('whole-site top three retrieval and abstention fixtures', () => {
  for (const [q, expected] of [
    ['交叉熵和困惑度有什么关系？', '/math-for-llms/cross-entropy.html#ppl'],
    ['RoPE 为什么能表示相对位置？', '/tinyllm/position-encoding.html'],
    ['Agentgateway 如何审核工具调用？', '/qwen3guard/gateway-architecture.html'],
    ['OpenCode 的记忆管理怎么做？', '/opencode-source/memory-overview.html'],
    ['TinyZero 如何进行自我对弈？', '/tinyzero/'],
    ['mini-redis 里的过期键怎么清理？', '/mini-redis/expiration.html'],
    ['Burn 的反向传播和 PyTorch 有什么区别？', '/burn/autodiff.html'],
    ['RSI 自我改进怎么验证？', '/learn-agent-rust/agent-rsi.html'],
    ['GRPO 怎么计算优势？', '/post-training/'],
    ['KV Cache 缓存了什么？', '/thinking-and-acting/attention-math.html'],
  ]) assert.ok(retrieve(q).some(s => s.url.startsWith(expected)), q)
  for (const q of ['明天北京会下雨吗', '红烧鱼怎么做', '今天适合买什么股票？']) {
    assert.deepEqual(retrieve(q), [])
  }
})

test('citation checking preserves code and formulas, rejects unknown IDs', () => {
  const result = checkCitations('证据 [1,2] [42] 和 `a[9]` 以及 $a[9]$', 2)
  assert.equal(result.answer, '证据 [1][2]  和 `a[9]` 以及 $a[9]$')
  assert.ok(result.warning)
  assert.ok(checkCitations('没有来源', 1).warning)
  assert.equal(checkCitations('[1]', 1).warning, '')
})

test('quiz extraction, prerequisites, metadata-only and fallback review', () => {
  const get = slug => load(entries.find(e => e.slug === slug).hash)
  assert.ok(get('moe-handbook-zh/1-introduction').parts.some(p => p.anchor === 's-1' && p.text.includes('专家')))
  assert.ok(get('strata-inference/glossary').parts.some(p => p.anchor === 'term-tokenizer' && p.text.includes('分词器')))
  assert.equal(get('tinyllm/self-attention').quiz.length, 5)
  assert.equal(get('math-for-llms/attention').quiz.length, 10)
  assert.equal(get('strata-inference/chapters/02-tokens-and-sampling').quiz[0].key, 'B')
  assert.ok(get('tinyllm/self-attention').prerequisites.includes('tinyllm/tensors-and-autograd'))
  for (const e of entries) {
    assert.doesNotMatch(e.slug, /\/notebooks\//)
    const c = load(e.hash)
    if (e.slug.startsWith('understanding-deep-learning/')) {
      assert.ok(c.parts.every(p => !p.text))
      assert.equal(c.quiz.length, 0)
    }
    assert.equal(new Set(c.quiz.map(q => q.id)).size, c.quiz.length)
    assert.ok(c.quiz.every(q => q.question && q.answer && (!q.key || q.choices.some(s => s.startsWith(q.key + '.')))))
  }
})

test('consent data contains no draft; calendar spacing, failed reviews and safe import', () => {
  const study = emptyStudy()
  const slug = 'tinyllm/self-attention'
  const card = '0'.repeat(24)
  const now = new Date(2026, 10, 3, 12).getTime()
  const rate = (r, time) => record(study, slug, card, r, time)
  assert.ok(rate('retry', now).due <= now)
  const first = rate('good', now)
  assert.equal(first.due, new Date(2026, 10, 6).getTime())
  assert.equal(rate('good', now + 10).streak, 1)
  assert.equal(rate('good', first.due).due, new Date(2026, 10, 13).getTime())
  assert.equal(rate('good', new Date(2026, 10, 13).getTime()).streak, 3)
  assert.equal(rate('hard', new Date(2026, 10, 14).getTime()).streak, 0)
  assert.deepEqual(parseStudy(JSON.stringify({ ...study, draft: 'private' })), study)
  assert.throws(() => parseStudy('{"version":1,"read":{"https://invalid":123},"reviews":{}}'))
})
