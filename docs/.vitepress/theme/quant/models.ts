import type { Bar, Settings } from './engine'
import type { Preset } from './catalog'
import type { ScanRow } from './runtime'
export type PathStats = {
  net: number
  worst: number
  annual: number | null
  volatility: number | null
  sharpe: number | null
  sortino: number | null
  calmar: number | null
  longest: number
  underwater: number
  months: Record<string, number>
  drawdown: number[]
  equity: number[]
  rolling: (number | null)[]
}
export type Trial = { net: number; benchmark: number; excess: number; fills: number; worst: number }
export type Training = {
  start: string
  end: string
  rows: ScanRow[]
  median: number
  adjacent: number | null
}
export type StudyJob = {
  bars: Bar[]
  label: string
  periods: number
  folds: number
  grid: [number[], number[]]
  settings: Omit<Settings, 'strategy'> & { strategy: Preset | 'python' }
  source: string
}
export type StudyReport = {
  schema: 'study-report/1'
  commentary?: string
  job: StudyJob
  metrics: PathStats & {
    closed: { start: string; end: string; pnl: number }[]
    fills: number
    fees: number
    streak: number
    unrealized: number
    winRate: number | null
    profitFactor: number | null
    topShare: number | null
  }
  checks: { label: string; flag: boolean; detail: string }[]
  stress: {
    fee: (Trial & { bp: number })[]
    slip: (Trial & { bp: number })[]
    gap: (Trial & { date: string }) | null
  }
  regimes: { key: 'up' | 'down' | 'flat'; count: number; net: number | null }[]
  orders: [number, string, number, number, number, number][]
  walk: {
    wins: number
    stable: number
    mean: number
    benchmark: number
    rounds: (Trial & { train: Training; first: string; last: string; days: number })[]
  }
}
export type StudyResult = { report: StudyReport; markdown: string }
export type Book = PathStats & {
  cash: number
  positions: number[]
  fees: number
  values: number[]
  contribution: number[]
  orders: [string, number, number, number, number, number, number][]
}
export type Allocation = { dates: string[]; matrix: (number | null)[][]; run: Book; base: Book }
export type Evidence = {
  research?: StudyReport
  portfolio?: { net: number; worst: number; size: number }
  paper?: { days: number; fills: number; net: number }
}
