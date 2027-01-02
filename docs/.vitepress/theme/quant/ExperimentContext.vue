<script setup lang="ts">
import { computed } from 'vue'
import { money, pct } from './engine'
import { names } from './catalog'
import type { Experiment } from './experiment'
const props = defineProps<{ input: Experiment }>()
const emit = defineEmits<{ go: [panel: string] }>()
const c = computed(() => props.input.context)
const origin = {
  lab: '单策略看板',
  study: '策略体检',
  portfolio: '组合回测',
  example: '内置样例',
  import: '本机导入',
}
const strategy = computed(() =>
  props.input.snapshot.strategy === 'combined'
    ? '组合策略'
    : props.input.snapshot.strategy === 'custom'
      ? '自定义 Python'
      : names[props.input.snapshot.strategy],
)
const back = computed(
  () =>
    props.input.owner ||
    (['lab', 'study', 'portfolio'].includes(props.input.from) ? props.input.from : 'lab'),
)
</script>
<template>
  <section class="ql-box nq-panel experiment-context" aria-label="本次实验上下文">
    <div class="ql-row">
      <h3>当前研究对象 · {{ origin[input.from] }}</h3>
      <button class="ql-secondary" @click="emit('go', back)">返回来源查看</button>
    </div>
    <p>
      {{ input.snapshot.symbol.toUpperCase() }} · {{ strategy }} ·
      {{
        input.snapshot.source === 'private' || input.snapshot.source === 'custom'
          ? '私有或自定义，仅本次内存'
          : '站内公开条件'
      }}
    </p>
    <dl class="context-params">
      <template v-for="(v, k) in input.snapshot.params" :key="k"
        ><dt>{{ k }}</dt>
        <dd>{{ v }}</dd></template
      >
    </dl>
    <p class="ql-text">
      {{
        c?.explanation ||
        '按完整行情与参数快照重新计算。这里展示的是研究对象，历史摘要和上下文说明均不代替复核证据。'
      }}
    </p>
    <template v-if="c?.cursor">
      <h4>图表光标 · 第 {{ c.cursor.index + 1 }} 根 · {{ c.cursor.date }}</h4>
      <p>
        开 {{ money(c.cursor.open) }} · 高 {{ money(c.cursor.high) }} · 低 {{ money(c.cursor.low) }} · 收
        {{ money(c.cursor.close) }}
      </p>
      <p v-if="c.account">
        持仓 {{ c.account.qty }} · 现金 {{ money(c.account.cash) }} · 权益 {{ money(c.account.equity) }} ·
        回撤 {{ pct(c.account.drawdown) }}
      </p>
      <p v-if="c.fill">
        {{ c.fill.signalDate }} 收盘信号：{{ c.fill.reason }} → {{ c.cursor.date }} 开盘{{
          c.fill.side === 'buy' ? '买入' : '卖出'
        }}
        {{ c.fill.qty }} × {{ money(c.fill.price) }}，手续费 {{ money(c.fill.commission) }}。
      </p>
      <p v-else-if="c.rejected">未成交：开盘可用资金不足以买入一个单位。</p>
      <p v-else>光标当日没有成交。</p>
      <p v-if="c.signal">
        本根收盘发出{{ c.signal === 'buy' ? '买入' : '卖出' }}信号，{{
          c.lastBar ? '没有下一根行情，尚未成交。' : '需等下一根开盘才可执行。'
        }}
      </p>
    </template>
    <p v-if="c?.net !== undefined">
      源结果净收益 {{ pct(c.net)
      }}<template v-if="c.benchmark !== undefined"> · 基准 {{ pct(c.benchmark) }}</template
      ><template v-if="c.worst !== undefined"> · 最大回撤 {{ pct(c.worst) }}</template
      ><template v-if="c.fills !== undefined"> · 成交 {{ c.fills }} 笔</template
      >。源结果仅供对照，研究室会重新运行。
    </p>
    <div v-if="c?.positions?.length" class="ql-table">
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
          <tr v-for="(p, i) in c.positions" :key="i">
            <td>{{ p.label }}</td>
            <td>{{ p.qty }}</td>
            <td>{{ money(p.value) }}</td>
            <td>{{ money(p.contribution) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <details v-if="input.job.kind === 'portfolio'">
      <summary>完整组合条件 · {{ input.job.args.legs.length }} 个资产</summary>
      <p v-for="(leg, i) in input.job.args.legs" :key="i">
        资产 {{ i + 1 }}：{{ names[leg.strategy] }} · 权重 {{ leg.weight }}% · {{ leg.bars.length }} 根 ·
        {{ leg.bars[0]?.date }} 至 {{ leg.bars.at(-1)?.date }}
      </p>
    </details>
  </section>
</template>
<style scoped>
.experiment-context h3 {
  margin-top: 0;
}
.experiment-context p {
  overflow-wrap: anywhere;
}
.context-params {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 0.6rem;
  margin: 0.75rem 0;
  font-size: 0.85rem;
}
.context-params dt {
  color: var(--vp-c-text-2);
}
.context-params dd {
  margin: 0 0.8rem 0 0;
  font-family: var(--vp-font-family-mono);
}
</style>
