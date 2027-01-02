<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, ref, shallowRef } from 'vue'
import examples from '../../../../scripts/data/nautilus-quotes.json'
import {
  defaults,
  money,
  params,
  pct,
  pricesCsv,
  readBars,
  simulate,
  strategies,
  tradesCsv,
  validate,
  type Settings,
} from '../quant/engine'
import QuantPlot from '../quant/QuantPlot.vue'
import '../quant/lab.css'

const ReaderAssistant = defineAsyncComponent(() => import('../reader/ReaderAssistant.vue'))
const datasets = shallowRef(examples)
const dataset = ref(0)
const bars = computed(() => datasets.value[dataset.value].bars)
const imported = computed(() => dataset.value === examples.length)
const draft = ref<Settings>({ ...defaults })
const result = shallowRef(simulate(bars.value, defaults))
const pinned = shallowRef<ReturnType<typeof simulate>>()
const reference = computed(
  () => pinned.value ?? simulate(bars.value, { ...result.value.settings, strategy: 'hold' }),
)
const dirty = computed(() => JSON.stringify(draft.value) !== JSON.stringify(result.value.settings))
const invalid = computed(() => validate(draft.value, bars.value.length))
const error = ref('')
const status = ref('')
const cursor = ref(bars.value.length - 1)
const plotCard = ref<HTMLElement>()
const view = ref<'price' | 'equity' | 'drawdown'>('equity')
const tabs = ['equity', 'price', 'drawdown'] as const
const titles = { price: '行情', equity: '权益', drawdown: '回撤' }
const price = computed(() => bars.value[cursor.value])
const point = computed(() => result.value.points[cursor.value])
const paramsNow = computed(() => result.value.settings)
const latest = computed(() => result.value.last)
const metrics = computed(() => [
  ['净收益率', pct(result.value.net), pct(reference.value.net), color(result.value.net)],
  ['最大回撤', pct(result.value.worst), pct(reference.value.worst), ''],
  ['期末权益', money(latest.value.equity), money(reference.value.last.equity), ''],
  ['成交笔数', String(result.value.orders.length), String(reference.value.orders.length), ''],
])
const order = computed(() => point.value.fill)
const comparisonName = computed(() => (pinned.value ? 'A 组' : '买入持有'))
const comparisonGap = computed(() => ((result.value.net - reference.value.net) * 100).toFixed(2))
const tutor = ref(false)
const tutorText = computed(() =>
  imported.value
    ? '在日线回测中，为什么收盘信号要等下一根 K 线开盘才能执行？请只用教材中的公开例子。'
    : '请从回测成交成本或时序中挑一个因素解释这组教学实验，给出一个只改一个参数的检查方法。合成日线，初始资金 100000，收盘产生信号，次日开盘模拟成交，期末持仓按收盘价计。' +
      [result.value, reference.value]
        .map(
          (r, i) =>
            (i ? comparisonName.value : '当前组') +
            ' ' +
            params(r.settings) +
            '，净收益率 ' +
            pct(r.net) +
            '，最大回撤 ' +
            pct(r.worst) +
            '，成交 ' +
            r.orders.length +
            ' 笔，手续费 ' +
            money(r.fees) +
            '。',
        )
        .join(''),
)
const formFields = [
  ['fee', '单边手续费'],
  ['slip', '单边滑点'],
  ['exposure', '目标仓位'],
] as const
const page = ref(0)
const perPage = 6
const pageCount = computed(() => Math.ceil(result.value.orders.length / perPage))
const visible = computed(() => result.value.orders.slice(page.value * perPage, (page.value + 1) * perPage))
function updateData(i: number, sets = datasets.value) {
  try {
    const next = sets[i].bars
    const s = {
      ...defaults,
      slow: Math.min(defaults.slow, next.length - 1),
      fast: Math.min(defaults.fast, next.length - 2),
    }
    const run = simulate(next, s)
    simulate(next, { ...s, strategy: 'hold' })
    datasets.value = sets
    dataset.value = i
    draft.value = s
    result.value = run
    pinned.value = undefined
    cursor.value = next.length - 1
    page.value = 0
    error.value = ''
    status.value = '行情已切换，参数已重置，原对照组已清除。'
  } catch (e) {
    error.value = (e as Error).message
  }
}
async function load(ev: Event) {
  const input = ev.target as HTMLInputElement,
    file = input.files?.[0]
  if (!file) return
  input.value = ''
  try {
    if (file.size > 1024 * 1024) throw Error('CSV 文件需小于或等于 1 MB。')
    const bars = readBars(await file.text())
    updateData(examples.length, [...examples, { title: '本机 CSV', bars }])
  } catch (e) {
    error.value = (e as Error).message
  }
}
function run() {
  if (invalid.value) return
  try {
    if (draft.value.strategy === 'hold') {
      draft.value.slow = Math.min(defaults.slow, bars.value.length - 1)
      draft.value.fast = Math.min(defaults.fast, bars.value.length - 2)
    }
    const r = simulate(bars.value, draft.value)
    simulate(bars.value, { ...draft.value, strategy: 'hold' })
    result.value = r
    cursor.value = bars.value.length - 1
    page.value = 0
    error.value = ''
    status.value = '已按当前参数完成回测。'
  } catch (e) {
    error.value = (e as Error).message
  }
}
function reset() {
  updateData(dataset.value)
}
function clearMessages() {
  status.value = ''
  error.value = ''
}
function unpin() {
  pinned.value = undefined
  status.value = ''
}
function pin() {
  pinned.value = result.value
  status.value = '已固定 A 组。改变一项参数后再运行，对照 B 组。'
}
function step(dir: number) {
  cursor.value = Math.max(0, Math.min(bars.value.length - 1, cursor.value + dir))
}
async function jump(index: number) {
  cursor.value = index
  await nextTick()
  plotCard.value?.scrollIntoView({ block: 'center' })
}
function download(name: string, text: string) {
  const a = document.createElement('a')
  const url = URL.createObjectURL(new Blob([text + '\n'], { type: 'text/csv;charset=utf-8' }))
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
const color = (v: number) => (v > 0 ? 'rise' : v < 0 ? 'fall' : '')
const side = (s: 'buy' | 'sell') => (s === 'buy' ? '买入' : '卖出')
const guide = [
  [
    '同一信号多付多少成本？',
    '选区间震荡，把手续费和滑点都设为 0，运行并固定 A 组。只把手续费改为 20 bp，比较手续费总额与期末权益差。',
    'behavioral-models.html#fee',
  ],
  [
    '跳空改变了成交价吗？',
    '选跳空与修复，切到行情图。点一笔成交，比较前日收盘、次日开盘和实际模拟成交价。',
    'backtest-engine.html#loop',
  ],
  [
    '收益更高，回撤一定更小吗？',
    '选趋势与反转，固定双均线结果为 A，再用通道突破跑 B。对照两条权益和回撤曲线。',
    'reports-and-statistics.html',
  ],
]
</script>
<template>
  <main class="ql reader-ignore">
    <header class="ql-head">
      <div>
        <a href="/nautilus-trader/">← 深入理解 NautilusTrader</a>
        <h1>量化实验室</h1>
      </div>
      <div class="ql-intro"><b>单品种日线回测</b><span>初始资金 100,000 · 仅做多 · 本地计算</span></div>
    </header>
    <div class="ql-work">
      <aside class="ql-box controls">
        <h2>行情数据</h2>
        <div class="ql-datasets">
          <button v-for="(set, i) in datasets" :key="i" :aria-pressed="dataset === i" @click="updateData(i)">
            {{ set.title }}
          </button>
        </div>
        <p>
          {{ imported ? '本机日线' : '合成日线' }} · {{ bars.length }} 根<br />{{ bars[0].date }} 至
          {{ bars.at(-1)!.date }}
        </p>
        <div class="ql-inline">
          <button class="ql-text" @click="download('bars.csv', pricesCsv(bars))">下载行情</button>
          <label class="ql-text file"
            >导入 CSV<input type="file" accept=".csv,text/csv" aria-label="导入 CSV" @change="load"
          /></label>
          <button v-if="datasets.length > examples.length" class="ql-text" @click="updateData(0, examples)">
            清除 CSV
          </button>
        </div>
        <details>
          <summary>CSV 格式及隐私</summary>
          <p>
            首行 date,open,high,low,close，使用英文逗号，日期 YYYY-MM-DD 升序且不重复。价格为正，不超过 100
            万，最多两位小数。3–3000 行，最大 1
            MB。切换行情会清空对照并恢复默认参数。文件只在本页内存中处理，刷新后清除。
          </p>
        </details>
        <form @submit.prevent="run" @input="clearMessages">
          <h2>策略参数</h2>
          <label class="ql-field"
            >策略<select v-model="draft.strategy">
              <option v-for="(title, key) in strategies" :key="key" :value="key">{{ title }}</option>
            </select></label
          >
          <template v-if="draft.strategy !== 'hold'">
            <label class="ql-field"
              >{{ draft.strategy === 'ma' ? '短均线' : '离场窗口'
              }}<span
                ><input
                  v-model.number="draft.fast"
                  type="number"
                  min="1"
                  :max="bars.length - 2"
                  required
                />日</span
              ></label
            >
            <label class="ql-field"
              >{{ draft.strategy === 'ma' ? '长均线' : '入场窗口'
              }}<span
                ><input
                  v-model.number="draft.slow"
                  type="number"
                  min="2"
                  :max="bars.length - 1"
                  required
                />日</span
              ></label
            >
          </template>
          <label class="ql-field" v-for="[k, title] in formFields" :key="k"
            >{{ title
            }}<span
              ><input
                v-model.number="draft[k]"
                type="number"
                :min="k === 'exposure' ? 1 : 0"
                max="100"
                required
              />{{ k === 'exposure' ? '%' : 'bp' }}</span
            ></label
          >
          <p>1 bp = 0.01%　·　按整数单位成交</p>
          <div class="ql-inline">
            <button class="ql-primary" :disabled="!!invalid">运行回测</button
            ><button type="button" @click="reset">重置</button>
          </div>
        </form>
        <p v-if="invalid || error" class="ql-warn" role="alert">{{ error || invalid }} 仍显示上次结果。</p>
        <p v-else role="status">{{ dirty ? '参数已改动，运行后更新结果。' : status }}</p>
      </aside>
      <section class="ql-results">
        <div class="ql-kpi">
          <div v-for="[k, v, baseline, cls] in metrics" :key="k" class="ql-box">
            <span>{{ pinned ? 'B 组 · ' : '' }}{{ k }}</span
            ><strong :class="cls">{{ v }}</strong>
            <small v-if="pinned">A 组 · {{ baseline }}</small>
          </div>
        </div>
        <div ref="plotCard" class="ql-box">
          <div class="ql-row">
            <div class="ql-switch">
              <button v-for="tab in tabs" :key="tab" :aria-pressed="view === tab" @click="view = tab">
                {{ titles[tab] }}
              </button>
            </div>
            <button v-if="!pinned" class="ql-secondary" :disabled="dirty" @click="pin">固定为 A 组</button>
            <button v-else class="ql-secondary" @click="unpin">取消固定</button>
          </div>
          <div class="ql-legend" v-if="view !== 'price'">
            <span><i></i>{{ pinned ? 'B 组' : '当前' }} · {{ params(paramsNow) }}</span>
            <span
              ><i class="ref-line"></i>{{ comparisonName }} ·
              {{ pinned ? params(reference.settings) : '同仓位和成本' }} · {{ pct(reference.net) }}</span
            >
          </div>
          <div v-else class="ql-legend">
            <span
              >{{ bars.length > 350 ? '按可用宽度显示收盘线或 K 线' : '行情' }}　<span class="rise"
                >▲ 买入</span
              >　<span class="fall">▼ 卖出</span></span
            >
            <template v-if="paramsNow.strategy !== 'hold'">
              <span><i class="ref-line"></i>{{ paramsNow.strategy === 'ma' ? '短均线' : '入场上沿' }}</span>
              <span><i class="lower"></i>{{ paramsNow.strategy === 'ma' ? '长均线' : '离场下沿' }}</span>
            </template>
          </div>
          <QuantPlot
            :bars="bars"
            :result="result"
            :reference="reference"
            :cursor="cursor"
            :view="view"
            @move="cursor = $event"
          />
          <div class="ql-scrub">
            <button aria-label="上一根" :disabled="cursor === 0" @click="step(-1)">‹</button>
            <input
              type="range"
              aria-label="行情回放日期"
              v-model.number="cursor"
              min="0"
              :max="bars.length - 1"
            />
            <button aria-label="下一根" :disabled="cursor === bars.length - 1" @click="step(1)">›</button>
          </div>
          <div class="ql-detail">
            <div>
              <b>{{ price.date }}</b
              ><span
                >开 {{ money(price.open) }}　高 {{ money(price.high) }}　低 {{ money(price.low) }}　收
                {{ money(price.close) }}</span
              >
            </div>
            <div>
              <b>持仓 {{ point.qty }}</b
              ><span
                >现金 {{ money(point.cash) }}　权益 {{ money(point.equity) }}　回撤
                {{ pct(point.drawdown) }}</span
              >
            </div>
            <div v-if="view !== 'price'">
              <b>{{ comparisonName }}</b
              ><span
                >权益 {{ money(reference.points[cursor].equity) }}　回撤
                {{ pct(reference.points[cursor].drawdown) }}</span
              >
            </div>
            <div v-else-if="paramsNow.strategy !== 'hold'">
              <b>{{ strategies[paramsNow.strategy] }}</b
              ><span
                >{{ paramsNow.strategy === 'ma' ? '短 / 长均线' : '上沿 / 下沿' }}　{{
                  point.upper != null ? money(point.upper) : '预热中'
                }}
                / {{ point.lower != null ? money(point.lower) : '预热中' }}</span
              >
            </div>
            <p v-if="order" class="ql-trace">
              {{ bars[cursor - 1].date }} 收盘 {{ money(bars[cursor - 1].close) }} · {{ order.reason }} →
              次日开盘 {{ money(price.open) }} → {{ side(order.side) }} {{ order.qty }} ×
              {{ money(order.price) }}，手续费 {{ money(order.commission) }}
            </p>
            <p v-else-if="point.rejected">开盘时资金不足以买入一个单位，本次未成交。</p>
            <p v-if="point.signal">
              收盘发出{{ side(point.signal) }}信号。{{
                cursor === bars.length - 1 ? '没有下一根行情，信号未成交。' : '下一根开盘才可成交。'
              }}
            </p>
          </div>
          <div class="ql-compare">
            较{{ comparisonName }}净收益率相差
            <b>{{ Number(comparisonGap) > 0 ? '+' : '' }}{{ comparisonGap }}</b> 个百分点 · 对照最大回撤
            {{ pct(reference.worst) }}
          </div>
          <div class="ql-row">
            <span
              >手续费 {{ money(result.fees) }}　滑点成本 {{ money(result.friction) }}　期末持仓
              {{ latest.qty }}</span
            >
            <button class="ql-text" @click="tutor = true">
              {{ imported ? '问 AI 回测规则' : '请 AI 分析结果' }} ↗
            </button>
          </div>
          <small v-if="imported">本机数据、文件名和结果均不加入 AI 提问。</small>
          <small v-else>仅预填合成行情的参数和结果摘要。确认发送后才调用免费 AI。</small>
          <p v-if="result.skipped">资金不足，跳过 {{ result.skipped }} 次买入。</p>
        </div>
      </section>
    </div>
    <section class="ql-box ql-orders">
      <div class="ql-row">
        <h2>成交明细 <small>点击成交日定位图表</small></h2>
        <button
          class="ql-text"
          :disabled="!result.orders.length"
          @click="download('trades.csv', tradesCsv(bars, result))"
        >
          导出成交 CSV ↓
        </button>
      </div>
      <template v-if="result.orders.length">
        <div class="ql-table">
          <table>
            <thead>
              <tr>
                <th>成交日</th>
                <th>方向</th>
                <th>成交价</th>
                <th>数量</th>
                <th>手续费</th>
                <th>剩余现金</th>
                <th>前一日信号</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="o in visible"
                :key="o.index"
                :class="{ picked: o.index === cursor }"
                @click="jump(o.index)"
              >
                <td>
                  <button class="ql-text">{{ bars[o.index].date }}</button>
                </td>
                <td :class="o.side === 'buy' ? 'rise' : 'fall'">{{ side(o.side) }}</td>
                <td>{{ money(o.price) }}</td>
                <td>{{ o.qty }}</td>
                <td>{{ money(o.commission) }}</td>
                <td>{{ money(o.cash) }}</td>
                <td>{{ o.reason }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="ql-inline ql-pager" v-if="pageCount > 1">
          <button :disabled="!page" @click="page--">上一页</button>{{ page + 1 }} / {{ pageCount
          }}<button :disabled="page + 1 === pageCount" @click="page++">下一页</button>
        </div>
      </template>
      <p v-else>本段没有成交。检查预热长度、价格是否满足信号条件，以及下一根开盘是否有足够资金。</p>
    </section>
    <h2>下一次实验，只改一个条件</h2>
    <div class="ql-guides">
      <article v-for="g in guide" :key="g[0]" class="ql-box">
        <b>{{ g[0] }}</b>
        <p>{{ g[1] }}</p>
        <a :href="'/nautilus-trader/' + g[2]" target="_blank" rel="noopener">回到教材 ↗</a>
      </article>
    </div>
    <section class="ql-notes">
      <h2>实验口径与复现</h2>
      <p>
        这里使用独立的教学回测器，在本机用合成或导入的日线演算。内置行情按自然日生成，未模拟休市。未加载
        NautilusTrader 原生引擎，不接入交易账户。模拟结果仅用于检验规则，不代表实盘表现。
      </p>
      <p>
        双均线在长窗满后，短期简单均线高于长期均线且空仓时买入，低于且持仓时卖出。通道突破用当日收盘价与此前长窗最高价、短窗最低价比较，严格突破才入场或离场。买入持有在第一根收盘后发出买入指令。
      </p>
      <p>
        成交统一用下一根开盘价，买入加滑点、卖出减滑点。价格和手续费四舍五入到分，买入按可用现金比例预留手续费并向下取整，卖出全部持仓。不计成交量限制、税、分红或拆股。权益为现金加持仓按收盘价计值，末日不强平。最大回撤从含初始资金的历史权益峰值计算。固定
        A 后，B 沿用同一段行情。
      </p>
      <p>
        <a href="/nautilus-trader/code/quant_lab.py" download>下载标准库 Python 脚本</a>　·　先下载行情保存为
        bars.csv，按当前已运行参数复现：
      </p>
      <code
        >python3 quant_lab.py --csv bars.csv --strategy {{ paramsNow.strategy }} --fast
        {{ paramsNow.fast }} --slow {{ paramsNow.slow }} --fee {{ paramsNow.fee }} --slip
        {{ paramsNow.slip }} --exposure {{ paramsNow.exposure }}</code
      >
      <p><a href="/nautilus-trader/python-backtest.html">继续用 NautilusTrader 的 Python 引擎回测 →</a></p>
    </section>
    <Teleport to="body">
      <ReaderAssistant
        v-if="tutor"
        lookup
        no-save
        initial-mode="lab"
        :initial-question="tutorText"
        :selection="{
          title: '量化实验室',
          book: '深入理解 NautilusTrader',
          quote: '日线回测的执行时序与交易成本',
          before: '',
          after: '',
        }"
        :lessons="[
          '/nautilus-trader/backtest-engine.html#loop',
          '/nautilus-trader/behavioral-models.html#fee',
          '/nautilus-trader/behavioral-models.html#latency',
        ]"
        @close="tutor = false"
      />
    </Teleport>
  </main>
</template>
