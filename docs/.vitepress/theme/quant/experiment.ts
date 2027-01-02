import type { Bar, Result } from './engine'
import type { StudyJob } from './models'
import type { Preset } from './catalog'
import type { JournalSnapshot } from './journal'
export type AdvisorJob =
  | { kind: 'single'; args: StudyJob & { schema: 'study-job/1' } }
  | {
      kind: 'portfolio'
      args: {
        legs: { bars: Bar[]; strategy: Preset; weight: number }[]
        fee?: number
        slip?: number
        interval?: number
        fast?: number
        slow?: number
        periods?: number
      }
    }
export type ExperimentContextData = {
  cursor?: { index: number; date: string; open: number; high: number; low: number; close: number }
  account?: { qty: number; cash: number; equity: number; drawdown: number }
  fill?: {
    side: 'buy' | 'sell'
    qty: number
    price: number
    commission: number
    reason: string
    signalDate?: string
  }
  signal?: 'buy' | 'sell'
  rejected?: boolean
  lastBar?: boolean
  benchmark?: number
  net?: number
  worst?: number
  fills?: number
  positions?: { label: string; qty: number; value: number; contribution: number }[]
  explanation?: string
}
export type Experiment = {
  from: 'lab' | 'study' | 'portfolio' | 'example' | 'import'
  job: AdvisorJob
  code: string
  snapshot: JournalSnapshot
  owner?: 'lab' | 'study' | 'portfolio'
  context?: ExperimentContextData
}
export function copyExperiment(e: Experiment): Experiment {
  return JSON.parse(JSON.stringify(e))
}
export function boardContext(
  bars: Bar[],
  r: Result,
  index: number,
  benchmark?: number,
): ExperimentContextData {
  const b = bars[index],
    p = r.points[index]
  if (!b || !p) return {}
  return {
    cursor: { index, ...b },
    account: { qty: p.qty, cash: p.cash, equity: p.equity, drawdown: p.drawdown },
    fill: p.fill
      ? {
          side: p.fill.side,
          qty: p.fill.qty,
          price: p.fill.price,
          commission: p.fill.commission,
          reason: p.fill.reason,
          signalDate: bars[index - 1]?.date,
        }
      : undefined,
    signal: p.signal,
    rejected: p.rejected,
    lastBar: index === bars.length - 1,
    benchmark,
    net: r.net,
    worst: r.worst,
    fills: r.orders.length,
    explanation:
      '图表光标来自看板；收盘生成信号，下一根开盘执行。现金及价格以分记账。上下文只用于解释，研究室会按完整快照重新计算。',
  }
}
export async function sourceFingerprint(code: string) {
  if (!code) return ''
  const normalized = code.trim().replace(/\r\n/g, '\n')
  return Array.from(
    new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(normalized))),
    (b) => b.toString(16).padStart(2, '0'),
  ).join('')
}
export function singleSnapshot(job: StudyJob, privateInput = false): JournalSnapshot {
  const { strategy, ...params } = job.settings
  const custom = strategy === 'python'
  const symbol = ['eth', 'btc', 'trend', 'range', 'gap'].includes(job.label)
    ? (job.label as JournalSnapshot['symbol'])
    : 'csv'
  return {
    source: privateInput || symbol === 'csv' ? 'private' : custom ? 'custom' : 'public',
    symbol,
    strategy: custom ? 'custom' : strategy,
    params: { ...params, periods: job.periods, folds: job.folds, days: job.bars.length },
  }
}
export function singleJob(
  bars: Bar[],
  settings: StudyJob['settings'],
  label: string,
  source = '',
): AdvisorJob {
  return {
    kind: 'single',
    args: {
      schema: 'study-job/1',
      bars,
      settings,
      label,
      source,
      periods: 365,
      folds: 3,
      grid: [
        [3, 5, 10],
        [15, 20, 30],
      ],
    },
  }
}
