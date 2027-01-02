// Usage follows check-learning-browser.mjs. Only our own site may receive requests.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { replayLabs } from '../docs/.vitepress/theme/learning/replayLabs.ts'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const base = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
const deployed = base === 'https://lewislau86.github.io'
if (!deployed && !['localhost', '127.0.0.1'].includes(new URL(base).hostname)) throw Error('Unexpected site')
const browser = await chromium.launch({
  channel: 'chrome',
  proxy: deployed && process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined,
})
const page = await browser.newPage({ viewport: { width: 1390, height: 994 }, acceptDownloads: true })
const errors = []
page.setDefaultTimeout(deployed ? 45000 : 14000)
page.on('pageerror', (e) => errors.push(e.message))
await page.route('**/*', (route) => {
  const url = route.request().url()
  if (url.startsWith(base + '/') || url.startsWith('data:') || url.startsWith('blob:'))
    return route.continue()
  if (/workers\.dev|turnstile/.test(url)) errors.push(url)
  return route.abort()
})
const loc = (s) => page.locator(s),
  btn = (name) => page.getByRole('button', { name, exact: true }),
  click = (name) => btn(name).click()
const root = '.cache/nt-learning/'
mkdirSync(root, { recursive: true })
const shot = (name) => page.screenshot({ path: root + name + (deployed ? '-live' : '') + '.png' })
const visit = (path) =>
  page.goto(base + path + (process.env.REV ? '?v=' + process.env.REV : ''), { waitUntil: 'domcontentloaded' })
const profile = async () => JSON.parse(await page.evaluate(() => localStorage.getItem('lewis-study-v1')))
const input = page.getByLabel('向 AI 助教提问')
const mobile = async () => {
  await page.setViewportSize({ width: 375, height: 820 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
}
try {
  await visit('/nautilus-trader/')
  await click('学习中心')
  await loc('.course-overview h3').waitFor()
  assert.equal(await loc('.course-overview h3').innerText(), '深入理解 NautilusTrader')
  assert.match(await loc('.course-overview').innerText(), /47 篇.*188 道练习/)
  assert.equal(await loc('.course-lesson').count(), 47)
  await shot('nt-overview')
  await loc('.study a[href="/nautilus-trader/lab.html"]').click()
  await loc('.ql .plot').waitFor()
  const net = loc('.ql-kpi strong').first()
  assert.equal(await net.innerText(), '+25.79%')
  await shot('nt-equity')
  await click('固定为 A 组')
  await loc('.ql select').selectOption('breakout')
  await click('运行回测')
  assert.equal(await net.innerText(), '+27.35%')
  assert.match(await loc('.ql-kpi small').first().innerText(), /A 组 · \+25.79%/)
  assert.match(await loc('.ql-compare').innerText(), /A 组/)
  await click('行情')
  await loc('.ql-table tbody button').first().click()
  await loc('.ql-trace').waitFor()
  assert.match(await loc('.ql-trace').innerText(), /次日开盘/)
  await shot('nt-price')
  await click('回撤')
  await click('上一根')
  await click('下一根')
  const [orders] = await Promise.all([page.waitForEvent('download'), click('导出成交 CSV ↓')])
  assert.equal(
    readFileSync(await orders.path(), 'utf8')
      .trim()
      .split('\n').length,
    6,
  )
  await click('请 AI 分析结果 ↗')
  assert.match(await input.inputValue(), /通道突破.*双均线/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(
    await loc('.ai-source a').first().getAttribute('href'),
    /nautilus-trader\/backtest-engine.html#loop/,
  )
  await click('关闭 AI 助教')
  await click('区间震荡')
  assert.equal(await net.innerText(), '-12.26%')
  assert.equal(await btn('取消固定').count(), 0)
  const fee = page.getByLabel('单边手续费')
  await fee.fill('0')
  await page.getByLabel('单边滑点').fill('0')
  await click('运行回测')
  assert.deepEqual(await loc('.ql-kpi strong').allTextContents(), ['-10.80%', '-14.27%', '89,199.71', '23'])
  await click('固定为 A 组')
  await fee.fill('20')
  await click('运行回测')
  assert.deepEqual(await loc('.ql-kpi strong').allTextContents(), ['-14.41%', '-17.59%', '85,591.63', '23'])
  assert.match(await loc('.ql-kpi small').nth(2).innerText(), /89,199.71/)
  await click('权益')
  await loc('.ql-work').scrollIntoViewIfNeeded()
  await shot('nt-costs')
  const file = (text) =>
    loc('input[type=file]').setInputFiles({
      name: 'private-test.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from(text),
    })
  const data =
    'date,open,high,low,close\n2025-01-01,100,101,99,100\n2025-01-02,100,106,99,105\n2025-01-03,106,125,100,123.45'
  await file(data.replace('125', '120'))
  await loc('.ql-warn').waitFor()
  await file(data)
  await btn('本机 CSV').waitFor()
  await click('问 AI 回测规则 ↗')
  assert.doesNotMatch(await input.inputValue(), /private|123.45|2025-|费 [0-9]/)
  await click('关闭 AI 助教')
  await click('清除 CSV')
  await mobile()
  await click('跳空与修复')
  await click('权益')
  assert.equal(await net.innerText(), '+21.92%')
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
  await loc('.ql-results').scrollIntoViewIfNeeded()
  await shot('nt-mobile')
  const firstFill = loc('.ql-table tbody button').first()
  const day = await firstFill.innerText()
  await firstFill.click()
  await loc('.ql-trace').waitFor()
  assert.equal(await loc('.ql-detail b').first().innerText(), day)
  await page.waitForFunction(() => {
    const rect = document.querySelector('.ql-trace').getBoundingClientRect()
    return rect.top > 0 && rect.bottom <= innerHeight
  })
  console.log('PASS overview → lab, strategies, A/B, fills, CSV, AI preview, mobile dark')
  await visit('/nautilus-trader/execution-engine.html')
  await click('本章导学')
  await loc('.lesson-plan').getByRole('button', { name: '成交去重', exact: true }).click()
  await click('请 AI 出题')
  assert.match(await input.inputValue(), /NautilusTrader.*成交去重/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.equal(
    await loc('.ai-source a').first().getAttribute('href'),
    '/nautilus-trader/execution-engine.html#fills',
  )
  await click('关闭 AI 助教')
  await click('分级练习')
  await loc('.concept-quiz select').selectOption({ label: 'L3' })
  await page.getByLabel('输入计算结果').fill('5')
  await click('提交答案')
  await page.getByText('回答正确', { exact: true }).waitFor()
  assert.equal(await profile(), null)
  await click('学习路线')
  await click('学前测评 · 10 题')
  for (let i = 0; i < 10; i++) {
    await loc('.concept-quiz .quiz-option').first().click()
    await click('提交答案')
    await click('下一题')
  }
  await page.getByText('测评结果', { exact: true }).waitFor()
  for (const [id, lab] of Object.entries(replayLabs)) {
    await click('知识图谱')
    await loc('[data-concept=' + id + ']').waitFor()
    if (id === 'nt-time') await shot('nt-graph')
    await loc('[data-concept=' + id + ']').click()
    await click('动手实验')
    await click('运行实验')
    const n = lab.values[Math.floor(lab.values.length / 2)]
    await page.getByLabel('挑战答案').fill(String(lab.run(n).answer))
    await click('验证挑战')
    await page.getByText('挑战通过，已计入本次实验进度。').waitFor()
    assert(
      await loc('.study .ai-scroll').evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
      id + ' horizontal overflow',
    )
  }
  await click('开启记录')
  await click('同意并开启本机记录')
  assert.equal(Object.values((await profile()).progress.concepts).filter((c) => c.labAt).length, 10)
  await click('结课挑战')
  await click('运行 6 组测试')
  await loc('.project pre').filter({ hasText: 'AssertionError' }).waitFor({ timeout: 97000 })
  await page
    .getByLabel('订单回放 Python 实现')
    .fill(readFileSync('docs/public/learning/order_replay.py', 'utf8').split('# endregion solution')[0])
  await click('运行 6 组测试')
  await loc('.project pre').filter({ hasText: '全部通过' }).waitFor({ timeout: 97000 })
  assert((await profile()).replayAt)
  assert(!(await profile()).projectAt)
  await visit('/tinyllm/self-attention.html')
  await click('Attention 专题')
  await loc('.learn-metrics').waitFor()
  assert.deepEqual(await loc('.learn-metrics b').allTextContents(), ['0 / 10', '0', '0', '0'])
  assert.equal(await loc('.learn-suggest').count(), 0)
  await visit('/nautilus-trader/')
  await click('订单回放专题')
  await loc('.learn-metrics').waitFor()
  assert.equal(await loc('.learn-metrics b').nth(1).innerText(), '10')
  assert.deepEqual(errors, [])
  console.log(
    'PASS linked RAG, adaptive quiz, pretest, 10 labs, Pyodide failure and success, opt-in and track isolation',
  )
} catch (e) {
  console.log(page.url(), errors, (await loc('body').innerText()).slice(-630))
  await shot('nt-failure')
  throw e
} finally {
  await browser.close()
}
