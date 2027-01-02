<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { variant, weaknesses, type Attempt } from './mentor'
import { numberMatches } from './course'
const props = defineProps<{ lesson: number; history: Attempt[] }>()
const emit = defineEmits<{ record: [Attempt]; ask: [string] }>()
const serial = ref(0),
  item = ref(0),
  answer = ref(''),
  feedback = ref(''),
  checked = ref(false),
  streak = ref(0)
const weak = computed(() => weaknesses(props.history, props.lesson))
const question = computed(() => variant(props.lesson, item.value, serial.value))
watch(
  () => props.lesson,
  () => {
    serial.value = props.history.length + 1
    item.value = weak.value[0].item
    answer.value = ''
    feedback.value = ''
    checked.value = false
    streak.value = 0
  },
  { immediate: true },
)
watch(
  () => props.history.length,
  () => {
    if (!checked.value && !answer.value.trim()) item.value = weak.value[0].item
  },
)
function submit() {
  if (checked.value || !answer.value.trim()) return
  const correct = numberMatches(answer.value, question.value.answer, 1e-6)
  streak.value = correct ? streak.value + 1 : 0
  feedback.value = correct
    ? '本题 100 / 100。' +
      (streak.value >= 2 ? '连续两题通过，可继续巩固其他薄弱点。' : '换一组数据再测一次。')
    : '本题 0 / 100。' + question.value.hint + ' 下一题只追问这个知识点。'
  emit('record', { lesson: props.lesson, item: item.value, correct, source: 'practice', at: Date.now() })
  checked.value = true
}
function next() {
  if (streak.value >= 2) {
    item.value = weak.value[0].item
    streak.value = 0
  }
  serial.value++
  answer.value = ''
  checked.value = false
  feedback.value = ''
}
</script>
<template>
  <section class="ql-box nq-panel nq-mentor">
    <h2>个性化导师 · 一步一问</h2>
    <p>根据答题记录优先练习薄弱点。练习分单独记录，连续答对两次后切换知识点。</p>
    <p v-for="w in weak" :key="w.item">
      {{ w.topic }} · {{ w.attempts ? `作答 ${w.attempts} 次，错误 ${w.wrong} 次` : '尚无记录' }} ·
      {{ w.mastered ? '近期连续通过' : '待巩固' }}
    </p>
    <p>
      <strong>{{ question.topic }}</strong
      >：{{ question.prompt }}
    </p>
    <label
      >导师练习答案<input
        v-model="answer"
        inputmode="decimal"
        maxlength="32"
        :disabled="checked"
        @keyup.enter="submit"
    /></label>
    <div class="ql-inline">
      <button class="ql-primary" :disabled="checked || !answer.trim()" @click="submit">核对这一步</button>
    </div>
    <p role="status">{{ feedback }}</p>
    <button v-if="checked" class="ql-secondary" @click="next">
      {{ streak ? '巩固再测' : '错后追问 · 换一组数据' }}
    </button>
    <button
      class="ql-text"
      @click="
        emit(
          'ask',
          '请一次只问一步，围绕' +
            question.topic +
            '指导我。题目：' +
            question.prompt +
            '。提示：' +
            question.hint +
            '。不要直接给答案；先确认我是否选对计算依据。',
        )
      "
    >
      向 AI 追问这个薄弱点 ↗
    </button>
  </section>
</template>
