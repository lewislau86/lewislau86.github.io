<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import { usePlayer } from './usePlayer'
import PlayerControls from './PlayerControls.vue'
import MathFrameTutor from './MathFrameTutor.vue'

type Point = [number, number]
type Line = { points: Point[]; color: string; width?: number; arrow?: boolean }
type Frame = {
  lines?: Line[]
  dots?: { point: Point; color: string; r?: number }[]
  labels?: { point: Point; text: string; small?: boolean }[]
  metrics: [string, string][]
  caption: string
}
type Dataset = {
  title: string
  figure: string
  background?: Line[]
  controls: { label: string; values: number[]; initial: number }[]
  scenarios: { params: number[]; frames: Frame[]; background?: Line[] }[]
}
const props = defineProps<{ lesson: string; figure: string }>()
const datasets = import.meta.glob('../../../../scripts/data/math-lens-*.json')
const data = ref<Dataset>()
const selected = ref<number[]>([])
const failed = ref(false)
const scenario = computed(() =>
  data.value?.scenarios.find((s) =>
    s.params.every((v, i) => v === selected.value[i]),
  ),
)
const frames = computed(() => scenario.value?.frames ?? [])
const p = reactive(
  usePlayer(() => Math.max(1, frames.value.length), { start: 'last' }),
)
const frame = computed(() => frames.value[p.frame])
const lines = computed(() => [
  ...(data.value?.background ?? []),
  ...(scenario.value?.background ?? []),
  ...(frame.value?.lines ?? []),
])
let generation = 0
async function load() {
  const current = ++generation
  p.stop()
  data.value = undefined
  failed.value = false
  try {
    const module = (await datasets[
      `../../../../scripts/data/math-lens-${props.lesson}.json`
    ]()) as { default: Dataset }
    if (current !== generation) return
    data.value = module.default
    selected.value = data.value.controls.map((c) => c.initial)
    p.seek(frames.value.length - 1)
  } catch {
    if (current === generation) failed.value = true
  }
}
onMounted(load)
watch(() => props.lesson, load)
function select(index: number, event: Event) {
  if (!data.value) return
  p.stop()
  selected.value[index] =
    data.value.controls[index].values[+(event.target as HTMLInputElement).value]
  p.seek(Math.min(p.frame, frames.value.length - 1))
}
const points = (list: Point[]) => list.map((p) => p.join(',')).join(' ')
// Only the arrowhead's screen geometry is computed here; all mathematical results come from the lesson JSON.
function arrow(list: Point[]) {
  if (list.length < 2) return ''
  const [a, b] = list.slice(-2)
  const dx = b[0] - a[0],
    dy = b[1] - a[1],
    length = Math.hypot(dx, dy)
  if (length === 0) return ''
  const u = dx / length,
    v = dy / length
  return points([
    [b[0] - 10 * u + 5 * v, b[1] - 10 * v - 5 * u],
    b,
    [b[0] - 10 * u - 5 * v, b[1] - 10 * v + 5 * u],
  ])
}
</script>

<template>
  <figure
    class="anim-card math-lens reader-ignore"
    :aria-label="data?.title ?? '数学交互图'"
  >
    <template v-if="data && frame">
      <strong>{{ data.title }}</strong>
      <div class="lens-controls">
        <label v-for="(control, i) in data.controls" :key="control.label">
          <span
            >{{ control.label }}
            <output>{{ Number(selected[i].toFixed(4)) }}</output></span
          >
          <input
            type="range"
            min="0"
            :max="control.values.length - 1"
            step="1"
            :aria-label="control.label"
            :value="control.values.indexOf(selected[i])"
            @input="select(i, $event)"
          />
        </label>
      </div>
      <svg viewBox="0 0 600 360" role="img" :aria-label="frame.caption">
        <template v-for="(line, i) in lines" :key="'l' + i">
          <polyline
            :points="points(line.points)"
            :class="line.color"
            fill="none"
            :stroke-width="line.width ?? 2"
            stroke-linejoin="round"
            stroke-linecap="round"
          />
          <polyline
            v-if="line.arrow"
            :points="arrow(line.points)"
            :class="line.color"
            fill="none"
            stroke-width="3"
          />
        </template>
        <circle
          v-for="(dot, i) in frame.dots"
          :key="'d' + i"
          :cx="dot.point[0]"
          :cy="dot.point[1]"
          :r="dot.r ?? 6"
          :class="[dot.color, 'dot']"
        />
        <text
          v-for="(label, i) in frame.labels"
          :key="'t' + i"
          :x="label.point[0]"
          :y="label.point[1]"
          :font-size="label.small ? 15 : 19"
          text-anchor="middle"
          dominant-baseline="central"
        >
          {{ label.text }}
        </text>
      </svg>
      <dl class="lens-metrics">
        <div v-for="[name, value] in frame.metrics" :key="name">
          <dt>{{ name }}</dt>
          <dd>{{ value }}</dd>
        </div>
      </dl>
      <p class="anim-caption" aria-live="polite">{{ frame.caption }}</p>
      <PlayerControls v-if="frames.length > 1" :p="p" />
      <MathFrameTutor
        :lesson="lesson"
        :title="data.title"
        :context="
          data.controls.map((c, i) => c.label + '=' + selected[i]).join('，') +
          '。' +
          frame.metrics.map(([k, v]) => k + '=' + v).join('，') +
          '。' +
          frame.caption
        "
        @open="p.stop()"
      />
    </template>
    <p v-else>
      {{
        failed
          ? '交互数据暂时无法加载，可打开下方静态图并运行本节 Notebook。'
          : '正在加载交互图…'
      }}
    </p>
    <figcaption>
      <a
        :href="withBase('/math-for-llms/figures/' + figure + '.svg')"
        target="_blank"
        rel="noopener"
        >打开静态图 ↗</a
      >
      ·
      <a :href="withBase('/math-for-llms/notebooks/' + lesson)"
        >逐格运行 Notebook</a
      >
    </figcaption>
  </figure>
</template>

<style scoped>
.math-lens {
  margin: 1.5rem 0;
}
.lens-controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.6rem 1rem;
  margin-top: 1rem;
}
.lens-controls label span {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.88rem;
}
.lens-controls output {
  font-variant-numeric: tabular-nums;
  color: var(--vp-c-brand-1);
}
.lens-controls input {
  width: 100%;
  accent-color: var(--vp-c-brand-1);
}
.math-lens svg {
  display: block;
  width: 100%;
  margin: 0.6rem 0;
}
.math-lens svg text {
  fill: var(--vp-c-text-1);
  font-weight: 600;
}
.blue {
  stroke: var(--vp-c-indigo-1);
}
.teal {
  stroke: var(--vp-c-green-1);
}
.gold {
  stroke: var(--vp-c-yellow-1);
}
.grid {
  stroke: var(--vp-c-text-3);
  opacity: 0.6;
}
.dot.blue {
  fill: var(--vp-c-indigo-1);
}
.dot.teal {
  fill: var(--vp-c-green-1);
}
.dot.gold {
  fill: var(--vp-c-yellow-1);
}
.dot.grid {
  fill: var(--vp-c-bg-soft);
}
.lens-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 0.5rem;
  margin: 0.5rem 0;
}
.lens-metrics div {
  min-width: 0;
  padding: 0.5rem;
  border-radius: 6px;
  background: var(--vp-c-bg-soft);
}
.lens-metrics dt {
  font-size: 0.78rem;
  color: var(--vp-c-text-2);
}
.lens-metrics dd {
  margin: 0;
  font-size: 0.91rem;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
figcaption {
  margin-top: 0.75rem;
  font-size: 0.84rem;
}
</style>
