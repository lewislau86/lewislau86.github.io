// Optional end-to-end check. Run after docs:build against docs:preview.
// Browser and Playwright installation are independent of the site's npm ci.
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
const { chromium } = createRequire(import.meta.url)('playwright-core')
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { labs, runLab } from '../docs/.vitepress/theme/learning/experiments.ts'
const host = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
const publicSite = host === 'https://lewislau86.github.io'
if (!publicSite && !['localhost', '127.0.0.1'].includes(new URL(host).hostname))
  throw Error('Use local preview or the published site')
const proxy = publicSite && process.env.HTTPS_PROXY
const screenshots = '.cache/learning-browser'
mkdirSync(screenshots, { recursive: true })
const browser = await chromium.launch({
  channel: 'chrome',
  headless: true,
  proxy: proxy ? { server: proxy } : undefined,
})
const page = await browser.newPage({ viewport: { width: 1350, height: 925 } })
page.setDefaultTimeout(publicSite ? 45000 : 15000)
const errors = [],
  sent = [],
  hits = []
page.on('pageerror', (e) => {
  errors.push(e.message)
  console.log(e.message)
})
page.on('console', (e) => {
  if (e.type() === 'error' && !e.text().includes('net::ERR')) console.log('err', e.text().slice(0, 200))
})
await page.route('**/*', (r) => {
  const url = r.request().url()
  if (url.includes('reader-rag/') || url.includes('pyodide/')) hits.push(url)
  if (url.startsWith(host + '/') || url.startsWith('data:')) return r.continue()
  if (url.includes('challenges.cloudflare.com/turnstile') || url.includes('workers.dev/ask')) sent.push(url)
  return r.abort()
})
const loc = (s) => page.locator(s),
  btn = (s) => page.getByRole('button', { name: s, exact: true }),
  click = (s) => btn(s).click()
const shot = (s) => page.screenshot({ path: screenshots + '/' + s + '.png' })
const read = async () => JSON.parse(await page.evaluate(() => localStorage.getItem('lewis-study-v1')))
const goto = async (s) => {
  await page.goto(host + s + (process.env.REV ? '?v=' + encodeURIComponent(process.env.REV) : ''), {
    waitUntil: 'domcontentloaded',
  })
  await btn('学习中心').waitFor()
}
const width = async () =>
  assert(await loc('.study .ai-scroll').evaluate((e) => e.scrollWidth - e.clientWidth <= 1), 'overflow')
const labels = (s) => page.getByLabel(s, { exact: true })
const wait = (s) => page.getByText(s, { exact: true }).first().waitFor()
try {
  await goto('/tinyllm/self-attention.html')
  assert.equal(hits.length, 0)
  await click('Attention 专题')
  await loc('.learn-item').first().waitFor()
  assert.equal(await loc('.learn-item').count(), 10)
  assert.equal(await read(), null)
  await shot('path')
  await click('知识图谱')
  await click('放大图谱')
  await click('重置图谱缩放')
  await shot('graph')
  await loc('[data-concept=attention-scaling]').click()
  assert.equal(await loc('.learn-read a').count(), 2)
  await click('AI 导学')
  const question = labels('向 AI 助教提问')
  assert.match(await question.inputValue(), /注意力缩放/)
  assert.equal(await loc('.ai-learning-consent input').isChecked(), false)
  await click('查原文')
  await loc('.ai-source').first().waitFor()
  assert.equal(
    await loc('.ai-source > a').first().getAttribute('href'),
    '/math-for-llms/attention.html#scale',
  )
  assert.match(await loc('.ai-source > a').nth(1).getAttribute('href'), /^\/tinyllm\/self-attention\.html#/)
  await click('考官')
  assert.equal(await question.inputValue(), '')
  await click('导学')
  assert.match(await question.inputValue(), /注意力缩放/)
  assert.equal(sent.length, 0)
  await click('关闭 AI 助教')
  await click('分级练习')
  await loc('.concept-quiz select').selectOption({ label: 'L3' })
  await labels('输入计算结果').fill('2')
  await click('提交答案')
  await wait('回答正确')
  await click('动手实验')
  await labels('我的预测').fill('private prediction 4499')
  await click('运行实验')
  await loc('.experiment table').waitFor()
  await shot('data')
  await click('请 AI 分析这组数据')
  assert.match(await question.inputValue(), /平均熵/)
  assert.doesNotMatch(await question.inputValue(), /private prediction/)
  await click('关闭 AI 助教')
  await labels('挑战答案').fill('0.25')
  await click('验证挑战')
  await wait('挑战通过，已计入本次实验进度。')
  assert.equal(await read(), null)
  await click('开启记录')
  await click('同意并开启本机记录')
  assert((await read()).progress.concepts['attention-scaling'].labAt)
  assert(!JSON.stringify(await read()).includes('private prediction'))
  await click('结课挑战')
  await click('运行 6 组测试')
  await loc('.project pre')
    .filter({ hasText: /AssertionError/ })
    .waitFor({ timeout: 94000 })
  await labels('单头注意力 Python 实现').fill(
    readFileSync('docs/public/learning/attention.py', 'utf8').split('# endregion solution')[0],
  )
  await click('运行 6 组测试')
  await loc('.project pre').filter({ hasText: '全部通过' }).waitFor({ timeout: 94000 })
  assert((await read()).projectAt)
  await shot('python')
  console.log('PASS desktop, graph, chapter links, RAG, numeric quiz, opt-in, Python rejection & success')
  await click('学习路线')
  await click('学前测评 · 10 题')
  for (let i = 0; i < 10; i++) {
    await loc('.concept-quiz .quiz-option').first().click()
    await click('提交答案')
    await click('下一题')
  }
  await wait('测评结果')
  assert.equal(Object.keys((await read()).progress.concepts).length, 10)
  await click('查看学习建议')
  await page.setViewportSize({ width: 375, height: 800 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await width()
  await shot('mobile')
  await click('知识图谱')
  await loc('.graph-select').first().waitFor()
  await width()
  await shot('mobilegraph')
  for (const [id, lab] of Object.entries(labs)) {
    await loc('[data-concept="' + id + '"]').click()
    await click('动手实验')
    await click('运行实验')
    await width()
    const x = runLab(id, lab.values[Math.floor(lab.values.length / 2)])
    await labels('挑战答案').fill(String(x.answer))
    await click('验证挑战')
    await wait('挑战通过，已计入本次实验进度。')
    await width()
    if (id === 'attention-scaling') await shot('mobilelab')
    await click('知识图谱')
  }
  assert(Object.values((await read()).progress.concepts).every((e) => e.labAt))
  await click('关闭学习中心')
  await goto('/tinyllm/notebooks/self-attention.html')
  await click('学习中心')
  await click('注意力缩放')
  await click('分级练习')
  await click('起步提示')
  await click('进阶提示')
  await width()
  await shot('mobilequiz')
  await click('记录设置')
  const [file] = await Promise.all([page.waitForEvent('download'), click('导出记录')])
  await click('撤回授权并清除学习记录')
  await click('确认清除')
  assert.equal(await read(), null)
  await click('了解并设置学习记录 →')
  await click('同意并开启本机记录')
  await click('记录设置')
  await loc('input[type=file]').setInputFiles(await file.path())
  await page.getByText(/已合并本机记录/).waitFor()
  assert((await read()).projectAt)
  assert(Object.values((await read()).progress.concepts).every((e) => e.labAt))
  await click('关闭学习中心')
  await goto('/')
  assert.equal(await btn('Attention 专题').count(), 0)
  await click('学习中心')
  await loc('.study .study-row.lesson').first().waitFor()
  assert.equal(await loc('.topic-link').count(), 0)
  assert((await read()).projectAt)
  await width()
  assert.deepEqual(sent, [])
  assert.deepEqual(errors, [])
  console.log(
    'PASS 10-item pretest, 10 mobile dark labs, record across books, import, export, revocation, no AI network on preview, homepage',
  )

  await click('关闭学习中心')
  await page.setViewportSize({ width: 1280, height: 850 })
  await goto('/math-for-llms/attention.html')
  await click('学习中心')
  await click('记录设置')
  await click('撤回授权并清除学习记录')
  await click('确认清除')
  await click('关闭学习中心')
  const entries = JSON.parse(readFileSync('docs/public/reader-rag/learning.json'))
  const grouped = Object.values(Object.groupBy(entries, (e) => e.book))
  assert.equal(grouped.length, 21)
  const list = process.env.QUICK ? grouped.filter((_, i) => [0, 2, 7, 11, 15, 20].includes(i)) : grouped
  for (const [e] of list) {
    await goto('/' + e.slug + '.html')
    await click('本章导学')
    await loc('.lesson-plan h3').waitFor()
    assert.equal(await loc('.lesson-plan h3').innerText(), e.title)
    await width()
    await loc('.lesson-plan summary').click()
    assert.equal(await loc('.lesson-plan details a').count(), entries.filter((x) => x.book === e.book).length)
    await loc('.lesson-plan summary').click()
    if (e.slug.startsWith('tinyllm')) {
      await shot('lesson')
      await click('AI 导学')
      assert.match(await labels('向 AI 助教提问').inputValue(), /TinyLLM/)
      await click('关闭 AI 助教')
      await click('开启本机记录')
      await click('同意并开启本机记录')
      await click('标记已读')
      assert((await read()).read[e.slug])
    }
    await click('关闭学习中心')
    console.log('PASS lesson', e.book)
  }
  await goto('/math-for-llms/notebooks/attention.html')
  await click('打开实验室')
  await click('AI 实验指导')
  await click('预览无误，进入助教编辑')
  assert.doesNotMatch(await labels('向 AI 助教提问').inputValue(), /摘录/)
  await click('关闭 AI 助教')
  await click('运行全部')
  await loc('.nb-lab header p')
    .filter({ hasText: /已运行全部/ })
    .waitFor({ timeout: 100000 })
  await click('AI 实验指导')
  const preview = loc('.lab-tutor pre')
  assert.doesNotMatch(await preview.innerText(), /摘录/)
  await loc('.lab-tutor label').first().click()
  assert.match(await preview.innerText(), /代码摘录/)
  await loc('.lab-tutor label').last().click()
  assert.match(await preview.innerText(), /输出或报错摘录/)
  await click('预览无误，进入助教编辑')
  assert.match(await labels('向 AI 助教提问').inputValue(), /代码摘录/)
  await click('关闭 AI 助教')
  await click('AI 实验指导')
  assert.doesNotMatch(await preview.innerText(), /摘录/)
  await click('关闭')
  assert.deepEqual(sent, [])
  assert.deepEqual(errors, [])
  console.log('PASS math notebook executed, opt-in preview code and output, resets, no external request')
} catch (e) {
  console.log(errors)
  await shot('sitesfail')
  throw e
} finally {
  await browser.close()
}
