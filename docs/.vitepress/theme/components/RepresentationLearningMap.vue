<script setup lang="ts">
import { withBase } from 'vitepress'
import course from '../../representation-learning-course.json'

defineProps<{ active?: string }>()
const parts = course.parts.map(part => ({
  ...part,
  written: part.chapters.filter(chapter => chapter.status === 'written').length,
}))
</script>

<template>
  <figure class="representation-map" aria-label="表征学习全书路线与本章位置">
    <div class="map-heading"><strong>全书路线</strong><a :href="withBase('/representation-learning/#book-contents')">查看完整目录 →</a></div>
    <ol class="map-path">
      <li v-for="part in parts" :key="part.id" class="map-step" :class="{ active: part.chapters.some(chapter => chapter.slug === active) }" :aria-current="part.chapters.some(chapter => chapter.slug === active) ? 'step' : undefined">
        <span>{{ part.label }}</span><strong>{{ part.name }}</strong>
        <small>{{ part.written ? `${part.written} / ${part.chapters.length} 章已成文` : `${part.chapters.length} 章规划中` }}</small>
      </li>
    </ol>
    <figcaption>高亮标出本章所在部分；正文与实验的完成状态分别记录。</figcaption>
  </figure>
</template>

<style scoped>
.representation-map { margin: 1.5rem 0 2rem; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: 10px; background: var(--vp-c-bg-soft); }
.map-heading { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: .8rem; font-size: .85rem; }
.map-heading a { font-size: .75rem; }
.map-path { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: .5rem; margin: 0; padding: 0; list-style: none; }
.map-step { display: flex; flex-direction: column; gap: .25rem; margin: 0; padding: .8rem; border: 1px solid var(--vp-c-divider); border-radius: 7px; background: var(--vp-c-bg); font-size: .8rem; }
.map-step.active { border-color: var(--vp-c-brand-1); box-shadow: inset 0 0 0 1px var(--vp-c-brand-1); background: var(--vp-c-brand-soft); }
.map-step > span { font-size: .65rem; color: var(--vp-c-text-3); }
.map-step small, figcaption { color: var(--vp-c-text-2); }
figcaption { margin-top: .7rem; font-size: .75rem; line-height: 1.7; }
</style>
