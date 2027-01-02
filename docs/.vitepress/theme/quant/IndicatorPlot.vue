<script setup lang="ts">
import { computed } from 'vue'
import type { Series } from './engine'
const props = defineProps<{ values: Series; cursor: number }>()
const emit = defineEmits<{ move: [number] }>()
const x = (i: number) => (1000 * (i + 0.5)) / props.values.length
const plot = computed(() => {
  const data = props.values.map((v) => v[1])
  const nums = data.filter((v): v is number => v !== null)
  const lo = Math.min(...nums, 0),
    hi = Math.max(...nums, 0)
  const y = (n: number) => 5 + (68 * (hi - n)) / (hi - lo || 1)
  const d = data
    .map((n, i) =>
      n === null ? '' : (data[i - 1] == null ? 'M' : 'L') + x(i).toFixed(2) + ' ' + y(n).toFixed(2),
    )
    .join('')
  return { d, zero: y(0) }
})
function pick(e: PointerEvent) {
  const box = (e.currentTarget as SVGElement).getBoundingClientRect()
  emit(
    'move',
    Math.min(
      props.values.length - 1,
      Math.max(0, Math.floor(((e.clientX - box.left) * props.values.length) / box.width)),
    ),
  )
}
</script>
<template>
  <svg
    viewBox="0 0 1000 78"
    preserveAspectRatio="none"
    aria-label="自定义指标曲线，虚线为零"
    role="img"
    @pointerdown="pick"
  >
    <line
      x1="0"
      x2="1000"
      :y1="plot.zero"
      :y2="plot.zero"
      stroke="var(--vp-c-text-3)"
      stroke-dasharray="4 4"
    />
    <path
      :d="plot.d"
      fill="none"
      stroke="var(--violet)"
      vector-effect="non-scaling-stroke"
      stroke-width="1.7"
    />
    <line
      :x1="x(cursor)"
      :x2="x(cursor)"
      y1="0"
      y2="78"
      stroke="var(--vp-c-text-1)"
      vector-effect="non-scaling-stroke"
    />
  </svg>
</template>
