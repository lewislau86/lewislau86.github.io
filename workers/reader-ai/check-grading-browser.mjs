// Local preview only. Neither the test answer nor a test token may leave this browser fixture.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const host = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
assert(['localhost', '127.0.0.1'].includes(new URL(host).hostname))
const folder = '.cache/learning-browser'
mkdirSync(folder, { recursive: true })
const read = key => JSON.parse(readFileSync('docs/public/reader-rag/' + key + '.json'))
const { hash } = read('learning').find(e => e.slug === 'tinyllm/quickstart')
const cards = read(hash).quiz
const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 1280, height: 870 } })
page.setDefaultTimeout(12000)
const btn = name => page.getByRole('button', { name, exact: true })
const click = name => btn(name).click()
const answer = page.getByLabel('我的作答', { exact: true })
const result = page.locator('.grade-result')
const storage = () => page.evaluate(() => localStorage.getItem('lewis-study-v1'))
const width = async () => assert(await page.locator('.study .ai-scroll').evaluate(el => el.scrollWidth <= el.clientWidth + 1))
let loaded = 0, mode = 'success', release
const calls = [], errors = []
page.on('pageerror', e => errors.push(e.message))
await page.route('**/*', async route => {
  const request = route.request()
  const url = request.url()
  if (url.startsWith(host + '/') || url.startsWith('data:')) return route.continue()
  if (url.startsWith('https://challenges.cloudflare.com/turnstile/')) {
    loaded++
    return route.fulfill({ contentType: 'text/javascript', body:
      'window.turnstile={render(el,opts){queueMicrotask(()=>opts.callback("fixture"));return "id"},remove(){}}' })
  }
  if (url !== 'https://lewis-reader-ai.lewislau86.workers.dev/grade') return route.abort()
  calls.push(request.postDataJSON())
  const headers = { 'Access-Control-Allow-Origin': host }
  if (mode === 'quota') return route.fulfill({ status: 429, headers, json: { error: '今日额度已用完。' } })
  if (mode === 'slow') await new Promise(resolve => { release = resolve })
  return route.fulfill({ headers, json: {
    core: 60, reason: 20, total: 80, correct: '判断正确。', missing: '缺少原因。', suggestion: '补充推理步骤。',
  } })
})
try {
  await page.goto(host + '/tinyllm/quickstart.html', { waitUntil: 'domcontentloaded' })
  await click('学习中心')
  await click('了解并设置学习记录 →')
  await click('同意并开启本机记录')
  await click('本章自测 · 6 题')
  assert(await btn('AI 评分').isDisabled())
  await answer.fill('x'.repeat(1601))
  assert(await btn('AI 评分').isDisabled())
  await answer.fill('练习草稿一')
  const initial = await storage()
  assert.equal(loaded, 0)
  await click('AI 评分')
  await result.waitFor()
  await page.locator('.study-card .ai-scope .ai-answer').filter({ hasText: cards[0].answer }).waitFor()
  assert.match(await result.innerText(), /80\s*\/ 100/)
  assert.deepEqual(calls[0], { hash, cardId: cards[0].id, answer: '练习草稿一', token: 'fixture' })
  assert.equal(await storage(), initial)
  await page.screenshot({ path: folder + '/grade-desktop.png' })
  await answer.fill('练习草稿二')
  assert.equal(await result.count(), 0)
  await click('理解')
  await click('下一题')
  await page.locator('.study .ai-chapter').filter({ hasText: '2 / 6' }).waitFor()
  await page.setViewportSize({ width: 360, height: 800 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await answer.fill('第二题草稿')
  await click('查看参考答案')
  await click('模糊')
  await page.locator('.study-card .ai-scope .ai-answer').filter({ hasText: '因果掩码' }).waitFor()
  const rated = await storage()
  assert(!rated.includes('草稿'))
  assert.equal(calls.length, 1)
  await width()
  await page.screenshot({ path: folder + '/grade-ready.png' })
  mode = 'quota'
  await click('AI 评分')
  await page.getByText(/今日额度已用完/).waitFor()
  assert.equal(await result.count(), 0)
  assert(await btn('下一题').isEnabled())
  mode = 'success'
  await click('AI 评分')
  await result.waitFor()
  await width()
  await page.screenshot({ path: folder + '/grade-mobile.png' })
  assert.deepEqual(calls[2], { hash, cardId: cards[1].id, answer: '第二题草稿', token: 'fixture' })
  assert.equal(await storage(), rated)
  mode = 'slow'
  for (const action of ['取消评分', '修改作答', '下一题']) {
    await answer.fill('重新作答 ' + action)
    const requested = page.waitForRequest('**/grade')
    await click('AI 评分')
    await requested
    if (action === '修改作答') await answer.fill('已修改')
    else await click(action)
    await btn('AI 评分').waitFor()
    release()
    if (action === '下一题') await page.getByText(/3 \/ 6/).waitFor()
    assert.equal(await result.count(), 0)
  }
  assert.equal(await answer.inputValue(), '')
  assert.equal(await storage(), rated)
  assert.equal(calls.length, 6)
  assert.deepEqual(errors, [])
  console.log('PASS grading before/after reveal and self-rating, privacy, limit, retry, cancel, edit, navigation, mobile dark')
} finally {
  await browser.close()
}
