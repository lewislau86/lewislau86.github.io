import { ref, onBeforeUnmount } from 'vue'
import type { Bar, Settings, Series } from './engine'
import quant_lab from '../../../../skills/nautilus-lab/scripts/quant_lab.py?raw'
import research from '../../../../skills/nautilus-lab/scripts/research.py?raw'
import lab from '../../../../skills/nautilus-lab/scripts/lab.py?raw'

import performance from '../../../../skills/nautilus-lab/scripts/performance.py?raw'
import study from '../../../../skills/nautilus-lab/scripts/study.py?raw'
import paper from '../../../../skills/nautilus-lab/scripts/paper.py?raw'
import advisor from '../../../../skills/nautilus-lab/scripts/advisor.py?raw'
import allocation from '../../../../skills/nautilus-lab/scripts/allocation.py?raw'
import { templates } from './catalog'

type Metric = { net: number; worst: number; trades: number; fees: number; equity: number }
export type ScanRow = Metric & { fast: number; slow: number }
export type Grid = {
  cut: number
  rows: ScanRow[]
  median: number
  validation?: Metric & { withoutCost: number; drawdownDates: string[] }
  testSeries?: Series
  benchmark?: Metric
  train30?: number
  test30?: number
}
type Inputs = { bars: Bar[]; settings: Settings; code: string }
type ScanInputs = Inputs & { short: number[]; long: number[]; split: number }
export function usePython() {
  let worker: Worker | undefined
  let rejectActive: ((e: Error) => void) | undefined
  const busy = ref(false)
  function stop() {
    worker?.terminate()
    worker = undefined
    rejectActive?.(new Error('已中止 Python。'))
  }
  onBeforeUnmount(stop)
  function request<T>(payload: unknown) {
    if (busy.value) throw Error('请等待当前任务结束。')
    const modules = worker
      ? undefined
      : { quant_lab, research, lab, study, performance, allocation, paper, advisor, templates }
    const w = (worker ??= new Worker('/nautilus-trader/lab-worker.js?v=4', { type: 'module' }))
    busy.value = true
    return new Promise<T>((resolve, reject) => {
      const timer = setTimeout(stop, 90000)
      const finish = () => {
        clearTimeout(timer)
        busy.value = false
        rejectActive = undefined
        w.onmessage = w.onerror = null
      }
      rejectActive = (e) => {
        finish()
        reject(e)
      }
      w.onmessage = ({ data }) => {
        finish()
        if (data.error) reject(new Error(data.error))
        else resolve(data.value)
      }
      w.onerror = () => {
        finish()
        stop()
        reject(new Error('无法启动 Python，请刷新重试。'))
      }
      w.postMessage({ modules, payload: JSON.stringify(payload) })
    })
  }
  return {
    busy,
    stop,
    request,
    execute: (x: Inputs) => request<Series>({ ...x, op: 'strategy' }),
    scan: (x: ScanInputs, reveal: boolean) => request<Grid>({ ...x, op: reveal ? 'validate' : 'scan' }),
  }
}
