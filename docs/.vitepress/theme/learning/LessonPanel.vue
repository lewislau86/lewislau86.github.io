<script setup lang="ts">
import { computed, defineAsyncComponent, ref } from 'vue'
import { trackFor } from './tracks'
import { type LearningEntry } from './concepts'
import type { Study } from '../reader/study'
import type { TutorMode } from '../reader/readerAi'

type Chapter = LearningEntry & { cardIds: string[] }
const props = defineProps<{
  chapter: Chapter
  catalog: Chapter[]
  study?: Study
}>()
const emit = defineEmits<{
  mark: []
  quiz: []
  select: [id: string]
  privacy: []
}>()
const ReaderAssistant = defineAsyncComponent(
  () => import('../reader/ReaderAssistant.vue'),
)
const tutor = ref<TutorMode>()
const current = computed(() => props.chapter)
const lessons = computed(() =>
  props.catalog.filter((c) => c.book === current.value.book),
)
const index = computed(() =>
  lessons.value.findIndex((c) => c.slug === current.value.slug),
)
const done = computed(
  () => lessons.value.filter((c) => props.study?.read[c.slug]).length,
)
const required = computed(() =>
  lessons.value.filter((c) => current.value.prerequisites.includes(c.slug)),
)
const next = computed(() =>
  lessons.value.find((c) => c.slug === current.value.next),
)
const track = computed(() => trackFor(current.value.slug))
const math = computed(() => current.value.slug.startsWith('math-for-llms/'))
const reviewed = computed(() =>
  (track.value?.concepts ?? []).filter((c) => current.value.conceptIds?.includes(c.id)),
)
const linkOnly = computed(() =>
  current.value.slug.startsWith('understanding-deep-learning/'),
)
const count = (c: Chapter) =>
  c.cardIds.filter((card) => props.study?.reviews[c.slug + ':' + card]).length
const hint = computed(() => {
  if (!props.study) return
  const weak = current.value.cardIds.filter((card) => {
    const result = props.study?.reviews[current.value.slug + ':' + card]?.result
    return result && result !== 'good'
  })
  return (
    '本章已练 ' +
    count(current.value) +
    ' 题，需巩固 ' +
    weak.length +
    ' 题。前置中已标记读完 ' +
    required.value.filter((c) => props.study?.read[c.slug]).length +
    ' / ' +
    required.value.length +
    ' 章。'
  )
})
const prompt = computed(() => {
  const title = current.value.title.slice(0, 160)
  return (
    '我正在学习《' +
    current.value.book +
    '》的「' +
    title +
    '」。' +
    (tutor.value === 'exam'
      ? '请根据教材给出一个具体场景和必要条件，只问一个能用一句话回答的问题。等我作答后再说明评分依据。'
      : math.value
        ? '请根据本章原文，先列明本次小题的已知条件和符号，只问一个可手算的数值或维度问题，等我回答再检查这一小步。'
        : '请依据原文说明本章解决的问题、必要的前置知识和一项可以自己验证的小任务。')
  )
})
</script>

<template>
  <section class="lesson-plan">
    <span class="ai-chapter"
      >{{ chapter.book }}　·　{{ index + 1 }} / {{ lessons.length }}</span
    >
    <h3>{{ chapter.title }}</h3>
    <div class="lesson-meter" v-if="study">
      <progress
        :value="done"
        :max="lessons.length"
        aria-label="本书已读章节"
      ></progress>
      <small>本书已读 {{ done }} 章</small>
    </div>
    <div class="ai-scope">
      <strong>先了解本章要解决的问题</strong>
      <p v-if="linkOnly">
        本书只索引标题和原文位置。可查找相关教材导学，AI 不会收到本书正文。
      </p>
      <p v-else-if="math">
        核对符号、维度和成立条件，从一个小数值开始推导。提交本章自测的作答后，可请求
        AI 按教材给分和指出缺失步骤。
      </p>
      <p v-else>
        让导师梳理前置知识、解释关键概念，再设计一个可以自己验证的小任务。
      </p>
      <div class="ai-actions">
        <button @click="tutor = 'guide'">
          {{ linkOnly ? '关联教材导学' : 'AI 导学' }}
        </button>
        <button @click="tutor = 'exam'">请 AI 出题</button>
      </div>
      <small>先预览问题。查原文不耗模型额度，发送后才调用免费 AI。</small>
    </div>
    <template v-if="required.length">
      <h4>建议先读</h4>
      <a
        v-for="item in required"
        :key="item.slug"
        :href="'/' + item.slug + '.html'"
      >
        {{ item.title }}
        <small>{{ study?.read[item.slug] ? '已读' : '→' }}</small>
      </a>
    </template>
    <template v-if="track && reviewed.length">
      <h4>相关知识点 · {{ track.title }}</h4>
      <div class="ai-actions">
        <button v-for="c in reviewed" :key="c.id" @click="emit('select', c.id)">
          {{ c.name }}
        </button>
      </div>
    </template>
    <h4>检验理解</h4>
    <p v-if="!chapter.cardIds.length">
      从本章选一个术语，合上原文，用一句话写下它的含义，再与原文定义核对。
    </p>
    <p v-else-if="study">
      本章已练 {{ count(chapter) }} / {{ chapter.cardIds.length }} 题。
    </p>
    <div class="ai-actions">
      <button v-if="chapter.cardIds.length" @click="emit('quiz')">
        {{ chapter.count ? '本章自测' : '对照原文回忆' }} ·
        {{ chapter.cardIds.length }} 题
      </button>
      <button v-if="study" @click="emit('mark')">
        {{ study.read[chapter.slug] ? '已读 · 撤销' : '标记已读' }}
      </button>
      <button v-else @click="emit('privacy')">开启本机记录</button>
    </div>
    <template v-if="next">
      <h4>接下来读</h4>
      <a :href="'/' + next.slug + '.html'">{{ next.title }} <span>→</span></a>
    </template>
    <details>
      <summary>本书学习路线 · {{ lessons.length }} 章</summary>
      <a
        v-for="item of lessons"
        :key="item.slug"
        :href="'/' + item.slug + '.html'"
        :aria-current="item.slug === chapter.slug ? 'page' : undefined"
        >{{ item.title }}
        <small>{{
          item.slug === chapter.slug
            ? '本章'
            : study?.read[item.slug]
              ? '已读'
              : '→'
        }}</small>
      </a>
    </details>
    <Teleport to="body">
      <ReaderAssistant
        v-if="tutor"
        lookup
        no-save
        :initial-mode="tutor"
        :initial-question="prompt"
        :learning-hint="hint"
        :lessons="['/' + chapter.slug + '.html']"
        :selection="{
          title: chapter.title.slice(0, 160),
          book: chapter.book.slice(0, 90),
          quote: chapter.title.slice(0, 160),
          before: '',
          after: '',
        }"
        @close="tutor = undefined"
      />
    </Teleport>
  </section>
</template>

<style scoped>
.lesson-plan h3 {
  font-size: 20px;
  margin: 6px 0 15px;
  line-height: 1.45;
}
.lesson-plan h4,
summary {
  font-size: 15px;
  margin: 20px 0 6px;
  font-weight: 650;
}
summary {
  cursor: pointer;
}
.ai-actions {
  margin: 10px 0;
}
.ai-scope button {
  background: var(--vp-c-bg);
}
.lesson-plan small {
  color: var(--vp-c-text-2);
  flex-shrink: 0;
  font-size: 12px;
}
.lesson-plan a,
.lesson-meter {
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: space-between;
  padding: 9px 0;
}
.lesson-plan a {
  color: var(--vp-c-brand-1);
  border-bottom: 1px solid var(--vp-c-divider);
}
.lesson-plan a:hover,
.lesson-plan a[aria-current] {
  font-weight: 650;
  background: var(--vp-c-brand-soft);
}
progress {
  flex: 1;
  min-width: 0;
  height: 8px;
  accent-color: var(--vp-c-brand-1);
}
</style>
