import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const prelude = `
import sys, json, copy
sys.path.insert(0, 'skills/nautilus-lab/scripts')
import advisor, study
from lab import DEFAULTS
legs = [dict(bars=study.market(k), weight=w, strategy='hold') for k,w in [('eth',60),('btc',40)]]
job = {'kind':'portfolio','args':{'legs':legs}}
`
const py = (code) => execFileSync('python3', ['-c', prelude + code], { encoding: 'utf8' })

test('16 historical single-variable controls reproduce reference cents and conclusions', () => {
  const result = JSON.parse(
    py(`
rows=[]
for step in (0,7,30,90):
 for fee in (5,100):
  job['args'].update(interval=step,fee=fee,slip=3)
  for action in ('fee','slip'):
   x=advisor.run(job,action)
   assert x['verified'] and x['verification']['benchmark']['matched']
   assert 'bars' not in x and 'args' not in x
   rows.append([x['original']['gapCents'],x['counterfactual']['gapCents'],x['attribution']['mainCause']])
print(json.dumps(rows))
`),
  )
  assert.deepEqual(result, [
    [0, 0, null],
    [0, 0, null],
    [0, 0, null],
    [0, 0, null],
    [457657, 404457, false],
    [457657, 425763, false],
    [1433979, 404457, true],
    [1433979, 1404151, false],
    [685005, 659621, false],
    [685005, 669778, false],
    [1155647, 659621, false],
    [1155647, 1141096, false],
    [72075, 55192, false],
    [72075, 61956, false],
    [384742, 55192, true],
    [384742, 375105, false],
  ])
})

test('snapshot isolation, identity, no source/raw bars in summaries, and tamper rejection', () => {
  assert.equal(
    py(`
before=copy.deepcopy(job)
x=advisor.run(job,'fee')
assert job==before
assert x==advisor.run(job,'fee')
bundle={'schema':'advisor-bundle/1','job':job,'evidence':x}
assert advisor.verify(bundle)==x
for mutate in ('metric','role','job'):
 b=copy.deepcopy(bundle)
 if mutate=='metric': b['evidence']['original']['gapCents']+=1
 elif mutate=='role': b['evidence']['team'][0]['finding']='forged'
 else: b['job']['args']['fee']=10
 try: advisor.verify(b)
 except ValueError: pass
 else: raise AssertionError('tampering accepted')
assert 'bars' not in advisor.canonical(x)
assert advisor.run(job,'slip')['id'] != x['id']
print('ok')
`).trim(),
    'ok',
  )
})

test('short single samples, risk dates, fixed segments and uninvested cash remain explicit', () => {
  assert.equal(
    py(`
single={'kind':'single','args':study.new_job(study.market('eth')[:45],dict(DEFAULTS),'csv')}
for action in advisor.ACTIONS:
 x=advisor.run(single,action)
 assert x['verified']
 if action=='stability':
  assert x['stability']['status']=='insufficient'
  assert x['stability']['computed']==0
assert advisor.run(single,'baseline')['context']['days']==45
single['args']['settings']['strategy']='hold'
single['args']['bars']=study.market('eth')[:3]
assert advisor.run(single,'risk')['verified']
# Repeated flat high prices exceed integer-account budget: cash earns zero, not market returns.
for b in single['args']['bars']:
 for key in ('open','high','low','close'): b[key]=100000000
x=advisor.run(single,'baseline')
assert x['original']['strategy']['fills']==0
assert x['original']['strategy']['net']==0
long=advisor.run(job,'stability')['stability']
assert long['status']=='computed' and long['computed']==3
assert all(a['end']<b['start'] for a,b in zip(long['segments'],long['segments'][1:]))
print('ok')
`).trim(),
    'ok',
  )
})

test('independent reviewer catches fill price, cash, fee and equity corruption', () => {
  assert.equal(
    py(`
dates,assets,actual,base=advisor._execute(job)
for kind,key in [('portfolio','equity'),('portfolio','cash'),('portfolio','fee'),('portfolio','price')]:
 r=copy.deepcopy(actual)
 if key=='equity': r['equity'][2]+=1
 elif key=='cash': r['cash']+=1
 elif key=='fee': r['orders'][0][5]+=1
 else: r['orders'][0][4]+=1
 assert not advisor.reconstruct(kind,dates,assets,r,5,3)['matched']
print('ok')
`).trim(),
    'ok',
  )
})

test('invalid actions, costs, weights, calendars and custom-source mismatch fail closed', () => {
  assert.equal(
    py(`
cases=[]
cases.append((job,'execute-shell'))
for field,value in [('fee',101),('interval',1),('legs',[dict(legs[0],weight=101),legs[1]])]:
 b=copy.deepcopy(job); b['args'][field]=value; cases.append((b,'baseline'))
b=copy.deepcopy(job); b['args']['legs'][0]['bars'][1]['date']=b['args']['legs'][0]['bars'][0]['date']; cases.append((b,'risk'))
single={'kind':'single','args':study.new_job(study.market('eth')[:50],dict(DEFAULTS,strategy='python'),'csv','def signal(): pass')}
cases.append((single,'baseline'))
for b,action in cases:
 try: advisor.run(b,action)
 except (ValueError,TypeError,KeyError): pass
 else: raise AssertionError('invalid input accepted')
print('ok')
`).trim(),
    'ok',
  )
})

test('CLI exports reusable all-action bundle, human report, and independently verifies each item', () => {
  const root = mkdtempSync(join(tmpdir(), 'nautilus-advisor-'))
  const output = join(root, 'run')
  try {
    const script = 'skills/nautilus-lab/scripts/advisor.py'
    const evidence = JSON.parse(
      execFileSync('python3', [script, '--action', 'all', '--output', output], { encoding: 'utf8' }),
    )
    assert.equal(evidence.length, 6)
    assert.ok(readFileSync(join(output, 'report.md'), 'utf8').includes('缩小比例'))
    const verified = JSON.parse(
      execFileSync('python3', [script, '--verify', join(output, 'bundle.json')], { encoding: 'utf8' }),
    )
    assert.deepEqual(verified, evidence)
    const bundle = JSON.parse(readFileSync(join(output, 'bundle.json'), 'utf8'))
    bundle.evidence[2].attribution.mainCause = true
    const forged = join(root, 'forged.json')
    writeFileSync(forged, JSON.stringify(bundle))
    assert.throws(() => execFileSync('python3', [script, '--verify', forged], { stdio: 'pipe' }))
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test('role handoffs bind fresh fields, reject duplicate roles, false claims, vetoes and changed inputs', () => {
  py(`
rows=[advisor.run(job,a) for a in advisor.ACTIONS]
def record(role,idx,path):
 e=rows[idx]
 return dict(role=role,executionMode='independent-agent',jobId=e['jobId'],actions=list(advisor.ACTIONS),evidenceIds=[r['id'] for r in rows],claims=[dict(text='观察',evidenceId=e['id'],path=path,observed=advisor._claim_value(e,path),interpretation='样本内验证')],gaps=[],verdict='supported')
roles=[record('researcher',1,'attribution.mainCause'),record('risk',4,'stability.segments[1].comparison.gapCents'),record('reviewer',5,'verification.matched'),record('synthesis',3,'risk.flag')]
assert len(advisor.check_team(rows,roles))==4
for change in ('role','claim','veto','job','ref','index','type'):
 r=copy.deepcopy(roles)
 c=r[0]['claims'][0]
 if change=='role': r[3]['role']='reviewer'
 if change=='claim': c['observed']=True
 if change=='type': c['observed']=0
 if change=='veto': r[2]['verdict']='blocked'
 if change=='job': r[1]['jobId']='wrong'
 if change=='ref': c['evidenceId']='wrong'
 if change=='index': r[1]['claims'][0]['path']='stability.segments[5].comparison.gapCents'
 try: advisor.check_team(rows,r)
 except ValueError: continue
 raise AssertionError(change)
`)
})
