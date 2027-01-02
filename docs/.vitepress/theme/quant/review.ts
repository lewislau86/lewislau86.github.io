import { capital, simulate, type Bar, type Result } from './engine.ts'

export function jobFor(bars: Bar[], result: Result) {
  const { fee, slip, exposure } = result.settings
  return {
    schema: 'nt-lab/1',
    rows: bars.map((b) => [b.date, b.open, b.high, b.low, b.close]),
    signals: result.points.map((p) => (p.signal === 'buy' ? 1 : p.signal === 'sell' ? -1 : 0)),
    fee,
    slip,
    exposure,
  }
}
export async function digest(job: ReturnType<typeof jobFor>) {
  const { rows, signals, fee, slip, exposure } = job
  const bytes = new TextEncoder().encode(JSON.stringify([rows, signals, fee, slip, exposure]))
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), (b) =>
    b.toString(16).padStart(2, '0'),
  ).join('')
}
export type Report = {
  input: string
  version: string
  iterations: number
  orders: unknown[][]
  equity: number[]
  cash: number
  qty: number
}
export function compareReport(report: Report, id: string, result: Result) {
  if (!report || report.input !== id) throw Error('任务不匹配。请核对行情、信号、手续费、滑点和仓位。')
  if (
    report.version !== '1.231.0' ||
    report.iterations !== result.points.length * 2 ||
    !Array.isArray(report.equity) ||
    report.equity.length !== result.points.length ||
    !report.equity.every(Number.isSafeInteger) ||
    !Array.isArray(report.orders) ||
    !Number.isSafeInteger(report.cash) ||
    !Number.isSafeInteger(report.qty)
  )
    throw Error('报告版本或逐日记录不完整。')
  const orders = result.orders.map((o) => [o.index, o.side, o.qty, o.price, o.commission])
  const day = result.points.findIndex((p, i) => p.equity !== report.equity[i])
  const order = orders.findIndex((o, i) => JSON.stringify(o) !== JSON.stringify(report.orders[i]))
  const errors = []
  if (day >= 0) errors.push('第 ' + (day + 1) + ' 根日线权益不同')
  if (order >= 0) errors.push('第 ' + (order + 1) + ' 笔成交不同')
  if (report.orders.length !== orders.length) errors.push('成交笔数不同')
  if (report.cash !== result.last.cash || report.qty !== result.last.qty) errors.push('期末现金或持仓不同')
  return { day, order, errors }
}

export function diagnosis(r: Result, bars: Bar[]) {
  let high = capital,
    peak = 0,
    worst = 0,
    from = 0,
    to = 0,
    invested = 0
  r.points.forEach((p, i) => {
    if (p.equity > high) {
      high = p.equity
      peak = i
    }
    if (p.drawdown < worst) {
      worst = p.drawdown
      from = peak
      to = i
    }
    if (p.qty > 0) invested++
  })
  const recovery = worst < 0 ? r.points.findIndex((p, i) => i > to && p.equity >= r.points[from].equity) : -1
  let free: number | undefined
  try {
    free = simulate(bars, { ...r.settings, fee: 0, slip: 0 }, r.series).net
  } catch {
    /* unrepresentable cost-free path */
  }
  return { from, to, recovery, invested, free }
}
export function download(name: string, text: string) {
  const a = document.createElement('a')
  const type = name.endsWith('.csv') ? 'text/csv' : name.endsWith('.json') ? 'application/json' : 'text/plain'
  const url = URL.createObjectURL(new Blob([text + '\n'], { type: type + ';charset=utf-8' }))
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
