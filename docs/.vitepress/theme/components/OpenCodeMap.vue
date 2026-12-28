<script setup lang="ts">
import { withBase } from 'vitepress'
import sidebar from '../../opencode-source-sidebar.json'

defineProps<{ active?: string }>()
const parts = sidebar.slice(1).map((group, i) => ({
  label: group.text.split(' · ')[0],
  name: group.text.split(' · ').slice(1).join(' · '),
  href: `/opencode-source/#part-${i + 1}`,
  slugs: group.items.map(item => item.link.split('/').pop()),
}))
</script>

<template>
  <nav class="opencode-map reader-ignore" aria-label="OpenCode 全书路线">
    <a v-for="part in parts" :key="part.href" :href="withBase(part.href)"
       :aria-current="active && part.slugs.includes(active) ? 'step' : undefined">
      <small>{{ part.label }}</small>
      <strong>{{ part.name }}</strong>
    </a>
  </nav>
</template>

<style scoped>
.opencode-map { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .5rem; margin: 1.25rem 0 1.75rem; }
.opencode-map a { display: flex; flex-direction: column; gap: .2rem; padding: .65rem .8rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); text-decoration: none; font-size: .85rem; line-height: 1.55; }
.opencode-map small { color: var(--vp-c-text-2); }
.opencode-map a:hover, .opencode-map [aria-current] { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); }
@media (max-width: 540px) {
  .opencode-map { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .opencode-map a { padding: .5rem .65rem; }
}
</style>
