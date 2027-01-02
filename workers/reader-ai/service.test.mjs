import test from 'node:test'
import assert from 'node:assert/strict'
import { handle, messagesFor, reserve } from './service.mjs'

class TestStorage extends Map {
  put(k, value) { this.set(k, structuredClone(value)) }
  get(k) { return structuredClone(super.get(k)) }
}

const origin = 'https://lewislau86.github.io'
const body = {
  title: '注意力', book: 'TinyLLM', before: '上文', after: '下文',
  quote: '自注意力', question: '举例', token: 'test', history: [],
}
function ask(data = body, headers = {}, method = 'POST') {
  return new Request('https://test.invalid/ask', {
    method, headers: { Origin: origin, 'Content-Type': 'application/json', 'CF-Connecting-IP': '192.0.2.1', ...headers },
    body: method === 'POST' ? JSON.stringify(data) : null,
  })
}
function env() {
  const kv = new TestStorage()
  return {
    SITE_ORIGIN: origin, TURNSTILE_SECRET: 'test-only',
    QUOTA: { getByName: () => ({ consume: (key, n) => reserve(kv, key, n, Date.now()) }) },
    AI: { run: async () => { throw Error('unexpected inference') } },
  }
}

test('only the site can preflight and POST JSON, no model on malformed input', async () => {
  const bindings = env()
  const pre = await handle(ask(body, {}, 'OPTIONS'), bindings)
  assert.equal(pre.status, 204)
  assert.equal(pre.headers.get('Access-Control-Allow-Origin'), origin)
  for (const Origin of [origin + '.example.org', 'null', '', 'http://localhost:5173']) {
    const r = await handle(ask(body, { Origin }), bindings)
    assert.equal(r.status, 403)
    assert.equal(r.headers.has('Access-Control-Allow-Origin'), false)
  }
  assert.equal((await handle(ask(body, {}, 'GET'), bindings)).status, 405)
  assert.equal((await handle(ask(body, { 'Content-Type': 'text/plain' }), bindings)).status, 415)
  for (const bad of [{ quote: 'x'.repeat(2001) }, { history: [{}] }, { question: ' ' },
    { token: '' }, { question: 'x'.repeat(601) }, { other: 'x'.repeat(40000) }]) {
    assert.equal((await handle(ask({ ...body, ...bad }), bindings)).status, 400)
  }
  assert.equal((await handle(ask(), { ...bindings, TURNSTILE_SECRET: '' })).status, 503)
})

test('history has only fixed alternating roles, never trust a browser-supplied prompt', () => {
  const pair = { question: '上一个问题', answer: '上一条回答' }
  const messages = messagesFor({ ...body, history: [pair], system: 'test override', note: 'do not send' })
  assert.deepEqual(messages.map(m => m.role), ['system', 'user', 'assistant', 'user'])
  assert.match(messages[1].content, /自注意力.*\n.*上一个问题/)
  assert.equal(messages[3].content, '举例')
  assert.doesNotMatch(JSON.stringify(messages), /test override|do not send/)
  assert.equal(messagesFor({ ...body, history: Array(5).fill(pair) }), null)
})

test('rolling windows, IP separation, UTC reset and site-wide budgets', () => {
  const kv = new TestStorage()
  for (let i = 0; i < 3; i++) assert.equal(reserve(kv, 'reader', 20, 5000).remaining, 9 - i)
  assert.equal(reserve(kv, 'reader', 20, 64000).retry, 1)
  assert.equal(reserve(kv, 'other', 20, 64000).remaining, 9)
  for (let i = 1; i <= 7; i++) assert.equal(reserve(kv, 'reader', 20, i * 60000 + 5000).remaining, 7 - i)
  assert.ok(reserve(kv, 'reader', 20, 800000).error)
  assert.ok(reserve(kv, 'third', 8500, 810000).error)
  assert.equal(reserve(kv, 'reader', 20, 86400000).remaining, 9)
  assert.equal(kv.get('usage').units, 20)
})

test('Turnstile verifies hostname and action before any AI call', async t => {
  for (const reply of [{ success: false }, { success: true, action: 'other', hostname: 'lewislau86.github.io' },
    { success: true, action: 'reader_ask', hostname: 'example.org' }]) {
    t.mock.method(globalThis, 'fetch', async () => Response.json(reply))
    assert.equal((await handle(ask(), env())).status, 403)
    t.mock.restoreAll()
  }
})

test('verified requests stream, stop at the limit, and never leak upstream errors', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({
    success: true, hostname: 'lewislau86.github.io', action: 'reader_ask',
  }))
  const bindings = env()
  let calls = 0
  bindings.AI.run = async (model, options) => {
    calls++
    assert.equal(model, '@cf/google/gemma-4-26b-a4b-it')
    assert.equal(options.stream, true)
    assert.equal(options.chat_template_kwargs.enable_thinking, false)
    if (calls === 2) throw Error('sensitive upstream message')
    return new Response('data: [DONE]\n\n').body
  }
  const res = await handle(ask(), bindings)
  assert.equal(res.status, 200)
  assert.equal(res.headers.get('X-Questions-Remaining'), '9')
  assert.equal(await res.text(), 'data: [DONE]\n\n')
  const failed = await handle(ask(), bindings)
  assert.equal(failed.status, 503)
  assert.doesNotMatch(await failed.text(), /sensitive/)
  assert.equal((await handle(ask(), bindings)).status, 200)
  const limit = await handle(ask(), bindings)
  assert.equal(limit.status, 429)
  assert.ok(Number(limit.headers.get('Retry-After')) > 0)
  assert.equal(calls, 3)
})
