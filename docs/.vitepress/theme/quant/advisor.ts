import {
  actionLabels,
  type JournalAction as Action,
  type JournalInput,
  type JournalSnapshot,
  type FailureCode,
} from './journal.ts'
import type { AdvisorJob, ExperimentContextData } from './experiment'
import { pct, money } from './engine.ts'

type Metrics = { net: number; worst: number; feesCents: number; equityCents: number; fills: number }
type Comparison = {
  strategy: Metrics
  benchmark: Metrics
  gapCents: number
  gapPP: number
  excessFeesCents: number
  assetContributionDeltaCents?: number[]
}
type Drawdown = {
  worst: number
  peakDate: string | null
  troughDate: string | null
  recoveryDate: string | null
}
export type Evidence = {
  jobId: string
  id: string
  action: Action
  verified: boolean
  verification: {
    matched: boolean
    strategy: { days: number; fills: number }
    benchmark: { days: number; fills: number }
  }
  context: { start: string; end: string; days: number; fee: number; slip: number }
  original: Comparison
  counterfactual: Comparison | null
  attribution: { mainCause: boolean | null; reductionRatio: number | null; reductionCents: number } | null
  risk?: { flag: boolean; threshold: number; strategy: Drawdown; benchmark: Drawdown }
  stability?: {
    status: 'computed' | 'insufficient'
    computed: number
    wins: number
    segments: { start: string; end: string; comparison: Comparison | null }[]
  }
}
export type Results = Partial<Record<Action, Evidence>>
export const tests = ['fee', 'slip', 'risk', 'stability'] as const
export type Test = (typeof tests)[number]
export type Focus = Test | 'auto'
export const goals: Record<Focus, string> = {
  auto: '为什么这次跑赢或跑输？',
  fee: '主要是手续费吗？',
  slip: '滑点能解释差距吗？',
  risk: '最大回撤发生在哪段？',
  stability: '换一段时间还有效吗？',
}
export const hypotheses: Record<Action, string> = {
  baseline: '同样的资金、行情和成本，当前策略能跑赢持有基准。',
  fee: '双方免手续费后，原先落后的差距会缩小一半以上。',
  slip: '双方免滑点后，原先落后的差距会缩小一半以上。',
  risk: '从任一历史高点到此后低点，损失都小于 30%。',
  stability: '固定参数，三段分别从空仓开始，至少两段能跑赢。',
  verify: '从成交和收盘价重建现金、持仓和权益，每天都应一致。',
}
export const owners = {
  baseline: '策略研究',
  fee: '策略研究',
  slip: '策略研究',
  risk: '风险审查',
  stability: '风险审查',
  verify: '独立复核',
}
export const remaining = (results: Results) => tests.filter((a) => !results[a])

// The job schema only contains ASCII identifiers, ISO dates, integers and arrays.
export async function jobKey(job: AdvisorJob) {
  const canonical = JSON.stringify(job, (_, v) =>
    v && typeof v === 'object' && !Array.isArray(v)
      ? Object.fromEntries(
          Object.keys(v)
            .sort()
            .map((k) => [k, v[k]]),
        )
      : v,
  )
  return Array.from(
    new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(canonical))),
    (b) => b.toString(16).padStart(2, '0'),
  ).join('')
}
export function importedSnapshot(job: AdvisorJob, days: number): JournalSnapshot {
  if (job.kind === 'single') {
    const {
      label,
      settings: { strategy, fast, slow, exposure, fee, slip },
      periods,
      folds,
    } = job.args
    return {
      source: 'private',
      symbol: label as JournalSnapshot['symbol'],
      strategy: strategy === 'python' ? 'custom' : strategy,
      params: { fast, slow, exposure, fee, slip, periods, folds, days },
    }
  }
  const { legs, fee = 5, slip = 3, interval = 30, fast = 5, slow = 20, periods = 365 } = job.args
  return {
    source: 'private',
    symbol: 'portfolio',
    strategy: 'combined',
    params: {
      days,
      fee,
      slip,
      interval,
      fast,
      slow,
      periods,
      count: legs.length,
      exposure: legs.reduce((sum, l) => sum + l.weight, 0),
    },
  }
}
export function modelInput(
  snapshot: JournalSnapshot,
  focus: Focus,
  r: Results,
  contextData?: ExperimentContextData,
) {
  if (
    !r.baseline ||
    !r.baseline.verified ||
    !remaining(r).length ||
    !['public', 'combined'].includes(snapshot.source) ||
    snapshot.symbol === 'csv' ||
    snapshot.strategy === 'custom'
  )
    return
  const { original: x, context } = r.baseline
  const { fast = 0, slow = 0, interval = 0, exposure = 100 } = snapshot.params
  const chart =
    contextData?.cursor && contextData.account
      ? {
          bar: contextData.cursor.index + 1,
          drawdown: +(contextData.account.drawdown * 100).toFixed(5),
          holding: contextData.account.qty > 0,
          event: contextData.fill?.side || (contextData.rejected ? 'rejected' : 'none'),
          signal: contextData.signal || 'none',
          last: !!contextData.lastBar,
        }
      : undefined
  return {
    kind: 'research-plan',
    version: 1,
    focus: focus !== 'auto' && r[focus] ? 'auto' : focus,
    strategy: snapshot.strategy,
    stats: {
      net: +(x.strategy.net * 100).toFixed(5),
      benchmark: +(x.benchmark.net * 100).toFixed(5),
      worst: +(x.strategy.worst * 100).toFixed(5),
      gapPP: +x.gapPP.toFixed(5),
      fills: x.strategy.fills,
      fee: context.fee,
      slip: context.slip,
      exposure,
      fast,
      slow,
      days: context.days,
      interval,
    },
    tested: tests.filter((a) => !!r[a]),
    ...(chart ? { chart } : {}),
  }
}
export type Proposal = { action: Test; hypothesis: string; reason: string }
export function readProposal(raw: string, focus: Focus, r: Results): Proposal {
  const x = JSON.parse(raw)
  const clean = (s: unknown) =>
    typeof s === 'string' && s.trim().length > 0 && s.length <= 180 && !/[<>]|https?:\/\//i.test(s)
  if (
    !x ||
    Object.keys(x).sort().join() !== 'action,hypothesis,reason,version' ||
    x.version !== 1 ||
    !remaining(r).includes(x.action) ||
    (focus !== 'auto' && !r[focus] && x.action !== focus) ||
    !clean(x.hypothesis) ||
    !clean(x.reason)
  )
    throw Error('未采纳模型规划。只允许未执行的对照和风险工具。')
  return x
}

// Each role sees only the evidence needed for its own decision. The reviewer
// can veto every step, including the result of a model-directed experiment.
function researcher(x: Comparison, fee?: Evidence, slip?: Evidence): Test | undefined {
  if (!fee && !slip) return x.gapCents > 0 && x.excessFeesCents > 0 ? 'fee' : 'slip'
  if (!fee) return 'fee'
  if (!slip) return 'slip'
}
function riskOfficer(
  worst: number,
  risk?: Evidence['risk'],
  stability?: Evidence['stability'],
): Test | undefined {
  if (!risk && worst <= -0.3) return 'risk'
  if (!stability) return 'stability'
  if (!risk) return 'risk'
}
export function veto(r: Results) {
  const rows = Object.values(r)
  return rows.some(
    (e) =>
      !e.verified ||
      !e.verification.matched ||
      e.jobId !== rows[0].jobId ||
      e.original.strategy.equityCents !== rows[0].original.strategy.equityCents ||
      e.original.benchmark.equityCents !== rows[0].original.benchmark.equityCents,
  )
}
export function nextTool(r: Results, focus: Focus = 'auto'): Action | undefined {
  if (veto(r)) return
  if (!r.baseline) return 'baseline'
  if (focus !== 'auto' && !r[focus]) return focus
  const x = r.baseline.original
  const cause = researcher(x, r.fee, r.slip)
  const stress = riskOfficer(x.strategy.worst, r.risk?.risk, r.stability?.stability)
  // If the cost hypothesis fails, first look for the interval in which the
  // strategy fell behind. If it holds, challenge it with the other cost.
  const support = r.fee?.attribution?.mainCause || r.slip?.attribution?.mainCause
  if (cause && x.gapCents > 0 && ((!r.fee && !r.slip) || support)) return cause
  return stress ?? cause ?? (r.verify ? undefined : 'verify')
}
export const gap = (pp: number) =>
  pp === 0 ? '持平' : (pp > 0 ? '落后 ' : '领先 ') + Math.abs(pp).toFixed(5) + ' 个百分点'
export function finding(e: Evidence) {
  if (!e.verified || !e.verification.matched) return '核算不一致，停止归因并检查首个差异。'
  const { original: x, attribution: a, risk, stability } = e
  if (e.action === 'baseline')
    return (
      '策略 ' +
      pct(x.strategy.net) +
      '，基准 ' +
      pct(x.benchmark.net) +
      '，' +
      gap(x.gapPP) +
      '。' +
      (!x.strategy.fills ? '策略没有成交，请检查预热长度和信号。' : '')
    )
  if (a && e.counterfactual) {
    const label = e.action === 'fee' ? '手续费' : '滑点'
    const start = '双方免' + label + '后' + gap(e.counterfactual.gapPP) + '。'
    if (a.mainCause === null || a.reductionRatio === null) return start + '原本没有落后，无法估计追回比例。'
    const change =
      (a.reductionRatio < 0 ? '差距扩大 ' : '差距缩小 ') + (100 * Math.abs(a.reductionRatio)).toFixed(2) + '%'
    return (
      start +
      change +
      '，' +
      (a.mainCause ? '超过一半，支持本题假设。' : '未超过一半，不支持主要归因于' + label + '。')
    )
  }
  if (risk) {
    const t = risk.strategy
    return (
      (risk.flag ? '触及 30% 教学警戒线。' : '未触及 30% 教学警戒线。') +
      '最大回撤 ' +
      pct(t.worst) +
      (t.troughDate
        ? '，从 ' +
          (t.peakDate || '初始资金') +
          ' 到 ' +
          t.troughDate +
          '，' +
          (t.recoveryDate ? t.recoveryDate + ' 恢复。' : '样本结束仍未恢复。')
        : '。')
    )
  }
  if (stability)
    return (
      '跑赢 ' +
      stability.wins +
      ' / ' +
      stability.computed +
      ' 个可计算时段。' +
      (stability.status === 'insufficient'
        ? '部分时段太短，暂不判断稳定性。'
        : stability.wins >= 2
          ? '至少两段跑赢，仍需新样本。'
          : '未能在多数时段跑赢。')
    )
  return '按双方成交重建现金流和持仓，逐日盯市核对 ' + e.context.days + ' 天，相差 0 分。'
}
export function entry(e: Evidence, snapshot: JournalSnapshot, r: Results): JournalInput {
  const failures: FailureCode[] = []
  const x = e.original
  if (veto(r)) failures.push('mismatch')
  else {
    if (!x.strategy.fills) failures.push('no-fills')
    if (e.attribution?.mainCause === null) failures.push('no-gap')
    if (e.risk?.flag) failures.push('risk')
    if (e.stability?.status === 'insufficient') failures.push('insufficient')
    else if (e.stability && e.stability.wins < 2) failures.push('weak')
    if (e.attribution?.mainCause === false || (e.action === 'baseline' && x.gapCents >= 0))
      failures.push('refuted')
  }
  const next = nextTool(r)
  const outcome = failures.some((f) => ['mismatch', 'risk', 'weak', 'refuted'].includes(f))
    ? 'failed'
    : failures.length
      ? 'inconclusive'
      : 'passed'
  const share = e.attribution?.reductionRatio
  return {
    key: e.jobId,
    action: e.action,
    snapshot,
    failures,
    outcome,
    next: next ? [next] : [],
    metrics: {
      net: x.strategy.net,
      worst: x.strategy.worst,
      benchmark: x.benchmark.net,
      gapPP: x.gapPP,
      fills: x.strategy.fills,
      ...(share == null ? {} : { share }),
    },
  }
}

export function synthesis(r: Results) {
  if (veto(r)) return '独立复核否决本轮。暂停解释，核对输入、成交与每日权益后重新研究。'
  const x = r.baseline?.original
  if (!x) return '请先核算策略与基准。'
  if (!x.strategy.fills) return '策略没有成交。请检查信号和可用行情长度，补足预热样本后再判断。'
  const factors = [r.fee, r.slip]
    .filter((e) => e?.attribution?.mainCause)
    .map((e) => (e?.action === 'fee' ? '手续费' : '滑点'))
  const cause =
    x.gapCents <= 0
      ? '没有落后差距，成本主因问题不适用。'
      : !r.fee || !r.slip
        ? '还缺成本对照。'
        : factors.length
          ? factors.join('、') + '单独移除时可追回过半差距。'
          : '单独移除手续费或滑点都未追回过半差距。'
  const risk = r.risk?.risk?.flag ? '回撤触及警戒线。' : ''
  const stability = r.stability?.stability
  const caution =
    stability?.status === 'insufficient'
      ? '请补充更长行情。'
      : stability && stability.wins < 2
        ? '多数时段未跑赢。'
        : ''
  const next = nextTool(r)
  const follow = next
    ? '下一步做' + actionLabels[next] + '。'
    : x.assetContributionDeltaCents && x.gapCents > 0
      ? '下一步固定权重和成本，将定期调仓改为仅信号切换，核对各资产持仓变化。'
      : '下一步冻结参数，在未参与本轮研究的新样本上复验。'
  return gap(x.gapPP) + '。' + cause + risk + caution + follow
}
export function report(r: Results, snapshot: JournalSnapshot, order: Action[]) {
  const base = r.baseline!
  return [
    '# 量化实验室 · 联合研究报告',
    '',
    base.context.start + ' 至 ' + base.context.end + ' · ' + snapshot.symbol + ' / ' + snapshot.strategy,
    '',
    '输入指纹 `' + base.jobId + '`',
    '',
    Object.entries(snapshot.params)
      .map(([k, v]) => k + '=' + v)
      .join(' · '),
    '',
    ...order.flatMap((a) => [
      '## ' + owners[a] + ' · ' + actionLabels[a],
      '',
      hypotheses[a],
      '',
      finding(r[a]!),
      '',
      '证据 `' + r[a]!.id + '`',
      '',
    ]),
    ...(base.original.assetContributionDeltaCents ?? []).map(
      (v, i) => '资产 ' + (i + 1) + ' 对基准贡献差额 ' + money(v) + '  ',
    ),
    '',
    '## 综合意见',
    '',
    synthesis(r),
    '',
    '历史模拟。成本对照固定其他参数，单项影响不可相加。三段各自预热，未重新选参。复核针对账本，未进行原生引擎验证。',
  ].join('\n')
}
