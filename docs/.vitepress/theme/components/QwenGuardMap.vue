<script setup lang="ts">
import { computed } from 'vue'
import { withBase } from 'vitepress'
import sidebar from '../../qwen3guard-sidebar.json'

const props = defineProps<{ active?: string, edition?: 'agent' | 'lab' }>()
const group = computed(() => {
  if (props.active)
    return sidebar.find(g => g.items.some(item => item.link === '/qwen3guard/' + props.active))
  return sidebar.find(g => g.text.startsWith(props.edition === 'agent' ? '第一篇' : '配套实验'))
})
</script>

<template>
  <nav v-if="group" class="guard-map reader-ignore" :class="{ agent: edition === 'agent' }"
       :aria-label="group.text + '章节地图'">
    <a v-for="chapter in group.items" :key="chapter.link" :href="withBase(chapter.link + '.html')"
       :aria-current="chapter.link === '/qwen3guard/' + active ? 'page' : undefined">
      <small>{{ chapter.text.split(' · ')[0] }}</small>
      {{ chapter.text.split(' · ')[1] }}
    </a>
  </nav>
</template>
<style scoped>
.guard-map { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin:1.4rem 0 }
.guard-map.agent { grid-template-columns:repeat(3,minmax(0,1fr)) }
.guard-map a { display:block; padding:10px; border-radius:9px; border:1px solid var(--vp-c-divider); color:var(--vp-c-text-1); font-size:13px; text-decoration:none; line-height:1.6; overflow-wrap:anywhere }
.guard-map small { display:block; color:var(--vp-c-text-2); margin-bottom:4px }
.guard-map a:hover, .guard-map a[aria-current] { background:var(--vp-c-brand-soft); border-color:var(--vp-c-brand-1); color:var(--vp-c-brand-1) }
@media(max-width:680px) { .guard-map, .guard-map.agent { grid-template-columns:repeat(2,minmax(0,1fr)) } }
</style>
