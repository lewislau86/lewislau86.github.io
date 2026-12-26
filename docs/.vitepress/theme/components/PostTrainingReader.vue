<script setup lang="ts">
import { ref } from 'vue'
defineProps<{ page: number }>()
const open = ref(false)
const pdf = 'https://2218342221.github.io/llm-post-training-book/post-training-zh.pdf'
</script>

<template>
  <div class="reader-ignore original-book">
    <button type="button" :aria-expanded="open" @click="open = !open">{{ open ? '收起原书' : '展开原书' }}</button>
    <a :href="pdf + '#page=' + page" target="_blank" rel="noopener">另页阅读中文 PDF · 第 {{ page }} 页 ↗</a>
    <iframe v-if="open" :key="page" :src="pdf + '#page=' + page + '&view=FitH'" title="大模型后训练 · 原站中文 PDF" />
  </div>
</template>

<style scoped>
.original-book { display: flex; flex-wrap: wrap; align-items: center; gap: .75rem; margin: 1rem 0; font-size: .9rem; }
button { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1); padding: .35rem .85rem; border-radius: 8px; font-weight: 600; }
button:hover { color: var(--vp-c-brand-2); }
iframe { width: 100%; height: 75vh; border: 1px solid var(--vp-c-divider); border-radius: 8px; }
</style>
