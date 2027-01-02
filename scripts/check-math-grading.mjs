// LOCALHOST-ONLY RESPONSE FIXTURES. Tests UI behavior, not production verification or model quality.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const base = new URL(process.env.BASE || 'http://127.0.0.1:5361').origin
assert(['localhost', '127.0.0.1'].includes(new URL(base).hostname), 'Fixtures require localhost')
const browser = await chromium.launch({ channel: 'chrome' })
const context = await browser.newContext({ viewport: { width: 1280, height: 960 } })
const page = await context.newPage()
page.setDefaultTimeout(18000)
const errors = [],
  calls = [],
  unexpected = []
let mode = 'success',
  release
const grade = {
  core: 50,
  reason: 25,
  total: 75,
  correct: '投影系数满足 $t=(a\\cdot b)/(b\\cdot b)$。',
  missing: '补充条件 $b\\ne0$。',
  suggestion: '验证残差满足 $(a-tb)\\cdot b=0$。',
}
page.on('pageerror', (error) => errors.push(error.message))
await context.route('**/*', async (route) => {
  const request = route.request(),
    url = request.url()
  if (url.startsWith(base + '/') || /^(data|blob):/.test(url)) return route.continue()
  if (url.startsWith('https://challenges.cloudflare.com/turnstile/'))
    return route.fulfill({
      contentType: 'text/javascript',
      body: 'window.turnstile={render(el,opts){queueMicrotask(()=>opts.callback("LOCALHOST_FIXTURE"));return "fixture"},remove(){}}',
    })
  if (url === 'https://lewis-reader-ai.lewislau86.workers.dev/grade') {
    const headers = {
      'Access-Control-Allow-Origin': base,
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Expose-Headers': 'X-Questions-Remaining',
      'X-Questions-Remaining': '9',
    }
    if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers })
    calls.push(request.postDataJSON())
    const current = mode
    if (current === 'delay')
      await new Promise((resolve) => {
        release = resolve
      })
    try {
      return await route.fulfill({
        status: current === 'limit' ? 429 : 200,
        headers,
        contentType: 'application/json',
        body: JSON.stringify(current === 'limit' ? { error: '今日评分额度已用完。' } : grade),
      })
    } catch {
      /* Request intentionally aborted by answer/question changes. */
    }
    return
  }
  unexpected.push(url)
  return route.abort()
})
const button = (name, root = page) => root.getByRole('button', { name, exact: true })
const panel = () => page.locator('.reader-ai.study:visible')
const proof = () => panel().getByLabel('我的数学推导', { exact: true })
const result = () => panel().getByRole('status', { name: 'AI 评分结果' })
const waitRequest = () => page.waitForRequest((r) => r.url().endsWith('/grade') && r.method() === 'POST')
const fit = async () =>
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
try {
  await page.goto(base + '/math-for-llms/vectors.html', { waitUntil: 'domcontentloaded' })
  await button('练习本章知识点').click()
  await button('分级练习', panel()).click()
  await panel().getByLabel('练习等级').selectOption('4')
  await proof().fill('投影令残差正交，非零方向下求系数。')
  assert.equal(calls.length, 0, 'Typing must not send an answer')
  const sent = waitRequest()
  await button('AI 评分', panel()).click()
  await sent
  await result().waitFor()
  assert.match(await result().innerText(), /75.*100/s)
  assert.match(await result().innerText(), /核心判断 50\/60/)
  assert.match(await result().innerText(), /依据与完整性 25\/40/)
  await result().locator('.katex').first().waitFor()
  assert.equal(calls[0].token, 'LOCALHOST_FIXTURE')
  assert.match(calls[0].mathId, /^mf-vectors/)
  assert.equal(calls[0].answer, '投影令残差正交，非零方向下求系数。')
  assert.deepEqual(Object.keys(calls[0]).sort(), ['answer', 'mathId', 'token'])
  mkdirSync('.cache/math-ai', { recursive: true })
  await page.screenshot({ path: '.cache/math-ai/grading-fixture-desktop.png' })
  await proof().fill('修改后的推导')
  await result().waitFor({ state: 'hidden' })
  mode = 'delay'
  let requested = waitRequest()
  await button('AI 评分', panel()).click()
  const inFlight = await requested
  const aborted = page.waitForEvent('requestfailed', { predicate: (r) => r === inFlight })
  await proof().fill('再次改答，应取消在途评分')
  await aborted
  release()
  assert.equal(await result().count(), 0)
  assert(await button('AI 评分', panel()).isEnabled())
  requested = waitRequest()
  await button('AI 评分', panel()).click()
  const oldQuestion = await requested
  const oldAborted = page.waitForEvent('requestfailed', { predicate: (r) => r === oldQuestion })
  await panel().getByLabel('练习等级').selectOption('5')
  await oldAborted
  release()
  assert.equal(await proof().inputValue(), '')
  assert.equal(await result().count(), 0)
  mode = 'limit'
  await proof().fill('限流后仍可自评')
  await button('AI 评分', panel()).click()
  await panel().getByRole('alert').waitFor()
  assert.match(await panel().getByRole('alert').innerText(), /今日评分额度已用完.*仍可对照教材自评/s)
  for (const box of await panel().locator('.concept-quiz input[type=checkbox]').all()) await box.check()
  await button('完成自评', panel()).click()
  assert.match(await panel().locator('.quiz-feedback').innerText(), /已记录自评/)
  await page.setViewportSize({ width: 375, height: 820 })
  await fit()
  await page.screenshot({ path: '.cache/math-ai/grading-fixture-mobile.png' })
  assert.deepEqual(errors, [])
  assert(unexpected.every(url => url.startsWith('https://api.iconify.design/')), 'Unexpected external service request')
  console.log(
    JSON.stringify({
      passed: true,
      fixture: true,
      scope:
        'L4 explicit submission, component scores, formula rendering, answer/question abort, 429 self-assessment',
      realModelCalls: 0,
      submissions: calls.length,
    }),
  )
} finally {
  release?.()
  await browser.close()
}
