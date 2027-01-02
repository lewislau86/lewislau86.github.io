<script setup lang="ts">
import { computed, defineAsyncComponent, ref } from 'vue'
import { useData } from 'vitepress'
const StudyPanel = defineAsyncComponent(() => import('./StudyPanel.vue'))
const { page } = useData()
const open = ref<'home' | 'path' | 'lesson'>()
const math = computed(() =>
  page.value.relativePath.startsWith('math-for-llms/'),
)
const replay = computed(() =>
  page.value.relativePath.startsWith('nautilus-trader/'),
)
const pilot = computed(() =>
  [
    'index.md',
    'tinyllm/self-attention.md',
    'math-for-llms/attention.md',
    'tinyllm/notebooks/self-attention.md',
    'math-for-llms/notebooks/attention.md',
  ].includes(page.value.relativePath),
)
</script>

<template>
  <button
    class="reader-chip reader-ignore"
    type="button"
    @click="open = 'home'"
  >
    学习中心
  </button>
  <button
    v-if="page.frontmatter.studyChapter"
    class="reader-chip reader-ignore"
    type="button"
    @click="open = 'lesson'"
  >
    本章导学
  </button>
  <button
    v-if="pilot && !math"
    class="reader-chip active reader-ignore"
    type="button"
    @click="open = 'path'"
  >
    Attention 专题
  </button>
  <button
    v-if="math"
    class="reader-chip active reader-ignore"
    type="button"
    @click="open = 'path'"
  >
    数学推导与验证
  </button>
  <button
    v-if="replay"
    class="reader-chip active reader-ignore"
    type="button"
    @click="open = 'path'"
  >
    订单回放专题
  </button>
  <Teleport to="body">
    <StudyPanel v-if="open" :initial="open" @close="open = undefined" />
  </Teleport>
</template>
