<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { money, pct, type Result, type Bar } from './engine'
const props = defineProps<{
  bars: Bar[]
  result: Result
  reference: Result
  cursor: number
  view: 'equity' | 'price' | 'drawdown'
}>()
const emit = defineEmits<{ move: [index: number] }>()
const host = ref<HTMLElement>()
const width = ref(800)
let observer: ResizeObserver
onMounted(() => {
  observer = new ResizeObserver(([e]) => {
    width.value = Math.max(240, Math.round(e.contentRect.width))
  })
  observer.observe(host.value!)
})
onBeforeUnmount(() => observer?.disconnect())
const right = computed(() => width.value - (props.view === 'equity' ? 78 : 60))
const step = computed(() => (right.value - 8) / props.bars.length)
function x(i: number) {
  return 8 + (i + 0.5) * step.value
}
const series = computed(() => {
  const p = props.result.points,
    b = props.reference.points
  if (props.view === 'price')
    return [props.bars.map((b) => b.close), p.map((t) => t.upper), p.map((t) => t.lower)]
  const view = props.view
  return [p.map((t) => t[view]), b.map((t) => t[view])]
})
const range = computed(() => {
  const values = series.value.flat().filter((v): v is number => v !== undefined)
  if (props.view === 'price') for (const b of props.bars) values.push(b.low, b.high)
  if (props.view === 'drawdown') values.push(0)
  const low = Math.min(...values),
    high = Math.max(...values)
  const span = high - low || Math.abs(high) * 0.02 || 0.01
  return props.view === 'drawdown'
    ? { top: 0, bottom: Math.min(-0.001, low * 1.08) }
    : { top: high + span * 0.1, bottom: low - span * 0.1 }
})
const y = (v: number) => 18 + (212 * (range.value.top - v)) / (range.value.top - range.value.bottom)
const ticks = computed(() =>
  Array.from({ length: 5 }, (_, i) => range.value.top - ((range.value.top - range.value.bottom) * i) / 4),
)
const dates = computed(() => {
  const n = Math.min(props.bars.length, width.value < 470 ? 2 : width.value < 750 ? 4 : 6)
  return Array.from({ length: n }, (_, i) => Math.round((i * (props.bars.length - 1)) / (n - 1)))
})
const line = (list: (number | undefined)[]) =>
  list
    .map((v, i) =>
      v === undefined
        ? ''
        : (i && list[i - 1] !== undefined ? 'L' : 'M') + x(i).toFixed(2) + ' ' + y(v).toFixed(2),
    )
    .join('')
const paths = computed(() => series.value.map(line))
const candles = computed(() => props.view === 'price' && step.value >= 2.3)
function pick(e: PointerEvent) {
  const left = host.value!.getBoundingClientRect().left
  emit('move', Math.max(0, Math.min(props.bars.length - 1, Math.floor((e.clientX - left - 8) / step.value))))
}
const label = (v: number) =>
  props.view === 'drawdown'
    ? pct(v)
    : props.view === 'equity'
      ? Math.round(v / 100).toLocaleString('en-US')
      : money(v)
</script>
<template>
  <div ref="host" class="plot">
    <svg
      :viewBox="'0 0 ' + width + ' 268'"
      role="img"
      :aria-label="
        view === 'price' ? '行情与成交点' : view === 'equity' ? '逐日收盘权益对比' : '相对历史权益峰值的回撤'
      "
      @pointerdown="pick"
      @pointermove="
        (e) => {
          if (e.pointerType === 'mouse' || e.buttons) pick(e)
        }
      "
    >
      <g v-for="(v, i) in ticks" :key="i">
        <line x1="8" :y1="y(v)" :x2="right" :y2="y(v)" stroke="var(--vp-c-divider)" stroke-dasharray="3 4" />
        <text :x="width - 2" :y="y(v) + 4" text-anchor="end">{{ label(v) }}</text>
      </g>
      <text
        v-for="(i, j) in dates"
        :key="i"
        :x="x(i)"
        y="254"
        :text-anchor="!j ? 'start' : j === dates.length - 1 ? 'end' : 'middle'"
      >
        {{ bars[i].date.slice(2) }}
      </text>
      <g v-if="candles">
        <g v-for="(bar, i) in bars" :key="i" :stroke="bar.close >= bar.open ? 'var(--rise)' : 'var(--fall)'">
          <line :x1="x(i)" :x2="x(i)" :y1="y(bar.high)" :y2="y(bar.low)" />
          <line
            :x1="x(i)"
            :x2="x(i)"
            :y1="y(Math.max(bar.open, bar.close))"
            :y2="y(Math.min(bar.open, bar.close)) + 0.75"
            :stroke-width="Math.min(16, step * 0.7)"
          />
        </g>
      </g>
      <path
        v-for="(d, i) in paths"
        :key="i"
        v-show="i || !candles"
        :d="d"
        fill="none"
        stroke-linejoin="round"
        :stroke="!i ? 'var(--curve)' : i === 1 ? 'var(--ref-line)' : 'var(--violet)'"
        :stroke-width="i || view === 'price' ? 1.5 : 2.35"
        :stroke-dasharray="i && view !== 'price' ? '5 4' : undefined"
      />
      <g v-if="view !== 'drawdown'">
        <path
          v-for="order in result.orders"
          :key="order.index"
          d="M0 -5 L5 4 L-5 4 Z"
          :transform="
            'translate(' +
            x(order.index) +
            ',' +
            (y(series[0][order.index]!) + (order.side === 'buy' ? 10 : -10)) +
            ') rotate(' +
            (order.side === 'buy' ? 0 : 180) +
            ')'
          "
          :fill="order.side === 'buy' ? 'var(--rise)' : 'var(--fall)'"
          stroke="var(--vp-c-bg)"
          stroke-width=".8"
        />
      </g>
      <line
        :x1="x(cursor)"
        :x2="x(cursor)"
        y1="12"
        y2="233"
        stroke="var(--vp-c-text-2)"
        stroke-dasharray="3 3"
      />
      <circle
        :cx="x(cursor)"
        :cy="y(series[0][cursor]!)"
        r="4.5"
        fill="var(--curve)"
        stroke="var(--vp-c-bg)"
        stroke-width="2"
      />
    </svg>
  </div>
</template>
<style scoped>
.plot {
  width: 100%;
  height: 268px;
  min-width: 0;
}
.plot svg {
  display: block;
  width: 100%;
  height: 268px;
  touch-action: pan-y;
  cursor: crosshair;
  overflow: visible;
}
.plot text {
  font: 11px var(--vp-font-family-mono);
  fill: var(--vp-c-text-2);
}
</style>
