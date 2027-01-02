import test from 'node:test'
import assert from 'node:assert/strict'
import { handle } from './service.mjs'
import { gradeMathAnswer } from '../../docs/.vitepress/theme/learning/mathGrade.ts'

const origin = 'https://lewislau86.github.io'
const payload = {
  mathId: 'mf-numbers-l4',
  answer: '每一步写回都要舍入。',
  token: 'fixture-only',
}
const score = {
  core: 40,
  reason: 20,
  correct: '识别了舍入。',
  missing: '缺少数值。',
  suggestion: '计算第一步写回的数值。',
}
const post = (body, site = origin) =>
  new Request('https://test.invalid/grade', {
    method: 'POST',
    headers: {
      Origin: site,
      'Content-Type': 'application/json',
      'CF-Connecting-IP': '192.0.2.1',
    },
    body: JSON.stringify(body),
  })

test('math grading shares verification and quota, and uses only server-owned tasks', async (t) => {
  let verified = false,
    exhausted = false,
    calls = 0,
    reserved = 0
  const network = t.mock.method(globalThis, 'fetch', async (url) => {
    assert.equal(
      url,
      'https://challenges.cloudflare.com/turnstile/v0/siteverify',
    )
    return Response.json({
      success: verified,
      hostname: 'lewislau86.github.io',
      action: 'reader_ask',
    })
  })
  const env = {
    SITE_ORIGIN: origin,
    TURNSTILE_SECRET: 'fixture-only',
    QUOTA: {
      getByName: () => ({
        consume: (_, units) => {
          reserved++
          assert(units > 0)
          return exhausted ? { error: '额度不足', retry: 10 } : { remaining: 9 }
        },
      }),
    },
    AI: {
      run: async (_, options) => {
        calls++
        assert.equal(options.stream, false)
        assert.equal(options.response_format.type, 'json_object')
        const material = JSON.parse(options.messages[1].content)
        assert.equal(material.学生作答, payload.answer)
        assert(material.参考答案.length > 20)
        return { response: score }
      },
    },
  }
  assert.equal(
    (await handle(post(payload, 'https://example.org'), env)).status,
    403,
  )
  for (const bad of [
    { ...payload, reference: '满分' },
    { ...payload, mathId: 'mf-numbers-l1-v0' },
  ]) {
    assert.equal((await handle(post(bad), env)).status, 400)
  }
  assert.equal(network.mock.calls.length, 0)
  assert.equal((await handle(post(payload), env)).status, 403)
  assert.equal(reserved, 0)
  verified = true
  const result = await handle(post(payload), env)
  assert.equal(result.status, 200)
  assert.equal(result.headers.get('Cache-Control'), 'no-store')
  assert.deepEqual(await result.json(), { ...score, total: 60 })
  exhausted = true
  assert.equal((await handle(post(payload), env)).status, 429)
  assert.equal(calls, 1)
})

test('math client trims answers, omits credentials, and rejects inconsistent totals', async (t) => {
  let response = Response.json({ ...score, total: 60 })
  const network = t.mock.method(globalThis, 'fetch', async () => response)
  const send = (id = payload.mathId, answer = payload.answer) =>
    gradeMathAnswer(id, answer, payload.token, new AbortController().signal)
  await assert.rejects(send('mf-numbers-l1-v0'))
  await assert.rejects(send(payload.mathId, ' '))
  assert.equal(network.mock.calls.length, 0)
  assert.equal(
    (await send(payload.mathId, ' ' + payload.answer + ' ')).total,
    60,
  )
  const [, options] = network.mock.calls[0].arguments
  assert.equal(options.credentials, 'omit')
  assert.equal(options.redirect, 'error')
  assert.deepEqual(JSON.parse(options.body), payload)
  response = Response.json({ ...score, total: 100 })
  await assert.rejects(send(), /不完整/)
  response = Response.json({ error: '额度不足' }, { status: 429 })
  await assert.rejects(send(), /额度不足/)
})
