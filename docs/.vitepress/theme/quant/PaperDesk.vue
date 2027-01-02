<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { capital, money, pct, type Bar } from './engine'
import { loadMarket, readInput, type Market } from './catalog'
import { usePython } from './runtime'
import { download } from './review'
import type { Evidence } from './models'
import SeriesChart from './SeriesChart.vue'
const props = defineProps<{ active: boolean }>()
const emit = defineEmits<{ ask: [string]; result: [Evidence['paper']] }>()
type Tick = [number, number, number, number, number]
type Tape = {
  schema: 'paper/1'
  mode: 'live' | 'history'
  asset: Market
  fee: number
  slip: number
  events: Tick[]
}
type Day = {
  date: string
  price: number
  start: number
  cash: number
  equity: number
  pnl: number
  qty: number
  fees: number
  fills: number
  rejected: number
  drawdown: number
  review: string[]
  pending: number
}
type Ledger = {
  days: Day[]
  fills: number
  pending: number
  orders: {
    time: number
    submitted: number
    price: number
    amount: number
    fee: number
    status: string
    cash: number
    qty: number
  }[]
}
const mode = ref<Tape['mode']>('history'),
  asset = ref<Market>('eth'),
  fee = ref(5),
  slip = ref(3),
  amount = ref(1)
const tape = shallowRef<Tape>(),
  ledger = shallowRef<Ledger>(),
  history = shallowRef<Bar[]>([])
const day = ref(''),
  err = ref(''),
  loading = ref(false),
  auto = ref(false),
  confirm = ref(false),
  imported = ref(false)
const { request } = usePython()
const latest = computed(() => ledger.value?.days.at(-1))
const selected = computed(() => ledger.value?.days.find((x) => x.date === day.value))
const stamp = (t: number) => new Date(t).toISOString().slice(0, 19).replace('T', ' ')
const limit = computed(() => (mode.value === 'history' ? history.value.length : 5000))
const last = computed(() => tape.value?.events.at(-1))
let timer: ReturnType<typeof setInterval> | undefined
let controller: AbortController | undefined
const firstDate = ref('2025-01-01')
async function quote(): Promise<Tick> {
  controller = new AbortController()
  const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)])
  const response = await fetch(
    'https://data-api.binance.vision/api/v3/trades?symbol=' + asset.value.toUpperCase() + 'USDT&limit=1',
    { cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error', signal },
  )
  if (!response.ok) throw Error('公开行情暂不可用，可稍后重试或改用历史回放。')
  const [trade] = await response.json()
  const time = trade.time,
    price = Math.round(Number(trade.price) * 100)
  if (
    !Number.isSafeInteger(time) ||
    Math.abs(Date.now() - time) > 120000 ||
    !Number.isSafeInteger(price) ||
    price <= 0
  )
    throw Error('报价过期或无效，请检查本机时钟和网络。')
  if (last.value && time <= Math.max(last.value[0], last.value[4]))
    throw Error('尚未收到更新的报价，请稍后重试。')
  return [time, price, price, 0, 0]
}
function historical(bar: Bar): Tick {
  return [Date.parse(bar.date + 'T00:00:00Z'), bar.open, bar.close, 0, 0]
}
function pause() {
  clearInterval(timer)
  auto.value = false
  controller?.abort()
}
watch(
  () => props.active,
  (v) => {
    if (!v) pause()
  },
)
onBeforeUnmount(pause)
function toggle() {
  if (auto.value) {
    pause()
    return
  }
  auto.value = true
  timer = setInterval(() => {
    if (!loading.value && props.active && !document.hidden) advance()
  }, 15000)
}
async function accept(next: Tape) {
  const r = await request<Ledger>({ op: 'paper', tape: next })
  tape.value = next
  ledger.value = r
  day.value = r.days.at(-1)!.date
  emit('result', { days: r.days.length, fills: r.fills, net: r.days.at(-1)!.equity / capital - 1 })
}
async function perform(fn: () => Promise<void>) {
  if (loading.value) return
  loading.value = true
  err.value = ''
  try {
    await fn()
  } catch (e) {
    pause()
    err.value = (e as Error).message
  } finally {
    loading.value = false
  }
}
function start() {
  perform(async () => {
    const hist =
      mode.value === 'history' ? (await loadMarket(asset.value)).filter((x) => x.date >= firstDate.value) : []
    if (mode.value === 'history' && (!firstDate.value || hist.length < 2))
      throw Error('请选择有效的回放起点。')
    const tick = mode.value === 'history' ? historical(hist[0]) : await quote()
    await accept({
      schema: 'paper/1',
      asset: asset.value,
      mode: mode.value,
      fee: fee.value,
      slip: slip.value,
      events: [tick],
    })
    history.value = hist
  })
}
function advance() {
  perform(async () => {
    const t = tape.value!
    if (t.events.length >= limit.value) throw Error('已到最后一条行情。请导出账户复盘。')
    const tick = mode.value === 'history' ? historical(history.value[t.events.length]) : await quote()
    await accept({ ...t, events: [...t.events, tick] })
  })
}
function order(sign: number) {
  perform(async () => {
    const lots = Math.round(amount.value * 1000)
    if (
      sign &&
      (!Number.isInteger(lots) || lots <= 0 || lots > 1e6 || Math.abs(amount.value * 1000 - lots) > 1e-6)
    )
      throw Error('委托数量为 0.001 至 1000，最多三位小数。')
    const t = tape.value!
    const events = t.events.slice()
    const i = events.length - 1
    const [time, open, close] = events[i]
    if (sign && t.mode === 'live' && Math.abs(Date.now() - time) > 120000) throw Error('报价过期，请先刷新。')
    events[i] = [
      time,
      open,
      close,
      sign ? lots * sign : 0,
      sign ? (t.mode === 'live' ? Math.max(time, Date.now()) : time) : 0,
    ]
    await accept({ ...t, events })
  })
}
function resume(e: Event) {
  perform(async () => {
    const t = JSON.parse(await readInput(e)) as Tape
    if (!Array.isArray(t?.events) || !t.events.length || !['eth', 'btc'].includes(t.asset))
      throw Error('账户格式错误')
    let hist: Bar[] = []
    if (t.mode === 'history') {
      const bars = await loadMarket(t.asset)
      const start = bars.findIndex((b) => historical(b)[0] === t.events[0][0])
      if (
        start < 0 ||
        t.events.some(
          (row, i) =>
            !bars[start + i] ||
            historical(bars[start + i])
              .slice(0, 3)
              .some((v, k) => v !== row[k]),
        )
      )
        throw Error('账户与历史行情不符')
      hist = bars.slice(start)
    }
    await accept(t)
    imported.value = true
    history.value = hist
    asset.value = t.asset
    mode.value = t.mode
    fee.value = t.fee
    slip.value = t.slip
  })
}
function reset() {
  pause()
  tape.value = ledger.value = undefined
  imported.value = confirm.value = false
  err.value = ''
  emit('result', undefined)
}
const prompt = computed(() => {
  const d = selected.value
  if (!d || imported.value)
    return '仅用公开教材中的例子，示范如何复盘一天的模拟交易，区分当日损益、手续费、拒单和未成交委托。'
  const rejects = ledger.value!.orders.filter((x) => x.status !== '成交' && stamp(x.time).startsWith(d.date))
  const reasons = Array.from(new Set(rejects.map((x) => x.status)))
  return (
    '请复盘一天的模拟交易。只核对期末减期初是否等于账本净变动，解释一条已有提示，给出明日的核对动作。' +
    asset.value.toUpperCase() +
    ' ' +
    d.date +
    ' UTC，期初 ' +
    money(d.start) +
    '，截至最新采样 ' +
    money(d.equity) +
    '，现金 ' +
    money(d.cash) +
    '，仓位 ' +
    d.qty / 1000 +
    '，价格 ' +
    money(d.price) +
    '，当日成交 ' +
    d.fills +
    ' 笔，拒单 ' +
    d.rejected +
    ' 笔，待成交数量（正买负卖）' +
    d.pending / 1000 +
    '，当日费用 ' +
    money(d.fees) +
    '，距峰值 ' +
    pct(d.drawdown) +
    '，当日净变动 ' +
    money(d.pnl) +
    '。拒单原因 ' +
    (reasons.join('、') || '无') +
    '。账本提示 ' +
    d.review[0] +
    '请勿猜测未记录的交易或给买卖建议。'
  )
})
</script>
<template>
  <div class="ql-work nq">
    <aside class="ql-box controls">
      <h2>虚拟账户 · 100,000</h2>
      <fieldset :disabled="!!tape || loading">
        <label
          >行情模式<select v-model="mode" aria-label="行情模式">
            <option value="history">历史逐日回放</option>
            <option value="live">实时公开成交价</option>
          </select></label
        >
        <label
          >模拟品种<select v-model="asset" aria-label="模拟品种">
            <option value="eth">ETH/USDT</option>
            <option value="btc">BTC/USDT</option>
          </select></label
        >
        <label v-if="mode === 'history'"
          >开始日<input v-model="firstDate" type="date" min="2023-01-01" max="2025-12-30"
        /></label>
        <div class="nq-pair">
          <label>费率 bp<input v-model.number="fee" type="number" /></label
          ><label>滑点 bp<input v-model.number="slip" type="number" /></label>
        </div>
      </fieldset>
      <p v-if="mode === 'live'">
        点击连接后，浏览器向 Binance
        公共行情接口请求最近成交价。每次刷新采样一次，可能有延迟。不会发送账户或委托。
      </p>
      <div class="ql-inline" v-if="!tape">
        <button class="ql-primary" :disabled="loading" @click="start">
          {{ mode === 'live' ? '连接公开行情' : '开始模拟' }}
        </button>
        <label class="file ql-text"
          >恢复账户<input
            type="file"
            :disabled="loading"
            aria-label="恢复模拟账户"
            accept=".json"
            @change="resume"
        /></label>
      </div>
      <template v-else-if="ledger && last">
        <h3>{{ stamp(last[0]) }} UTC</h3>
        <b class="nq-price">{{ money(last[2]) }}</b>
        <div class="ql-inline">
          <button class="ql-primary" :disabled="loading || tape.events.length >= limit" @click="advance">
            {{ mode === 'live' ? '刷新报价' : '推进下一日' }}
          </button>
          <button class="ql-secondary" v-if="mode === 'live'" @click="toggle">
            {{ auto ? '暂停采样' : '每 15 秒采样' }}
          </button>
        </div>
        <p v-if="tape.events.length >= limit">已到样本末尾，可导出账户。</p>
        <template v-else-if="ledger.pending">
          <p>待成交 · {{ ledger.pending > 0 ? '买入' : '卖出' }} {{ Math.abs(ledger.pending) / 1000 }}</p>
          <button class="ql-text" :disabled="loading" @click="order(0)">撤销委托</button>
        </template>
        <template v-else>
          <label>模拟委托数量<input type="number" min=".001" step=".001" v-model.number="amount" /></label>
          <div class="ql-inline">
            <button :disabled="loading" class="ql-secondary" @click="order(1)">模拟买入</button
            ><button :disabled="loading" class="ql-secondary" @click="order(-1)">模拟卖出</button>
          </div>
        </template>
        <p>{{ mode === 'live' ? '晚于委托的下一次新采样' : '下一根日线开盘' }}才可成交。只做多，不透支。</p>
        <div class="ql-inline">
          <button class="ql-text" :disabled="loading" @click="download('paper.json', JSON.stringify(tape))">
            导出账户
          </button>
          <button class="ql-text" v-if="!confirm" :disabled="loading" @click="confirm = true">
            结束模拟
          </button>
          <template v-else
            ><button class="ql-text" :disabled="loading" @click="reset">确认清空账户</button
            ><button class="ql-text" @click="confirm = false">取消</button></template
          >
        </div>
      </template>
      <p v-if="err" role="alert" class="ql-warn">{{ err }}</p>
      <p v-if="loading" role="status">正在本机处理…</p>
    </aside>
    <div class="nq-stack">
      <section v-if="ledger && latest && selected" class="ql-box nq-panel">
        <div class="ql-row">
          <h2>每日复盘 · UTC</h2>
          <label
            >复盘日期<select v-model="day" aria-label="复盘日期">
              <option v-for="d in ledger.days" :key="d.date">{{ d.date }}</option>
            </select></label
          >
        </div>
        <p v-if="imported">已按导入事件重新记账。外部记录来源未经认证，向 AI 提问时只使用教材示例。</p>
        <div class="nq-cards">
          <div
            v-for="[k, v] in [
              ['所选日权益', money(selected.equity)],
              ['当日净变动', money(selected.pnl)],
              ['现金', money(selected.cash)],
              ['持仓', selected.qty / 1000],
              ['成交', selected.fills],
              ['拒单', selected.rejected],
              ['手续费', money(selected.fees)],
              [
                '距前峰',
                selected.drawdown < 0 && selected.drawdown > -0.00005 ? '不足 0.01%' : pct(selected.drawdown),
              ],
            ]"
            :key="k"
          >
            <small>{{ k }}</small
            ><b>{{ v }}</b>
          </div>
        </div>
        <p>
          {{ selected.date }} · 期初 {{ money(selected.start) }} → 最新 {{ money(selected.equity) }}。待成交
          {{ selected.pending / 1000 }}，正买负卖。
        </p>
        <p class="nq-checkline" v-for="text in selected.review" :key="text">{{ text }}</p>
        <button class="ql-secondary" @click="emit('ask', prompt)">
          {{ imported ? '问 AI 复盘方法' : 'AI 每日复盘' }} ↗
        </button>
        <p>
          先预览问题，确认发送后才调用 AI。AI
          的分析仅供参考，金额与拒单原因请对照本机账本。导出账户后也可以让本地 $nautilus-lab 逐日复盘。
        </p>
        <SeriesChart
          v-if="ledger.days.length > 1"
          title="账户累计收益"
          :labels="ledger.days.map((d) => d.date)"
          :values="ledger.days.map((d) => d.equity / capital - 1)"
        />
        <h3>执行流水 · 最近 100 笔</h3>
        <div class="ql-table">
          <table>
            <thead>
              <tr>
                <th>提交时间</th>
                <th>处理时间</th>
                <th>方向</th>
                <th>数量</th>
                <th>模拟价</th>
                <th>费用</th>
                <th>结果</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="o in ledger.orders.slice(-100).reverse()" :key="o.time">
                <td>{{ stamp(o.submitted) }}</td>
                <td>{{ stamp(o.time) }}</td>
                <td>{{ o.amount > 0 ? '买入' : '卖出' }}</td>
                <td>{{ Math.abs(o.amount) / 1000 }}</td>
                <td>{{ money(o.price) }}</td>
                <td>{{ money(o.fee) }}</td>
                <td>{{ o.status }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="ql-box nq-panel">
        <h2>先下单，再观察下一次报价</h2>
        <p>
          开始模拟后，先提交 1
          单位买入，再推进一日，核对执行价、手续费和收盘权益。试着卖出超过持仓的数量，查看拒单原因。
        </p>
        <p>
          历史模式使用收盘价盯市，实时模式仅取页面打开期间的公开成交价样本，不补缺失报价。每个 UTC
          日按最后一次采样结算，系统按规则自动生成当日提示。切换工作区会暂停实时采样。
        </p>
        <p>账户仅保存在页面内存中。刷新前请导出，稍后导入可继续。没有实盘交易接口，不需要交易密钥。</p>
        <a href="/nautilus-trader/orders.html#state-machine">阅读订单状态机 ↗</a>
      </section>
    </div>
  </div>
</template>
