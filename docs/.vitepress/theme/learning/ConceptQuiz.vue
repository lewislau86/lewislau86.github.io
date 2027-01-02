<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { questionFor, grade } from './questions'
import { practiceStart, type Attempt, type Progress } from './mastery'
const QuizGrader = defineAsyncComponent(
  () => import('../reader/QuizGrader.vue'),
)
const proof = ref('')
const props = defineProps<{
  conceptId: string
  progress?: Progress
  pretest?: boolean
}>()
const emit = defineEmits<{
  result: [event: Attempt]
  select: [id: string]
  tutor: [mode: 'exam' | 'socratic', prompt: string]
  finish: []
}>()
const level = ref(1),
  variant = ref(0),
  selected = ref<number | null>(null),
  numericInput = ref(''),
  hinted = ref(false),
  hintStep = ref(0),
  submitted = ref(false),
  correct = ref(false),
  rubricChecks = ref<number[]>([])
const question = computed(() =>
  questionFor(props.conceptId, level.value, variant.value),
)
function resetAnswer() {
  proof.value = ''
  selected.value = null
  numericInput.value = ''
  hinted.value = false
  hintStep.value = 0
  submitted.value = false
  correct.value = false
  rubricChecks.value = []
}
watch(
  () => [props.conceptId, props.pretest],
  () => {
    const start = practiceStart(props.progress, props.conceptId, props.pretest)
    level.value = start.level
    variant.value = start.variant
    resetAnswer()
  },
  { immediate: true },
)
function submit() {
  const q = question.value
  if (!q || submitted.value) return
  const objective = grade(
    q,
    q.numeric !== undefined && numericInput.value.trim()
      ? Number(numericInput.value)
      : selected.value,
  )
  if (
    objective === null &&
    rubricChecks.value.length !== (q.rubric?.length || 0)
  )
    return
  correct.value = objective === null ? true : objective
  submitted.value = true
  emit('result', {
    conceptId: props.conceptId,
    questionId: q.id,
    level: q.level,
    correct: correct.value,
    hinted: hinted.value,
    selfAssessed: objective === null,
  })
}
function next() {
  if (props.pretest) {
    emit('finish')
    return
  }
  level.value = Math.min(5, level.value + 1)
  variant.value =
    (props.progress?.concepts[props.conceptId]?.attempts || []).filter(
      (attempt) => attempt.level === level.value,
    ).length % 2
  resetAnswer()
}
function retry() {
  if (!correct.value) level.value = Math.max(1, level.value - 1)
  variant.value++
  resetAnswer()
}
function showHint() {
  hinted.value = true
  hintStep.value = Math.min(2, hintStep.value + 1)
}
function askTutor() {
  const q = question.value
  if (q) {
    hinted.value = true
    emit(
      'tutor',
      q.rubric ? 'exam' : 'socratic',
      q.rubric
        ? `题目：${q.prompt}。评分要点：${q.rubric.join('、')}。请先等我给出解法，然后逐项点评，指出证据不足的地方。`
        : `请为这个公开练习提供逐步提示，不要直接给答案。题目：${q.prompt}。${q.options ? `选项：${q.options.join('；')}` : ''}`,
    )
  }
}
</script>
<template>
  <section
    class="concept-quiz reader-ignore"
    aria-label="知识点分级练习"
    v-if="question"
  >
    <div class="quiz-top">
      <strong>{{
        pretest
          ? '摸底题'
          : `L${level} · ${level <= 3 ? '理解与计算' : level === 4 ? '实现与验证' : '迁移应用'}`
      }}</strong><label v-if="!pretest"
        >练习等级
        <select v-model.number="level" @change="resetAnswer">
          <option v-for="n in 5" :key="n" :value="n">L{{ n }}</option>
        </select></label
      >
    </div>
    <p class="quiz-prompt">{{ question.prompt }}</p>
    <fieldset v-if="question.options" :disabled="submitted">
      <legend class="sr-only">选择一个答案</legend>
      <label
        v-for="(option, i) in question.options"
        :key="i"
        class="quiz-option"
        ><input
          type="radio"
          :name="question.id"
          :value="i"
          v-model="selected"
        />{{ option }}</label
      >
    </fieldset>
    <label v-else-if="question.numeric !== undefined" class="quiz-option"
      >计算结果
      <input
        type="text"
        inputmode="text"
        class="quiz-numeric"
        v-model="numericInput"
        :disabled="submitted"
        aria-label="输入计算结果"
      /><span>允许误差 {{ question.tolerance }}</span></label
    >
    <div v-else>
      <p>
        先用小例子验证，或写下论证。逐项勾选表示已自查，系统不会自动验证开放题。
      </p>
      <template v-if="conceptId.startsWith('mf-')">
        <label class="quiz-proof"
          >我的推导或反例
          <textarea
            v-model="proof"
            rows="5"
            maxlength="1600"
            aria-label="我的数学推导"
            placeholder="写出已知条件、每一步等式或一组可复算的反例。草稿只在本次页面中。"
          ></textarea>
        </label>
        <QuizGrader :key="question.id" :math-id="question.id" :answer="proof" />
      </template>
      <label v-for="(item, i) in question.rubric" :key="i" class="quiz-option"
        ><input
          type="checkbox"
          v-model="rubricChecks"
          :value="i"
          :disabled="submitted"
        />{{ item }}</label
      >
    </div>
    <div class="quiz-actions">
      <button
        @click="submit"
        :disabled="
          submitted ||
          (question.options
            ? selected === null
            : question.numeric !== undefined
              ? !numericInput.trim() || !Number.isFinite(Number(numericInput))
              : rubricChecks.length !== question.rubric?.length)
        "
      >
        {{
          question.options || question.numeric !== undefined
            ? '提交答案'
            : '完成自评'
        }}</button><button
        :disabled="submitted || hintStep === 2"
        @click="showHint"
      >
        {{ hintStep ? '进阶提示' : '起步提示' }}</button
      ><button @click="askTutor">
        {{ question.rubric ? '请 AI 点评' : '请 AI 提示' }}
      </button>
    </div>
    <p v-if="hinted" class="quiz-note">
      提示：{{
        question.hints?.[Math.max(0, hintStep - 1)] || question.hint
      }}（本次记为使用提示）
    </p>
    <div
      v-if="submitted"
      role="status"
      aria-live="polite"
      class="quiz-feedback"
    >
      <strong>{{
        question.options || question.numeric !== undefined
          ? correct
            ? '回答正确'
            : '需要再练一次'
          : '已记录自评'
      }}</strong>
      <p
        v-if="
          conceptId.startsWith('mf-') &&
          (question.options || question.numeric !== undefined)
        "
        class="math-score"
      >
        数值核验得分 {{ correct ? 100 : 0 }} / 100 · 当前只检查本题答案
      </p>
      <p>{{ question.explanation }}</p>
      <p v-if="!correct">建议先检查相关概念，再按学习路线巩固。</p>
      <div class="quiz-actions">
        <button v-if="!pretest && level <= 3" @click="retry">
          {{
            correct ? '换题重试' : level > 1 ? '降低一级再练' : '换题巩固'
          }}</button><button
          v-if="!correct && !pretest"
          @click="emit('select', question.prerequisite)"
        >
          {{
            question.prerequisite === conceptId
              ? '复习本知识点'
              : '复习前置知识'
          }}</button
        ><button v-if="correct || pretest" @click="next">
          {{ pretest ? '下一题' : level < 5 ? '下一等级' : '再练本级' }}
        </button>
      </div>
    </div>
    <p class="quiz-note">
      掌握度需要独立作答、动手实验和隔天复习。开放题自评与使用提示的答题不会作为独立客观证据。
    </p>
  </section>
</template>
<style src="./quiz.css"></style>
<style scoped>
.quiz-proof {
  display: grid;
  gap: 8px;
  margin: 14px 0;
  font-size: 14px;
}
.quiz-proof textarea {
  width: 100%;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  padding: 10px;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  font-size: 14px;
  resize: vertical;
}
.math-score {
  color: var(--vp-c-brand-1);
  font-weight: 600;
}
</style>
