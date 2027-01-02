<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  nextTick,
  onMounted,
  ref,
  shallowReactive,
  shallowRef,
  watch,
} from 'vue'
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
import IndicatorPlot from '../quant/IndicatorPlot.vue'
import QuantPlot from '../quant/QuantPlot.vue'
import { usePython } from '../quant/runtime'
import { download, diagnosis } from '../quant/review'
import { templates, loadMarket, rules, names, type Preset } from '../quant/catalog'
import type { Evidence } from '../quant/models'
import {
  copyExperiment,
  boardContext,
  singleJob,
  singleSnapshot,
  sourceFingerprint,
  type Experiment,
} from '../quant/experiment'
import { templateName } from '../quant/catalog'
import '../quant/lab.css'
import '../quant/studio.css'
import { lessonLinks } from '../quant/course'
const { momentum, reversion } = templates
const AdvisorDesk = defineAsyncComponent(() => import('../quant/AdvisorDesk.vue'))
const experiment = shallowRef<Experiment>()
function receiveExperiment(owner: 'study' | 'portfolio', input?: Experiment) {
  if (input) {
    experiment.value = copyExperiment(input)
    go('advisor')
  } else if (experiment.value?.owner === owner || experiment.value?.from === owner)
    experiment.value = undefined
}
const StudyDesk = defineAsyncComponent(() => import('../quant/StudyDesk.vue'))
const CourseDesk = defineAsyncComponent(() => import('../quant/CourseDesk.vue'))
const courseLesson = ref('')
function teach(q: string, lesson: string) {
  courseLesson.value = lesson
  ask('course', q)
}
const PaperDesk = defineAsyncComponent(() => import('../quant/PaperDesk.vue'))
const PortfolioDesk = defineAsyncComponent(() => import('../quant/PortfolioDesk.vue'))
const panels = {
  lab: '单策略',
  advisor: 'AI 研究室',
  study: '策略体检',
  portfolio: '组合回测',
  paper: '模拟交易',
  course: '闯关课程',
}
type Panel = keyof typeof panels
const panel = ref<Panel>('lab')
const visited = ref(new Set<Panel>())
const evidence = shallowReactive<Evidence>({})
const inheritRun = ref(false)
const mainNav = ref<HTMLElement>()
function go(key: string, inherit = false) {
  if (!Object.hasOwn(panels, key)) return
  panel.value = key as Panel
  visited.value.add(panel.value)
  inheritRun.value = key === 'study' && inherit
  const url = new URL(window.location.href)
  if (key === 'lab') url.searchParams.delete('desk')
  else url.searchParams.set('desk', key)
  history.replaceState(history.state, '', url)
  if (mainNav.value && mainNav.value.getBoundingClientRect().top < 64)
    mainNav.value.scrollIntoView({ block: 'start' })
}
function chooseRule(k: Preset) {
  if (k === 'hold' || k === 'breakout' || k === 'ma') {
    draft.value.strategy = k
    tool.value = '回测看板'
  } else replaceCode(templates[k])
}
const activeMarket = computed(() => ['trend', 'range', 'gap', 'eth', 'btc', 'csv'][dataset.value])
const PythonEditor = defineAsyncComponent(() => import('../quant/PythonEditor.vue'))
const ParameterScan = defineAsyncComponent(() => import('../quant/ParameterScan.vue'))
const NativeReview = defineAsyncComponent(() => import('../quant/NativeReview.vue'))
const { execute, busy, stop } = usePython()
const code = ref(momentum)
const ranCode = ref('')
const previous = ref('')
const idea = ref('用短期和长期均线的相对偏离，写一个趋势策略')
const tools = ['回测看板', 'Python 策略', '参数扫描', '回测诊断', '原生核对'] as const
type Tool = (typeof tools)[number]
const tool = ref<Tool>('回测看板')
const scanned = ref(false)
const historyIndex = examples.length
const builtins = [
  ...examples,
  ...['ETH/USDT', 'BTC/USDT'].map((title) => ({ title, bars: [] as (typeof examples)[number]['bars'] })),
]
const ready = ref(false)
onMounted(() => {
  const section = new URL(location.href).searchParams.get('desk')
  if (section) go(section)
  ready.value = true
})
const loading = ref(false)
const task = ref<'code' | 'analysis' | 'risk' | 'study' | 'portfolio' | 'paper' | 'course'>('analysis')
const prompt = ref('')

const ReaderAssistant = defineAsyncComponent(() => import('../reader/ReaderAssistant.vue'))
const datasets = shallowRef(builtins)
const dataset = ref(0)
const bars = computed(() => datasets.value[dataset.value].bars)
const imported = computed(() => dataset.value === builtins.length)
const historical = computed(() => dataset.value >= historyIndex && !imported.value)
const draft = ref<Settings>({ ...defaults })
const result = shallowRef(simulate(bars.value, defaults))
const pinned = shallowRef<ReturnType<typeof simulate>>()
const reference = computed(
  () => pinned.value ?? simulate(bars.value, { ...result.value.settings, strategy: 'hold' }),
)
const dirty = computed(
  () =>
    (draft.value.strategy === 'python' && ranCode.value !== code.value) ||
    JSON.stringify(draft.value) !== JSON.stringify(result.value.settings),
)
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
const stats = computed(() => diagnosis(result.value, bars.value))
const tutorText = computed(() =>
  imported.value
    ? '在日线回测中，为什么收盘信号要等下一根 K 线开盘才能执行？请只用教材中的公开例子。'
    : '请从回测成本、回撤或执行时序中挑一个因素诊断这次实验，给出一个只改一个参数的检查方法。' +
      (historical.value ? builtins[dataset.value].title + ' 历史日线' : '合成日线') +
      '，初始资金 100000，收盘信号，次日开盘成交，期末按收盘价计。' +
      (stats.value.free == null ? '' : '同策略零成本净收益率 ' + pct(stats.value.free) + '。') +
      (result.value.worst
        ? '最大回撤区间 ' +
          bars.value[stats.value.from].date +
          ' 至 ' +
          bars.value[stats.value.to].date +
          '。'
        : '') +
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
const sources = computed(() =>
  task.value === 'study'
    ? [
        '/nautilus-trader/reports-and-statistics.html#walk-forward',
        '/nautilus-trader/reports-and-statistics.html#validation',
        '/nautilus-trader/behavioral-models.html#fee',
      ]
    : task.value === 'portfolio'
      ? lessonLinks('reports-and-statistics.html#portfolio')
      : task.value === 'course'
        ? lessonLinks(courseLesson.value)
        : task.value === 'paper'
          ? [
              '/nautilus-trader/positions.html#paper-review',
              '/nautilus-trader/positions.html#walkthrough',
              '/nautilus-trader/behavioral-models.html#fee',
            ]
          : task.value === 'code'
            ? [
                '/nautilus-trader/python-backtest.html#strategy-lab',
                '/nautilus-trader/indicators.html#warmup',
              ]
            : task.value === 'risk'
              ? [
                  '/nautilus-trader/reports-and-statistics.html#validation',
                  '/nautilus-trader/reports-and-statistics.html#examples',
                  '/nautilus-trader/behavioral-models.html#fee',
                ]
              : [
                  '/nautilus-trader/backtest-engine.html#loop',
                  '/nautilus-trader/behavioral-models.html#fee',
                  '/nautilus-trader/reports-and-statistics.html#examples',
                ],
)
function ask(which: typeof task.value, question = '') {
  task.value = which
  prompt.value =
    which === 'code'
      ? '请按教材的实验室接口写一个可运行的 Python 代码块。只定义 indicator(close, fast, slow) 和 signal(close, fast, slow, value)，用切片和条件判断，预热返回 None 和 0，信号只用整数 1、-1、0，不导入库、不循环。需求为 ' +
        idea.value
      : which !== 'analysis'
        ? question
        : tutorText.value
  tutor.value = true
}
function replaceCode(text: string) {
  previous.value = code.value
  code.value = text
  tutor.value = false
  tool.value = 'Python 策略'
  draft.value.strategy = 'python'
}
function open(name: Tool) {
  tool.value = name
  if (name === 'Python 策略') draft.value.strategy = 'python'
  if (name === '参数扫描') scanned.value = true
}
async function choose(i: number) {
  if (i >= historyIndex && i < builtins.length && !builtins[i].bars.length) {
    loading.value = true
    try {
      builtins[i].bars = await loadMarket(i === historyIndex ? 'eth' : 'btc')
    } catch {
      error.value = '历史行情载入失败，请重试。'
      return
    } finally {
      loading.value = false
    }
  }
  updateData(i)
}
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
    stop()
    scanned.value = false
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
    if (tool.value === 'Python 策略' || tool.value === '参数扫描') tool.value = '回测看板'
    ranCode.value = ''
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
    updateData(builtins.length, [...builtins, { title: '本机 CSV', bars }])
  } catch (e) {
    error.value = (e as Error).message
  }
}
watch(
  [code, () => JSON.stringify(draft.value)],
  () => {
    clearMessages()
    if (busy.value) stop()
  },
  { flush: 'sync' },
)
async function apply(fast: number, slow: number) {
  draft.value.fast = fast
  draft.value.slow = slow
  tool.value = '回测看板'
  await run()
}
async function run() {
  if (invalid.value || busy.value || loading.value) return
  clearMessages()
  try {
    if (draft.value.strategy === 'hold') {
      draft.value.slow = Math.min(defaults.slow, bars.value.length - 1)
      draft.value.fast = Math.min(defaults.fast, bars.value.length - 2)
    }
    const custom = draft.value.strategy === 'python'
    const series = custom
      ? await execute({ bars: bars.value, settings: draft.value, code: code.value })
      : undefined
    const r = simulate(bars.value, draft.value, series)
    simulate(bars.value, { ...draft.value, strategy: 'hold' })
    result.value = r
    ranCode.value = custom ? code.value : ''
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
let advisorGeneration = 0
function clearBoardExperiment() {
  advisorGeneration++
  if (experiment.value?.from === 'lab') experiment.value = undefined
}
watch([code, draft, bars, result, pinned], clearBoardExperiment, { deep: true, flush: 'sync' })
watch(
  cursor,
  () => {
    if (experiment.value?.from === 'lab' && !dirty.value)
      experiment.value = {
        ...experiment.value,
        context: boardContext(
          bars.value,
          result.value,
          cursor.value,
          pinned.value ? undefined : reference.value.net,
        ),
      }
  },
  { flush: 'sync' },
)
async function researchBoard() {
  if (dirty.value || busy.value || loading.value || invalid.value) return
  const generation = ++advisorGeneration
  const settings = { ...result.value.settings }
  const preset = settings.strategy === 'python' ? templateName(ranCode.value) : settings.strategy
  const custom = preset === 'python'
  const selectedCode = custom ? ranCode.value : ''
  const job = singleJob(
    bars.value,
    { ...settings, strategy: preset },
    activeMarket.value,
    await sourceFingerprint(selectedCode),
  )
  if (generation !== advisorGeneration || dirty.value || job.kind !== 'single') return
  experiment.value = copyExperiment({
    from: 'lab',
    owner: 'lab',
    job,
    code: selectedCode,
    snapshot: singleSnapshot(job.args, imported.value),
    context: boardContext(
      bars.value,
      result.value,
      cursor.value,
      pinned.value ? undefined : reference.value.net,
    ),
  })
  go('advisor')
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
      <div class="ql-intro">
        <b>{{ panels[panel] }} · 研究与教学</b
        ><span role="status">{{ ready ? '初始资金 100,000 · 仅做多 · 本地计算' : '正在加载实验工具…' }}</span>
      </div>
    </header>
    <nav class="nq-tabs nq-nav" ref="mainNav" aria-label="工作区">
      <button
        v-for="(title, k) in panels"
        :key="k"
        :aria-pressed="panel === k"
        :disabled="!ready"
        @click="go(k)"
      >
        {{ title }}
      </button>
    </nav>
    <AdvisorDesk
      v-if="visited.has('advisor')"
      v-show="panel === 'advisor'"
      :input="experiment"
      :active="panel === 'advisor'"
      @go="go"
    />
    <StudyDesk
      v-if="visited.has('study')"
      v-show="panel === 'study'"
      :settings="paramsNow"
      :code="ranCode"
      :market="activeMarket"
      :bars="bars"
      :active-run="inheritRun"
      @result="evidence.research = $event"
      @advisor="receiveExperiment('study', $event)"
      @go="go"
      @ask="ask('study', $event)"
    />
    <PortfolioDesk
      v-if="visited.has('portfolio')"
      v-show="panel === 'portfolio'"
      @result="evidence.portfolio = $event"
      @advisor="receiveExperiment('portfolio', $event)"
      @ask="ask('portfolio', $event)"
    />
    <PaperDesk
      v-if="visited.has('paper')"
      v-show="panel === 'paper'"
      :active="panel === 'paper'"
      @result="evidence.paper = $event"
      @ask="ask('paper', $event)"
    />
    <CourseDesk
      v-if="visited.has('course')"
      v-show="panel === 'course'"
      :evidence="evidence"
      :active="panel === 'course'"
      @go="go"
      @ask="teach"
    />
    <div v-show="panel === 'lab'">
      <nav class="ql-tools" aria-label="实验工具">
        <button
          v-for="name in tools"
          :key="name"
          :disabled="!ready"
          :aria-pressed="name === tool"
          @click="open(name)"
        >
          {{ name }}
        </button>
        <a href="/nautilus-trader/lab-assets/nautilus-lab.zip" download>本地 AI Skill ↓</a>
      </nav>
      <div class="ql-work" :inert="!ready || undefined">
        <aside class="ql-box controls">
          <h2>行情数据</h2>
          <div class="ql-datasets">
            <button
              v-for="(set, i) in datasets"
              :key="i"
              :aria-pressed="dataset === i"
              :disabled="!ready || loading || busy"
              @click="choose(i)"
            >
              {{ set.title }}
            </button>
          </div>
          <p>
            {{ imported ? '本机日线' : historical ? '历史日线 · UTC' : '合成日线' }} ·
            {{ bars.length }} 根<br />{{ bars[0].date }} 至
            {{ bars.at(-1)!.date }}
          </p>
          <p v-if="loading">正在载入历史行情…</p>
          <p v-if="historical">
            <a
              target="_blank"
              rel="noopener"
              :href="
                'https://data.binance.vision/?prefix=data/spot/monthly/klines/' +
                activeMarket.toUpperCase() +
                'USDT/1d/'
              "
              >Binance 现货日线 ↗</a
            >
            · <a :href="'/nautilus-trader/lab-assets/' + activeMarket + '-usdt.json'" download>归档校验值</a>
          </p>
          <div class="ql-inline">
            <button class="ql-text" @click="download('bars.csv', pricesCsv(bars))">下载行情</button>
            <label class="ql-text file"
              >导入 CSV<input
                type="file"
                :disabled="!ready || loading || busy"
                accept=".csv,text/csv"
                aria-label="导入 CSV"
                @change="load"
            /></label>
            <button
              v-if="datasets.length > builtins.length"
              class="ql-text"
              :disabled="loading"
              @click="updateData(0, builtins)"
            >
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
            <details class="nq-library">
              <summary>经典策略库 · 7 种</summary>
              <article v-for="(title, k) in names" :key="k">
                <b>{{ title }}</b>
                <p>{{ rules[k] }}</p>
                <button type="button" class="ql-text" @click="chooseRule(k)">
                  {{ k in templates ? '复制到编辑器' : '选择策略' }} →
                </button>
              </article>
            </details>
            <label class="ql-field"
              >策略<select
                v-model="draft.strategy"
                @change="
                  tool =
                    draft.strategy === 'python' ? 'Python 策略' : tool === 'Python 策略' ? '回测看板' : tool
                "
              >
                <option v-for="(title, key) in strategies" :key="key" :value="key">{{ title }}</option>
              </select></label
            >
            <template v-if="draft.strategy !== 'hold'">
              <label class="ql-field"
                >{{
                  draft.strategy === 'ma' ? '短均线' : draft.strategy === 'python' ? '短窗 fast' : '离场窗口'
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
                >{{
                  draft.strategy === 'ma' ? '长均线' : draft.strategy === 'python' ? '长窗 slow' : '入场窗口'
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
              <button class="ql-primary" :disabled="!!invalid || loading || busy">运行回测</button
              ><button type="button" :disabled="loading" @click="reset">重置</button>
            </div>
          </form>
          <button class="ql-text" :disabled="dirty || loading || busy" @click="go('study', true)">
            用当前结果做策略体检 →
          </button>
          <p v-if="invalid || error" class="ql-warn" role="alert">{{ error || invalid }} 仍显示上次结果。</p>
          <p v-else role="status">{{ dirty ? '参数已改动，运行后更新结果。' : status }}</p>
        </aside>
        <section class="ql-results">
          <div v-if="tool === 'Python 策略'" class="ql-box ql-research ql-python">
            <div class="ql-row">
              <h2>编写指标与信号</h2>
              <button class="ql-text" @click="download('strategy.py', code)">下载草稿 ↓</button>
            </div>
            <p>
              close 只包含截至当日的收盘价。指标返回数值或 None。信号 1 开多、−1 平多、0 保持。次日开盘执行。
            </p>
            <div class="ql-inline">
              <button class="ql-secondary" @click="replaceCode(momentum)">动量模板</button>
              <button class="ql-secondary" @click="replaceCode(reversion)">均值回归模板</button>
              <button v-if="previous" class="ql-text" @click="replaceCode(previous)">恢复上一版</button>
            </div>
            <PythonEditor :code="code" @edit="code = $event" />
            <details>
              <summary>支持的 Python 语法</summary>
              <p>
                限 4096 字符，可用条件分支、局部赋值、切片、四则运算和
                abs、min、max、sum、sumsq、len、round、sqrt。只运行可信代码。首次启动按需加载约 13 MB，90
                秒超时。草稿仅保存在本页。
              </p>
            </details>
            <div class="ql-inline">
              <button v-if="busy" class="ql-secondary" @click="stop">停止 Python</button>
              <button v-else class="ql-primary" :disabled="!!invalid || loading" @click="run">
                运行 Python 策略
              </button>
              <span role="status">{{ busy ? '正在本机运行 Python…' : dirty ? '草稿有改动' : status }}</span>
            </div>
            <p v-if="error || invalid" role="alert" class="ql-warn">{{ error || invalid }}</p>
            <div class="ql-inline ql-idea">
              <input v-model="idea" aria-label="策略需求" maxlength="280" placeholder="输入策略需求" /><button
                class="ql-text"
                :disabled="!idea.trim()"
                @click="ask('code')"
              >
                请 AI 写策略 ↗
              </button>
            </div>
            <small
              >只预填需求与函数约定，不附加编辑器源码、文件和回测数据。AI 返回的代码须人工检查后运行。</small
            >
          </div>
          <ParameterScan
            v-if="scanned"
            v-show="tool === '参数扫描'"
            :bars="bars"
            :settings="draft"
            :code="code"
            :private-data="imported"
            @apply="apply"
            @ask="ask('risk', $event)"
          />
          <template v-if="tool === '回测诊断' || tool === '原生核对'"
            ><p v-if="dirty" class="ql-warn">参数有改动，以下使用上次运行的结果。</p></template
          >
          <NativeReview v-if="tool === '原生核对'" :bars="bars" :result="result" :private-data="imported" />
          <div v-if="tool === '回测诊断'" class="ql-box ql-research ql-diagnosis">
            <h2>回测诊断 · {{ strategies[paramsNow.strategy] }}</h2>
            <p>
              共 {{ bars.length }} 日，收盘持仓 {{ stats.invested }} 日，{{ result.orders.length }} 笔成交。{{
                result.last.signal ? '最后一个信号未成交。' : ''
              }}
            </p>
            <p v-if="result.worst">
              最大回撤 {{ pct(result.worst) }}，从
              <button class="ql-text" @click="jump(stats.from)">{{ bars[stats.from].date }}</button> 到
              <button class="ql-text" @click="jump(stats.to)">{{ bars[stats.to].date }}</button>。{{
                stats.recovery < 0
                  ? '截至期末尚未恢复至该峰值。'
                  : '于 ' + bars[stats.recovery].date + ' 收复峰值。'
              }}
            </p>
            <p v-else>未出现收盘权益回撤。请同时核对成交笔数。</p>
            <p v-if="stats.free != null">
              把手续费与滑点同时归零，净收益率为 {{ pct(stats.free) }}，比实际设置相差
              {{ ((stats.free - result.net) * 100).toFixed(2) }}
              个百分点。成本会改变可买数量，差额可能不同于费用总和。
            </p>
            <p v-if="!result.orders.length">没有成交。先检查预热窗口、信号阈值和可用资金。</p>
            <p v-else-if="result.orders.length < 5">不足 5 笔成交，少数交易可能主导结果。</p>
            <div class="ql-inline">
              <button class="ql-text" @click="ask('analysis')">
                {{ imported ? '问 AI 诊断步骤' : '请 AI 诊断回测' }} ↗</button
              ><button class="ql-text" @click="open('参数扫描')">检查过拟合 →</button>
            </div>
          </div>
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
              <template v-if="paramsNow.strategy !== 'hold' && paramsNow.strategy !== 'python'">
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
            <div v-if="result.series" class="ql-indicator">
              <span
                >自定义指标 · {{ result.series[cursor][1]?.toFixed(4) ?? '预热中' }}　信号
                {{ result.series[cursor][0] }}</span
              >
              <IndicatorPlot :values="result.series" :cursor="cursor" @move="cursor = $event" />
            </div>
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
                <b>{{ price.date }}</b><span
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
                <b>{{ comparisonName }}</b><span
                  >权益 {{ money(reference.points[cursor].equity) }}　回撤
                  {{ pct(reference.points[cursor].drawdown) }}</span
                >
              </div>
              <div v-else-if="paramsNow.strategy !== 'hold' && paramsNow.strategy !== 'python'">
                <b>{{ strategies[paramsNow.strategy] }}</b><span
                  >{{ paramsNow.strategy === 'ma' ? '短 / 长均线' : '上沿 / 下沿' }}　{{
                    point.upper != null ? money(point.upper) : '预热中'
                  }}
                  / {{ point.lower != null ? money(point.lower) : '预热中' }}</span
                >
              </div>
              <p v-if="order" class="ql-trace">
                <span
                  >{{ bars[cursor - 1].date }} 收盘 {{ money(bars[cursor - 1].close) }} ·
                  {{ order.reason }}</span
                >
                → <span>次日开盘 {{ money(price.open) }}</span> →
                <span
                  >{{ side(order.side) }} {{ order.qty }} × {{ money(order.price) }}，手续费
                  {{ money(order.commission) }}</span
                >
                →
                <span>持仓 {{ point.qty }} · 现金 {{ money(point.cash) }}</span>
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
              <button class="ql-text" @click="ask('analysis')">
                {{ imported ? '问 AI 回测规则' : '请 AI 分析结果' }} ↗
              </button>
            </div>
            <small v-if="imported">本机数据、文件名和结果均不加入 AI 提问。</small>
            <small v-else>仅预填当前策略的参数和结果摘要，不附源码。确认发送后才调用免费 AI。</small>
            <p v-if="result.skipped">资金不足，跳过 {{ result.skipped }} 次买入。</p>
          </div>
        </section>
      </div>
      <section class="ql-box ql-orders" :inert="!ready || undefined">
        <div class="ql-row">
          <button
            class="ql-secondary"
            :disabled="dirty || busy || loading || !!invalid"
            @click="researchBoard"
          >
            把当前结果与图表光标传入 AI 研究室 →
          </button>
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
          网页使用独立教学回测器，合成日线按自然日生成。历史行情为 Binance 现货 ETH/USDT 与 BTC/USDT
          固定样本，按整数单位模拟。原生核对采用本地 NautilusTrader
          报告，不接入交易账户。模拟结果仅用于检验规则，不代表实盘表现。
        </p>
        <p>
          双均线在长窗满后，短期简单均线高于长期均线且空仓时买入，低于且持仓时卖出。通道突破用当日收盘价与此前长窗最高价、短窗最低价比较，严格突破才入场或离场。买入持有在第一根收盘后发出买入指令。
        </p>
        <p>
          成交统一用下一根开盘价，买入加滑点、卖出减滑点。价格和手续费四舍五入到分，买入按可用现金比例预留手续费并向下取整，卖出全部持仓。不计成交量限制、税、分红或拆股。权益为现金加持仓按收盘价计值，末日不强平。最大回撤从含初始资金的历史权益峰值计算。固定
          A 后，B 沿用同一段行情。
        </p>
        <p v-if="result.series">
          下载已运行的
          <button class="ql-text" @click="download('strategy.py', ranCode)">strategy.py</button>
          和行情，解压本地 Skill，在包根目录运行
        </p>
        <p v-else>
          <a href="/nautilus-trader/code/quant_lab.py" download>下载标准库 Python 脚本</a
          >　·　先下载行情保存为 bars.csv，按当前已运行参数复现：
        </p>
        <code
          >python3
          {{
            result.series
              ? 'scripts/lab.py --python strategy.py'
              : 'quant_lab.py --strategy ' + paramsNow.strategy
          }}
          --csv bars.csv --fast {{ paramsNow.fast }} --slow {{ paramsNow.slow }} --fee
          {{ paramsNow.fee }} --slip {{ paramsNow.slip }} --exposure {{ paramsNow.exposure }}</code
        >
        <p><a href="/nautilus-trader/python-backtest.html">继续用 NautilusTrader 的 Python 引擎回测 →</a></p>
      </section>
    </div>
    <Teleport to="body">
      <ReaderAssistant
        v-if="tutor"
        lookup
        no-save
        :initial-mode="task === 'course' ? 'exam' : 'lab'"
        :initial-question="prompt"
        :allow-strategy="task === 'code'"
        @strategy="replaceCode"
        :selection="{
          title: '量化实验室',
          book: '深入理解 NautilusTrader',
          quote:
            task === 'code'
              ? '量化实验室的 Python 策略接口'
              : task === 'study'
                ? '滚动验证、参数稳定性与压力测试'
                : task === 'portfolio'
                  ? '组合回测与资产归因'
                  : task === 'paper'
                    ? '模拟账户每日复盘与成交记账'
                    : task === 'course'
                      ? '量化课程实验与毕业项目'
                      : task === 'risk'
                        ? '时间切分与过拟合'
                        : '日线回测的执行时序与交易成本',
          before: '',
          after: '',
        }"
        :lessons="sources"
        @close="tutor = false"
      />
    </Teleport>
  </main>
</template>
