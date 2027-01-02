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
let quotes = false
await page.route('**/*', async (route) => {
  const url = route.request().url()
  if (url.startsWith(host + '/') || url.startsWith('blob:') || url.startsWith('data:'))
    return route.continue()
  if (quotes && url.startsWith('https://data-api.binance.vision/api/v3/trades?')) return route.continue()
  if (/workers\.dev|turnstile|data-api.binance.vision/.test(url)) errors.push(url)
  return route.abort()
})
try {
  await page.goto(host + '/nautilus-trader/?v=' + (process.env.REV || 'dev'), {
    waitUntil: 'domcontentloaded',
  })
  for (const desk of ['course', 'study', 'portfolio', 'paper']) {
    assert.equal(await loc('.vp-doc a[href$="lab.html?desk=' + desk + '"]').count(), 1)
  }
  await loc('.vp-doc a[href$="lab.html?desk=study"]').click()
  await loc('.nq-nav button:enabled').first().waitFor()
  await click('只看首轮训练')
  await body('首轮训练 ·')
  assert.equal(await loc('.nq-report:visible').count(), 0)
  const task = JSON.parse(await save('导出研究任务'))
  assert.equal(task.bars.length, 1096)
  await click('锁定规则，运行滚动验证与体检')
  await body('复核 6 项')
  await shot('health')
  const report = JSON.parse(await save('下载报告 JSON'))
  assert.equal(report.metrics.fills, 66)
  assert.equal(report.walk.wins, 1)
  await click('请 AI 复核体检 ↗')
  assert.match(await label('向 AI 助教提问').inputValue(), /滑点固定 3 bp.*5 改至 20 bp.*-8.89%/)
  await click('关闭 AI 助教')
  assert.match(await save('下载 Markdown'), /分段收益算术平均/)
  await click('滚动验证')
  await click('第 3 轮')
  await body('第 3 轮 · 训练收益热力图')
  await shot('walk')
  await click('压力测试')
  await click('只改滑点')
  await body('模拟价格跳空')
  await click('收益分布')
  await body('已平仓 33 轮')
  await shot('distribution')
  await page.setViewportSize({ width: 375, height: 830 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await fit()
  await click('滚动验证')
  await fit()
  await shot('walk-mobile')
  await page.setViewportSize({ width: 1360, height: 1000 })
  await page.evaluate(() => document.documentElement.classList.remove('dark'))
  const script = 'skills/nautilus-lab/scripts/study.py'
  const jobFile = join(temp, 'study.json'),
    reportFile = join(temp, 'web-report.json')
  writeFileSync(jobFile, JSON.stringify(task))
  writeFileSync(reportFile, JSON.stringify(report))
  execFileSync('python3', [script, '--verify', reportFile])
  execFileSync('python3', [script, '--job', jobFile, '--output', join(temp, 'job')])
  assert.deepEqual(JSON.parse(readFileSync(join(temp, 'job/report.json'), 'utf8')).orders, report.orders)
  report.metrics.fills++
  await file('导入研究报告', 'bad.json', JSON.stringify(report))
  await body('复算不一致')
  assert.equal(await loc('.nq-report:visible').count(), 0)
  const out = join(temp, 'report')
  execFileSync('python3', [script, '--sample', 'btc', '--strategy', 'bollinger', '--output', out])
  await label('导入研究报告').setInputFiles(join(out, 'report.json'))
  await body('报告已逐项复算一致')
  await body('BTC · 布林带回归')
  await click('问 AI 体检方法 ↗')
  assert.doesNotMatch(await label('向 AI 助教提问').inputValue(), /BTC|%|2025/)
  await click('关闭 AI 助教')
  console.log(
    'PASS blind preview, metrics, rolling, shocks, privacy, charts, verified CLI report, tamper rejection',
  )
  await click('组合回测')
  await click('运行组合回测')
  await body('1096 个共同日期')
  await body('0.791')
  await body('+252.39%')
  await shot('portfolio')
  const orders = await save('下载调仓明细')
  assert.match(orders, /ETH,buy/)
  await label('权重 1 (%)').fill('80')
  await click('运行组合回测')
  await body('权重超过')
  await label('权重 1 (%)').fill('55')
  await label('策略 1').selectOption('roc')
  await click('运行组合回测')
  await body('1096 个共同日期')
  await page.setViewportSize({ width: 375, height: 830 })
  await fit()
  await shot('portfolio-mobile')
  await page.setViewportSize({ width: 1360, height: 1000 })
  console.log('PASS portfolio, budget, fees, attribution, correlation')
  await click('模拟交易')
  await click('开始模拟')
  await body('每日复盘 · UTC')
  await click('模拟买入')
  await click('撤销委托')
  await click('模拟买入')
  await click('推进下一日')
  await body('2025-01-02 · 期初')
  await label('模拟委托数量').fill('2')
  await click('模拟卖出')
  await click('推进下一日')
  await body('持仓不足')
  await label('模拟委托数量').fill('1')
  await click('模拟卖出')
  await click('推进下一日')
  await body('2025-01-04 · 期初')
  await label('复盘日期').selectOption('2025-01-03')
  await click('AI 每日复盘 ↗')
  assert.match(await label('向 AI 助教提问').inputValue(), /2025-01-03.*拒单 1 笔.*拒单原因 持仓不足/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(await loc('.ai-source a').first().getAttribute('href'), /positions.html#paper-review/)
  await click('关闭 AI 助教')
  await shot('paper')
  const journal = await save('导出账户')
  assert.equal(JSON.parse(journal).events.length, 4)
  const jp = join(temp, 'journal.json')
  writeFileSync(jp, journal)
  assert.match(
    execFileSync('python3', ['skills/nautilus-lab/scripts/paper.py', jp, '--date', '2025-01-03'], {
      encoding: 'utf8',
    }),
    /拒单 1 笔/,
  )
  await click('结束模拟')
  await click('确认清空账户')
  await file('恢复模拟账户', 'journal.json', journal)
  await body('持仓不足')
  await click('问 AI 复盘方法 ↗')
  assert.doesNotMatch(await label('向 AI 助教提问').inputValue(), /ETH|2025|手续费 [0-9]/)
  await click('关闭 AI 助教')
  await page.setViewportSize({ width: 375, height: 830 })
  await fit()
  await page.setViewportSize({ width: 1360, height: 1000 })
  console.log(
    'PASS paper queue, cancel, fills, rejection, day selection, local AI ledger, private journal import',
  )
  await click('闯关课程')
  await body('关卡考核')
  assert.equal(await loc('.nq-level:disabled').count(), 6)
  await label('答案 1').fill('100')
  await label('答案 2').fill('5')
  await click('提交本关')
  await body('本次得分 50')
  assert.equal(await loc('.nq-level:disabled').count(), 6)
  await click('请 AI 单题辅导 ↗')
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(await loc('.ai-source a').first().getAttribute('href'), /indicators.html#warmup/)
  await click('关闭 AI 助教')
  const pass = async (a, b, last = false) => {
    await label('答案 1').fill(String(a))
    await label('答案 2').fill(String(b))
    await click('提交本关')
    await body('本次得分 100')
    await click(last ? '开始毕业项目' : '下一关 →')
  }
  await pass(13, 5)
  await pass(100.2, 10)
  await click('运行策略考核')
  await body('本次得分 0')
  const editor = loc('.nq-course .cm-content')
  await editor.click()
  await page.keyboard.press('ControlOrMeta+a')
  await page.keyboard.insertText(
    'def indicator(close, fast, slow):\n    return close[-1]-close[-2] if len(close)>1 else None\n\ndef signal(close, fast, slow, value):\n    if not value:\n        return 0\n    return 1 if value>0 else -1',
  )
  await click('运行策略考核')
  await body('本次得分 100')
  await click('下一关 →')
  await pass(20, 25)
  await pass(400, 0)
  await pass(4, 101800)
  await pass(1008, 1, true)
  await body('毕业项目 · 策略')
  await click('提交毕业项目')
  await body('项目得分 0')
  const ref = JSON.parse(readFileSync(join(out, 'report.json'), 'utf8'))
  const readings = [
    -ref.metrics.worst * 100,
    ref.walk.wins,
    100 * ref.stress.fee.find((x) => x.bp === 20).excess,
    ref.walk.rounds.at(-1).fills,
  ]
  for (const [i, v] of readings.entries()) await label('项目读数 ' + (i + 1)).fill(v.toFixed(2))
  await label('研究假设').fill('手续费加到二十个基点后仍能保持超额收益。')
  await label('风险与反例').fill('需要考虑成交偏少且验证窗口之间市场阶段不同。')
  await label('复核计划').fill('使用另一段未看过的同品种行情，只改变手续费。')
  await click('提交毕业项目')
  await body('项目得分 100')
  assert.match(await save('下载毕业作业'), /复核计划/)
  if (!live) {
    // Exercise the browser consent and evidence checks with an offline grading fixture.
    await page.route('https://challenges.cloudflare.com/turnstile/**', (route) =>
      route.fulfill({
        contentType: 'application/javascript',
        body: "window.turnstile={render(el,o){setTimeout(()=>o.callback('test'),20);return 'test'},remove(){}}",
      }),
    )
    await page.route('https://*.workers.dev/quant', (route) => {
      const { task } = route.request().postDataJSON()
      assert.equal(task.kind, 'argument-review')
      assert.equal(task.report.rounds, ref.walk.rounds.length)
      assert(!('bars' in task.report))
      return route.fulfill({
        json: {
          version: 1,
          criteria: ['hypothesis', 'evidence', 'validation'].map((id, i) => ({
            id,
            score: [4, 6, 3][i],
            max: [5, 10, 5][i],
            quote: task.student[['hypothesis', 'risk', 'plan'][i]].slice(0, 7),
            evidence: [{ field: 'rounds', value: task.report.rounds }],
            reason: '练习需要更多样本。',
          })),
          followup: '你会怎样选择独立样本？',
        },
      })
    })
    const consent = page.getByLabel(/我授权本次发送上方三段作答/)
    await consent.check()
    await click('发送并评阅论证')
    await body('论证得分 13 / 20')
    await consent.uncheck()
    assert.equal(await page.getByText('论证得分 13 / 20').count(), 0)
    console.log('PASS local argument review fixture and consent withdrawal')
  }
  await click('AI 答辩 ↗')
  assert.doesNotMatch(await label('向 AI 助教提问').inputValue(), /手续费加到|BTC|2025-/)
  await click('关闭 AI 助教')
  await fit()
  await shot('course')
  await page.setViewportSize({ width: 375, height: 830 })
  await fit()
  await shot('course-mobile')
  await page.setViewportSize({ width: 1360, height: 1000 })
  assert.equal(await page.evaluate(() => localStorage.getItem('nautilus-course-v1')), null)
  await label('在本机保存成绩').check()
  assert.deepEqual(
    await page.evaluate(() => JSON.parse(localStorage.getItem('nautilus-course-v1'))),
    Array(7).fill(100),
  )
  await click('模拟交易')
  console.log(
    'PASS seven levels, wrong answer, Python, report-based grading, private oral defense and local opt-in',
  )
  if (process.env.LIVE_PRICES === '1') {
    await click('结束模拟')
    await click('确认清空账户')
    await label('行情模式').selectOption('live')
    quotes = true
    await click('连接公开行情')
    await body('每日复盘 · UTC')
    await click('模拟买入')
    await body('待成交 · 买入')
    await click('每 15 秒采样')
    await loc('.nq .ql-table:visible tbody tr').first().waitFor({ timeout: 36000 })
    await click('暂停采样')
    await shot('quote')
    const actual = JSON.parse(await save('导出账户'))
    assert(actual.events[1][0] > actual.events[0][4])
    console.log(
      'PASS real public trades, virtual fill at next fresh sample',
      actual.events.map((x) => x[0]),
    )
    quotes = false
  }
  await visit('course')
  await body('量化实战 · 7 / 7')
  await label('在本机保存成绩').uncheck()
  assert.equal(await page.evaluate(() => localStorage.getItem('nautilus-course-v1')), null)
  await click('策略体检')
  if (process.env.TRIAL_REPORT) {
    const annotated = JSON.parse(readFileSync(process.env.TRIAL_REPORT, 'utf8'))
    assert(annotated.commentary?.length)
    await label('导入研究报告').setInputFiles(process.env.TRIAL_REPORT)
    await body('报告已逐项复算一致')
    assert.equal(await loc('.nq details[open] p').last().textContent(), annotated.commentary)
    const text = await save('下载 Markdown')
    assert(text.includes(annotated.commentary.split('\n')[0]))
    console.log('PASS independent local Skill report with analyst notes')
  }
  report.metrics.fills--
  report.commentary = '<b data-probe="true">公开演示文本</b>'
  await file('导入研究报告', 'notes.json', JSON.stringify(report))
  await body(report.commentary)
  assert.equal(await loc('[data-probe]').count(), 0)
  const csv = [
    'date,open,high,low,close',
    ...task.bars
      .slice(0, 240)
      .map((b) => [b.date, b.open / 100, b.high / 100, b.low / 100, b.close / 100].join(',')),
  ].join('\n')
  await click('单策略')
  await file('导入 CSV', 'asset.csv', csv)
  await body('行情已切换')
  await loc('.nq-library summary').click()
  await loc('.nq-library article').filter({ hasText: '布林带回归' }).getByRole('button').click()
  await click('运行 Python 策略')
  await body('已按当前参数完成回测')
  await click('用当前结果做策略体检 →')
  await body('只看首轮训练')
  assert.equal(await loc('.nq-report:visible').count(), 0)
  await click('只看首轮训练')
  await body('首轮训练 ·')
  const customTask = JSON.parse(await save('导出研究任务'))
  assert.equal(customTask.settings.strategy, 'bollinger')
  assert.equal(customTask.label, 'csv')
  await click('锁定规则，运行滚动验证与体检')
  await body('CSV · 布林带回归')
  await click('问 AI 体检方法 ↗')
  assert.doesNotMatch(await label('向 AI 助教提问').inputValue(), /布林|2023-|%|asset.csv/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(await loc('.ai-source a').first().getAttribute('href'), /#walk-forward/)
  await click('关闭 AI 助教')
  await click('组合回测')
  await label('权重 1 (%)').fill('50')
  await click('＋ 添加资产')
  await file('资产日线 3', 'synthetic.csv', csv)
  await body('240 根 · 重选')
  await click('运行组合回测')
  await body('240 个共同日期')
  await label('权重 3 (%)').fill('5')
  assert.equal(await loc('.nq-chart:visible').count(), 0)
  console.log(
    'PASS saved progress cleared, notes text only, strategy template, CSV study with RAG, three-leg portfolio',
  )

  assert.deepEqual(errors, [])
} catch (e) {
  console.error((await loc('body').innerText()).slice(0, 1050), errors)
  await shot('fail')
  throw e
} finally {
  await browser.close()
}
