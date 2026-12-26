<script setup lang="ts">
import { computed } from 'vue'
import { useData, withBase, type DefaultTheme } from 'vitepress'

const { page, theme } = useData<DefaultTheme.Config>()
const route = computed(() => '/' + page.value.relativePath.replace(/(index)?\.md$/, ''))
const parts = computed(() => {
  const base = route.value.slice(0, route.value.lastIndexOf('/') + 1)
  const sidebar = theme.value.sidebar as DefaultTheme.SidebarMulti
  const groups = sidebar[base] as DefaultTheme.SidebarItem[]
  if (base === '/post-training/') {
    return groups[0].items!.slice(1).map((item, i) => ({
      label: ['入门与实践', '原理与推导', '进阶研读'][i], title: item.text, href: item.link!, active: false
    }))
  }
  const units = groups.slice(1).map((group, i) => {
    const [label, title] = group.text!.split(' · ')
    return { label, title, href: base + '#part-' + (i + 1), active: group.items!.some(item => item.link === route.value) }
  })
  // 深度强化学习的总目录有 15 组，单元导读只显示当前位置及相邻单元。
  const current = units.findIndex(unit => unit.active)
  return base === '/deep-rl/' && current >= 0
    ? units.slice(Math.max(0, current - 1), current + 2)
    : units
})
</script>

<template>
  <nav class="post-map reader-ignore" :aria-label="route.startsWith('/deep-rl/') ? '深度强化学习阅读路线' : '后训练阅读路线'">
    <a v-for="part in parts" :key="part.href" :href="withBase(part.href)"
       :aria-current="part.active ? 'step' : undefined">
      <small>{{ part.label }}</small>
      <strong>{{ part.title }}</strong>
    </a>
  </nav>
</template>

<style scoped>
.post-map { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 9rem), 1fr)); gap: .5rem; margin: 1.25rem 0 1.75rem; }
.post-map a { display: flex; flex-direction: column; gap: .2rem; padding: .65rem .8rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); text-decoration: none; font-size: .85rem; line-height: 1.55; }
.post-map small { color: var(--vp-c-text-2); }
.post-map a:hover, .post-map [aria-current] { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); }
@media (max-width: 540px) {
  .post-map { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .post-map a { padding: .5rem .65rem; }
}
</style>
