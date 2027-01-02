<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { pct, money, capital, simulate } from './engine'
import { names } from './catalog'
import type { StudyReport } from './models'
import HeatGrid from './HeatGrid.vue'
import SeriesChart from './SeriesChart.vue'
const props = defineProps<{ report: StudyReport; privateData: boolean }>()
const emit = defineEmits<{ ask: [string] }>()
const r = computed(() => props.report),
  m = computed(() => r.value.metrics),
  w = computed(() => r.value.walk)
const dates = computed(() => r.value.job.bars.map((b) => b.date))
const flags = computed(() => r.value.checks.filter((x) => x.flag))
const tab = ref('体检清单'),
  fold = ref(0),
  cost = ref<'fee' | 'slip'>('fee')
const round = computed(() => w.value.rounds[fold.value])
const strategy = computed(() => r.value.job.settings.strategy)
const levels = computed(() => r.value.stress[cost.value])
const benchmarkFills = computed(() =>
  w.value.rounds.map((f) => {
    const bars = r.value.job.bars.filter((b) => b.date >= f.first && b.date <= f.last)
    return simulate(bars, { ...r.value.job.settings, strategy: 'hold' }).orders.length
  }),
)
const phase = { up: '上涨月', flat: '震荡月', down: '下跌月' }
const ratio = (v: number | null) => (v === null ? '—' : v.toFixed(3))
const percent = (v: number | null) => (v === null ? '—' : pct(v))
const cards = computed(() => [
  ['净收益率', pct(m.value.net)],
  ['最大回撤', pct(m.value.worst)],
  ['年化收益', percent(m.value.annual)],
  ['年化波动', percent(m.value.volatility)],
  ['夏普比率', ratio(m.value.sharpe)],
  ['索提诺比率', ratio(m.value.sortino)],
  ['卡玛比率', ratio(m.value.calmar)],
  ['盈利因子', ratio(m.value.profitFactor)],
  ['平仓胜率', percent(m.value.winRate)],
  ['最长水下', m.value.longest + ' 根'],
  ['当前水下', m.value.underwater + ' 根'],
  ['未平仓浮盈亏', money(m.value.unrealized)],
])
const bins = computed(() => {
  const v = m.value.closed.map((x) => x.pnl)
  const unit = Math.max(1, Math.ceil(Math.max(...v.map(Math.abs)) / 4))
  return Array.from({ length: 8 }, (_, i) => {
    const a = (i - 4) * unit,
      b = a + unit
    return { a, b, n: v.filter((x) => x >= a && (i === 7 ? x <= b : x < b)).length }
  })
})
watch(r, () => {
  fold.value = 0
  tab.value = '体检清单'
})
function ask() {
  const { fee, slip } = r.value.job.settings
  const compare = r.value.stress.fee.find((x) => x.bp === (fee === 20 ? 5 : 20))!
  emit(
    'ask',
    props.privateData
      ? '只用教材举例。怎样根据手续费压力和滚动验证，判断一份本地研究报告的证据是否足够？'
      : '只比较两档手续费，其他条件全部不变，滑点固定 ' +
          slip +
          ' bp。单边费用从 ' +
          fee +
          ' 改至 ' +
          compare.bp +
          ' bp 时，净收益变为 ' +
          pct(compare.net) +
          '。请计算相对原档的收益差（百分点），再说明一个局限。原档全样本固定参数收益 ' +
          pct(m.value.net) +
          '，最大回撤 ' +
          pct(m.value.worst) +
          '，滚动验证 ' +
          w.value.wins +
          '/' +
          w.value.rounds.length +
          ' 轮跑赢同期买入持有。',
  )
}
</script>
<template>
  <section class="ql-box nq-panel nq-report">
    <div class="ql-row">
      <h2>
        {{ r.job.label.toUpperCase() }} · {{ strategy === 'python' ? '自定义' : names[strategy] }}
        {{ strategy === 'hold' ? '' : r.job.settings.fast + ' / ' + r.job.settings.slow }}
      </h2>
      <button class="ql-text" @click="ask">{{ privateData ? '问 AI 体检方法' : '请 AI 复核体检' }} ↗</button>
    </div>
    <p>
      {{ dates[0] }} 至 {{ dates.at(-1) }} · {{ dates.length }} 根 · 费 {{ r.job.settings.fee }} bp · 滑点
      {{ r.job.settings.slip }} bp · 仓位 {{ r.job.settings.exposure }}% · {{ m.fills }} 笔成交
    </p>
    <div class="nq-cards">
      <div v-for="[label, value] in cards" :key="label">
        <small>{{ label }}</small
        ><b>{{ value }}</b>
      </div>
    </div>
    <details>
      <summary>指标口径与限制</summary>
      <p>
        全段固定参数，初始资金 100,000。按每年
        {{
          r.job.periods
        }}
        根日线，几何年化收益，日简单收益样本标准差年化。无风险利率和最低目标为零。夏普按日均收益除以样本标准差，索提诺以负收益平方在全期的均值开方为分母，两者再乘年化根数平方根。卡玛为年化收益除以最大回撤绝对值。盈利因子为已平仓正利润之和除以已平仓损失绝对值之和。水下期统计连续低于前峰的收盘数。分母为零或年化样本少于
        30 根时显示 —。私人文件仅在本机复算。
      </p>
    </details>
    <nav class="nq-tabs">
      <button
        v-for="t in ['体检清单', '收益分布', '滚动验证', '压力测试']"
        :key="t"
        :aria-pressed="t === tab"
        @click="tab = t"
      >
        {{ t }}
      </button>
    </nav>
    <template v-if="tab === '体检清单'">
      <h3>需复核 {{ flags.length }} 项 · 共 {{ r.checks.length }} 项</h3>
      <p>按教学阈值逐项检查。未触发提示也不能排除过拟合或数据偏差。</p>
      <div v-for="item in r.checks" :key="item.label" class="nq-check">
        <b :class="item.flag ? 'ql-warn' : ''">{{ item.flag ? '△' : '✓' }} {{ item.label }}</b
        ><span>{{ item.detail }}</span>
      </div>
      <p>单策略按整数单位成交。费用提示从当前档开始检查，如果当前档已落后，不能由此推断低费时曾有优势。</p>
      <SeriesChart title="累计收益" :values="m.equity.map((v) => v / capital - 1)" :labels="dates" />
      <SeriesChart title="水下曲线" :values="m.drawdown" :labels="dates" />
      <p>曲线回到零才收复前峰。前缀复算只检查一次截断，无法排除输入数据含有未来信息。</p>
    </template>
    <template v-if="tab === '收益分布'">
      <SeriesChart
        title="月收益 · 含首尾不足月"
        :values="Object.values(m.months)"
        :labels="Object.keys(m.months)"
        columns
      />
      <div class="nq-months">
        <div v-for="(v, date) in m.months" :key="date" :class="v >= 0 ? 'rise' : 'fall'">
          <small>{{ date }}</small
          >{{ pct(v) }}
        </div>
      </div>
      <SeriesChart title="滚动 30 根收益" :values="m.rolling" :labels="dates.slice(29)" />
      <h3>不同市场阶段 · 月均收益</h3>
      <div class="nq-cards">
        <div v-for="s in r.regimes" :key="s.key">
          <small>{{ phase[s.key] }} · {{ s.count }} 月</small><b>{{ percent(s.net) }}</b>
        </div>
      </div>
      <p>
        按标的当月收盘涨跌幅分组，高于 5% 为上涨月，低于 −5%
        为下跌月，其余为震荡月。第一段从首日收盘起算。分组仅用于事后分析。
      </p>
      <h3>每轮净盈亏 · 已平仓 {{ m.closed.length }} 轮</h3>
      <template v-if="m.closed.length">
        <div class="nq-hist" v-for="(b, i) in bins" :key="b.a">
          <small>[{{ money(b.a) }}, {{ money(b.b) }}{{ i === 7 ? ']' : ')' }}</small
          ><span
            ><i
              :style="{
                width: (b.n / Math.max(...bins.map((v) => v.n))) * 100 + '%',
                background: b.a < 0 ? 'var(--fall)' : 'var(--rise)',
              }"
            ></i></span
          >{{ b.n }}
        </div>
        <details>
          <summary>逐轮盈亏 · 已扣双边费用</summary>
          <div class="ql-table">
            <table>
              <thead>
                <tr>
                  <th>买入日</th>
                  <th>卖出日</th>
                  <th>净盈亏</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="x in m.closed" :key="x.start">
                  <td>{{ x.start }}</td>
                  <td>{{ x.end }}</td>
                  <td>{{ money(x.pnl) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </details>
      </template>
      <p v-else>尚未完成一轮买入与卖出。</p>
    </template>
    <template v-if="tab === '滚动验证'">
      <h3>
        分段平均 {{ pct(w.mean) }} · 基准 {{ pct(w.benchmark) }} · {{ w.wins }} / {{ w.rounds.length }} 轮胜出
      </h3>
      <p>
        固定长度训练窗逐轮前移，只使用验证日前的行情。各验证段互不重叠，均独立空仓预热。算术平均仅比较各段表现，不是可投资组合的累计收益。
      </p>
      <div class="ql-table">
        <table>
          <thead>
            <tr>
              <th>轮次</th>
              <th>训练截止</th>
              <th>窗口</th>
              <th>验证段</th>
              <th>净收益</th>
              <th>基准</th>
              <th>回撤</th>
              <th>成交</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(x, i) in w.rounds" :key="x.first" :class="{ picked: i === fold }" @click="fold = i">
              <td>
                <button class="ql-text" @click="fold = i">第 {{ i + 1 }} 轮</button>
              </td>
              <td>{{ x.train.end }}</td>
              <td>{{ strategy === 'hold' ? '—' : x.train.rows[0].fast + '/' + x.train.rows[0].slow }}</td>
              <td>{{ x.first }} 至 {{ x.last }}</td>
              <td>{{ x.fills ? pct(x.net) : '未成交' }}</td>
              <td>{{ benchmarkFills[i] ? pct(x.benchmark) : '未成交' }}</td>
              <td>{{ pct(x.worst) }}</td>
              <td>{{ x.fills }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="benchmarkFills.includes(0) || w.rounds.some((x) => !x.fills)" class="ql-warn">
        未成交的账户持有现金，分段收益按 0%
        计算。可能没有入场信号，或预算不足以买入一整单位。未成交不代表市场价格不变。
      </p>
      <h3>第 {{ fold + 1 }} 轮 · 训练收益热力图</h3>
      <p>{{ round.train.start }} 至 {{ round.train.end }}。点上方轮次切换。逐轮看参数高点是否孤立。</p>
      <HeatGrid v-if="strategy !== 'hold'" :train="round.train" />
      <p v-else>买入持有无窗口参数。</p>
    </template>
    <template v-if="tab === '压力测试'">
      <div class="ql-inline">
        <button :aria-pressed="cost === 'fee'" @click="cost = 'fee'">只改手续费</button
        ><button :aria-pressed="cost === 'slip'" @click="cost = 'slip'">只改滑点</button>
      </div>
      <SeriesChart
        title="固定参数与买入持有"
        :values="levels.map((x) => x.net)"
        :base="levels.map((x) => x.benchmark)"
        :labels="levels.map((x) => x.bp + ' bp')"
      />
      <p>按测试档位等距展示。虚线为同一成本下的买入持有。成交数量可能随成本变化。</p>
      <div class="ql-table">
        <table>
          <thead>
            <tr>
              <th>单边 bp</th>
              <th>净收益</th>
              <th>基准</th>
              <th>超额（百分点）</th>
              <th>回撤</th>
              <th>成交</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="x in levels" :key="x.bp" :class="{ picked: x.bp === r.job.settings[cost] }">
              <td>{{ x.bp }}</td>
              <td>{{ pct(x.net) }}</td>
              <td>{{ pct(x.benchmark) }}</td>
              <td>{{ (x.excess * 100).toFixed(2) }}</td>
              <td>{{ pct(x.worst) }}</td>
              <td>{{ x.fills }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <h3>模拟价格跳空</h3>
      <p v-if="r.stress.gap">
        首次买入的下一根日线（{{ r.stress.gap.date }}）起，将全部开高低收下移 20%，重算信号。净收益
        {{ pct(r.stress.gap.net) }}，最大回撤 {{ pct(r.stress.gap.worst) }}，基准
        {{ pct(r.stress.gap.benchmark) }}。此为合成冲击。
      </p>
      <p v-else>没有可用于模拟跳空的买入后行情。</p>
    </template>
  </section>
</template>
