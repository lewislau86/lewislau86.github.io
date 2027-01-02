// Test real local or published assets. Only test chat fixtures on localhost.
import { createRequire } from 'node:module'
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const host = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
const live = host === 'https://lewislau86.github.io'
if (!live && !['localhost', '127.0.0.1'].includes(new URL(host).hostname)) throw Error('Unexpected host')
const browser = await chromium.launch({
  channel: 'chrome',
  proxy:
    (live || process.env.LIVE_PRICES) && process.env.HTTPS_PROXY
      ? { server: process.env.HTTPS_PROXY }
      : undefined,
})
const page = await browser.newPage({ viewport: { width: 1360, height: 1000 }, acceptDownloads: true })
const errors = []
const temp = mkdtempSync(join(tmpdir(), 'lab-studio-'))
mkdirSync('.cache/qnext', { recursive: true })
const shot = (name) => page.screenshot({ path: '.cache/qnext/' + (live ? 'live-' : '') + name + '.png' })
page.setDefaultTimeout(live ? 45000 : 15000)
page.on('pageerror', (err) => {
  errors.push(err.message)
  console.log(err.message)
})
page.on('console', (msg) => {
  if (msg.type() === 'error' && !msg.text().includes('net::ERR')) console.log(msg.text().slice(0, 250))
})
const button = (name) => page.getByRole('button', { name, exact: true })
const click = (name) => button(name).click(),
  label = (name) => page.getByLabel(name, { exact: true }),
  loc = (s) => page.locator(s)
const body = (needle) =>
  page.getByText(needle, { exact: false }).filter({ visible: true }).first().waitFor({ timeout: 98000 })
const fit = async () =>
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
const save = async (name) => {
  const [download] = await Promise.all([page.waitForEvent('download'), click(name)])
  return readFileSync(await download.path(), 'utf8')
}
const file = (target, name, data) =>
  label(target).setInputFiles({ name, mimeType: 'application/json', buffer: Buffer.from(data) })
const visit = async (desk) => {
  await page.goto(host + '/nautilus-trader/lab.html?desk=' + desk + '&v=' + (process.env.REV || 'dev'), {
    waitUntil: 'domcontentloaded',
  })
  await loc('.nq-nav button:enabled').first().waitFor()
}
let calls = 0,
  mode = 'local'
await page.route('**/*', async (route) => {
  const url = route.request().url()
  if (url.startsWith(host + '/') || url.startsWith('blob:') || url.startsWith('data:'))
    return route.continue()
  if (!live && mode === 'fixture') {
    if (url.startsWith('https://challenges.cloudflare.com/turnstile/'))
      return route.fulfill({
        contentType: 'application/javascript',
        body: "window.turnstile={render(el,o){setTimeout(()=>o.callback('test'),20);return 'test'},remove(){}}",
      })
    if (url.endsWith('/quant')) {
      calls++
      const { task } = route.request().postDataJSON()
      assert.equal(task.kind, 'research-plan')
      assert.equal(task.stats.fills, 74)
      assert.deepEqual(task.tested, [])
      assert.doesNotMatch(JSON.stringify(task), /bars|code|close|student|history|source/)
      return route.fulfill({
        json: { version: 1, action: 'risk', hypothesis: '回撤低于警戒线。', reason: '先检查最大回撤。' },
      })
    }
  }
  if (/workers\.dev|turnstile/.test(url)) errors.push(url)
  return route.abort()
})
const ready = () => body('本机已复核 1 项')
const done = () => body('六项研究完成')
const count = async (n) => assert.equal(await loc('.advisor .tool').count(), n)
try {
  await visit('advisor')
  await ready()
  await body('6.85005')
  await shot('advisor-start')
  await click('主要是手续费吗？')
  await click('只做免手续费')
  await body('差距缩小 3.71%')
  await count(2)
  await click('自动研究 · 本机')
  await done()
  await count(6)
  await body('回撤触及警戒线')
  await shot('advisor-report')
  const data = await save('导出完整证据包')
  const md = await save('下载完整报告')
  assert.match(md, /6.59621/)
  assert.match(md, /独立复核/)
  const path = join(temp, 'web.json')
  writeFileSync(path, data)
  const script = 'skills/nautilus-lab/scripts/advisor.py'
  const proof = JSON.parse(execFileSync('python3', [script, '--verify', path], { encoding: 'utf8' }))
  assert.equal(proof.length, 6)
  assert(proof.every((row) => row.verified))
  const storage = () => page.evaluate(() => localStorage.getItem('nautilus-research-journal-v1'))
  assert.equal(await storage(), null)
  const consent = page.getByLabel(/明确同意在此浏览器保存/)
  await consent.check()
  assert.equal(JSON.parse(await storage()).entries.length, 6)
  await page.setViewportSize({ width: 375, height: 830 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await fit()
  await shot('advisor-mobile')
  await page.setViewportSize({ width: 1360, height: 1000 })
  await loc('.research-memory button:enabled').filter({ hasText: '同条件载入' }).first().click()
  await done()
  assert.equal(JSON.parse(await storage()).entries.length, 12)
  await consent.uncheck()
  assert.equal(await storage(), null)
  const local = join(temp, 'local')
  execFileSync('python3', [script, '--example', 'single', '--action', 'all', '--output', local])
  const target = '导入并复算证据包'
  await label(target).setInputFiles(join(local, 'bundle.json'))
  await body('本地证据包已重算，6 项一致')
  await body('云端研究规划已关闭')
  await count(6)
  if (process.env.TRIAL_TEAM) {
    await label(target).setInputFiles(process.env.TRIAL_TEAM)
    await body('本地团队评议 · 引用已逐项核对')
    await body('综合意见 · 独立 Agent')
    const conflict = JSON.parse(readFileSync(process.env.TRIAL_TEAM, 'utf8'))
    conflict.records[2].verdict = 'blocked'
    await file(target, 'bad-team.json', JSON.stringify(conflict))
    await body('暂停综合')
    await count(0)
    console.log('PASS team handoff and independent veto')
  }
  const bad = JSON.parse(data)
  bad.evidence[1].attribution.mainCause = true
  await file(target, 'bad.json', JSON.stringify(bad))
  await body('复算不一致')
  await count(0)
  console.log(
    'PASS 6 tools, fee rebuttal, reviewed report, native Python interchange, memory opt-in, tamper and mobile',
  )
  await click('单策略')
  await click('把当前结果与图表光标传入 AI 研究室 →')
  await ready()
  await body('图表光标 · 第')
  await click('组合回测')
  await click('运行组合回测')
  await click('把组合结果传入 AI 研究室 →')
  await ready()
  await body('当前研究对象 · 组合回测')
  await click('策略体检')
  await click('只看首轮训练')
  await body('首轮训练 ·')
  assert.equal(await button('把已揭盲结果传入 AI 研究室 →').count(), 0)
  await click('锁定规则，运行滚动验证与体检')
  await click('把已揭盲结果传入 AI 研究室 →')
  await body('当前研究对象 · 策略体检')
  await ready()
  await click('闯关课程')
  await label('导师练习答案').fill('9999')
  await click('核对这一步')
  await body('本题 0 / 100')
  await click('错后追问 · 换一组数据')
  await label('导师练习答案').fill('15')
  await click('核对这一步')
  await body('本题 100 / 100')
  console.log('PASS single chart cursor, portfolio and revealed study input, mentor follow-up')
  if (!live) {
    mode = 'fixture'
    await visit('advisor')
    await ready()
    await loc('.advisor summary').filter({ hasText: '让云端 AI' }).click()
    await page.getByLabel(/我同意本次发送以上/).check()
    await click('让 AI 规划并执行')
    await done()
    await body('模型选择风险检查')
    assert.match(await loc('.advisor .tool').nth(1).innerText(), /风险检查/)
    assert.equal(calls, 1)
    console.log('PASS localhost model fixture triggers risk first and bounded tool loop')
  }
  assert.deepEqual(errors, [])
} catch (e) {
  console.log((await page.locator('body').innerText()).slice(0, 820))
  throw e
} finally {
  await browser.close()
}
