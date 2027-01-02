<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from 'vue'
const ReaderAssistant = defineAsyncComponent(
  () => import('../reader/ReaderAssistant.vue'),
)
const props = defineProps<{ lesson: string; title: string; context: string }>()
const emit = defineEmits<{ open: [] }>()
const opened = ref(false)
const prompt = computed(
  () =>
    '请解释数学实验当前这一帧。' +
    props.title.slice(0, 60) +
    '。当前公开参数和读数为 ' +
    props.context.slice(0, 320) +
    '。选一条读数，写出公式、代入过程和成立条件。区分本次结果与一般结论，最后只建议一个改变参数的验证。',
)
watch(
  () => [props.lesson, props.context],
  () => {
    opened.value = false
  },
  { flush: 'sync' },
)
function show() {
  emit('open')
  opened.value = true
}
</script>
<template>
  <span class="math-frame-tutor reader-ignore">
    <button type="button" @click="show">让 AI 解释当前这一步</button>
    <Teleport to="body">
      <ReaderAssistant
        v-if="opened"
        lookup
        no-save
        initial-mode="lab"
        :initial-question="prompt"
        :selection="{
          title: title.slice(0, 160),
          book: '大模型的数学底座',
          quote: context.slice(0, 900),
          before: '',
          after: '',
        }"
        :lessons="['/math-for-llms/' + lesson + '.html']"
        @close="opened = false"
      />
    </Teleport>
  </span>
</template>
<style scoped>
button {
  padding: 5px 10px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 7px;
  background: var(--vp-c-bg);
  font-size: 12px;
  color: var(--vp-c-brand-1);
  margin-top: 8px;
  cursor: pointer;
}
button:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 3px;
}
</style>
