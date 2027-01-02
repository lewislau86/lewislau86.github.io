<script setup lang="ts">
import { computed, reactive, ref, shallowRef, watch } from 'vue'
import { defaults, pricesCsv, pct, type Bar, type Settings } from './engine'
import { loadMarket, names, rules, templateName, readInput, type Preset } from './catalog'
import samples from '../../../../scripts/data/nautilus-quotes.json'
import { usePython } from './runtime'
import { download } from './review'
import { copyExperiment, singleSnapshot, type Experiment } from './experiment'
import type { StudyJob, Training, StudyResult, StudyReport } from './models'
import HeatGrid from './HeatGrid.vue'
import StudyReportView from './StudyReport.vue'
const props = defineProps<{
  bars: Bar[]
  settings: Settings
  code: string
  market: string
  activeRun: boolean
}>()
const emit = defineEmits<{
  ask: [string]
  result: [StudyReport | undefined]
  go: [string]
  advisor: [Experiment | undefined]
}>()
const { busy, request, stop } = usePython()
const config = reactive({ ...defaults, strategy: 'ma' as Preset | 'python' })
const source = ref<'eth' | 'btc' | 'active'>('eth')
const short = ref('3,5,10'),
  long = ref('15,20,30'),
  periods = ref(365),
  folds = ref(3)
const first = shallowRef<{ job: StudyJob; train: Training }>()
const out = shallowRef<StudyResult>()
const err = ref(''),
  pending = ref(false),
  local = ref(false),
  verified = ref(false),
  seen = ref(false)
const importCode = ref('')
const advisorCode = ref('')
const importedReport = ref(false)
const running = computed(() => busy.value || pending.value)
let gen = 0
function clear() {
  emit('advisor', undefined)
  gen++
  stop()
  pending.value = false
  first.value = undefined
  out.value = undefined
  err.value = ''
  verified.value = false
  emit('result', undefined)
}
watch([config, short, long, periods, folds, source], clear, { flush: 'sync' })
watch([() => props.bars, () => props.settings, () => props.code], () => {
  if (!verified.value && (source.value === 'active' || config.strategy === 'python')) clear()
})
function useActive() {
  clear()
  source.value = 'active'
  Object.assign(config, props.settings)
  if (props.settings.strategy === 'python') config.strategy = templateName(props.code)
}
if (props.activeRun) useActive()
watch(
  () => props.activeRun,
  (active) => {
    if (active) useActive()
  },
)
watch(
  () => props.settings,
  () => {
    if (config.strategy === 'python' && props.settings.strategy !== 'python') config.strategy = 'ma'
  },
)
function windows(s: string) {
  return s
    .trim()
    .split(/[,，\s]+/)
    .map(Number)
}
async function run(mode: 'preview' | 'study' | 'verify', event?: Event) {
  const id = ++gen
  emit('advisor', undefined)
  err.value = ''
  pending.value = true
  out.value = undefined
  verified.value = false
  emit('result', undefined)
  try {
    let answer: StudyResult
    if (mode === 'verify') {
      first.value = undefined
      const report = JSON.parse(await readInput(event!, 4194304))
      if (id !== gen) return
      answer = await request<StudyResult>({ op: 'verify', report, code: importCode.value || props.code })
      const data = answer.report.job
      if (data.label === 'eth' || data.label === 'btc') {
        if (pricesCsv(data.bars) !== pricesCsv(await loadMarket(data.label)))
          throw Error('导入行情与站内公开样本不一致。')
      }
      if (data.label !== 'csv' && data.label !== 'eth' && data.label !== 'btc') {
        const index = ['trend', 'range', 'gap'].indexOf(data.label)
        if (index < 0 || pricesCsv(data.bars) !== pricesCsv(samples[index].bars))
          throw Error('导入行情与站内合成样本不一致。')
      }
      if (id !== gen) return
      local.value = true
      verified.value = true
    } else {
      const bars = source.value === 'active' ? props.bars : await loadMarket(source.value)
      if (id !== gen) return
      const args = {
        bars,
        cfg: { ...config },
        label: source.value === 'active' ? props.market : source.value,
        periods: periods.value,
        folds: folds.value,
        grid: [windows(short.value), windows(long.value)],
      }
      const data = { op: mode, args, code: config.strategy === 'python' ? props.code : '' }
      if (mode === 'preview') {
        first.value = await request<{ job: StudyJob; train: Training }>(data)
        return
      }
      answer = await request<StudyResult>(data)
      if (
        !first.value ||
        JSON.stringify(first.value.train) !== JSON.stringify(answer.report.walk.rounds[0].train)
      )
        throw Error('首轮训练条件已变化，请重新锁定。')
      local.value = args.label === 'csv' || config.strategy === 'python'
    }
    if (id !== gen) return
    seen.value = true
    out.value = answer
    advisorCode.value =
      answer.report.job.settings.strategy === 'python'
        ? mode === 'verify'
          ? importCode.value || props.code
          : props.code
        : ''
    importedReport.value = mode === 'verify'
    first.value = undefined
    emit('result', answer.report)
  } catch (e) {
    if (id === gen) err.value = (e as Error).message
  } finally {
    if (id === gen) pending.value = false
  }
}
function researchStudy() {
  if (!out.value || running.value || first.value) return
  const report = out.value.report
  emit(
    'advisor',
    copyExperiment({
      from: importedReport.value ? 'import' : 'study',
      owner: 'study',
      job: { kind: 'single', args: { ...report.job, schema: 'study-job/1' } },
      code: advisorCode.value,
      snapshot: singleSnapshot(report.job, importedReport.value || local.value),
      context: {
        net: report.metrics.net,
        worst: report.metrics.worst,
        fills: report.metrics.fills,
        explanation:
          '已揭盲的完整体检结果。研究室将重新运行固定参数全段回测；滚动验证和训练选参不能作为未来泛化保证。',
      },
    }),
  )
}
async function attach(e: Event) {
  importCode.value = ''
  try {
    importCode.value = await readInput(e, 16384)
    err.value = ''
  } catch (ex) {
    err.value = (ex as Error).message
  }
}
</script>
<template>
  <div class="ql-work nq">
    <aside class="ql-box controls">
      <h2>研究条件</h2>
      <button class="ql-text" :disabled="running" @click="useActive">沿用看板上次结果的参数</button>
      <fieldset :disabled="running">
        <label
          >行情<select v-model="source">
            <option value="eth">ETH/USDT</option>
            <option value="btc">BTC/USDT</option>
            <option value="active">看板行情 · {{ market.toUpperCase() }}</option>
          </select></label
        >
        <label
          >研究策略<select v-model="config.strategy">
            <option v-for="(title, k) in names" :key="k" :value="k">{{ title }}</option>
            <option v-if="settings.strategy === 'python'" value="python">看板已运行的 Python</option>
          </select></label
        >
        <p v-if="config.strategy !== 'python'">{{ rules[config.strategy] }}</p>
        <template v-if="config.strategy !== 'hold'">
          <div class="nq-pair">
            <label>固定短窗<input type="number" v-model.number="config.fast" /></label
            ><label>固定长窗<input type="number" v-model.number="config.slow" /></label>
          </div>
          <label>滚动短窗候选<input v-model="short" maxlength="36" /></label>
          <label>滚动长窗候选<input v-model="long" maxlength="36" /></label>
        </template>
        <div class="nq-pair">
          <label>手续费 bp<input type="number" v-model.number="config.fee" /></label
          ><label>滑点 bp<input type="number" v-model.number="config.slip" /></label>
        </div>
        <div class="nq-pair">
          <label>仓位 %<input type="number" v-model.number="config.exposure" /></label
          ><label
            >验证轮数<select v-model.number="folds">
              <option v-for="n in [2, 3, 4, 5, 6]" :key="n">{{ n }}</option>
            </select></label
          >
        </div>
        <label
          >年化根数<select v-model.number="periods">
            <option>365</option>
            <option>252</option>
          </select></label
        >
      </fieldset>
      <button v-if="!running" class="ql-primary" @click="run('preview')">只看首轮训练</button>
      <button v-else class="ql-secondary" @click="clear">停止计算</button>
      <p>固定窗口用于全段体检。滚动验证只在候选网格里选参，每列最多 6 个数。</p>
    </aside>
    <div class="nq-stack">
      <section class="ql-box nq-panel">
        <div class="ql-row">
          <h2>研究报告</h2>
          <a href="/nautilus-trader/lab-assets/nautilus-lab.zip" download>本地 AI Skill ↓</a>
        </div>
        <p>
          从本页直接进入可先隐藏后段。前半段训练，后半段均分为验证窗口。按训练期末权益排序，持平优先较小回撤、较短窗口。窗口须短于最小验证段至少两根。
        </p>
        <div class="ql-inline">
          <label class="file ql-text"
            >导入研究报告<input
              type="file"
              aria-label="导入研究报告"
              accept=".json"
              :disabled="running"
              @change="run('verify', $event)"
          /></label>
          <template v-if="out">
            <button class="ql-secondary" @click="download('report.md', out.markdown)">下载 Markdown</button>
            <button class="ql-secondary" @click="download('report.json', JSON.stringify(out.report))">
              下载报告 JSON
            </button>
            <button class="ql-secondary" :disabled="running" @click="researchStudy">
              把已揭盲结果传入 AI 研究室 →
            </button>
            <button class="ql-text" @click="emit('go', 'course')">带入毕业项目 →</button>
          </template>
          <button
            v-if="first || out"
            class="ql-text"
            @click="download('study.json', JSON.stringify(first?.job || out?.report.job))"
          >
            导出研究任务
          </button>
        </div>
        <details>
          <summary>交给本地 AI · 文件说明</summary>
          <p>
            在本机解压 Skill，导出研究任务后告诉 AI「用 $nautilus-lab 读取
            study.json，做滚动研究和原生复核，生成报告并解释最弱的一条证据」。在此导入
            report.json，浏览器会独立复算。全段与各轮的原生成交文件另存，网页只复算教学报告。<a
              href="/nautilus-trader/python-backtest.html#research-report"
              target="_blank"
              rel="noopener"
              >查看导入步骤 ↗</a
            >
          </p>
          <p>
            任务和报告 JSON 包含完整行情和参数，不含自定义源码。导入报告上限 4
            MB。自定义策略需先在看板运行相同源码，或在下方手动提供可信的 .py
            文件。导入后按受限语法复算。仅打开可信来源的文件。
          </p>
          <label class="file ql-text"
            >{{ importCode ? '已附策略 · 重新选择' : '附加自定义策略'
            }}<input
              type="file"
              aria-label="附加自定义策略"
              accept=".py"
              @change="attach"
              :disabled="running"
          /></label>
          <button class="ql-text" v-if="importCode" @click="importCode = ''">清除附件</button>
        </details>
        <p v-if="running" role="status">正在本机计算，首次需加载 Python…</p>
        <p v-if="err" role="alert" class="ql-warn">{{ err }}</p>
        <p v-if="verified" class="nq-ok">
          报告已逐项复算一致。附加文字不参与数值复算。下方按文件内条件展示，左侧条件用于新研究。复算不认证文件来源。
        </p>
        <details v-if="out?.report.commentary" open>
          <summary>随报告附加的评语 · 未经核验</summary>
          <p style="white-space: pre-wrap">{{ out.report.commentary }}</p>
        </details>
        <p v-if="seen">已查看验证数据。再次调整参数属于探索，请换未观察行情复核。</p>
      </section>
      <section v-if="first" class="ql-box nq-panel">
        <h2>首轮训练 · {{ first.train.start }} 至 {{ first.train.end }}</h2>
        <p>
          共 {{ first.train.rows.length }} 组。第一名
          {{
            config.strategy === 'hold'
              ? '买入持有'
              : first.train.rows[0].fast + ' / ' + first.train.rows[0].slow
          }}，训练净收益 {{ pct(first.train.rows[0].net) }}。
        </p>
        <HeatGrid v-if="config.strategy !== 'hold'" :train="first.train" />
        <button class="ql-primary" :disabled="running" @click="run('study')">
          锁定规则，运行滚动验证与体检
        </button>
      </section>
      <StudyReportView
        v-else-if="out"
        :report="out.report"
        :private-data="local"
        @ask="emit('ask', $event)"
      />
      <section v-else class="ql-box nq-panel">
        <h2>如果把手续费加到 20 bp，还能跑赢吗？</h2>
        <ol class="nq-steps">
          <li>
            <b>提出假设</b>
            <p>先记录一项可推翻的预测。点击「只看首轮训练」，观察最佳窗口和相邻窗口的收益差。</p>
          </li>
          <li>
            <b>锁定规则</b>
            <p>每轮只看当时可用的数据。选定窗口后，在紧接着的行情里与同成本买入持有比较。</p>
          </li>
          <li>
            <b>寻找反例</b>
            <p>检查水下曲线、盈利集中度和单因素压力。把验证结果与报告交给 AI 复核。</p>
          </li>
        </ol>
        <a href="/nautilus-trader/reports-and-statistics.html#walk-forward">阅读教材中的验证方法 ↗</a>
      </section>
    </div>
  </div>
</template>
