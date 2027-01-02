// Exercise real math learning routes; all requests outside the local site are blocked.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const base = new URL(process.env.BASE || 'http://127.0.0.1:5361').origin
assert(['localhost', '127.0.0.1'].includes(new URL(base).hostname), 'Use a local preview server')
const browser = await chromium.launch({ channel: 'chrome' })
const context = await browser.newContext({ viewport: { width: 1320, height: 960 } })
const page = await context.newPage()
page.setDefaultTimeout(18000)
const errors = [],
  cloudRequests = []
page.on('pageerror', (error) => errors.push(error.message))
page.on('request', (request) => {
  if (/workers\.dev|turnstile|challenges\.cloudflare/.test(request.url())) cloudRequests.push(request.url())
})
await context.route('**/*', (route) => {
  const url = route.request().url()
  return url.startsWith(base + '/') || /^(data|blob):/.test(url) ? route.continue() : route.abort()
})
const button = (name, root = page) => root.getByRole('button', { name, exact: true })
const panel = () => page.locator('.reader-ai.study:visible')
const cache = '.cache/math-ai'
mkdirSync(cache, { recursive: true })
try {
  await page.goto(base + '/math-for-llms/', { waitUntil: 'domcontentloaded' })
  await button('选择目标与摸底').click()
  const goal = panel().getByLabel('我的数学学习目标')
  await goal.selectOption('attention')
  const count = await panel().locator('.learn-item').count()
  assert(count > 0 && count < 25)
  await panel()
    .getByRole('button', { name: /^学前测评/ })
    .click()
  await panel().locator('.concept-quiz').waitFor()
  assert.match(await panel().locator('.quiz-top').innerText(), /摸底题/)
  await button('学习路线', panel()).click()
  await goal.selectOption('all')
  assert.equal(await panel().locator('.learn-item').count(), 25)
  await button('知识图谱', panel()).click()
  const graph = panel().locator('.learning-graph')
  await graph.waitFor()
  assert.equal(await graph.locator('[data-concept]').count(), 25)
  await button('放大图谱', graph).click()
  await button('重置图谱缩放', graph).click()
  await page.screenshot({ path: cache + '/learning-graph-desktop.png' })
  await graph.locator('[data-concept="mf-vectors"]').click()
  await button('分级练习', panel()).click()
  await panel().getByLabel('练习等级').selectOption('4')
  const proof = panel().getByLabel('我的数学推导', { exact: true })
  const secret = 'PRIVATE_MATH_LEARNING_DRAFT'
  await proof.fill(secret)
  await panel().getByLabel('练习等级').selectOption('5')
  assert.equal(await proof.inputValue(), '')
  await proof.fill(secret)
  await button('学习路线', panel()).click()
  await panel().locator('.learn-item').nth(2).click()
  await button('分级练习', panel()).click()
  await panel().getByLabel('练习等级').selectOption('4')
  assert.equal(await proof.inputValue(), '')
  await button('关闭学习中心').click()
  await page.goto(base + '/math-for-llms/vectors.html', { waitUntil: 'domcontentloaded' })
  await button('练习本章知识点').waitFor()
  assert.equal(await button('Attention 专题').count(), 0)
  await button('练习本章知识点').click()
  assert.match(await panel().locator('.learning h3').innerText(), /向量/)
  await button('关闭学习中心').click()
  const lens = page.locator('.math-experiment').first()
  await lens.locator('.grid b').first().waitFor()
  const control = lens.getByLabel('拖动到任意一步')
  await control.fill('0')
  const metricName = await lens.locator('.grid small').first().innerText()
  const metricValue = await lens.locator('.grid b').first().innerText()
  const caption = await lens.locator('.anim-caption').innerText()
  await button('让 AI 解释当前这一步', lens).click()
  const preview = page.getByLabel('向 AI 助教提问', { exact: true })
  await preview.waitFor()
  const prompt = await preview.inputValue()
  assert(prompt.includes(caption), 'Current frame caption is absent from preview')
  assert(prompt.includes(metricName + '=' + metricValue), 'Current reading is absent from preview')
  await page.setViewportSize({ width: 375, height: 820 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
  await page.screenshot({ path: cache + '/learning-frame-mobile-dark.png' })
  // The modal owns pointer focus. Dispatch a real DOM input event to verify state invalidation.
  await control.evaluate((el) => {
    el.value = '1'
    el.dispatchEvent(new Event('input', { bubbles: true }))
  })
  await preview.waitFor({ state: 'hidden' })
  assert.equal(await page.evaluate(() => localStorage.getItem('lewis-study-v1')), null)
  assert(
    !(await page.evaluate(
      (value) => Object.values(localStorage).some((item) => item.includes(value)),
      secret,
    )),
  )
  assert.deepEqual(cloudRequests, [])
  assert.deepEqual(errors, [])
  console.log(
    JSON.stringify({
      passed: true,
      scope: 'Math goals, pretest, graph, chapter, proof reset, current-frame preview',
      cloudRequests: 0,
      screenshots: cache,
    }),
  )
} finally {
  await browser.close()
}
