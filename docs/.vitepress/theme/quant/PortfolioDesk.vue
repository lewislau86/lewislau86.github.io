<script setup lang="ts">
import { ref, shallowRef, reactive, computed, watch } from 'vue'
import { loadMarket, readInput, names, type Preset, type Market } from './catalog'
import { usePython } from './runtime'
import { money, pct, readBars, capital, type Bar } from './engine'
import { download } from './review'
import { copyExperiment, type AdvisorJob, type Experiment } from './experiment'
import type { Allocation, Evidence } from './models'
import SeriesChart from './SeriesChart.vue'
const emit = defineEmits<{
  ask: [string]
  result: [Evidence['portfolio']]
  advisor: [Experiment | undefined]
}>()
type Leg = { asset: Market | 'csv'; weight: number; strategy: Preset; bars?: Bar[] }
const legs = reactive<Leg[]>([
  { asset: 'eth', weight: 60, strategy: 'hold' },
  { asset: 'btc', weight: 40, strategy: 'hold' },
])
const cfg = reactive({ fee: 5, slip: 3, interval: 30, fast: 5, slow: 20, periods: 365 })
const total = computed(() => legs.reduce((sum, l) => sum + Number(l.weight), 0))
const label = (i: number) => (legs[i].asset === 'csv' ? 'CSV ' + (i + 1) : legs[i].asset.toUpperCase())
const { request, busy, stop } = usePython()
const result = shallowRef<Allocation>()
const advisorInput = shallowRef<Experiment>()
const error = ref(''),
  loading = ref(false)
let seq = 0
function reset() {
  advisorInput.value = undefined
  emit('advisor', undefined)
  seq++
  stop()
  loading.value = false
  error.value = ''
  result.value = undefined
  emit('result', undefined)
}
watch([legs, cfg], reset, { flush: 'sync' })
async function attach(e: Event, leg: Leg) {
  delete leg.bars
  try {
    leg.bars = readBars(await readInput(e))
    error.value = ''
  } catch (ex) {
    error.value = (ex as Error).message
  }
}
async function run() {
  reset()
  const id = seq
  loading.value = true
  try {
    if (total.value > 100) throw Error('权重超过 100%，请减少配置。')
    const choices = await Promise.all(
      legs.map(async (l) => {
        if (l.asset === 'csv' && !l.bars) throw Error('请先导入各资产的日线。')
        return {
          strategy: l.strategy,
          weight: l.weight,
          bars: l.asset === 'csv' ? l.bars! : await loadMarket(l.asset),
        }
      }),
    )
    if (id !== seq) return
    const out = await request<Allocation>({ op: 'portfolio', args: { legs: choices, ...cfg } })
    if (seq !== id) return
    result.value = out
    const job: AdvisorJob = { kind: 'portfolio', args: { legs: choices, ...cfg } }
    advisorInput.value = copyExperiment({
      from: 'portfolio',
      owner: 'portfolio',
      job,
      code: '',
      snapshot: {
        source: legs.some((l) => l.asset === 'csv') ? 'private' : 'combined',
        symbol: 'portfolio',
        strategy: 'combined',
        params: { ...cfg, exposure: total.value, count: choices.length, days: out.dates.length },
      },
      context: {
        net: out.run.net,
        worst: out.run.worst,
        benchmark: out.base.net,
        fills: out.run.orders.length,
        positions: legs.map((l, i) => ({
          label: label(i),
          qty: out.run.positions[i] / 1e6,
          value: out.run.values[i],
          contribution: out.run.contribution[i],
        })),
        explanation:
          '完整组合使用共同日期、百万分之一单位份额和次日开盘调仓；单策略整数单位模型不能直接按权重拼接。研究室会重算组合及同权重静态持有基准。',
      },
    })
    emit('result', { net: out.run.net, worst: out.run.worst, size: legs.length })
  } catch (e) {
    if (seq === id) error.value = (e as Error).message
  } finally {
    if (seq === id) loading.value = false
  }
}
function csv() {
  if (!result.value) return
  download(
    'portfolio.csv',
    [
      'date,asset,side,units,price,fee,cash',
      ...result.value.run.orders.map(([date, k, s, n, p, f, c]) =>
        [date, label(k), s > 0 ? 'buy' : 'sell', n / 1e6, p / 100, f / 100, c / 100].join(','),
      ),
    ].join('\n'),
  )
}
const normalize = (v: number) => v / capital - 1
</script>
<template>
  <div class="nq nq-stack">
    <section class="ql-box nq-panel">
      <div class="ql-row">
        <h2>资金分配 · {{ total }}% 已配置</h2>
        <button
          class="ql-text"
          :disabled="legs.length >= 6"
          @click="legs.push({ asset: 'csv', weight: 10, strategy: 'hold' })"
        >
          ＋ 添加资产
        </button>
      </div>
      <p>
        初始 100,000。可组合 2–6 条同计价货币的日线。内置 ETH 和 BTC，股票或 ETF 可用本机
        CSV。只保留全部资产共有的日期，不补价。未分配或空仓部分留作现金。组合支持小数份额，单策略只买整数单位，两者的收益不能直接按权重拼接。
      </p>
      <div v-for="(leg, i) in legs" :key="i" class="nq-leg">
        <label
          >资产 {{ i + 1
          }}<select :aria-label="'资产 ' + (i + 1)" v-model="leg.asset">
            <option value="eth">ETH/USDT</option>
            <option value="btc">BTC/USDT</option>
            <option value="csv">本机 CSV</option>
          </select></label
        >
        <label
          >策略 {{ i + 1
          }}<select :aria-label="'策略 ' + (i + 1)" v-model="leg.strategy">
            <option v-for="(title, k) in names" :key="k" :value="k">{{ title }}</option>
          </select></label
        >
        <label
          >权重 {{ i + 1 }} (%)<input v-model.number="leg.weight" type="number" min="1" max="100"
        /></label>
        <label v-if="leg.asset === 'csv'" class="ql-text file"
          >{{ leg.bars ? leg.bars.length + ' 根 · 重选' : '导入日线'
          }}<input
            :aria-label="'资产日线 ' + (i + 1)"
            type="file"
            accept=".csv"
            @change="attach($event, leg)"
        /></label>
        <button v-if="legs.length > 2" class="ql-text" @click="legs.splice(i, 1)">移除</button>
      </div>
      <div class="nq-form">
        <label
          >调仓间隔<select v-model.number="cfg.interval">
            <option value="0">仅信号切换</option>
            <option v-for="n in [7, 30, 90]" :value="n" :key="n">每 {{ n }} 根</option>
          </select></label
        >
        <label>短窗<input v-model.number="cfg.fast" type="number" /></label
        ><label>长窗<input v-model.number="cfg.slow" type="number" /></label>
        <label>手续费 bp<input v-model.number="cfg.fee" type="number" /></label
        ><label>滑点 bp<input v-model.number="cfg.slip" type="number" /></label>
        <label
          >年化根数<select v-model.number="cfg.periods">
            <option>365</option>
            <option>252</option>
          </select></label
        >
      </div>
      <details>
        <summary>调仓规则与 CSV 要求</summary>
        <p>
          CSV 需要 date,open,high,low,close，日期严格升序，3–3000
          根，最多两位小数。请自行统一币种和复权口径。信号切换或到达间隔后，按次日开盘价和目标权重先卖后买，买单按需求比例分享现金。数量精确到百万分之一单位，金额记到分。未模拟整手限制、分红、税费和汇率。基准按相同权重和成本买入后保持。相关性按共同交易日收盘简单收益计算。
        </p>
      </details>
      <div class="ql-inline">
        <button v-if="loading || busy" class="ql-secondary" @click="reset">计算中 · 停止</button
        ><button v-else class="ql-primary" @click="run">运行组合回测</button>
        <button
          v-if="advisorInput && result"
          class="ql-secondary"
          @click="emit('advisor', copyExperiment(advisorInput))"
        >
          把组合结果传入 AI 研究室 →
        </button>
        <button v-if="result" class="ql-text" @click="csv">下载调仓明细</button>
        <button
          class="ql-text"
          @click="emit('ask', '用公开教材举例，为什么把两个正相关资产放在一起，组合的回撤仍可能很大？')"
        >
          问 AI 分散风险 ↗
        </button>
      </div>
      <p v-if="error" role="alert" class="ql-warn">{{ error }}</p>
    </section>
    <section class="ql-box nq-panel" v-if="result">
      <h2>组合与静态持有 · {{ result.dates.length }} 个共同日期</h2>
      <div class="nq-cards">
        <div
          v-for="[k, v] in [
            ['净收益', pct(result.run.net)],
            ['基准', pct(result.base.net)],
            ['最大回撤', pct(result.run.worst)],
            ['年化波动', result.run.volatility === null ? '—' : pct(result.run.volatility)],
            ['成交', result.run.orders.length],
            ['手续费', money(result.run.fees)],
            ['现金', money(result.run.cash)],
            ['期末权益', money(result.run.equity.at(-1)!)],
          ]"
          :key="k"
        >
          <small>{{ k }}</small><b>{{ v }}</b>
        </div>
      </div>
      <SeriesChart
        title="累计收益 · 虚线为静态持有"
        :labels="result.dates"
        :values="result.run.equity.map(normalize)"
        :base="result.base.equity.map(normalize)"
      />
      <div class="nq-halves">
        <div>
          <h3>期末归因 · 含浮动盈亏</h3>
          <div class="ql-table">
            <table>
              <thead>
                <tr>
                  <th>资产</th>
                  <th>持仓</th>
                  <th>市值</th>
                  <th>净贡献</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(leg, i) in legs" :key="i">
                  <td>{{ label(i) }}</td>
                  <td>{{ result.run.positions[i] / 1e6 }}</td>
                  <td>{{ money(result.run.values[i]) }}</td>
                  <td>{{ money(result.run.contribution[i]) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div>
          <h3>日收益相关系数</h3>
          <div class="ql-table">
            <table>
              <thead>
                <tr>
                  <th></th>
                  <th v-for="(_, i) in legs" :key="i">{{ label(i) }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, i) in result.matrix" :key="i">
                  <th>{{ label(i) }}</th>
                  <td
                    v-for="(v, k) in row"
                    :key="k"
                    :style="{
                      background:
                        'color-mix(in srgb, var(--curve) ' + Math.abs(v ?? 0) * 25 + '%, transparent)',
                    }"
                  >
                    {{ v?.toFixed(3) ?? '—' }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <p>净贡献合计应等于期末权益减初始资金。相关系数越接近 1，同涨同跌越明显，零波动时显示 —。</p>
    </section>
  </div>
</template>
