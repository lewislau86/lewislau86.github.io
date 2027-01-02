<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { loadMarket, readInput } from './catalog'
import { pct, money } from './engine'
import { usePython } from './runtime'
import { download } from './review'
import type { AdvisorJob, Experiment } from './experiment'
import { actions, actionLabels, type JournalAction as Action, type JournalEntry } from './journal'
import {
  entry,
  finding,
  gap,
  goals,
  hypotheses,
  importedSnapshot,
  jobKey,
  modelInput,
  nextTool,
  owners,
  readProposal,
  report,
  synthesis,
  veto,
  type Evidence,
  type Focus,
  type Proposal,
  type Results,
} from './advisor'
import ResearchMemory from './ResearchMemory.vue'
import QuantModel from './QuantModel.vue'
import ExperimentContext from './ExperimentContext.vue'

const props = defineProps<{ input?: Experiment; active: boolean }>()
const emit = defineEmits<{ go: [string] }>()
const journal = ref<InstanceType<typeof ResearchMemory>>()
const exp = shallowRef<Experiment>()
const key = ref('')
const results = shallowRef<Results>({})
const rows = computed(() => Object.values(results.value))
const base = computed(() => results.value.baseline)
const blocked = computed(() => veto(results.value))
const focus = ref<Focus>('auto')
const next = computed(() => nextTool(results.value, focus.value))
const summary = computed(() => synthesis(results.value))
const raw = new Map<Action, string>()
const { request, stop } = usePython()
const running = ref(false),
  sending = ref(false),
  status = ref(''),
  error = ref(''),
  consent = ref(false)
const custom = ref('')
type RecordRow = {
  role: 'researcher' | 'risk' | 'reviewer' | 'synthesis'
  executionMode: string
  claims: { text: string; interpretation: string; path: string; evidenceId: string }[]
  gaps: string[]
}
const records = shallowRef<RecordRow[]>([])
const roleNames = { researcher: '策略研究', risk: '风险审查', reviewer: '独立复核', synthesis: '综合意见' }
const proposal = ref<Proposal>()
const prompt = computed(() => {
  if (!exp.value || blocked.value) return
  const task = modelInput(exp.value.snapshot, focus.value, results.value, exp.value.context)
  return task && JSON.stringify(task, null, 2)
})
const recent = computed(() => journal.value?.history(key.value).find((row) => row.origin === 'stored'))
const pending = computed(() => running.value || sending.value)
let generation = 0

function cancel() {
  generation++
  stop()
  running.value = false
  consent.value = false
  status.value = '已停止。已完成的步骤仍可查看。'
}
onBeforeUnmount(cancel)
function reset() {
  cancel()
  key.value = ''
  exp.value = undefined
  raw.clear()
  records.value = []
  results.value = {}
  proposal.value = undefined
  error.value = ''
  status.value = ''
  focus.value = 'auto'
  return generation
}
function add(line: string, expected: Action) {
  const e: Evidence = JSON.parse(line)
  if (e.jobId !== key.value || e.action !== expected || !actions.includes(e.action))
    throw Error('输入指纹或动作不一致，已拒绝。')
  const context = exp.value!.context
  if (context?.net !== undefined && Math.abs(context.net - e.original.strategy.net) > 1e-8)
    throw Error('与来源净收益不一致，请返回查看行情和参数。')
  results.value = { ...results.value, [expected]: e }
  raw.set(expected, line)
  journal.value?.record(entry(e, exp.value!.snapshot, results.value))
  if (blocked.value) throw Error('独立复核发现差异，本轮已中止。')
}
async function run(mode: Action | 'auto', first?: Action) {
  const input = exp.value
  if (!input || !key.value || running.value || blocked.value) return
  const id = ++generation
  running.value = true
  error.value = ''
  consent.value = false
  let step: Action | undefined
  try {
    // Re-plan after each tool. One immutable input, at most six distinct calls.
    for (let i = 0; i < actions.length; i++) {
      step = !base.value
        ? 'baseline'
        : first && !results.value[first]
          ? first
          : mode === 'auto'
            ? next.value
            : mode
      if (!step || results.value[step]) break
      status.value = owners[step] + '正在执行' + actionLabels[step] + '…'
      const line = await request<string>({ op: 'advisor', job: input.job, code: input.code, action: step })
      if (id !== generation) return
      add(line, step)
      if (mode !== 'auto' && mode === step) break
    }
    status.value = next.value ? '本机已复核 ' + rows.value.length + ' 项。' : '六项研究完成，账本复核一致。'
  } catch (e) {
    if (id !== generation) return
    if (step && !blocked.value)
      journal.value?.record({
        key: key.value,
        action: step,
        snapshot: input.snapshot,
        outcome: 'inconclusive',
        failures: ['error'],
        next: [step],
      })
    error.value = (e as Error).message
    status.value = ''
  } finally {
    if (id === generation) running.value = false
  }
}

async function start(input?: Experiment, mode: Action | 'auto' = 'baseline', first?: Action) {
  const id = reset()
  custom.value = ''
  running.value = true
  status.value = '准备行情与研究条件…'
  try {
    if (!input) {
      const [eth, btc] = await Promise.all([loadMarket('eth'), loadMarket('btc')])
      const job: AdvisorJob = {
        kind: 'portfolio',
        args: {
          legs: [
            { bars: eth, strategy: 'hold', weight: 60 },
            { bars: btc, strategy: 'hold', weight: 40 },
          ],
        },
      }
      input = {
        from: 'example',
        owner: 'portfolio',
        job,
        code: '',
        snapshot: { ...importedSnapshot(job, eth.length), source: 'combined' },
        context: { explanation: 'ETH 60% 与 BTC 40%，每 30 根日线调仓。与相同权重、只买入一次的组合对照。' },
      }
    }
    const hash = await jobKey(input.job)
    if (id !== generation) return
    key.value = hash
    exp.value = input
    running.value = false
    await run(mode, first)
  } catch (e) {
    if (id !== generation) return
    error.value = (e as Error).message
    running.value = false
    status.value = ''
  }
}
watch(
  () => props.input,
  (input) => {
    if (props.active) void start(input)
    else reset()
  },
)
watch(
  () => props.active,
  (yes) => {
    if (!yes) {
      if (pending.value) cancel()
      consent.value = false
    } else if (!exp.value) void start(props.input)
  },
  { immediate: true },
)
watch(focus, () => {
  consent.value = false
})
function acceptPlan(text: string) {
  if (!consent.value || !prompt.value || !props.active) return
  try {
    proposal.value = readProposal(text, focus.value, results.value)
    void run('auto', proposal.value.action)
  } catch (e) {
    error.value = (e as Error).message
  }
}
function resume(e: JournalEntry) {
  if (e.key !== key.value || !exp.value || pending.value) return
  // History can prioritize a fresh experiment, never supply a result.
  void start(exp.value, 'auto', e.next?.[0] || e.action)
}
function bundle() {
  if (!exp.value || blocked.value) return
  const evidence =
    raw.size === actions.length
      ? '[' + actions.map((a) => raw.get(a)).join(',') + ']'
      : raw.get(rows.value.at(-1)!.action)
  download(
    'bundle.json',
    '{"schema":"advisor-bundle/1","job":' + JSON.stringify(exp.value.job) + ',"evidence":' + evidence + '}',
  )
}
async function audit(event: Event) {
  const code = custom.value
  const id = reset()
  running.value = true
  status.value = '正在本机逐项重算，导入结论暂不采信…'
  try {
    const text = await readInput(event, 4 * 1024 * 1024)
    if (id !== generation) return
    const { lines, records: checked } = await request<{ lines: string[]; records: RecordRow[] }>({
      op: 'audit-bundle',
      raw: text,
      code,
    })
    const source = JSON.parse(text)
    const job: AdvisorJob = (checked.length ? source.bundle : source).job
    const hash = await jobKey(job)
    if (id !== generation) return
    const first: Evidence = JSON.parse(lines[0])
    key.value = hash
    exp.value = {
      from: 'import',
      job,
      snapshot: importedSnapshot(job, first.context.days),
      code: job.kind === 'single' && job.args.source ? code : '',
    }
    custom.value = ''
    for (const line of lines) add(line, JSON.parse(line).action)
    records.value = checked
    status.value = '本地证据包已重算，' + lines.length + ' 项一致。'
  } catch (e) {
    if (id !== generation) return
    error.value = '未采信证据包。' + (e as Error).message
    status.value = ''
  } finally {
    if (id === generation) running.value = false
  }
}
async function attach(e: Event) {
  const id = generation
  try {
    const code = await readInput(e, 65536)
    if (id === generation) custom.value = code
  } catch (ex) {
    if (id === generation) error.value = (ex as Error).message
  }
}
function exportReport() {
  if (exp.value && base.value)
    download(
      'research.md',
      report(
        results.value,
        exp.value.snapshot,
        rows.value.map((e) => e.action),
      ),
    )
}
</script>
<template>
  <div class="nq nq-stack advisor">
    <section class="ql-box nq-panel">
      <div class="ql-row">
        <h2>AI 研究室</h2>
        <button class="ql-text" :disabled="pending" @click="start()">载入 ETH / BTC 示例</button>
      </div>
      <p>
        从单策略看板、组合回测或已完成的策略体检带入结果。研究室先在本机回测，再按证据选择下一步。仅用于历史模拟。
      </p>
      <div class="nq-tabs" aria-label="研究问题">
        <button
          v-for="(label, k) in goals"
          :key="k"
          :disabled="pending"
          :aria-pressed="focus === k"
          @click="focus = k"
        >
          {{ label }}
        </button>
      </div>
      <template v-if="base && !blocked">
        <div class="nq-cards">
          <div>
            策略净收益<b>{{ pct(base.original.strategy.net) }}</b>
          </div>
          <div>
            持有基准<b>{{ pct(base.original.benchmark.net) }}</b>
          </div>
          <div>
            基准减策略 · 百分点<b>{{ base.original.gapPP.toFixed(5) }}</b>
          </div>
          <div>
            最大回撤<b>{{ pct(base.original.strategy.worst) }}</b>
          </div>
        </div>
        <p>
          {{ base.context.start }} 至 {{ base.context.end }} · {{ base.context.days }} 根 · 策略成交
          {{ base.original.strategy.fills }} 笔 · 手续费 {{ money(base.original.strategy.feesCents) }} ·
          基准手续费 {{ money(base.original.benchmark.feesCents) }}
        </p>
        <p v-if="focus !== 'auto' && results[focus]" class="answer">{{ finding(results[focus]!) }}</p>
        <p v-else-if="next">接下来检验 · {{ hypotheses[next] }}</p>
      </template>
      <div class="ql-inline">
        <button v-if="next && exp" class="ql-primary" :disabled="pending" @click="run('auto')">
          自动研究 · 本机
        </button>
        <button v-if="next && exp" class="ql-secondary" :disabled="pending" @click="run(next!)">
          只做{{ actionLabels[next] }}
        </button>
        <button v-if="running" class="ql-secondary" @click="cancel">停止研究</button>
        <button v-else-if="exp" class="ql-secondary" :disabled="pending" @click="start(exp, 'auto')">
          从头复算
        </button>
      </div>
      <p role="status">{{ status }}</p>
      <p v-if="error" class="ql-warn" role="alert">{{ error }}</p>
      <template v-if="prompt">
        <details>
          <summary>可选 · 让云端 AI 选实验，先查看发送内容</summary>
          <p>
            模型只选一次实验并给出理由，其余步骤按本机证据调整。收益与回撤用百分数，费用和滑点用
            bp。单策略会附上光标位置、信号、回撤与持仓状态。不会发送行情、源码、成交价格数量或研究记忆。
          </p>
          <pre>{{ prompt }}</pre>
          <label
            ><input v-model="consent" type="checkbox" :disabled="running" />
            我同意本次发送以上公开实验摘要</label
          >
          <QuantModel
            v-if="active && consent"
            :prompt="prompt"
            button-label="让 AI 规划并执行"
            :disabled="running"
            @busy="sending = $event"
            @result="acceptPlan"
            @error="error = $event"
          />
        </details>
      </template>
      <p v-else-if="exp && ['custom', 'private'].includes(exp.snapshot.source)">
        此快照仅在本机处理，云端研究规划已关闭。
      </p>
      <template v-if="proposal"
        ><p>模型选择{{ actionLabels[proposal.action] }} · {{ proposal.reason }}</p>
        <p>待检验的想法 · {{ proposal.hypothesis }} 实际判据和结论见对应实验。</p></template
      >
      <p v-if="recent?.origin === 'stored'">
        发现同条件历史记录。可以在研究记忆里续做，历史指标需要重新计算。
      </p>
    </section>
    <ExperimentContext v-if="exp" :input="exp" @go="emit('go', $event)" />
    <section v-if="exp && rows.length" class="ql-box nq-panel">
      <div class="ql-row">
        <h2>联合研究报告</h2>
        <span>{{ rows.length }} / 6 项 · {{ key.slice(0, 12) }}</span>
      </div>
      <p class="answer" :class="{ 'ql-warn': blocked }">{{ summary }}</p>
      <p>
        网页由本地规则分配研究、风控与复核任务，综合意见只采信重算结果。模型规划可选。任一账本不一致即暂停归因。
      </p>
      <div class="step-list">
        <button
          v-for="a in actions"
          :key="a"
          class="ql-secondary"
          :disabled="pending || blocked || !!results[a]"
          @click="run(a)"
        >
          {{ results[a] ? (results[a]?.verified ? '✓ ' : '× ') : '＋ ' }}{{ actionLabels[a] }}
        </button>
      </div>
      <article v-for="(e, i) in rows" :key="e.id" class="tool">
        <div>
          <small>步骤 {{ i + 1 }} · {{ owners[e.action] }}</small>
          <h3>{{ actionLabels[e.action] }}</h3>
        </div>
        <div>
          <p>{{ hypotheses[e.action] }}</p>
          <strong>{{ blocked ? '复核存在分歧，暂停解释。' : finding(e) }}</strong>
          <p v-if="!blocked && e.attribution && e.counterfactual">
            策略 {{ pct(e.counterfactual.strategy.net) }} · 基准 {{ pct(e.counterfactual.benchmark.net) }} ·
            差距缩小金额 {{ money(e.attribution.reductionCents) }}。单项影响包含仓位变化，不能相加。
          </p>
          <p v-if="!blocked && e.action === 'baseline' && e.original.assetContributionDeltaCents">
            相对静态基准的净贡献差额
            <span v-for="(value, j) in e.original.assetContributionDeltaCents" :key="j"
              >　{{
                exp.from === 'example'
                  ? ['ETH', 'BTC'][j]
                  : exp.context?.positions?.[j]?.label || '资产 ' + (j + 1)
              }}
              {{ money(value) }}</span
            >
          </p>
          <div v-if="!blocked && e.stability">
            <p v-for="part in e.stability.segments" :key="part.start">
              {{ part.start }} 至 {{ part.end }} ·
              {{ part.comparison ? gap(part.comparison.gapPP) : '预热样本不足' }}
            </p>
            <small>各段独立空仓预热，不重新选参，收益不能串联。</small>
          </div>
          <details>
            <summary>查看复核证据</summary>
            <pre>{{ JSON.stringify(e, null, 2) }}</pre>
          </details>
        </div>
      </article>
      <div class="ql-inline" v-if="!blocked">
        <button class="ql-secondary" :disabled="pending || rows.length !== 6" @click="exportReport">
          下载完整报告
        </button>
        <button class="ql-secondary" :disabled="pending" @click="bundle">
          导出{{ rows.length === 6 ? '完整' : '最近一步' }}证据包
        </button>
        <button
          class="ql-secondary"
          :disabled="pending"
          @click="download('job.json', JSON.stringify(exp.job))"
        >
          导出研究任务
        </button>
      </div>
      <p>
        证据包与任务包含行情和参数，不含策略源码。请妥善保管私有数据。复核覆盖成交现金流和逐日权益，原生引擎需用本地
        Skill 另行核对。
      </p>
    </section>
    <section v-if="records.length" class="ql-box nq-panel">
      <h2>本地团队评议 · 引用已逐项核对</h2>
      <p>网页已核对各项引用与复算结果。角色身份与解释来自导入文件，需单独判断。</p>
      <details v-for="record in records" :key="record.role">
        <summary>
          {{ roleNames[record.role] }} ·
          {{ record.executionMode === 'independent-agent' ? '独立 Agent' : '单 Agent 顺序执行' }} ·
          {{ record.claims.length }} 条主张
        </summary>
        <p v-for="c in record.claims">
          {{ c.text }} {{ c.interpretation }} <small>{{ c.path }} · {{ c.evidenceId.slice(0, 12) }}</small>
        </p>
        <p v-for="gap in record.gaps">待查 · {{ gap }}</p>
      </details>
    </section>
    <section class="ql-box nq-panel">
      <h2>本地 Agent 接力</h2>
      <p>
        在本机用
        <a href="/nautilus-trader/lab-assets/nautilus-lab.zip" download>nautilus-lab Skill</a>
        运行研究任务。把生成的 bundle.json 或团队评议 team.json
        带回这里，浏览器会按原条件重算。自定义策略需先选匹配的源码。
      </p>
      <div class="ql-inline">
        <label class="ql-text file"
          >{{ custom ? '已选源码 · 更换' : '选取策略源码（可选）'
          }}<input type="file" accept=".py" aria-label="研究室策略源码" :disabled="pending" @change="attach"
        /></label>
        <label class="ql-text file"
          >导入并复算证据包<input
            type="file"
            accept=".json"
            aria-label="导入并复算证据包"
            :disabled="pending"
            @change="audit"
        /></label>
      </div>
    </section>
    <ResearchMemory ref="journal" :current-key="key" @resume="resume" />
  </div>
</template>
<style scoped>
.advisor h2 {
  margin: 0 0 6px;
}
.advisor .nq-tabs {
  gap: 4px 18px;
}
.advisor .answer {
  padding: 12px 16px;
  border-radius: 8px;
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-text-1);
  font-size: 15px;
}
.step-list {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 14px 0;
}
.tool {
  display: grid;
  grid-template-columns: 140px minmax(0, 1fr);
  gap: 14px;
  padding: 14px 0;
  border-top: 1px solid var(--vp-c-divider);
}
.tool h3,
.tool p:first-child {
  margin: 0;
}
.tool details,
.advisor details {
  margin-top: 10px;
}
.advisor pre {
  white-space: pre-wrap;
  overflow: auto;
  max-height: 260px;
  overflow-wrap: anywhere;
  font-size: 12px;
  padding: 12px;
  background: var(--vp-c-bg-soft);
  border-radius: 10px;
}
@media (max-width: 650px) {
  .tool {
    grid-template-columns: minmax(0, 1fr);
    gap: 4px;
  }
}
</style>
