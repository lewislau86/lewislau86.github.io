// Run after docs:build, with playwright-core and a local Python containing NautilusTrader.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync, rmSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
const { chromium } = createRequire(import.meta.url)('playwright-core')
const base = new URL(process.env.BASE || 'http://127.0.0.1:4173').origin
const live = base === 'https://lewislau86.github.io'
if (!live && !['localhost', '127.0.0.1'].includes(new URL(base).hostname)) throw Error('Unexpected origin')
const python = process.env.NATIVE_PYTHON || 'python3'
const browser = await chromium.launch({
  channel: 'chrome',
  proxy: live && process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined,
})
const page = await browser.newPage({ viewport: { width: 1370, height: 995 }, acceptDownloads: true })
const folder = '.cache/quant/' + (live ? 'live-' : 'local-')
mkdirSync('.cache/quant', { recursive: true })
const loc = (s) => page.locator(s),
  button = (name) => page.getByRole('button', { name, exact: true }),
  click = (name) => button(name).click()
const shot = async (name) => page.screenshot({ path: folder + name + '.png' })
const errors = [],
  calls = []
page.setDefaultTimeout(live ? 47000 : 18000)
page.on('pageerror', (e) => {
  errors.push(e.message)
  console.log(e.message)
})
page.on('console', (e) => {
  if (e.type() === 'error' && !e.text().includes('net::ERR')) console.log(e.text().slice(0, 200))
})
let answer = ''
await page.route('**/*', async (route) => {
  const req = route.request(),
    url = req.url()
  if (url.startsWith(base + '/') || url.startsWith('blob:') || url.startsWith('data:'))
    return route.continue()
  if (!live && url.startsWith('https://challenges.cloudflare.com/turnstile/'))
    return route.fulfill({
      contentType: 'text/javascript',
      body: 'window.turnstile={render(el,opts){queueMicrotask(()=>opts.callback("fixture"));return "test"},remove(){}}',
    })
  if (!live && url === 'https://lewis-reader-ai.lewislau86.workers.dev/ask') {
    calls.push(req.postDataJSON())
    return route.fulfill({
      headers: { 'Access-Control-Allow-Origin': base },
      contentType: 'text/event-stream',
      body: 'data: ' + JSON.stringify({ response: answer }) + '\n\ndata: [DONE]\n\n',
    })
  }
  if (/workers\.dev|turnstile/.test(url)) errors.push(url)
  return route.abort()
})
async function save(name, dest) {
  const [item] = await Promise.all([page.waitForEvent('download'), click(name)])
  await item.saveAs(dest)
}
const body = (needle) => page.getByText(needle, { exact: false }).first().waitFor({ timeout: 97000 })
const table = loc('.ql-kpi strong')
async function fit() {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
}
try {
  await page.goto(base + '/nautilus-trader/lab.html?v=' + (process.env.REV ?? 'test'), {
    waitUntil: 'domcontentloaded',
  })
  // A direct visit renders static HTML first. Playwright waits until hydration enables the button.
  await loc('.ql .plot').waitFor()
  const skill = loc('.ql-tools a[download]')
  assert.equal(await skill.getAttribute('href'), '/nautilus-trader/lab-assets/nautilus-lab.zip')
  await click('ETH/USDT')
  await body('历史日线')
  assert.deepEqual(await table.allTextContents(), ['+0.29%', '-41.85%', '100,292.49', '66'])
  await click('原生核对')
  await body('全部一致')
  assert.match(await loc('.ql-native').innerText(), /2192 个报价事件/)
  await shot('native')
  await click('回测诊断')
  assert.match(await loc('.ql-diagnosis').innerText(), /2024-03-11.*2025-04-24/)
  await click('Python 策略')
  const editor = loc('.ql-code .cm-content')
  await editor.waitFor()
  await click('运行 Python 策略')
  await loc('.ql-indicator').or(loc('.ql-python [role=alert]')).first().waitFor({ timeout: 97000 })
  assert.equal(await loc('.ql-python [role=alert]').count(), 0)
  console.log('Python', await table.allTextContents())
  const initial = await table.allTextContents()
  await shot('editor')
  await click('均值回归模板')
  await click('运行 Python 策略')
  await body('已按当前参数完成回测')
  assert.notDeepEqual(await table.allTextContents(), initial)
  await click('请 AI 写策略 ↗')
  const q = page.getByLabel('向 AI 助教提问')
  assert.match(await q.inputValue(), /indicator\(close, fast, slow\)/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(await loc('.ai-source a').first().getAttribute('href'), /python-backtest.html#strategy-lab/)
  if (!live) {
    const changed = readFileSync('skills/nautilus-lab/assets/momentum.py', 'utf8').replace(
      'value > 1',
      'value > 2',
    )
    answer = '```python\n' + changed + '\n```\n[1]'
    await click('问 AI')
    const before = await table.allTextContents()
    await click('放入策略编辑器，暂不运行')
    assert.match(await editor.innerText(), /value > 2/)
    assert.deepEqual(await table.allTextContents(), before)
    assert.equal(calls.length, 1)
    assert.equal(calls[0].tutorMode, 'lab')
    assert.doesNotMatch(JSON.stringify(calls[0]), /def indicator|return -1 if|2025-12/)
  } else await click('关闭 AI 助教')
  await click('动量模板')
  await click('运行 Python 策略')
  await body('已按当前参数完成回测')
  assert.deepEqual(await table.allTextContents(), initial)
  await click('参数扫描')
  await click('扫描训练段')
  await body('锁定第一名')
  assert.equal(await loc('.ql-scan tbody tr').count(), 9)
  assert.equal(await loc('.ql-validation').count(), 0)
  await click('锁定第一名，验证留出段')
  await body('样本外验证')
  const result = await loc('.ql-validation').innerText()
  assert.match(result, /29\.60%/)
  assert.match(result, /40\.68%/)
  await loc('.ql-scan').scrollIntoViewIfNeeded()
  await shot('scan')
  await click('请 AI 诊断过拟合 ↗')
  assert.match(await q.inputValue(), /验证段.*29\.60%/)
  await click('查原文')
  await loc('.ai-source a').first().waitFor()
  assert.match(
    await loc('.ai-source a').first().getAttribute('href'),
    /reports-and-statistics.html#validation/,
  )
  await click('关闭 AI 助教')
  await click('核对验证段原生报告')
  await body('仅核对留出段')
  const testJob = folder + 'validation-job.json',
    testReport = folder + 'validation-report.json'
  await save('导出原生任务', testJob)
  rmSync(testReport, { force: true })
  const v = JSON.parse(
    execFileSync(python, ['skills/nautilus-lab/scripts/lab.py', '--job', testJob, '--native', testReport], {
      encoding: 'utf8',
    }),
  )
  assert.deepEqual(v.native, { version: '1.231.0', matched: true, fills: 10, days: 329, final: 129595.06 })
  await page.getByLabel('导入原生报告').setInputFiles(testReport)
  await body('全部一致')
  await click('收起验证段核对')
  await click('按此参数回测全段')
  await body('已按当前参数完成回测')
  await click('原生核对')
  await body('没有预先计算')
  const job = folder + 'job.json',
    report = folder + 'report.json'
  await save('导出原生任务', job)
  assert.doesNotMatch(readFileSync(job, 'utf8'), /def |code|strategy/)
  rmSync(report, { force: true })
  const info = JSON.parse(
    execFileSync(python, ['skills/nautilus-lab/scripts/lab.py', '--job', job, '--native', report], {
      encoding: 'utf8',
    }),
  )
  assert.equal(info.native.matched, true)
  const upload = page.getByLabel('导入原生报告')
  await upload.setInputFiles(report)
  await body('全部一致')
  console.log('Native', info.native)
  await page.setViewportSize({ width: 375, height: 830 })
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await fit()
  await click('参数扫描')
  await loc('.ql-scan').scrollIntoViewIfNeeded()
  await fit()
  await shot('mobile-scan')
  await click('Python 策略')
  await editor.waitFor()
  await fit()
  await shot('mobile-python')
  await click('区间震荡')
  await click('原生核对')
  await body('全部一致')
  await upload.setInputFiles(report)
  await body('任务不匹配')
  assert.equal(await loc('.ql-native .ql-detail').count(), 0)
  await fit()
  await click('回测诊断')
  await fit()
  await click('Python 策略')
  await editor.waitFor()
  await editor.click()
  await page.keyboard.press('ControlOrMeta+a')
  await page.keyboard.insertText('import os')
  await click('运行 Python 策略')
  await body('不支持 Import')
  await click('动量模板')
  await click('运行 Python 策略')
  await body('已按当前参数完成回测')
  const prices = Array.from({ length: 150 }, (_, i) =>
    [new Date(Date.UTC(2012, 0, 1 + i)).toISOString().slice(0, 10), 123.45, 125, 120, 123.45].join(','),
  )
  await page.getByLabel('导入 CSV').setInputFiles({
    name: 'private.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from(['date,open,high,low,close', ...prices].join('\n')),
  })
  await button('本机 CSV').waitFor()
  await click('参数扫描')
  await click('扫描训练段')
  await body('锁定第一名')
  await click('锁定第一名，验证留出段')
  await click('问 AI 验证方法 ↗')
  assert.equal(await q.inputValue(), '如何用时间切分检查过拟合？只用公开教材举例。')
  await click('关闭 AI 助教')
  await click('回测诊断')
  await click('问 AI 诊断步骤 ↗')
  assert.doesNotMatch(await q.inputValue(), /private|123.45|2012-|%|成交笔数/)
  await click('关闭 AI 助教')
  assert.deepEqual(errors, [])
  console.log(
    'PASS historical data, native baseline & round trip, Python presets and restrictions, chronological holdout, diagnosis, AI preview and mobile',
  )
} catch (e) {
  console.error((await loc('body').innerText()).slice(0, 1230), errors)
  await shot('failure')
  throw e
} finally {
  await browser.close()
}
