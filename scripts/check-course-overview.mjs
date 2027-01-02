// Optional browser check with the same environment as check-learning-browser.mjs.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { existsSync, mkdirSync, readFileSync } from 'node:fs'
import { BOOKS } from '../docs/.vitepress/theme/reader/books.ts'
import { emptyStudy, record } from '../docs/.vitepress/theme/reader/study.ts'

const { chromium } = createRequire(import.meta.url)('playwright-core')
const entries = JSON.parse(readFileSync('docs/public/reader-rag/learning.json'))
const covers = BOOKS.filter(([path]) => existsSync('docs' + path + 'index.md'))
const host = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
const published = host === 'https://lewislau86.github.io'
if (!published && !['127.0.0.1', 'localhost'].includes(new URL(host).hostname)) throw Error('Unexpected host')
const proxy = published && process.env.HTTPS_PROXY
const browser = await chromium.launch({ channel: 'chrome', proxy: proxy ? { server: proxy } : undefined })
const page = await browser.newPage({ viewport: { width: 1280, height: 850 } })
page.setDefaultTimeout(published ? 45000 : 12000)
const errors = []
page.on('pageerror', e => errors.push(e.message))
await page.route('**/*', route => {
  const url = route.request().url()
  if (url.startsWith(host + '/') || url.startsWith('data:')) return route.continue()
  if (/workers\.dev|turnstile/.test(url)) errors.push(url)
  return route.abort()
})
const loc = selector => page.locator(selector)
const button = name => page.getByRole('button', { name, exact: true })
const click = name => button(name).click()
const open = async path => {
  await page.goto(host + path + (process.env.REV ? '?rev=' + encodeURIComponent(process.env.REV) : ''), {
    waitUntil: 'domcontentloaded',
  })
  await click('学习中心')
  await loc('.study input[type=search]').waitFor()
  await loc('.study .ai-muted[role=status]').waitFor({ state: 'hidden' })
}
const fit = async () => assert(await loc('.study .ai-scroll').evaluate(el => el.scrollWidth <= el.clientWidth + 1), page.url())
const dir = '.cache/learning-browser/'
mkdirSync(dir, { recursive: true })
const shot = name => page.screenshot({ path: dir + name + (published ? '-online' : '') + '.png' })
try {
  await open('/tinyllm/')
  const heading = loc('.course-overview h3')
  assert.equal(await heading.innerText(), 'TinyLLM 教程')
  assert.equal(await loc('.topic-link').count(), 0)
  assert.equal(await loc('.course-start').getAttribute('href'), '/tinyllm/setup.html')
  await shot('tinyllm-overview')
  const search = page.getByLabel('搜索课程章节')
  await search.fill('大模型的数学底座')
  assert.equal(await loc('.course-lesson').count(), 0)
  await search.fill('实验环境')
  await loc('.course-lesson button').click()
  const topics = [/3\.9\.18/, /新终端.*torch/, /CPU.*CUDA/, /first-run\.py.*first-run\.ipynb/]
  const answers = [/3\.10/, /激活.*\.venv/, /不需要/, /code\/first-run\.py/]
  await page.setViewportSize({ width: 375, height: 812 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  for (const [i, topic] of topics.entries()) {
    await loc('.study .ai-chapter').filter({ hasText: (i + 1) + ' / 4' }).waitFor()
    await loc('.study-card > .ai-answer').filter({ hasText: topic }).waitFor()
    const draft = page.getByLabel('我的作答')
    assert.equal(await draft.inputValue(), '')
    await draft.fill(['3.10', '是否激活 .venv', '不用', 'code/first-run.py'][i])
    assert.ok(await button('AI 评分').isEnabled())
    await click('查看参考答案')
    await loc('.study-card .ai-scope .ai-answer').filter({ hasText: answers[i] }).waitFor()
    await fit()
    if (!i) await shot('tinyllm-setup')
    await click('理解')
    await click(i < 3 ? '下一题' : '完成练习')
  }
  assert.equal(await page.evaluate(() => localStorage.getItem('lewis-study-v1')), null)
  console.log('PASS TinyLLM course entry, search, 4 setup answers, mobile dark, default privacy')

  const history = emptyStudy()
  const math = entries.find(e => e.slug === 'math-for-llms/attention')
  history.progress = { version: 1, concepts: { 'attention-scaling': { attempts: [], labAt: Date.now() } } }
  history.read[math.slug] = Date.now()
  history.read['tinyllm/setup'] = Date.now() - 60000
  record(history, math.slug, math.cardIds[0], 'retry')
  await page.evaluate(data => localStorage.setItem('lewis-study-v1', JSON.stringify(data)), history)
  for (const [path, name] of covers) {
    await open(path)
    await page.evaluate(() => document.documentElement.classList.add('dark'))
    const course = entries.filter(e => e.slug.startsWith(path.slice(1)))
    assert.equal(await heading.innerText(), name)
    const topic = { '/nautilus-trader/': '订单回放专题', '/math-for-llms/': '数学推导与验证' }[path]
    assert.deepEqual(await loc('.topic-link strong').allInnerTexts(), topic ? [topic] : [], path)
    assert.equal(await loc('.reader-bar').getByText('Attention 专题', { exact: true }).count(), 0, path)
    assert.deepEqual(await loc('.course-lesson a').evaluateAll(list => list.map(a => a.getAttribute('href'))),
      course.map(e => '/' + e.slug + '.html'))
    assert.equal(await loc('.course-lesson button').count(), course.filter(e => e.cardIds.length).length)
    assert.equal(await loc('.study-stats b').first().innerText(), path === '/math-for-llms/' ? '1' : '0')
    assert.ok(await loc('.study a').evaluateAll((links, prefix) =>
      links.every(a => a.pathname.startsWith(prefix)), path))
    await fit()
    if (path === '/tinyllm/') {
      assert.equal(await loc('.study-next a').getAttribute('href'), '/tinyllm/quickstart.html')
      await shot('tinyllm-resume')
    }
    console.log('PASS', name, course.length)
  }
  // Saved attention history may drive a review suggestion, never a site-wide topic.
  for (const path of ['/', '/index.html']) {
    await open(path)
    assert.deepEqual(await loc('.reader-bar button').allInnerTexts(), ['跨书问答', '学习中心'])
    assert.equal(await loc('.topic-link').count(), 0)
    assert.match(await loc('.study .ai-chapter').first().innerText(), /全站学习/)
    const books = await loc('.study .lesson span small').allInnerTexts()
    assert.equal(new Set(books).size, 6)
    await page.getByLabel('搜索自测章节').fill('TinyLLM')
    await loc('.study .lesson').filter({ hasText: 'TinyLLM' }).first().waitFor()
    await fit()
  }
  for (const [path, title] of [
    ['/tinyllm/self-attention.html', 'Attention 专题'],
    ['/tinyllm/notebooks/self-attention.html', 'Attention 专题'],
    ['/math-for-llms/attention.html', '数学推导与验证'],
    ['/math-for-llms/notebooks/attention.html', '数学推导与验证'],
  ]) {
    await open(path)
    assert.equal(await loc('.topic-link strong').innerText(), title)
    assert.equal(await loc('.reader-bar .reader-chip.active').filter({ hasText: title }).count(), 1)
  }
  await open('/tinyllm/setup.html')
  assert.equal(await loc('.topic-link').count(), 0)
  await loc('.study').getByRole('button', { name: '本章导学', exact: true }).click()
  await click('请 AI 出题')
  assert.match(await page.getByLabel('向 AI 助教提问').inputValue(), /具体场景.*只问一个/)
  assert.deepEqual(errors, [])
  console.log('PASS all', covers.length, 'overviews, scoped history and review, Attention links and exam preview')
} catch (error) {
  console.log(page.url(), errors)
  await shot('overview-error')
  throw error
} finally {
  await browser.close()
}
