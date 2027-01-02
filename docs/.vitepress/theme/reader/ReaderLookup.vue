<script setup lang="ts">
import { defineAsyncComponent, ref } from 'vue'
import { useData, useRoute } from 'vitepress'
import { bookOf } from './store'

const ReaderAssistant = defineAsyncComponent(() => import('./ReaderAssistant.vue'))
const open = ref(false)
const route = useRoute()
const { page } = useData()
</script>

<template>
  <button type="button" class="reader-chip reader-lookup reader-ignore" @click="open = true">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true">
      <path d="M10 4c.9 6 2 7 8 8-6 1-7.1 2-8 8-1-6-2-7-8-8 6-1 7-2 8-8Z M19 2v5m-2.5-2.5h5"/>
    </svg>
    跨书问答
  </button>
  <Teleport to="body">
    <ReaderAssistant v-if="open" lookup
      :selection="{ title: page.title.slice(0, 160), book: bookOf(route.path).slice(0, 90), quote: '', before: '', after: '' }"
      @close="open = false" />
  </Teleport>
</template>
