<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount, useId } from 'vue'
import type { Concept } from './concepts'
import { conceptLevels } from './graph'
import { names } from './path'

const props = defineProps<{
  area: string
  concepts: Concept[]
  active: string
  states: Record<string, keyof typeof names>
}>()
const emit = defineEmits<{ select: [id: string] }>()
const zoom = ref(1)
const host = ref<HTMLElement>()
const available = ref(680)
const focused = ref('')
const marker = 'arrow-' + useId()
let observer: ResizeObserver
onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    available.value = entry.contentRect.width
  })
  observer.observe(host.value!)
})
onBeforeUnmount(() => observer?.disconnect())
const levels = computed(() => conceptLevels(props.concepts))
const rows = computed(() =>
  Array.from({ length: Math.max(0, ...levels.value.values()) + 1 }, (_, i) =>
    props.concepts.filter((c) => levels.value.get(c.id) === i),
  ),
)
const width = computed(() => Math.max(278, available.value - 2))
const height = computed(() => rows.value.length * 96 - 20)
const pitch = computed(() => (width.value - 16) / Math.max(...rows.value.map((r) => r.length)))
const nodeWidth = computed(() => Math.min(178, pitch.value - 6))
const nodes = computed(
  () =>
    new Map(
      rows.value.flatMap((row, level) =>
        row.map(
          (c, i) =>
            [
              c.id,
              { x: width.value / 2 + (i - (row.length - 1) / 2) * pitch.value, y: 6 + level * 96 },
            ] as const,
        ),
      ),
    ),
)
const edges = computed(() =>
  props.concepts.flatMap((c) =>
    c.prerequisites.map((id, i) => {
      const a = nodes.value.get(id)!,
        b = nodes.value.get(c.id)!
      const x = a.x,
        y = a.y + 64
      const end = b.x + (i - (c.prerequisites.length - 1) / 2) * Math.min(22, nodeWidth.value / 5)
      // Longer dependencies follow the margin so the connector never covers a node.
      const lane = x <= width.value / 2 ? (b.x < x ? 4 : 10) : width.value - 4 - (i % 2) * 4
      return {
        id: id + '-' + c.id,
        active: [id, c.id].includes(focused.value || props.active),
        path:
          b.y - y > 80
            ? 'M' + x + ' ' + y + ' V' + (y + 12) + ' H' + lane + ' V' + (b.y - 14) + ' H' + end + ' V' + b.y
            : 'M' +
              x +
              ' ' +
              y +
              ' C' +
              x +
              ' ' +
              (y + 16) +
              ' ' +
              end +
              ' ' +
              (b.y - 16) +
              ' ' +
              end +
              ' ' +
              b.y,
      }
    }),
  ),
)
const detail = computed(() => props.concepts.find((c) => c.id === (focused.value || props.active)))
function move(event: KeyboardEvent, id: string) {
  const offset = ['ArrowRight', 'ArrowDown'].includes(event.key)
    ? 1
    : ['ArrowLeft', 'ArrowUp'].includes(event.key)
      ? -1
      : 0
  if (!offset) return
  event.preventDefault()
  const i = props.concepts.findIndex((c) => c.id === id)
  const next = props.concepts[(i + offset + props.concepts.length) % props.concepts.length]
  host.value?.querySelector<HTMLButtonElement>('[data-concept="' + next.id + '"]')?.focus()
}
</script>
<template>
  <section class="learning-graph" :aria-label="area + ' 知识依赖图'">
    <div class="graph-tools">
      <span>沿箭头向下学习，点击进入知识点</span>
      <div role="group" aria-label="图谱缩放">
        <button aria-label="缩小图谱" :disabled="zoom <= 0.8" @click="zoom = Math.max(0.8, zoom - 0.2)">
          −
        </button>
        <button aria-label="重置图谱缩放" @click="zoom = 1">{{ Math.round(zoom * 100) }}%</button>
        <button aria-label="放大图谱" :disabled="zoom >= 1.8" @click="zoom = Math.min(1.8, zoom + 0.2)">
          ＋
        </button>
      </div>
    </div>
    <div ref="host" class="graph-scroll" tabindex="0" aria-label="知识图谱，放大后可滑动查看">
      <div class="canvas" :style="{ zoom, width: width + 'px', height: height + 'px' }">
        <svg :viewBox="'0 0 ' + width + ' ' + height" aria-hidden="true">
          <defs>
            <marker
              :id="marker"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="5"
              markerHeight="5"
              orient="auto"
            >
              <path d="M0 0 L10 5 L0 10z" fill="currentColor" />
            </marker>
          </defs>
          <path
            v-for="edge in edges"
            :key="edge.id"
            :d="edge.path"
            fill="none"
            :stroke="edge.active ? 'var(--vp-c-brand-1)' : 'currentColor'"
            :stroke-width="edge.active ? 2 : 1.3"
            :marker-end="'url(#' + marker + ')'"
          />
        </svg>
        <button
          v-for="c in concepts"
          :key="c.id"
          class="graph-select"
          :data-concept="c.id"
          :style="{
            width: nodeWidth + 'px',
            left: nodes.get(c.id)!.x - nodeWidth / 2 + 'px',
            top: nodes.get(c.id)!.y + 'px',
          }"
          :aria-pressed="c.id === active"
          :title="c.summary"
          @click="emit('select', c.id)"
          @keydown="move($event, c.id)"
          @focus="focused = c.id"
          @blur="focused = ''"
          @mouseenter="focused = c.id"
          @mouseleave="focused = ''"
        >
          <strong>{{ c.name }}</strong><span class="learn-state" :class="states[c.id]">{{
            names[states[c.id]]
          }}</span>
        </button>
      </div>
    </div>
    <div v-if="detail" class="graph-detail">
      <strong>{{ detail.name }}</strong> · {{ detail.summary }}
      <div v-if="detail.prerequisites.length">
        前置知识　{{ detail.prerequisites.map((id) => concepts.find((c) => c.id === id)?.name).join('、') }}
      </div>
    </div>
  </section>
</template>
<style scoped>
.learning-graph {
  border: 1px solid var(--vp-c-divider);
  border-radius: 14px;
  background: var(--vp-c-bg-soft);
  padding: 14px;
}
.graph-tools {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  color: var(--vp-c-text-2);
  font-size: 13px;
}
.graph-tools button {
  padding: 5px 10px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 7px;
  background: var(--vp-c-bg);
}
.graph-scroll {
  overflow: auto;
  padding: 10px 0;
  max-height: 70dvh;
}
.canvas {
  position: relative;
  margin: auto;
}
svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  color: var(--vp-c-text-3);
  pointer-events: none;
}
.graph-select {
  position: absolute;
  height: 64px;
  padding: 2px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  background: var(--vp-c-bg);
  font-size: 14px;
  line-height: 1.4;
}
.graph-select .learn-state {
  display: block;
  text-align: center;
  font-size: 12px;
  margin-top: 3px;
}
.graph-select:is(:hover, :focus-visible, [aria-pressed='true']) {
  border-color: var(--vp-c-brand-1);
  color: var(--vp-c-brand-1);
  box-shadow: 0 0 0 1px var(--vp-c-brand-1);
}
.graph-detail {
  font-size: 13px;
  border-top: 1px solid var(--vp-c-divider);
  padding-top: 10px;
  color: var(--vp-c-text-2);
}
@media (max-width: 520px) {
  .learning-graph {
    padding: 8px;
  }
  .graph-select {
    font-size: 12px;
  }
  .graph-select[data-concept='flash-attention'] {
    font-size: 11px;
  }
  .graph-tools {
    font-size: 12px;
  }
  .graph-select .learn-state {
    font-size: 11px;
  }
}
</style>
