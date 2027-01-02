/** Research history is a reminder, never trusted computation evidence. */
export const actions = ['baseline', 'fee', 'slip', 'risk', 'stability', 'verify'] as const
export type JournalAction = (typeof actions)[number]
export const actionLabels: Record<JournalAction, string> = {
  baseline: '基准实验',
  fee: '免手续费',
  slip: '免滑点',
  risk: '风险检查',
  stability: '稳定性检查',
  verify: '重新复核',
}
export const failureLabels = {
  refuted: '假设未获支持',
  'no-fills': '没有成交',
  'no-gap': '无落后差距',
  risk: '风险超限',
  weak: '稳定性不足',
  mismatch: '复核不一致',
  insufficient: '证据不足',
  error: '运行未完成',
  rejected: '输入被拒绝',
} as const
export type FailureCode = keyof typeof failureLabels
export type JournalSnapshot = {
  source: 'public' | 'private' | 'custom' | 'combined'
  symbol: 'eth' | 'btc' | 'trend' | 'range' | 'gap' | 'csv' | 'portfolio'
  strategy:
    'ma' | 'breakout' | 'hold' | 'momentum' | 'reversion' | 'bollinger' | 'roc' | 'custom' | 'combined'
  params: Partial<
    Record<
      'fast' | 'slow' | 'exposure' | 'fee' | 'slip' | 'interval' | 'days' | 'periods' | 'folds' | 'count',
      number
    >
  >
}
export type JournalInput = {
  key: string
  action: JournalAction
  snapshot: JournalSnapshot
  outcome: 'passed' | 'failed' | 'inconclusive'
  metrics?: Partial<Record<'net' | 'worst' | 'benchmark' | 'gapPP' | 'fills' | 'share', number>>
  failures?: FailureCode[]
  next?: JournalAction[]
}
export type JournalEntry = JournalInput & {
  id: string
  at: number
  origin: 'session' | 'stored'
  evidence: 'recheck-required'
}
export const JOURNAL_KEY = 'nautilus-research-journal-v1'
export const MAX_ENTRIES = 120
const metricNames = ['net', 'worst', 'benchmark', 'gapPP', 'fills', 'share']
const strategies = [
  'ma',
  'breakout',
  'hold',
  'momentum',
  'reversion',
  'bollinger',
  'roc',
  'custom',
  'combined',
]
const obj = (x: unknown): x is Record<string, unknown> =>
  !!x &&
  typeof x === 'object' &&
  !Array.isArray(x) &&
  [Object.prototype, null].includes(Object.getPrototypeOf(x))
const finite = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x) && Math.abs(x) <= 1e12
const member = <T extends string>(x: unknown, list: readonly T[]): x is T =>
  typeof x === 'string' && list.includes(x as T)
export const validKey = (x: unknown): x is string => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x)
const paramNames = [
  'fast',
  'slow',
  'exposure',
  'fee',
  'slip',
  'interval',
  'days',
  'periods',
  'folds',
  'count',
] as const
function cleanSnapshot(x: unknown): JournalSnapshot | null {
  if (
    !obj(x) ||
    !member(x.source, ['public', 'private', 'custom', 'combined']) ||
    !member(x.symbol, ['eth', 'btc', 'trend', 'range', 'gap', 'csv', 'portfolio']) ||
    !member(x.strategy, strategies) ||
    !obj(x.params)
  )
    return null
  const params: JournalSnapshot['params'] = {}
  for (const k of paramNames) {
    const v = x.params[k]
    if (v !== undefined) {
      if (!finite(v) || v < 0 || v > 1e6) return null
      params[k] = v
    }
  }
  return { source: x.source, symbol: x.symbol, strategy: x.strategy as JournalSnapshot['strategy'], params }
}
export function cleanInput(x: unknown): JournalInput | null {
  if (
    !obj(x) ||
    !validKey(x.key) ||
    !member(x.action, actions) ||
    !member(x.outcome, ['passed', 'failed', 'inconclusive'])
  )
    return null
  const snapshot = cleanSnapshot(x.snapshot)
  if (!snapshot || (x.metrics !== undefined && !obj(x.metrics))) return null
  const metrics: JournalInput['metrics'] = {}
  for (const k of metricNames) {
    const v = x.metrics?.[k]
    if (v !== undefined) {
      if (!finite(v)) return null
      metrics[k as keyof typeof metrics] = v
    }
  }
  if (
    x.failures !== undefined &&
    (!Array.isArray(x.failures) ||
      x.failures.length > 8 ||
      !Array.from(x.failures).every((v) => member(v, Object.keys(failureLabels))))
  )
    return null
  if (
    x.next !== undefined &&
    (!Array.isArray(x.next) || x.next.length > 6 || !Array.from(x.next).every((v) => member(v, actions)))
  )
    return null
  return {
    key: x.key,
    action: x.action,
    snapshot,
    outcome: x.outcome,
    metrics,
    failures: [...new Set((x.failures || []) as FailureCode[])],
    next: [...new Set((x.next || ['verify']) as JournalAction[])],
  }
}
export function recordEntry(x: unknown, now = Date.now(), sequence = 0): JournalEntry | null {
  const clean = cleanInput(x)
  if (!clean || !Number.isSafeInteger(now) || now < 0 || !Number.isSafeInteger(sequence) || sequence < 0)
    return null
  return { ...clean, id: `${now}-${sequence}`, at: now, origin: 'session', evidence: 'recheck-required' }
}
export function isPublic(e: JournalInput) {
  return (
    ['public', 'combined'].includes(e.snapshot.source) &&
    ['eth', 'btc', 'trend', 'range', 'gap', 'portfolio'].includes(e.snapshot.symbol) &&
    e.snapshot.strategy !== 'custom'
  )
}
/** An explicit opt-in is required for serializing even public summaries. */
export function serializeJournal(entries: JournalEntry[], consent: boolean): string | null {
  if (!consent) return null
  const rows = entries
    .filter(isPublic)
    .slice(0, MAX_ENTRIES)
    .map((e) => ({ ...cleanInput(e), id: e.id, at: e.at }))
  return JSON.stringify({ schema: 'research-journal/1', entries: rows })
}
export function parseJournal(raw: string): { entries: JournalEntry[]; corrupt: boolean } {
  try {
    if (raw.length > 250_000) throw Error()
    const x = JSON.parse(raw)
    if (
      !obj(x) ||
      x.schema !== 'research-journal/1' ||
      !Array.isArray(x.entries) ||
      x.entries.length > MAX_ENTRIES
    )
      throw Error()
    const ids = new Set<string>()
    const entries = x.entries.map((row: unknown) => {
      const clean = cleanInput(row)
      if (
        !clean ||
        !isPublic(clean) ||
        !obj(row) ||
        typeof row.id !== 'string' ||
        !/^\d{1,16}-\d{1,8}$/.test(row.id) ||
        ids.has(row.id) ||
        !Number.isSafeInteger(row.at) ||
        Number(row.at) < 0 ||
        Number(row.at) > 8640000000000000
      )
        throw Error()
      ids.add(row.id)
      return {
        ...clean,
        id: row.id,
        at: Number(row.at),
        origin: 'stored',
        evidence: 'recheck-required',
      } as JournalEntry
    })
    return { entries, corrupt: false }
  } catch {
    return { entries: [], corrupt: true }
  }
}
export function filterJournal(entries: JournalEntry[], search: string, action = '', outcome = '', key = '') {
  const q = search.trim().toLowerCase().slice(0, 100)
  return entries.filter(
    (e) =>
      (!action || e.action === action) &&
      (!outcome || e.outcome === outcome) &&
      (!key || (validKey(key) && e.key === key)) &&
      (!q ||
        [
          e.key,
          actionLabels[e.action],
          e.snapshot.symbol,
          e.snapshot.strategy,
          ...(e.failures || []).map((f) => failureLabels[f]),
        ].some((v) => v.toLowerCase().includes(q))),
  )
}
export function canResume(e: JournalEntry, key: string) {
  return validKey(key) && e.key === key && !!cleanInput(e)
}
export function differences(a: JournalEntry, b: JournalEntry): string[] {
  const out: string[] = []
  if (a.key !== b.key) out.push('输入指纹不同，指标不能视为同条件变化')
  for (const k of ['source', 'symbol', 'strategy'] as const)
    if (a.snapshot[k] !== b.snapshot[k]) out.push(`${k}: ${a.snapshot[k]} → ${b.snapshot[k]}`)
  for (const k of paramNames)
    if (a.snapshot.params[k] !== b.snapshot.params[k])
      out.push(`${k}: ${a.snapshot.params[k]} → ${b.snapshot.params[k]}`)
  for (const k of metricNames) {
    const av = a.metrics?.[k as keyof typeof a.metrics],
      bv = b.metrics?.[k as keyof typeof b.metrics]
    if (av !== bv) out.push(`${k}: ${av ?? '缺失'} → ${bv ?? '缺失'}`)
  }
  return out.length ? out : ['枚举条件与数值摘要相同；仍须重新计算']
}
