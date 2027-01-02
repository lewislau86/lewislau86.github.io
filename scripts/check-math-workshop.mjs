// Real site assets and generated Python answers. No model or verification fixtures.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { readFileSync, mkdirSync } from 'node:fs'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const base = new URL(process.env.BASE || 'http://127.0.0.1:5361').origin
if (
  !['localhost', '127.0.0.1', 'lewislau86.github.io'].includes(
    new URL(base).hostname,
  )
)
  throw Error('Unexpected test host')
const data = JSON.parse(
  readFileSync(
    new URL('../scripts/data/math-tutor-labs.json', import.meta.url),
  ),
)
const answerFor = (lab, id) =>
  data.labs.find((item) => item.id === lab).cases.find((item) => item.id === id)
    .answer
const browser = await chromium.launch({ channel: 'chrome' })
const context = await browser.newContext({
  viewport: { width: 1320, height: 960 },
})
const page = await context.newPage()
page.setDefaultTimeout(18000)
const errors = [],
  modelRequests = []
page.on('pageerror', (error) => errors.push(error.message))
page.on('request', (request) => {
  if (/workers\.dev|turnstile|challenges\.cloudflare/.test(request.url()))
    modelRequests.push(request.url())
})
await page.route('**/*', (route) => {
  const url = route.request().url()
  return url.startsWith(base + '/') ||
    url.startsWith('data:') ||
    url.startsWith('blob:')
    ? route.continue()
    : route.abort()
})
const button = (name, root = page) =>
  root.getByRole('button', { name, exact: true })
const lab = () => page.locator('.math-workshop:visible')
const prediction = () => lab().getByLabel('数学实验预测值', { exact: true })
const submit = () => button('提交预测并核对', lab()).click()
const currentAnswer = async () =>
  answerFor(
    await lab().getByLabel('选择数学微实验').inputValue(),
    await lab().getByLabel('选择实验情景').inputValue(),
  )
const fit = async () =>
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
    'mobile page overflows',
  )
const cache = '.cache/math-ai'
mkdirSync(cache, { recursive: true })
try {
  await page.goto(base + '/math-for-llms/vectors.html', {
    waitUntil: 'domcontentloaded',
  })
  await button('先预测再验证').click()
  await lab().waitFor()
  await lab().getByLabel('选择数学微实验').selectOption('dot-product')
  await lab().getByLabel('选择实验情景').selectOption('0')
  assert.equal(await lab().locator('.math-calculation').count(), 0)
  assert.equal(await lab().locator('.math-score').count(), 0)
  await prediction().fill(String((await currentAnswer()) + 17))
  await submit()
  assert.match(
    await lab().locator('.math-score').innerText(),
    /计算得分 0 \/ 100/,
  )
  assert(await prediction().isDisabled())
  assert.equal(
    await lab().getByText('已通过本次实验验证。', { exact: true }).count(),
    0,
  )
  await button('换一个情景再测', lab()).click()
  assert.equal(await prediction().inputValue(), '')
  assert.equal(await lab().locator('.math-score').count(), 0)
  await prediction().fill(String(await currentAnswer()))
  await submit()
  assert.match(
    await lab().locator('.math-score').innerText(),
    /计算得分 100 \/ 100/,
  )
  assert.equal(
    await lab().getByText('已通过本次实验验证。', { exact: true }).count(),
    1,
  )
  await page.screenshot({ path: cache + '/workshop-desktop.png' })
  await lab().getByLabel('选择实验情景').selectOption('2')
  await button('先看第一步', lab()).click()
  await prediction().fill(String(await currentAnswer()))
  await submit()
  assert.match(
    await lab().locator('.math-score').innerText(),
    /已查看过计算，只记作练习核对/,
  )
  assert.equal(
    await lab().getByText('已通过本次实验验证。', { exact: true }).count(),
    0,
  )
  await button('查看两种条件的对照', lab()).click()
  assert.equal(await lab().locator('.math-comparison article').count(), 2)
  assert.notEqual(
    await lab().getByLabel('选择对照情景').inputValue(),
    await lab().getByLabel('选择实验情景').inputValue(),
  )
  const secret = 'PRIVATE_MATH_DERIVATION'
  await lab().getByLabel('我的一步推导（选填）').fill(secret)
  await button('预览 AI 实验辅导问题', lab()).click()
  const prompt = page.getByLabel('向 AI 助教提问', { exact: true })
  await prompt.waitFor()
  const publicPreview = await prompt.inputValue()
  assert(!publicPreview.includes(secret))
  assert(publicPreview.length <= 580)
  assert.match(publicPreview, /Python 预计算微实验/)
  assert.equal(
    typeof JSON.parse(publicPreview.slice(publicPreview.indexOf('{'))).实验,
    'string',
  )
  await button('关闭 AI 助教').click()
  await lab()
    .getByRole('checkbox', { name: '我同意在 AI 问题预览中加入本次预测和推导' })
    .check()
  await button('预览 AI 实验辅导问题', lab()).click()
  const privatePreview = await prompt.inputValue()
  assert(privatePreview.includes(secret))
  assert.equal(
    JSON.parse(privatePreview.slice(privatePreview.indexOf('{'))).我的推导,
    secret,
  )
  await button('关闭 AI 助教').click()
  await lab().getByLabel('选择实验情景').selectOption('0')
  assert.equal(await lab().getByLabel('我的一步推导（选填）').count(), 0)
  assert.equal(await prediction().inputValue(), '')
  assert.equal(await lab().locator('.math-comparison').count(), 0)
  await lab().getByLabel('选择实验情景').selectOption('2')
  await prediction().fill(String(await currentAnswer()))
  await submit()
  assert.match(
    await lab().locator('.math-score').innerText(),
    /已查看过计算，只记作练习核对/,
  )
  assert.equal(
    await lab().getByText('已通过本次实验验证。', { exact: true }).count(),
    0,
  )
  await button('结课挑战', page.locator('.study:visible')).click()
  await page.locator('.math-challenge:visible').waitFor()
  for (const [index, id] of [
    'dot-product',
    'gradient-descent',
    'causal-mask',
  ].entries()) {
    assert.equal(await lab().getByLabel('选择数学微实验').inputValue(), id)
    assert(await lab().getByLabel('选择数学微实验').isDisabled())
    await prediction().fill(String(await currentAnswer()))
    await submit()
    if (index < 2) await button('继续下一项验证 →').click()
  }
  assert.match(
    await page.locator('.math-complete').innerText(),
    /本次三项验证全部通过/,
  )
  await button('重新开始本次挑战').click()
  assert.equal(await page.locator('.math-complete').count(), 0)
  assert.equal(await prediction().inputValue(), '')
  await prediction().fill(String(await currentAnswer()))
  await submit()
  assert.match(
    await lab().locator('.math-score').innerText(),
    /已查看过计算，只记作练习核对/,
  )
  await page.setViewportSize({ width: 375, height: 820 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await fit()
  await page.screenshot({ path: cache + '/challenge-mobile-dark.png' })
  await button('关闭学习中心').click()
  assert.equal(
    await page.evaluate(() => localStorage.getItem('lewis-study-v1')),
    null,
  )
  assert(
    !(await page.evaluate(
      (value) =>
        Object.values(localStorage).some((item) => item.includes(value)),
      secret,
    )),
  )
  assert.deepEqual(modelRequests, [])
  assert.deepEqual(errors, [])
  console.log(
    JSON.stringify({
      passed: true,
      scope: 'MathWorkshop and three-stage challenge',
      modelCalls: 0,
      screenshots: cache,
    }),
  )
} finally {
  await browser.close()
}
