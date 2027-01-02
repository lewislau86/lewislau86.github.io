import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import {
  lessonLinks,
  lessons,
  numberMatches,
  projectQuestions,
  starter,
} from '../docs/.vitepress/theme/quant/course.ts'
import btc from '../skills/nautilus-lab/assets/btc-usdt.json' with { type: 'json' }

const run = (code) =>
  execFileSync(
    'python3',
    [
      '-c',
      `
import sys, json, math, statistics
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, 'skills/nautilus-lab/scripts')
import study, allocation, performance, paper, research
from lab import DEFAULTS, backtest, ROOT
from performance import CAPITAL as C
def throws(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected validation failure")
def bars(prices):
    return [dict(date=str(date(2025,1,1)+timedelta(days=i)),open=x,close=x,high=x,low=x)
            for i,x in enumerate(prices)]
` + code,
    ],
    { encoding: 'utf8' },
  )
test('BTC daily coverage and monthly provenance', () => {
  assert.equal(btc.symbol, 'BTCUSDT')
  assert.equal(btc.timezone, 'UTC')
  assert.equal(btc.rows.length, 1096)
  assert.equal(Object.keys(btc.sha256).length, 36)
  btc.rows.forEach(([date], i) => {
    assert.equal(date, new Date(Date.UTC(2023, 0, 1 + i)).toISOString().slice(0, 10))
    assert.match(btc.sha256['BTCUSDT-1d-' + date.slice(0, 7) + '.zip'], /^[a-f0-9]{64}$/)
  })
})
test('equity, underwater duration, annualization, open P/L, and undefined ratios', () =>
  run(`
dates = [b['date'] for b in bars([1]*32)]
a=performance.path_stats(dates[:6], [C,12_000_000,9_000_000,10_800_000,12_000_000,C],365)
assert a['longest']==2 and a['underwater']==1 and a['worst']==-.25 and a['annual'] is None
a=performance.path_stats(dates, [C]*30+[11_000_000,9_900_000],252)
assert math.isclose(a['months']['2025-01'],.1) and math.isclose(a['months']['2025-02'],-.1)
assert math.isclose(a['annual'],.99**(252/32)-1)
assert math.isclose(a['calmar'],a['annual']/.1)
assert math.isclose(a['volatility'],statistics.stdev([0]*30+[.1,-.1])*math.sqrt(252))
assert math.isclose(a['rolling'][-1],-.01)
a=performance.path_stats(dates,[C]*32,365)
assert all(a[k] is None for k in ['sharpe','sortino','calmar'])
data=bars([10000,10000,11000,9000,9500])
r={'orders':[[1,'buy',2,10000,2,0],[2,'sell',2,11000,2,0],[3,'buy',1,9000,1,0]],
   'equity':[C,C-2,C+1996,C+1995,C+2495],'qty':1,'fee':5}
a=performance.performance(data,r,365)
assert a['closed'][0]['pnl']==1996 and a['unrealized']==499 and a['profitFactor'] is None
assert a['winRate']==1 and a['longest']==1
`))
test('walk-forward never selects on the future, reruns costs independently, accounts for every date', () =>
  run(`
data=study.market('trend')
cfg=dict(DEFAULTS,fee=7,slip=11)
job=study.new_job(data,cfg,'trend')
r=study.analyse(job)
first=study.analyse(job,preview=True)
assert first==r['walk']['rounds'][0]['train'] and 'walk' not in first
cut=120
for fold in r['walk']['rounds']:
    assert fold['train']['end']==data[cut-1]['date'] and fold['first']==data[cut]['date']
    assert fold['train']['start']==data[cut-120]['date']
    assert fold['days']==40 and fold['last']==data[cut+39]['date']
    changed=data[:cut]+[dict(b,open=1,high=1,low=1,close=1) for b in data[cut:]]
    check=study.walk(changed,cfg,'',3,study.GRID)
    assert check['rounds'][(cut-120)//40]['train']==fold['train']
    rows=fold['train']['rows']
    assert len(rows)==9
    best=rows[0]
    near=[a['net'] for a in rows if
        abs([3,5,10].index(a['fast'])-[3,5,10].index(best['fast']))+
        abs([15,20,30].index(a['slow'])-[15,20,30].index(best['slow']))==1]
    assert fold['train']['adjacent']==statistics.median(near)
    test_cfg=dict(cfg,fast=best['fast'],slow=best['slow'])
    actual=study.trial(data[cut:cut+40],test_cfg,'')
    assert all(fold[k]==v for k,v in actual.items())
    cut+=40
assert cut==len(data)
for k in ('fee','slip'):
    for x in r['stress'][k]:
        assert x==dict(bp=x['bp'],**study.trial(data,dict(cfg,**{k:x['bp']}),''))
assert r['stress']['gap']['date']==data[r['orders'][0][0]+1]['date']
assert study.market('trend')==data
throws(lambda: study.analyse(dict(job,folds=7)))
throws(lambda: study.analyse(dict(job,grid=[[5],[40]])))
throws(lambda: study.analyse(dict(job,bars=data[:60])))
`))
test('cash-only folds, template coverage, report and custom source checks', () =>
  run(`
data=bars([10000000]*240)
r=study.analyse(study.new_job(data,dict(DEFAULTS,strategy='hold'),'csv'))
assert not r['orders'] and r['stress']['gap'] is None and not r['metrics']['closed']
assert '未成交' in study.markdown(r)
for key in study.STRATEGIES[:-1]:
    job=study.new_job(study.market('range'),dict(DEFAULTS,strategy=key),'range')
    rpt=study.analyse(job)
    m=rpt['metrics']
    assert sum(x['pnl'] for x in m['closed'])+m['unrealized']==m['equity'][-1]-C
    assert m['fees']==sum(x[4] for x in rpt['orders'])
    assert m['worst']==min(m['drawdown'])
    assert math.isclose(math.prod(1+x for x in m['months'].values()),1+m['net'])
code=(ROOT/'assets/roc.py').read_text(encoding='utf8')
job=study.new_job(study.market('gap'),dict(DEFAULTS,strategy='python'),'csv',code)
r=study.analyse(job,code)
assert code not in str(r)
throws(lambda: study.verify(r))
throws(lambda: study.verify(r,code+'\\n# change'))
r['commentary']='analysis'
assert study.verify(json.loads(json.dumps(r)),code)==r
throws(lambda: study.verify(dict(r,commentary='x'*4001),code))
r['walk']['rounds'][2]['net']+=.0001
throws(lambda: study.verify(r,code))
`))
test('portfolio common calendar, residual cash, causality, conservation and sell-first rebalancing', () =>
  run(`
def leg(data,weight,strategy='hold'):
    return dict(bars=data,weight=weight,strategy=strategy)
a,b=bars([10000]*7+[11000]*2),bars([10000]*7+[9500]*2)
ls=[leg(a,60),leg(b,40)]
r=allocation.portfolio(ls,0,0,0,1,2)
assert r['run']==r['base'] and r['run']['equity'][-1]==10400000
assert r['run']['contribution']==[600000,-200000]
assert r['run']['positions']==[600000000,400000000]
assert math.isclose(r['matrix'][0][1],-1)
r=allocation.portfolio([leg(a,50),leg(b[1:],40)],0,0,0,1,2)
assert r['dates'][0]==a[1]['date'] and r['run']['cash']==1000000
r=allocation.portfolio(ls,5,3,7,1,2)['run']
assert [x[2] for x in r['orders'][-2:]]==[-1,1]
assert sum(r['contribution'])==r['equity'][-1]-C==r['cash']+sum(r['values'])-C
assert all(x[-1]>=0 for x in r['orders'])
assert sum(x[5] for x in r['orders'])==r['fees']
assert allocation.corr([1,1],[2,3]) is None
throws(lambda: allocation.portfolio([leg(a,80),leg(b,30)],fast=1,slow=2))
throws(lambda: allocation.portfolio([leg(a,60),leg(b[-3:],40)],fast=1,slow=2))
ls=[leg(study.market('trend'),45,'ma'),leg(study.market('gap'),45,'bollinger')]
r=allocation.portfolio(ls)['run']
earlier=allocation.portfolio([dict(l,bars=l['bars'][:150]) for l in ls])['run']
assert earlier['equity']==r['equity'][:150]
assert earlier['orders']==[o for o in r['orders'] if o[0]<=ls[0]['bars'][149]['date']]
`))
test('virtual queue fills strictly later, cancellation, UTC rollover, rejection and no double fees', () =>
  run(`
t=1735776000000
ev=[[t-1000,10000,10000,2000,t-500],[t-500,9200,9200,0,0],
    [t,9000,9500,-3000,t],[t+100,9500,9500,0,0]]
acc=dict(schema='paper/1',mode='live',asset='eth',fee=10,slip=0,events=ev)
r=paper.daily(acc)
assert r['fills']==1 and len(r['days'])==2 and r['days'][0]['pending']==2000
assert r['orders'][0]['time']==t and r['orders'][1]['status']=='持仓不足'
d=r['days'][1]
assert d['date']=='2025-01-02' and d['pnl']==982 and d['fees']==18 and d['qty']==2000
assert d['cash']==C-18018 and d['equity']==C+982 and d['rejected']==1
assert paper.daily(dict(acc,events=[[t-1,10000,10000,0,0],ev[-1]]))['orders']==[]
assert paper.daily(dict(acc,events=[[t-1,10000,10000,1000000,t-1],[t,100000,100000,0,0]]))['orders'][0]['status']=='现金不足'
throws(lambda: paper.daily(dict(acc,events=ev+[ev[-1]])))
throws(lambda: paper.daily(dict(acc,mode='history')))
throws(lambda: paper.daily(dict(acc,events=[ev[0],[t-750,10000,10000,1,t-750]])))
`))
test('every level retrieves book sections and grades numbers or executed code, including report readings', () => {
  assert.equal(lessons.length, 7)
  for (const l of lessons) {
    const links = lessonLinks(l.chapter)
    assert.equal(new Set(links).size, 3)
    for (const link of links) {
      const [url, id] = link.split('#')
      assert(url.startsWith('/nautilus-trader/'))
      assert(readFileSync('docs' + url.replace('.html', '.md'), 'utf8').includes('{#' + id + '}'))
    }
    for (const [, v] of l.questions) assert(numberMatches(v, Number(v)))
  }
  assert(numberMatches('−5.21', -5.212, 0.00501))
  for (const s of ['', '1e5', ' ', '+', '.', '0%']) assert(!numberMatches(s, 0))
  const correct = starter
    .replace('return None', 'return close[-1]-close[-2] if len(close)>1 else None')
    .replace('return 0', 'return 0 if not value else 1 if value>0 else -1')
  const result = JSON.parse(
    run(`
assert research.challenge(${JSON.stringify(starter)})==[False,False]
assert research.challenge(${JSON.stringify(correct)})==[True,True]
print(json.dumps(study.analyse(study.new_job(study.market('eth'),DEFAULTS,'eth'))))
`),
  )
  assert.equal(result.metrics.fills, 66)
  assert.equal(result.metrics.longest, 502)
  assert.deepEqual(
    projectQuestions(result).map((q) => q.n.toFixed(2)),
    ['41.85', '1.00', '-139.76', result.walk.rounds.at(-1).fills.toFixed(2)],
  )
})
