<script setup lang="ts">
import { computed, defineAsyncComponent, ref } from 'vue'
import { useData } from 'vitepress'
import { mathChapterForSlug } from '../learning/mathConcepts'
const StudyPanel = defineAsyncComponent(
  () => import('../reader/StudyPanel.vue'),
)
const { page } = useData()
const concept = computed(() =>
  mathChapterForSlug(page.value.relativePath.replace(/\.md$/, '')),
)
const home = computed(
  () => page.value.relativePath === 'math-for-llms/index.md',
)
const open = ref<{
  initial: 'home' | 'path' | 'lesson'
  concept?: string
  activity?: 'lesson' | 'quiz' | 'lab'
}>()
</script>
<template>
  <section class="math-study-entry reader-ignore" aria-label="数学智能学习">
    <div>
      <small>{{ home ? '数学学习助手' : '本章数学学习' }}</small>
      <strong>{{
        home
          ? '先算一步，再把推导连起来'
          : (concept?.name ?? '核对条件、推导与数值')
      }}</strong>
      <p>
        {{
          home
            ? '按目标诊断基础，跟着提示推导，用可复算的小实验检查结论。'
            : '先核对符号与已知条件，再手算一步。图表和实验可把当前读数带入 AI 辅导。'
        }}
      </p>
    </div>
    <div class="math-entry-actions">
      <button @click="open = { initial: 'path', concept: concept?.id }">
        {{ home ? '选择目标与摸底' : '练习本章知识点' }}
      </button>
      <button
        v-if="concept"
        @click="
          open = { initial: 'path', concept: concept.id, activity: 'lab' }
        "
      >
        先预测再验证
      </button>
      <button @click="open = { initial: home ? 'home' : 'lesson' }">
        {{ home ? '全书自测与复习' : '本章导学与评分' }}
      </button>
    </div>
    <small
      >数值题在本机判分，推导题可请求 AI
      点评。发送前可预览，进度保存需主动开启。</small
    >
    <Teleport to="body">
      <StudyPanel v-if="open" v-bind="open" @close="open = undefined" />
    </Teleport>
  </section>
</template>
<style scoped>
.math-study-entry {
  display: grid;
  gap: 12px;
  margin: 20px 0;
  padding: 18px 20px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  background: var(--vp-c-bg-soft);
}
.math-study-entry strong {
  display: block;
  font-size: 18px;
  line-height: 1.6;
  color: var(--vp-c-text-1);
}
.math-study-entry small {
  font-size: 12px;
  color: var(--vp-c-text-2);
}
.math-study-entry p {
  margin: 5px 0 0;
  font-size: 14px;
  color: var(--vp-c-text-2);
}
.math-entry-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
button {
  padding: 7px 13px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: var(--vp-c-bg);
  font-size: 13px;
  color: var(--vp-c-brand-1);
}
button:first-child {
  background: var(--vp-button-brand-bg);
  color: var(--vp-button-brand-text);
  border-color: transparent;
}
button:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 3px;
}
@media (max-width: 520px) {
  .math-study-entry {
    padding: 14px;
  }
  .math-entry-actions {
    display: grid;
    grid-template-columns: 1fr;
  }
  button {
    text-align: left;
  }
}
</style>
