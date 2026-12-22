<script setup lang="ts">
import { nextTick, onMounted, watch } from 'vue'
import { useData, withBase } from 'vitepress'
const props = defineProps<{ active?: number }>()
const { hash } = useData()

function revealChapter() {
  if (props.active || !/^#chapter-\d+$/.test(hash.value)) return
  const chapter = document.querySelector<HTMLDetailsElement>('details.math-chapter' + hash.value)
  if (chapter) chapter.open = true
}

onMounted(async () => {
  revealChapter()
  // VitePress 复用侧栏并自动打开当前章，跨页后收起其余章。
  await nextTick()
  const inactive = '#VPSidebarNav .level-0.collapsible:not(.collapsed, .has-active) > .item'
  document.querySelectorAll<HTMLElement>(inactive).forEach(item => item.click())
})
watch(hash, revealChapter, { flush: 'post' })

const parts = [
  ['1', '数学语言'], ['2–3', '线性代数'], ['4–5', '微积分'],
  ['6–7', '概率统计'], ['8–9', '优化与信息'], ['10–12', '数学工具'],
  ['13–14', '机器学习'], ['15–19', '大模型工程'], ['20–25', '进阶理论']
]
</script>

<template>
  <nav class="math-map reader-ignore" aria-label="全书学习路线">
    <a v-for="([range, title], i) in parts" :key="range"
       :href="withBase('/math-for-llms/#part-' + (i + 1))"
       :aria-current="active === i + 1 ? 'step' : undefined">
      <small>{{ range }}</small>{{ title }}
    </a>
  </nav>
</template>

<style scoped>
.math-map { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .45rem; margin: 1.3rem 0; }
.math-map a { display: flex; flex-wrap: wrap; align-items: baseline; gap: .15rem .55rem; padding: .55rem .7rem; font-size: .875rem; line-height: 1.55; text-decoration: none; color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 8px; }
.math-map small { font-variant-numeric: tabular-nums; color: var(--vp-c-text-2); }
.math-map a:hover, .math-map a[aria-current] { color: var(--vp-c-brand-1); border-color: currentColor; background: var(--vp-c-brand-soft); }
@media (max-width: 560px) {
  .math-map a { padding: .4rem .2rem; flex-direction: column; align-items: center; font-size: .78rem; }
}
</style>
