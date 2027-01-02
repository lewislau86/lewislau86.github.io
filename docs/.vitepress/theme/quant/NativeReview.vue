<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import { money, params, type Bar, type Result } from './engine'
import { compareReport, digest, jobFor, download, type Report } from './review'
const props = defineProps<{ bars: Bar[]; result: Result; privateData: boolean; validation?: boolean }>()
const job = computed(() => jobFor(props.bars, props.result))
const report = shallowRef<Report>()
const check = shallowRef<ReturnType<typeof compareReport>>()
const origin = ref('')
const message = ref('')
let request = 0
async function load(file?: File) {
  const seq = ++request
  report.value = undefined
  message.value = '正在核对任务指纹…'
  try {
    if (file && file.size > 1024 * 1024) throw Error('报告不能超过 1 MB。')
    const id = await digest(job.value)
    let raw: Report
    if (file) raw = JSON.parse(await file.text())
    else {
      if (props.validation) throw Error('这里仅核对留出段，请导出本段任务并导入本地报告。')
      if (props.privateData) throw Error('本机 CSV 请导出任务并导入本地报告。')
      const response = await fetch('/nautilus-trader/lab-assets/native.json', { credentials: 'omit' })
      if (!response.ok) throw Error('载入预先计算的报告失败。')
      raw = (await response.json()).find((r: Report) => r.input === id)
      if (!raw) throw Error('当前配置没有预先计算的报告。请用本地 Skill 重放，或重置为默认参数。')
    }
    if (seq !== request) return
    check.value = compareReport(raw, id, props.result)
    report.value = raw
    origin.value = file ? '导入的本地报告' : '随站发布的预计算报告'
    message.value = ''
  } catch (e) {
    if (seq === request) message.value = (e as Error).message
  }
}
function select(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files?.[0]) load(input.files[0])
  input.value = ''
}
watch(
  () => props.result,
  () => load(),
  { immediate: true },
)
</script>
<template>
  <section class="ql-box ql-research ql-native">
    <h2>原生核对 · NautilusTrader</h2>
    <p>{{ params(result.settings) }}　·　{{ bars.length }} 日</p>
    <p v-if="message" role="status">{{ message }}</p>
    <div v-if="report && check" class="ql-detail">
      <b :class="check.errors.length ? 'ql-warn' : ''">{{
        check.errors.length ? check.errors.join('，') : '逐笔成交、逐日权益与期末账户全部一致'
      }}</b>
      <p>{{ origin }} · v{{ report.version }} · {{ report.iterations }} 个报价事件</p>
      <p>
        核对 {{ report.equity.length }} 日、{{ report.orders.length }} 笔成交。原生期末权益
        {{ money(report.equity.at(-1)!) }}，现金 {{ money(report.cash) }}，持仓 {{ report.qty }}。
      </p>
      <p v-if="check.day >= 0">
        {{ bars[check.day].date }} · 网页 {{ money(result.points[check.day].equity) }} · 原生
        {{ money(report.equity[check.day]) }}
      </p>
      <button class="ql-text" @click="download('report.json', JSON.stringify(report))">下载核对报告</button>
    </div>
    <p v-if="!validation">
      对内置行情的三种策略，本站提供默认参数下实际运行的报告。改变参数或使用 Python、CSV 时，用下面的本地
      Skill 运行。网页逐项比对报告，无法认证外部文件来源。
    </p>
    <h3>交给本地 AI 重放</h3>
    <div class="ql-inline">
      <a href="/nautilus-trader/lab-assets/nautilus-lab.zip" download>下载 Skill ↓</a>
      <button class="ql-secondary" @click="download('job.json', JSON.stringify(job))">导出原生任务</button>
      <label class="ql-text file"
        >导入报告<input type="file" aria-label="导入原生报告" accept=".json" @change="select"
      /></label>
    </div>
    <p>
      任务包含当前行情、每日信号与成本参数，不含 Python 源码。文件留在本机。将解压后的 nautilus-lab 放入本地
      AI 的技能目录，或在包内执行下方命令。把 job.json 放在包的根目录，使用新报告文件名。
    </p>
    <code
      >uv run --python 3.12 --with nautilus_trader==1.231.0 scripts/lab.py --job job.json --native
      report.json</code
    >
    <p>
      也可以告诉本地 AI「用 $nautilus-lab 重放 job.json，生成 report.json
      并检查首个差异」。完成后在本页导入报告。
    </p>
    <p>
      BacktestEngine 以 LAB.SIM 教学品种和现金账户，从每日开盘双边报价重放前日信号，收盘按市值记账。ETH
      历史价格按数值映射，未复制交易所规则。这里核对执行和记账，信号由策略端计算。
    </p>
    <a
      href="https://github.com/lewislau86/lewislau86.github.io/tree/master/skills/nautilus-lab"
      target="_blank"
      rel="noopener"
      >查看 Skill 源码 ↗</a
    >
  </section>
</template>
