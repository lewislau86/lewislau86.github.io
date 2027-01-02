// Prices, cash and commissions are in cents. The chart alone converts to display units.
export type Bar = { date: string; open: number; high: number; low: number; close: number }
export type Strategy = 'ma' | 'breakout' | 'hold' | 'python'
export type Series = [-1 | 0 | 1, number | null][]
export type Settings = {
  strategy: Strategy
  fast: number
  slow: number
  fee: number
  slip: number
  exposure: number
}
export const defaults: Settings = { strategy: 'ma', fast: 5, slow: 20, fee: 5, slip: 3, exposure: 90 }
export const strategies = { ma: '双均线', breakout: '通道突破', hold: '买入持有', python: 'Python 自定义' }
export const capital = 10_000_000
export const money = (v: number) =>
  (v / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
export const pct = (v: number) => (v > 0 ? '+' : '') + (100 * v).toFixed(2) + '%'
export const params = (s: Settings) =>
  strategies[s.strategy] +
  (s.strategy === 'hold' ? '' : ' ' + s.fast + '/' + s.slow) +
  ' · 费 ' +
  s.fee +
  ' / 滑 ' +
  s.slip +
  ' bp · ' +
  s.exposure +
  '%'
export const maxRows = 3000

export function readBars(text: string): Bar[] {
  const [header, ...lines] = text
    .trim()
    .replace(/^\uFEFF/, '')
    .split(/\r?\n/)
  const names = header
    .toLowerCase()
    .split(',')
    .map((v) => v.trim())
  const fields = ['date', 'open', 'high', 'low', 'close'].map((k) => names.indexOf(k))
  if (fields.includes(-1) || new Set(names).size !== names.length)
    throw Error('首行需要 date,open,high,low,close，列名不能重复。')
  if (lines.length < 3 || lines.length > maxRows) throw Error('请输入 3 至 ' + maxRows + ' 根日线。')
  let previous = ''
  return lines.map((line, i) => {
    const row = line.split(',').map((v) => v.trim())
    const [date, ...prices] = fields.map((j) => row[j])
    const prefix = '第 ' + (i + 2) + ' 行'
    if (row.length !== names.length) throw Error(prefix + '列数不符。')
    const time = Date.parse(date + 'T00:00:00Z')
    if (
      !/^\d{4}-\d\d-\d\d$/.test(date) ||
      !Number.isFinite(time) ||
      new Date(time).toISOString().slice(0, 10) !== date ||
      date <= previous
    )
      throw Error(prefix + '日期无效、重复或乱序。请按 YYYY-MM-DD 升序排列。')
    previous = date
    if (prices.some((p) => !/^\d+(?:\.\d{1,2})?$/.test(p) || Number(p) <= 0 || Number(p) > 1e6))
      throw Error(prefix + '价格须大于 0、不超过 100 万，最多两位小数。')
    const [open, high, low, close] = prices.map((p) => Math.round(Number(p) * 100))
    if (high < Math.max(open, close) || low > Math.min(open, close))
      throw Error(prefix + '最高价或最低价与开收盘价矛盾。')
    return { date, open, high, low, close }
  })
}
export function pricesCsv(bars: Bar[]) {
  return [
    'date,open,high,low,close',
    ...bars.map((b) =>
      [b.date, ...[b.open, b.high, b.low, b.close].map((p) => (p / 100).toFixed(2))].join(','),
    ),
  ].join('\n')
}
type Side = 'buy' | 'sell'
export interface Order {
  index: number
  side: Side
  price: number
  qty: number
  commission: number
  cash: number
  reason: string
}
export function validate(s: Settings, length: number) {
  if (!Object.hasOwn(strategies, s.strategy)) return '请选择一个策略。'
  if (
    s.strategy !== 'hold' &&
    (![s.fast, s.slow].every(Number.isInteger) || s.fast < 1 || s.fast >= s.slow || s.slow >= length)
  )
    return '窗口须为正整数，短窗 < 长窗 < 行情根数（' + length + '）。'
  if (![s.fee, s.slip].every((n) => Number.isInteger(n) && n >= 0 && n <= 100))
    return '手续费和滑点须为 0 至 100 的整数，单位 bp。'
  if (!Number.isInteger(s.exposure) || s.exposure < 1 || s.exposure > 100)
    return '仓位比例须为 1 至 100 的整数。'
  return ''
}
function charge(cents: number, bp: number) {
  return Math.floor((cents * bp + 5000) / 10000)
}
export function simulate(bars: Bar[], settings: Settings, series?: Series) {
  const error = validate(settings, bars.length)
  if (error) throw Error(error)
  const { strategy, fast, slow, fee, slip, exposure } = settings
  if (
    strategy === 'python' &&
    (series?.length !== bars.length ||
      series.some(([s, v]) => ![-1, 0, 1].includes(s) || (v !== null && !Number.isFinite(v))))
  )
    throw Error('自定义信号缺失或格式错误。')
  const orders: Order[] = []
  const sums = [0]
  let cash = capital,
    qty = 0,
    peak = capital,
    worst = 0,
    fees = 0,
    friction = 0,
    skipped = 0
  let pending: { side: Side; reason: string } | undefined
  const points = bars.map((bar, i) => {
    // The only instruction allowed at today's open is the one produced yesterday.
    let fill: Order | undefined
    let rejected = false
    if (pending) {
      const { side, reason } = pending
      const sign = side === 'buy' ? 1 : -1
      const price = bar.open + sign * charge(bar.open, slip)
      const budget = Math.floor((cash * exposure) / 100)
      const size = sign === 1 ? Math.floor((budget * 10000) / (price * (10000 + fee))) : qty
      if (size) {
        const amount = size * price,
          commission = charge(amount, fee)
        cash -= sign * amount + commission
        qty += sign * size
        fees += commission
        friction += size * Math.abs(price - bar.open)
        fill = { index: i, side, price, qty: size, commission, cash, reason }
        orders.push(fill)
      } else {
        skipped++
        rejected = true
      }
      pending = undefined
    }
    const equity = cash + qty * bar.close
    // Reject pathological CSV prices before leaving the exact integer range.
    if (!Number.isSafeInteger(equity) || equity > 8e11 || cash < 0)
      throw Error('数据波动超出精确记账范围，请检查复权口径或缩短样本。')
    peak = Math.max(peak, equity)
    const drawdown = equity / peak - 1
    worst = Math.min(drawdown, worst)
    sums.push(sums[i] + bar.close)
    let upper: number | undefined, lower: number | undefined
    if (strategy === 'python') {
      const action = series![i][0]
      if (!qty && action === 1) pending = { side: 'buy', reason: '自定义入场信号' }
      if (qty && action === -1) pending = { side: 'sell', reason: '自定义离场信号' }
    } else if (strategy === 'hold') {
      if (i === 0) pending = { side: 'buy', reason: '首日收盘后建立持有计划' }
    } else if (strategy === 'ma') {
      if (i + 1 >= fast) upper = (sums[i + 1] - sums[i + 1 - fast]) / fast
      if (i + 1 >= slow) {
        const shortSum = sums[i + 1] - sums[i + 1 - fast],
          longSum = sums[i + 1] - sums[i + 1 - slow]
        lower = longSum / slow
        const gap = shortSum * slow - longSum * fast
        if (!qty && gap > 0) pending = { side: 'buy', reason: '空仓，短均线高于长均线' }
        if (qty && gap < 0) pending = { side: 'sell', reason: '持仓，短均线低于长均线' }
      }
    } else if (i >= slow) {
      upper = Math.max(...bars.slice(i - slow, i).map((b) => b.high))
      lower = Math.min(...bars.slice(i - fast, i).map((b) => b.low))
      if (!qty && bar.close > upper) pending = { side: 'buy', reason: '收盘价突破前 ' + slow + ' 日最高价' }
      if (qty && bar.close < lower) pending = { side: 'sell', reason: '收盘价跌破前 ' + fast + ' 日最低价' }
    }
    return { equity, drawdown, cash, qty, fill, rejected, upper, lower, signal: pending?.side }
  })
  const last = points.at(-1)!
  return {
    settings: { ...settings },
    points,
    series,
    orders,
    worst,
    fees,
    friction,
    skipped,
    last,
    net: last.equity / capital - 1,
  }
}
export type Result = ReturnType<typeof simulate>
export function tradesCsv(bars: Bar[], r: Result) {
  const { strategy, fast, slow, fee, slip, exposure } = r.settings
  return [
    'signal_date,fill_date,side,open,fill_price,quantity,fee,cash,strategy,fast,slow,fee_bp,slip_bp,exposure_pct',
    ...r.orders.map((o) =>
      [
        bars[o.index - 1].date,
        bars[o.index].date,
        o.side,
        (bars[o.index].open / 100).toFixed(2),
        (o.price / 100).toFixed(2),
        o.qty,
        (o.commission / 100).toFixed(2),
        (o.cash / 100).toFixed(2),
        strategy,
        fast,
        slow,
        fee,
        slip,
        exposure,
      ].join(','),
    ),
  ].join('\n')
}
