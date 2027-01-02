import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { reserve } from '../reader-ai/service.mjs'
import { handle, privateOrigin } from './service.mjs'
import { configuration, isModel } from './provider.mjs'

const page = readFileSync(new URL('./connect.html', import.meta.url), 'utf8')
const owner = 'owner@example.org'
const access = (email = owner) => ({ access: { getIdentity: async () => ({ email }) } })
const config = { key: 'test-only-key', model: 'gpt-6.3-astra', api: 'chat' }
test('accept the listed GPT 6.3 Astra ID without allowing arbitrary model variants', () => {
  for (const model of ['gpt-6.3-astra', 'gpt-6.3', 'openai/gpt-6.3-astra']) {
    assert.ok(isModel(model))
    assert.equal(configuration(JSON.stringify({ ...config, model })).model, model)
  }
  for (const model of ['gpt-6.3-astra-extra', 'gpt-6.30', 'unknown/gpt-6.3', 'gpt-6.3\n', null]) {
    assert.equal(isModel(model), false)
  }
})
function bindings(extra = {}) {
  return {
    ALLOWED_EMAILS: owner, WHITZARD: JSON.stringify(config),
    QUOTA: { getByName: () => ({ consume: () => ({ remaining: 29 }) }) }, ...extra,
  }
}
const body = { title: '标题', book: '数学', question: '解释', quote: '注意力', before: '', after: '', history: [] }
function request(data = body, headers = {}) {
  return new Request(privateOrigin + '/ask', {
    method: 'POST', body: JSON.stringify(data),
    headers: { Origin: privateOrigin, 'Content-Type': 'application/json', ...headers },
  })
}

test('no network calls for missing Access, spoofed identity, other emails or missing secrets', async t => {
  const network = t.mock.method(globalThis, 'fetch', async () => { throw Error() })
  for (const ctx of [{}, { access: {} }, access(''), access('someone@example.org'),
    access('owner@example.org.evil'), { access: { getIdentity() { throw Error() } } }]) {
    const forged = request({ ...body, email: owner }, {
      'Cf-Access-Authenticated-User-Email': owner, 'Cf-Access-Jwt-Assertion': 'fake',
    })
    assert.equal((await handle(forged, bindings(), ctx)).status, 403)
    assert.equal((await handle(new Request(privateOrigin), bindings(), ctx, page)).status, 403)
  }
  for (const ALLOWED_EMAILS of [undefined, '', '*', '@example.org', 'owner@example.org.evil']) {
    assert.equal((await handle(request(), bindings({ ALLOWED_EMAILS }), access())).status, 403)
  }
  for (const WHITZARD of ['', undefined, '{}', JSON.stringify({ ...config, model: 'gpt-6.3-other' }),
    JSON.stringify({ ...config, api: 'unknown' })]) {
    assert.equal((await handle(request(), bindings({ WHITZARD }), access())).status, 503)
  }
  assert.equal((await handle(request(), bindings({ QUOTA: null }), access())).status, 503)
  assert.equal(network.mock.calls.length, 0)
})

test('only a first-party window gets a non-cacheable page with no credentials or identity', async () => {
  const response = await handle(new Request(privateOrigin), bindings(), access(owner.toUpperCase()), page)
  const html = await response.text()
  assert.equal(response.status, 200)
  assert.match(response.headers.get('cache-control'), /no-store/)
  assert.match(response.headers.get('content-security-policy'), /frame-ancestors 'none'/)
  assert.ok(response.headers.get('content-security-policy').includes(html.match(/script nonce="([^"]+)"/)[1]))
  assert.doesNotMatch(html, /owner@example|test-only-key|__SITE__|__NONCE__|CF_Authorization/)
  assert.match(html, /https:\/\/lewislau86.github.io/)
  assert.equal((await handle(new Request('https://wrong.example/'), bindings(), access(), page)).status, 403)
})

test('cross-origin POST, invalid JSON input, excess context and rate limits never reach the model', async t => {
  const network = t.mock.method(globalThis, 'fetch', async () => { throw Error() })
  for (const Origin of ['https://lewislau86.github.io', 'null', privateOrigin + '.example.com', '']) {
    const response = await handle(request(body, { Origin }), bindings(), access())
    assert.equal(response.status, 403)
    assert.equal(response.headers.has('access-control-allow-origin'), false)
  }
  assert.equal((await handle(request(body, { 'Content-Type': 'text/plain' }), bindings(), access())).status, 415)
  for (const extra of [{ question: 'x'.repeat(601) }, { other: 'x'.repeat(40000) }, { sourceIds: ['https://bad.example'] }]) {
    assert.equal((await handle(request({ ...body, ...extra }), bindings(), access())).status, 400)
  }
  const kv = new Map()
  kv.put = kv.set
  const quota = { consume: id => reserve(kv, id, 1, 1, { perReader: 1, total: 1 }) }
  const env = bindings({ QUOTA: { getByName: () => quota } })
  quota.consume('other')
  assert.equal((await handle(request(), env, access())).status, 429)
  assert.equal(network.mock.calls.length, 0)
})

test('fixed destination, capped generation and only verified RAG sources and visible content', async t => {
  const source = JSON.stringify({ slug: 'tinyllm/self-attention', title: '注意力', book: '数学',
    parts: [{ section: '缩放', anchor: 'scale', text: '已核对的原文' }] })
  const hash = createHash('sha256').update(source).digest('hex').slice(0, 24)
  const network = t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url === 'https://lewislau86.github.io/reader-rag/' + hash + '.json') return new Response(source)
    const chat = url.endsWith('completions')
    const data = chat ? [
      { choices: [{ delta: { reasoning_content: 'hidden', content: '正文 [1]' } }] },
      { choices: [{ finish_reason: 'length' }] }, '[DONE]',
    ] : [
      { type: 'response.reasoning.delta', delta: 'hidden' },
      { type: 'response.output_text.delta', delta: '正文 [1]' },
      { type: 'response.completed', response: { metadata: 'hidden' } },
    ]
    const bytes = new TextEncoder().encode(data.map(e => 'data: ' + (typeof e === 'string' ? e : JSON.stringify(e)) + '\r\n\r\n').join(''))
    return new Response(new ReadableStream({ start(c) {
      for (const byte of bytes) c.enqueue(Uint8Array.of(byte))
      c.close()
    } }), { headers: { 'content-type': 'text/event-stream; charset=utf-8', 'X-Upstream': 'hidden' } })
  })
  for (const api of ['chat', 'responses']) {
    const env = bindings({ WHITZARD: JSON.stringify({ ...config, api }) })
    const response = await handle(request({ ...body, quote: '', sourceIds: [hash + ':0'], url: 'https://bad.example',
      system: 'override', model: 'override', max_tokens: 9999, note: 'private note' }), env, access())
    assert.equal(response.status, 200)
    assert.equal(response.headers.has('X-Upstream'), false)
    assert.equal(response.headers.get('X-Questions-Remaining'), '29')
    const output = await response.text()
    assert.match(output, /正文 \[1\]/)
    assert.match(output, /data: \[DONE\]/)
    assert.doesNotMatch(output, /hidden|test-only-key/)
    const [url, options] = network.mock.calls.at(-1).arguments
    assert.equal(url, 'https://api.whitzard.net/v1/' + (api === 'chat' ? 'chat/completions' : 'responses'))
    assert.equal(options.redirect, 'error')
    assert.equal(options.headers.Authorization, 'Bearer test-only-key')
    assert.match(options.body, /已核对的原文/)
    assert.doesNotMatch(options.body, /override|9999|bad.example|owner@example|private note|test-only-key/)
    const payload = JSON.parse(options.body)
    assert.equal(payload.model, config.model)
    assert.equal(payload.max_completion_tokens ?? payload.max_output_tokens, 2048)
    assert.equal(payload.store, false)
  }
})

test('upstream failures and incomplete streams cannot leak diagnostics or signal success', async t => {
  for (const mock of [() => { throw Error('hidden') }, () => new Response('hidden', { status: 401 }),
    () => new Response('hidden'), () => new Response('data: {"error":"hidden"}\n\n', { headers: { 'content-type': 'text/event-stream' } }),
    () => new Response('data: {"choices":[{"delta":{"content":"partial"}}]}\n', { headers: { 'content-type': 'text/event-stream' } })]) {
    t.mock.method(globalThis, 'fetch', mock)
    const result = await handle(request(), bindings(), access())
    const text = await result.text()
    assert.doesNotMatch(text, /hidden|test-only-key|\[DONE\]/)
    assert.match(text, /error/)
    t.mock.restoreAll()
  }
})
