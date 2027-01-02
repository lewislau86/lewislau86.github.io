import momentum from '../../../../skills/nautilus-lab/assets/momentum.py?raw'
import reversion from '../../../../skills/nautilus-lab/assets/reversion.py?raw'
import bollinger from '../../../../skills/nautilus-lab/assets/bollinger.py?raw'
import roc from '../../../../skills/nautilus-lab/assets/roc.py?raw'
import { readBars, type Bar } from './engine'
export const templates = { momentum, reversion, bollinger, roc }
export const names = {
  ma: '双均线',
  breakout: '通道突破',
  hold: '买入持有',
  momentum: '均线动量',
  reversion: '均值回归',
  bollinger: '布林带回归',
  roc: '价格变化率',
}
export type Preset = keyof typeof names
export type Market = 'eth' | 'btc'
export const rules: Record<Preset, string> = {
  ma: '短均线高于长均线时买入，低于时卖出。震荡行情中可能频繁换手。',
  breakout: '突破此前长窗最高价买入，跌破此前短窗最低价平仓。当天高低价不计入通道。',
  hold: '首日收盘发出买入信号，随后保持仓位。用于检验择时是否有用。',
  momentum: '短均线相对长均线偏离超过 1% 买入，低于 −1% 平仓。阈值能减少部分换手。',
  reversion: '收盘价低于长均线 fast / 2 个百分点时买入，回到均线平仓。单边下行可能持续亏损。',
  bollinger: '收盘价比长均线低 fast / 3 个总体标准差时入场，回归均线退出。fast 设为 6 对应两倍标准差。',
  roc: '过去 slow 个间隔涨幅超过 fast% 买入，低于 −fast% 卖出。fast 控制阈值。',
}
export async function loadMarket(key: Market): Promise<Bar[]> {
  const response = await fetch('/nautilus-trader/lab-assets/' + key + '-usdt.json', { credentials: 'omit' })
  if (!response.ok) throw Error('历史行情载入失败，请重试。')
  const { symbol, rows } = await response.json()
  if (symbol !== key.toUpperCase() + 'USDT' || rows?.length !== 1096) throw Error('行情包格式有误')
  return readBars(
    [
      'date,open,high,low,close',
      ...rows.map(([date, ...nums]: [string, ...number[]]) =>
        [date, ...nums.map((n) => (n / 100).toFixed(2))].join(','),
      ),
    ].join('\n'),
  )
}
export function templateName(code: string) {
  return (
    (Object.keys(templates) as (keyof typeof templates)[]).find((k) => templates[k].trim() === code.trim()) ||
    'python'
  )
}
export async function readInput(e: Event, max = 1024 * 1024) {
  const el = e.target as HTMLInputElement
  const file = el.files?.[0]
  el.value = ''
  if (!file || file.size > max) throw Error('请选择小于等于 ' + max / 1024 + ' KB 的文件。')
  return file.text()
}
