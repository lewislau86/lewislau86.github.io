<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import BookSource from '../components/BookSource.vue'
import type { Source } from './readerSearch'
const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))
defineProps<{ sources: Source[] }>()
</script>

<template>
  <section class="ai-sources" aria-label="检索原文">
    <strong>检索原文 · {{ sources.length }}</strong>
    <div v-for="(source, i) in sources" :key="source.id" class="ai-source">
      <a :href="source.url" target="_blank" rel="noopener noreferrer">
        <span>[{{ i + 1 }}] {{ source.book }} · {{ source.title }}</span>
        {{ source.section }} ↗
      </a>
      <p v-if="!source.text" class="ai-muted">仅提供原文链接，不参与 AI 回答。</p>
      <details v-else>
        <summary>展开原文</summary>
        <ReaderAnswer :text="source.text" />
        <BookSource :path="source.url" />
      </details>
    </div>
  </section>
</template>
