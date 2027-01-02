<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import NativeReview from './NativeReview.vue'
import { pct, simulate, strategies, type Bar, type Settings } from './engine'
import { usePython, type Grid } from './runtime'
import { download } from './review'
const props = defineProps<{ bars: Bar[]; settings: Settings; code: string; privateData: boolean }>()
const emit = defineEmits<{ apply: [number, number]; ask: [string] }>()
const short = ref('3,5,10'),
  long = ref('15,20,30'),
  split = ref(70)
const grid = shallowRef<Grid>()
const error = ref('')
const revealed = ref(false)
const { busy, scan, stop } = usePython()
const cut = computed(() => Math.floor((props.bars.length * split.value) / 100))
const signature = computed(() =>
  JSON.stringify([
    short.value,
    long.value,
    split.value,
    props.settings.strategy,
    props.settings.fee,
    props.settings.slip,
    props.settings.exposure,
    props.settings.strategy === 'python' ? props.code : '',
  ]),
)
const winner = computed(() => grid.value?.rows[0])
const checkNative = ref(false)
const validationRun = computed(() => {
  const g = grid.value
  if (!g?.validation) return
  const bars = props.bars.slice(g.cut)
  const best = g.rows[0]
  const result = simulate(bars, { ...props.settings, fast: best.fast, slow: best.slow }, g.testSeries)
  return { bars, result }
})
const risk = computed(() => {
  const g = grid.value
  if (!g?.validation) return []
  const flags: string[] = []
  if (g.train30! > g.test30!) flags.push('留出段的 30 日等效收益低于训练段，需核对市场阶段变化。')
  if (g.validation.net < g.benchmark!.net) flags.push('验证段落后于同成本买入持有。')
  if (g.validation.trades < 5) flags.push('验证段不足 5 笔成交，个别交易对结果影响较大。')
  if (g.validation.withoutCost > 0 && g.validation.net <= 0)
    flags.push('验证段计入成本后由盈转为持平或亏损。')
  if (g.rows[0].net - g.median > 0.1)
    flags.push('最佳组合比训练中位数高出 10 个百分点以上，检查相邻窗口是否稳定。')
  return flags.length ? flags : ['本轮未触发上述风险提示。单次切分不足以排除过拟合。']
})
let generation = 0
watch([signature, () => props.bars], () => {
  generation++
  checkNative.value = false
  stop()
  grid.value = undefined
  error.value = ''
})
function windows(text: string) {
  const nums = text
    .trim()
    .split(/[,，\s]+/)
    .map(Number)
  if (nums.length > 6 || !nums.every((n) => Number.isInteger(n) && n > 0))
    throw Error('每列填写 1 至 6 个正整数。')
  return nums
}
async function run(reveal = false) {
  const seq = ++generation
  error.value = ''
  if (
    ![props.settings.fee, props.settings.slip].every((n) => Number.isInteger(n) && n >= 0 && n <= 100) ||
    !Number.isInteger(props.settings.exposure) ||
    props.settings.exposure < 1 ||
    props.settings.exposure > 100
  ) {
    error.value = '请检查手续费、滑点和仓位。'
    return
  }
  if (!reveal) grid.value = undefined
  try {
    const settings = { ...props.settings }
    const g = await scan(
      {
        bars: props.bars,
        settings,
        code: settings.strategy === 'python' ? props.code : '',
        short: windows(short.value),
        long: windows(long.value),
        split: split.value,
      },
      reveal,
    )
    if (seq !== generation) return
    if (reveal && JSON.stringify(g.rows) !== JSON.stringify(grid.value?.rows))
      throw Error('训练结果已变化，请重新扫描。')
    checkNative.value = false
    grid.value = g
    if (reveal) revealed.value = true
  } catch (e) {
    if (seq === generation) error.value = (e as Error).message
  }
}
function ask() {
  const g = grid.value!,
    a = g.rows[0],
    v = g.validation!
  emit(
    'ask',
    props.privateData
      ? '如何用时间切分检查过拟合？只用公开教材举例。'
      : '根据这次教学实验，指出证据最弱的一环，给一个不反复使用验证集的复核方法。' +
          strategies[props.settings.strategy] +
          '，按时间前 ' +
          split.value +
          '% 选参，' +
          g.rows.length +
          ' 组，冠军 ' +
          a.fast +
          '/' +
          a.slow +
          '，训练净收益 ' +
          pct(a.net) +
          '，训练中位数 ' +
          pct(g.median) +
          '，训练和验证的 30 日等效收益分别为 ' +
          pct(g.train30!) +
          '、' +
          pct(g.test30!) +
          '。验证段从空仓预热，净收益 ' +
          pct(v.net) +
          '，最大回撤 ' +
          pct(v.worst) +
          '，成交 ' +
          v.trades +
          ' 笔，买入持有 ' +
          pct(g.benchmark!.net) +
          '。',
  )
}
function save() {
  const rows = grid.value!.rows.map((r) =>
    [r.fast, r.slow, r.net, r.worst, r.trades, r.fees, r.equity].join(','),
  )
  download('train.csv', ['fast,slow,train_return,drawdown,trades,fees,final_equity', ...rows].join('\n'))
}
</script>
<template>
  <section class="ql-box ql-research ql-scan">
    <h2>参数扫描 · 先选参，再验证</h2>
    <p>
      按当前设置扫描 {{ strategies[settings.strategy] }}，沿用单边手续费 {{ settings.fee }} bp、滑点
      {{ settings.slip }} bp 和 {{ settings.exposure }}% 仓位。两段均从 100,000 和空仓开始，分别预热。
    </p>
    <div class="ql-inputs">
      <label>短窗候选<input aria-label="短窗候选" v-model="short" maxlength="36" /></label>
      <label>长窗候选<input aria-label="长窗候选" v-model="long" maxlength="36" /></label>
      <label
        >训练占比<select aria-label="训练占比" v-model.number="split">
          <option v-for="n in [60, 70, 80]" :key="n" :value="n">{{ n }}%</option>
        </select></label
      >
    </div>
    <div class="ql-split">
      <span :style="{ width: split + '%' }">训练 {{ cut }} 日</span
      ><span>验证 {{ bars.length - cut }} 日</span>
    </div>
    <p>
      训练截至 {{ bars[cut - 1]?.date }}，验证始于 {{ bars[cut]?.date }}。每列至多 6
      个值，跳过重复、倒序或不满足两段预热的组合。用训练期末权益排序，持平时优先回撤小、窗口短的组合。
    </p>
    <p v-if="settings.strategy === 'hold'">
      买入持有没有窗口参数，请先选择双均线、通道突破或 Python 自定义。
    </p>
    <div class="ql-inline">
      <button v-if="busy" class="ql-secondary" @click="stop">停止扫描</button>
      <button v-else class="ql-primary" :disabled="settings.strategy === 'hold'" @click="run()">
        扫描训练段
      </button>
      <button v-if="grid" class="ql-text" @click="save">导出训练排名</button>
      <span v-if="busy" role="status">正在本机运行 Python…</span>
    </div>
    <p v-if="error" class="ql-warn" role="alert">{{ error }}</p>
    <p v-if="revealed">本次会话已看过验证结果。再次选参属于探索，请另用未观察的数据复核。</p>
    <template v-if="grid && winner">
      <h3>训练排名 · {{ grid.rows.length }} 组</h3>
      <div class="ql-table">
        <table>
          <thead>
            <tr>
              <th>短 / 长</th>
              <th>净收益率</th>
              <th>最大回撤</th>
              <th>成交</th>
              <th>相对零收益</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in grid.rows" :key="i" :class="{ picked: !i }">
              <td>{{ r.fast }} / {{ r.slow }}</td>
              <td>{{ pct(r.net) }}</td>
              <td>{{ pct(r.worst) }}</td>
              <td>{{ r.trades }}</td>
              <td>
                <div class="ql-bar">
                  <i
                    :class="{ loss: r.net < 0 }"
                    :style="{
                      width:
                        (Math.abs(r.net) / Math.max(0.00001, ...grid.rows.map((x) => Math.abs(x.net)))) * 50 +
                        '%',
                    }"
                  ></i>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        训练中位数 {{ pct(grid.median) }}。第一名 {{ winner.fast }} / {{ winner.slow }}，领先中位数
        {{ ((winner.net - grid.median) * 100).toFixed(2) }} 个百分点。
      </p>
      <button v-if="!grid.validation" class="ql-secondary" :disabled="busy" @click="run(true)">
        锁定第一名，验证留出段
      </button>
      <div v-else class="ql-detail ql-validation">
        <b>样本外验证 · {{ winner.fast }} / {{ winner.slow }}</b>
        <p>
          净收益率 {{ pct(grid.validation.net) }} · 最大回撤 {{ pct(grid.validation.worst) }} · 成交
          {{ grid.validation.trades }} 笔 · 同期买入持有 {{ pct(grid.benchmark!.net) }}
        </p>
        <p>
          30 日等效收益从训练段 {{ pct(grid.train30!) }} 到验证段 {{ pct(grid.test30!) }}。按 (期末权益 ÷
          期初权益) 的 30 / 日线根数次方减 1 计算，停市日不计。
        </p>
        <b>过拟合检查</b>
        <p v-for="flag in risk" :key="flag">{{ flag }}</p>
        <p>以上为经验提示，不能据此判定过拟合。</p>
        <div class="ql-inline">
          <button class="ql-secondary" @click="emit('apply', winner.fast, winner.slow)">
            按此参数回测全段
          </button>
          <button class="ql-text" @click="checkNative = !checkNative">
            {{ checkNative ? '收起验证段核对' : '核对验证段原生报告' }}
          </button>
          <button class="ql-text" @click="ask">
            {{ privateData ? '问 AI 验证方法' : '请 AI 诊断过拟合' }} ↗
          </button>
        </div>
      </div>
      <NativeReview
        v-if="checkNative && validationRun"
        :bars="validationRun.bars"
        :result="validationRun.result"
        :private-data="privateData"
        validation
      />
    </template>
  </section>
</template>
