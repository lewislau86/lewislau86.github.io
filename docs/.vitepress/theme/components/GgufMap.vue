<script setup lang="ts">
import { withBase } from 'vitepress'
import sidebar from '../../gguf-quant-internals-sidebar.json'

defineProps<{ active?: string }>()
const parts = sidebar.slice(1).map(({ text, items }, index) => ({
  name: text.split(' · ').pop(),
  range: [items[0], items[items.length - 1]].map(item => item.text.split(' ')[1]).join('–'),
  href: withBase(`/gguf-quant-internals/#part-${index + 1}`),
  slugs: items.map(item => item.link.split('/').pop()),
}))
</script>

<template>
  <nav class="gguf-map reader-ignore" aria-label="全书路线">
    <a v-for="part in parts" :key="part.href" :href="part.href"
       :aria-current="active && part.slugs.includes(active) ? 'step' : undefined">
      <small>{{ part.range }}</small>
      <strong>{{ part.name }}</strong>
    </a>
  </nav>
</template>

<style scoped>
.gguf-map {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: .5rem;
  margin: 1.25rem 0 1.75rem;
}
.gguf-map a {
  display: flex;
  flex-direction: column;
  gap: .2rem;
  padding: .65rem .8rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: var(--vp-c-bg-soft);
  color: var(--vp-c-text-1);
  text-decoration: none;
  font-size: .85rem;
  line-height: 1.55;
}
.gguf-map small { color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.gguf-map a:hover, .gguf-map [aria-current] {
  border-color: var(--vp-c-brand-1);
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
}
@media (max-width: 540px) {
  .gguf-map { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .gguf-map a { padding: .5rem .65rem; }
}
</style>
