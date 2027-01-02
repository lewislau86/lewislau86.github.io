<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { pct } from './engine'
const props = defineProps<{
  title: string
  labels: string[]
  values: (number | null)[]
  base?: number[]
  columns?: boolean
}>()
const selected = ref(-1)
watch(
  () => props.values,
  () => (selected.value = -1),
)
const mark = computed(() =>
  selected.value < 0 ? props.values.length - 1 : Math.min(props.values.length - 1, selected.value),
)
const step = computed(() => 552 / Math.max(1, props.values.length))
const x = (i: number) => 8 + (i + 0.5) * step.value
const limits = computed(() => {
  const vals = [...props.values, ...(props.base || []), 0].filter((n): n is number => n != null)
  return [Math.min(...vals), Math.max(...vals)]
})
function y(v: number) {
  const [lo, hi] = limits.value
  return 14 + ((hi - v) * 136) / (hi - lo || 1)
}
function line(values: (number | null)[]) {
  return values
    .map((v, i) =>
      v == null ? '' : (values[i - 1] == null ? 'M' : 'L') + x(i).toFixed(2) + ' ' + y(v).toFixed(2),
    )
    .join('')
}
function move(e: PointerEvent) {
  const b = (e.currentTarget as SVGElement).getBoundingClientRect()
  selected.value = Math.min(
    props.values.length - 1,
    Math.max(0, Math.floor((((e.clientX - b.left) * 640) / b.width - 8) / step.value)),
  )
}
</script>
<template>
  <figure class="nq-chart" v-if="values.length">
    <figcaption>
      <b>{{ title }}</b
      ><span
        >{{ labels[mark] }}　<strong>{{ values[mark] == null ? '—' : pct(values[mark]!) }}</strong
        ><em v-if="base">　基准 {{ pct(base[mark]) }}</em></span
      >
    </figcaption>
    <svg viewBox="0 0 640 162" role="img" :aria-label="title" @pointermove="move" @pointerdown="move">
      <g
        v-for="(v, i) in limits[1] === limits[0] ? [0] : [limits[0], (limits[0] + limits[1]) / 2, limits[1]]"
        :key="i"
      >
        <line x1="8" x2="560" :y1="y(v)" :y2="y(v)" stroke="var(--vp-c-divider)" stroke-dasharray="4 3" />
        <text x="634" :y="y(v) + 5" text-anchor="end" fill="var(--vp-c-text-2)" font-size="14">
          {{ (v * 100).toFixed(1) }}%
        </text>
      </g>
      <line x1="8" x2="560" :y1="y(0)" :y2="y(0)" stroke="var(--vp-c-text-3)" />
      <template v-if="columns">
        <rect
          v-for="(v, i) in values"
          :key="i"
          :x="x(i) - step * 0.33"
          :y="Math.min(y(v ?? 0), y(0))"
          :width="step * 0.66"
          :height="Math.abs(y(v ?? 0) - y(0))"
          :fill="(v ?? 0) >= 0 ? 'var(--rise)' : 'var(--fall)'"
          rx="2"
        />
      </template>
      <path
        v-else
        :d="line(values)"
        stroke="var(--curve)"
        stroke-width="2"
        vector-effect="non-scaling-stroke"
        fill="none"
      />
      <path
        v-if="base"
        :d="line(base)"
        stroke="var(--ref-line)"
        fill="none"
        stroke-width="1.8"
        stroke-dasharray="5 3"
        vector-effect="non-scaling-stroke"
      />
      <line :x1="x(mark)" :x2="x(mark)" y1="10" y2="152" stroke="var(--vp-c-text-2)" stroke-dasharray="3 3" />
      <circle v-if="values[mark] != null" :cx="x(mark)" :cy="y(values[mark]!)" r="4" fill="var(--curve)" />
    </svg>
    <div>
      <small>{{ labels[0] }}</small
      ><input
        :aria-label="title + '读数'"
        type="range"
        :value="mark"
        @input="selected = Number(($event.target as HTMLInputElement).value)"
        min="0"
        :max="values.length - 1"
      /><small>{{ labels.at(-1) }}</small>
    </div>
  </figure>
</template>
