import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import btc from '../skills/nautilus-lab/assets/btc-usdt.json' with { type: 'json' }
import history from '../skills/nautilus-lab/assets/eth-usdt.json' with { type: 'json' }
import examples from './data/nautilus-quotes.json' with { type: 'json' }
import reports from './data/nautilus-native.json' with { type: 'json' }
import { defaults, simulate, pricesCsv, readBars } from '../docs/.vitepress/theme/quant/engine.ts'
import { compareReport, digest, jobFor, diagnosis } from '../docs/.vitepress/theme/quant/review.ts'

const eth = history.rows.map(([date, open, high, low, close]) => ({ date, open, high, low, close }))
const python = (code) => execFileSync('python3', ['-c', code], { encoding: 'utf8' })

test('ETH contains all UTC dates in the three years and 36 source checksums', () => {
  assert.equal(history.symbol, 'ETHUSDT')
  assert.equal(history.timezone, 'UTC')
  assert.equal(history.interval, '1d')
  assert.equal(eth.length, 1096)
  eth.forEach(({ date }, i) => {
    assert.equal(date, new Date(Date.UTC(2023, 0, 1 + i)).toISOString().slice(0, 10))
    assert.match(history.sha256['ETHUSDT-1d-' + date.slice(0, 7) + '.zip'], /^[a-f0-9]{64}$/)
  })
  assert.deepEqual(readBars(pricesCsv(eth)), eth)
})
test('all native reference runs match by fingerprint, executions and daily NAV', async () => {
  const ids = new Set(reports.map((r) => r.input))
  assert.equal(ids.size, 15)
  for (const bars of [
    ...examples.map((s) => s.bars),
    eth,
    btc.rows.map(([date, open, high, low, close]) => ({ date, open, high, low, close })),
  ]) {
    for (const strategy of ['ma', 'breakout', 'hold']) {
      const r = simulate(bars, { ...defaults, strategy })
      const id = await digest(jobFor(bars, r))
      assert.ok(ids.delete(id))
      const report = reports.find((item) => item.input === id)
      assert.deepEqual(compareReport(report, id, r).errors, [])
      assert.deepEqual(
        report.fillDates,
        r.orders.map((o) => bars[o.index].date),
      )
    }
  }
  assert.equal(ids.size, 0)
})
test('a matched flag cannot conceal changed fills, equity, balances or different inputs', async () => {
  const r = simulate(eth, defaults)
  const job = jobFor(eth, r)
  const id = await digest(job)
  const copy = structuredClone(reports.find((item) => item.input === id))
  assert.throws(() => compareReport({ ...copy, version: 'unknown' }, id, r))
  assert.throws(() => compareReport({ ...copy, equity: [] }, id, r))
  const other = await digest({ ...job, fee: job.fee + 1 })
  assert.throws(() => compareReport(copy, other, r), /不匹配/)
  copy.matched = true
  copy.orders[0][4]++
  copy.equity[4]++
  copy.cash++
  assert.deepEqual(compareReport(copy, id, r), {
    day: 4,
    order: 0,
    errors: ['第 5 根日线权益不同', '第 1 笔成交不同', '期末现金或持仓不同'],
  })
  const { from, to, free } = diagnosis(r, eth)
  assert.deepEqual([eth[from].date, eth[to].date], ['2024-03-11', '2025-04-24'])
  assert.equal(free, simulate(eth, { ...defaults, fee: 0, slip: 0 }).net)
})
test('Python strategy sees only its prefix, validates signals, and selection ignores the holdout', () => {
  const out = JSON.parse(
    python(`
import json,sys
from pathlib import Path
sys.path.insert(0,'skills/nautilus-lab/scripts')
from lab import DEFAULTS, scan, evaluate, historical, backtest, read_tape, tape
source=Path('skills/nautilus-lab/assets/momentum.py').read_text()
cfg={**DEFAULTS,'strategy':'python'}
bars=historical()
args=(cfg,source,[3,5,10],[15,20,30])
train=scan(bars,*args)
assert 'validation' not in train and 'benchmark' not in train
cut=train['cut']
changed=bars[:cut]+[dict(b,open=100,high=100,low=100,close=100) for b in bars[cut:]]
assert scan(changed,*args)==train
a,series=backtest(bars,cfg,source)
assert backtest(changed,cfg,source)[1][:cut]==series[:cut]
assert all(x==[0,None] for x in series[:cfg['slow']-1])
for bad in ['import os',source.replace('return 0','return 2'),source.replace('sum(close[-fast:])','close * 1000000'),source.replace('return 0','return close.__class__')]:
    try: evaluate(bad,(1,2,3),1,2)
    except ValueError: pass
    else: raise AssertionError(bad)
job=tape(bars,a['signals'],cfg)
assert read_tape(job)==bars
for invalid in [dict(job,signals=[0]),dict(job,code=source),dict(job,fee=True),dict(job,rows=job['rows'][::-1])]:
    try: read_tape(invalid)
    except ValueError: pass
    else: raise AssertionError('invalid job accepted')
print(json.dumps([a,series,scan(bars,*args,reveal=True)]))
`),
  )
  const [oracle, series, grid] = out
  const r = simulate(eth, { ...defaults, strategy: 'python' }, series)
  assert.deepEqual(
    r.points.map((p) => p.equity),
    oracle.equity,
  )
  assert.deepEqual(jobFor(eth, r).signals, oracle.signals)
  for (const o of r.orders) assert.equal(series[o.index - 1][0], o.side === 'buy' ? 1 : -1)
  assert.equal(grid.cut, 767)
  assert.equal(grid.rows.length, 9)
  assert.deepEqual([grid.rows[0].fast, grid.rows[0].slow, grid.validation.equity], [10, 30, 129595.06])
})
test('downloaded skill is self-contained and identical to source, including its validation CLI', () => {
  const info = JSON.parse(
    python(`
import zipfile,tempfile,subprocess,sys,json
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile('docs/public/nautilus-trader/lab-assets/nautilus-lab.zip') as z:
        for name in z.namelist():
            assert name.startswith("nautilus-lab/") and '..' not in Path(name).parts
            assert z.read(name)==(Path('skills')/name).read_bytes()
        z.extractall(tmp)
    root=Path(tmp)/'nautilus-lab'
    assert (root/'SKILL.md').is_file() and (root/'scripts/native.py').is_file()
    result=json.loads(subprocess.check_output([sys.executable,'scripts/lab.py','--python','assets/momentum.py','--validate','--export','job.json'],cwd=root))
    job=json.loads((root/'job.json').read_text())
    assert len(job['rows'])==329 and result['holdoutStart']==job['rows'][0][0]
    assert set(job)=={'schema','rows','signals','fee','slip','exposure'}
    (root/'notes.txt').write_text('public note')
    def study(*args):
        subprocess.check_output([sys.executable, 'scripts/study.py', *args], cwd=root)
    study('--sample','btc','--strategy','bollinger','--output','trial')
    study('--verify','trial/report.json','--notes','notes.txt','--output','final')
    data=json.loads((root/'final/report.json').read_text())
    assert data['commentary']=='public note' and data['job']['label']=='btc'
    assert 'public note' in (root/'final/report.md').read_text()
    print(json.dumps(result))
`),
  )
  assert.equal(info.settings.slow, info.scan.rows[0].slow)
  assert.equal(info.settings.fast, info.scan.rows[0].fast)
  assert.equal(info.scan.validation.trades, 10)
  assert.equal(info.holdoutStart, '2025-02-06')
  for (const [pub, source] of [
    ['code/quant_lab.py', 'skills/nautilus-lab/scripts/quant_lab.py'],
    ['lab-assets/native.json', 'scripts/data/nautilus-native.json'],
    ['lab-assets/btc-usdt.json', 'skills/nautilus-lab/assets/btc-usdt.json'],
    ['lab-assets/eth-usdt.json', 'skills/nautilus-lab/assets/eth-usdt.json'],
  ])
    assert.deepEqual(readFileSync('docs/public/nautilus-trader/' + pub), readFileSync(source))
})
