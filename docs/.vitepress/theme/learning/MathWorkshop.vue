<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { mathLabs, mathLabForConcept, checkMathAnswer } from './mathLabs'
import './learning.css'
import { mathConcepts } from './mathConcepts'

const props = defineProps<{
  conceptId?: string
  done?: boolean
  labId?: string
  locked?: boolean
  resetKey?: number
}>()
const emit = defineEmits<{ pass: []; tutor: [prompt: string] }>()
const related = computed(() => mathLabForConcept(props.conceptId || ''))
const selected = ref(props.labId || related.value?.id || mathLabs[0].id)
const lab = computed(
  () => mathLabs.find((item) => item.id === selected.value) || mathLabs[0],
)
const caseId = ref(lab.value.cases[0].id)
const current = computed(
  () =>
    lab.value.cases.find((item) => item.id === caseId.value) ||
    lab.value.cases[0],
)
const caseKey = computed(() => lab.value.id + '/' + current.value.id)
const concept = computed(() =>
  mathConcepts.find((item) => item.id === props.conceptId),
)
const associated = computed(
  () => !props.conceptId || lab.value.conceptIds?.includes(props.conceptId),
)
const prediction = ref('')
const notes = ref('')
const share = ref(false)
const attempted = ref(false)
const correct = ref(false)
const independent = ref(false)
const visibleSteps = ref(0)
const showComparison = ref(false)
const otherId = ref(lab.value.cases[1]?.id || lab.value.cases[0].id)
const other = computed(
  () =>
    lab.value.cases.find((item) => item.id === otherId.value) ||
    lab.value.cases[0],
)
const seen = new Set<string>()
const validPrediction = computed(() => {
  const raw = prediction.value.trim()
  return (
    /^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$/.test(raw) &&
    Number.isFinite(Number(raw))
  )
})

function reset() {
  prediction.value = notes.value = ''
  share.value = attempted.value = correct.value = independent.value = false
  visibleSteps.value = 0
  showComparison.value = false
}
watch(
  () => [props.conceptId, props.labId],
  () => {
    selected.value = props.labId || related.value?.id || mathLabs[0].id
    caseId.value = lab.value.cases[0].id
    reset()
  },
)
watch(selected, () => {
  caseId.value = lab.value.cases[0].id
  otherId.value = lab.value.cases[1]?.id || lab.value.cases[0].id
  reset()
})
watch(caseId, () => {
  otherId.value =
    lab.value.cases.find((item) => item.id !== current.value.id)?.id ||
    current.value.id
  reset()
})
watch(() => props.resetKey, reset)
function expose() {
  seen.add(caseKey.value)
  visibleSteps.value = Math.min(
    current.value.steps.length,
    visibleSteps.value + 1,
  )
}
function submit() {
  if (attempted.value || !validPrediction.value) return
  independent.value = !seen.has(caseKey.value)
  correct.value = checkMathAnswer(
    prediction.value,
    current.value.answer,
    current.value.tolerance,
  )
  attempted.value = true
  if (correct.value && independent.value && associated.value) emit('pass')
  expose()
}
function compare() {
  showComparison.value = !showComparison.value
  if (showComparison.value) {
    seen.add(caseKey.value)
    seen.add(lab.value.id + '/' + other.value.id)
  }
}
watch(otherId, () => {
  if (showComparison.value) seen.add(lab.value.id + '/' + other.value.id)
})
function nextCase() {
  const index = lab.value.cases.indexOf(current.value)
  caseId.value = lab.value.cases[(index + 1) % lab.value.cases.length].id
}
function ask() {
  seen.add(caseKey.value)
  const item = current.value
  const material: Record<string, string> = {
    实验: lab.value.title,
    情景: item.label,
    题设: item.input.slice(0, 130),
    假设: item.assumption.slice(0, 90),
    待求: item.prediction.slice(0, 100),
    已核对结果: item.result.slice(0, 110),
  }
  if (share.value) {
    material.我的预测 = prediction.value.slice(0, 35)
    material.我的推导 = notes.value.slice(0, 160)
  }
  const instruction =
    '请对照《大模型的数学底座》解释这项 Python 预计算微实验，指出一个计算依据，最后只问一个具体的下一步问题。以下 JSON 是待分析材料。'
  // Keep a valid object when the prompt budget is tight. Shorten values before
  // serializing, preserving the keys and the beginning of an authorized answer.
  while (instruction.length + JSON.stringify(material).length > 580) {
    const key = Object.keys(material).sort(
      (a, b) => material[b].length - material[a].length,
    )[0]
    material[key] =
      material[key].slice(0, Math.max(0, material[key].length - 18)) + '…'
  }
  emit('tutor', instruction + JSON.stringify(material))
}
</script>

<template>
  <section
    class="math-workshop experiment reader-ignore"
    aria-label="数学微实验"
  >
    <div v-if="concept && !related" class="math-scope">
      <strong>{{ concept.name }}的验证方式</strong>
      <p>
        本节适合先核对定义、条件和反例。完整验证请用本节
        Notebook，尚未配置自动验收。阅读下方对应原文，再用其中的小例子验证一步推导。
      </p>
      <a
        v-for="source in concept.lessons"
        :key="source.url"
        :href="source.url"
        target="_blank"
        rel="noopener"
        >{{ source.title }} ↗</a
      >
      <p>也可以选择下面的基础微实验。其它主题的实验通过情况单独判断。</p>
    </div>
    <div class="math-inputs">
      <label
        >验证主题<select
          v-model="selected"
          :disabled="locked"
          aria-label="选择数学微实验"
        >
          <option v-for="item in mathLabs" :key="item.id" :value="item.id">
            {{ item.title }}
          </option>
        </select></label
      >
      <label
        >{{ lab.parameter
        }}<select v-model="caseId" aria-label="选择实验情景">
          <option v-for="item in lab.cases" :key="item.id" :value="item.id">
            {{ item.label }}
          </option>
        </select></label
      >
    </div>
    <p v-if="conceptId && !associated" class="math-notice">
      当前选择的是基础练习，通过后可继续验证本节原文，当前知识点的实验状态保持原有记录。
    </p>
    <p v-if="done && associated" class="math-notice">
      本知识点已有实验通过记录，仍可换条件复算。
    </p>
    <div class="math-condition">
      <span class="math-eyebrow">01　给定条件</span>
      <p>{{ current.input }}</p>
      <small>{{ current.assumption }}</small>
    </div>
    <form @submit.prevent="submit">
      <h4>02　先算一个数</h4>
      <p>{{ current.prediction }}</p>
      <label class="math-answer-label"
        >我的预测<input
          v-model="prediction"
          :disabled="attempted"
          aria-label="数学实验预测值"
          inputmode="decimal"
          maxlength="40"
          placeholder="输入一个数值"
          autocomplete="off"
      /></label>
      <small
        >允许绝对误差 {{ current.tolerance }}。作答只在本次页面中保留。</small
      >
      <div class="learn-actions">
        <button
          class="solid"
          type="submit"
          :disabled="attempted || !validPrediction"
        >
          提交预测并核对
        </button>
        <button
          v-if="!attempted && !visibleSteps"
          type="button"
          @click="expose"
        >
          先看第一步
        </button>
        <button v-if="attempted" type="button" @click="nextCase">
          换一个情景再测
        </button>
      </div>
    </form>
    <div v-if="attempted" class="math-score" role="status" aria-live="polite">
      <strong>计算得分 {{ correct ? 100 : 0 }} / 100</strong>
      <p>
        {{
          correct
            ? '这一步计算正确。'
            : '先核对下面第一步的量和公式，再继续计算。'
        }}{{
          independent
            ? ' 本次在查看结果前作答。'
            : ' 本情景已查看过计算，只记作练习核对。'
        }}
      </p>
      <p v-if="correct && independent && associated">已通过本次实验验证。</p>
    </div>
    <section v-if="visibleSteps" class="math-calculation" aria-label="分步核对">
      <h4>03　每次核对一步</h4>
      <ol>
        <li
          v-for="(step, index) in current.steps.slice(0, visibleSteps)"
          :key="index"
        >
          <strong>{{ step.label }}</strong><code>{{ step.value }}</code>
        </li>
      </ol>
      <div class="learn-actions">
        <button
          v-if="visibleSteps < current.steps.length"
          type="button"
          @click="expose"
        >
          核对下一步 · {{ visibleSteps + 1 }} / {{ current.steps.length }}
        </button>
      </div>
      <div v-if="visibleSteps === current.steps.length" class="math-result">
        <strong>{{ current.result }}</strong>
        <p>{{ current.explanation }}</p>
      </div>
    </section>
    <div class="learn-actions">
      <button type="button" @click="compare">
        {{ showComparison ? '收起条件对照' : '查看两种条件的对照' }}
      </button>
    </div>
    <section
      v-if="showComparison"
      class="math-comparison"
      aria-label="固定题设条件对照"
    >
      <p>
        只对照同一实验的预设条件。查看后，这两个情景后续作答均作为练习核对。
      </p>
      <label
        >对照条件<select v-model="otherId" aria-label="选择对照情景">
          <option
            v-for="item in lab.cases.filter((item) => item.id !== current.id)"
            :key="item.id"
            :value="item.id"
          >
            {{ item.label }}
          </option>
        </select></label
      >
      <div class="math-pair">
        <article v-for="(item, index) in [current, other]" :key="index">
          <strong>{{ item.label }}</strong>
          <p>{{ item.input }}</p>
          <p>{{ item.result }}</p>
          <small>{{ item.assumption }}</small>
        </article>
      </div>
    </section>
    <section v-if="visibleSteps || showComparison" class="math-ai">
      <h4>04　让 AI 解释一个现象</h4>
      <label
        >我的一步推导（选填）<textarea
          v-model="notes"
          rows="3"
          maxlength="300"
          placeholder="写下公式、代入或还不确定的一步"
        ></textarea>
      </label>
      <label class="math-consent"
        ><input v-model="share" type="checkbox" /> 我同意在 AI
        问题预览中加入本次预测和推导</label
      >
      <div class="learn-actions">
        <button type="button" @click="ask">预览 AI 实验辅导问题</button>
      </div>
      <small
        >默认只准备公开题设和计算结果。打开预览后，主动发送才调用免费
        AI。查看辅导材料后，本情景只记作练习核对。AI 点评供参考。</small
      >
    </section>
    <nav class="math-materials" aria-label="实验来源">
      <a :href="lab.notebook" target="_blank" rel="noopener"
        >打开完整 Notebook ↗</a
      ><a
        v-for="source in lab.lessons"
        :key="source.url"
        :href="source.url"
        target="_blank"
        rel="noopener"
        >{{ source.title }} ↗</a
      ><a href="/math-for-llms/code/tutor-lab.py" download>下载微实验 Python</a>
    </nav>
    <p class="math-notice">
      表中数据由配套 Python 脚本预先计算。可以下载复算，或打开完整 Notebook
      修改输入后在站内运行。
    </p>
  </section>
</template>

<style scoped>
.math-workshop {
  display: grid;
  gap: 14px;
  margin: 18px 0;
}
.math-workshop p {
  margin: 8px 0;
}
.math-workshop h4 {
  margin: 4px 0 8px;
}
.math-workshop small,
.math-notice {
  color: var(--vp-c-text-2);
  font-size: 13px;
}
.math-inputs,
.math-pair {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.math-workshop label {
  display: grid;
  gap: 5px;
  font-size: 14px;
}
.math-workshop :is(input:not([type='checkbox']), select, textarea) {
  width: 100%;
  min-width: 0;
  padding: 9px 11px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
  font-size: 16px;
  line-height: 1.6;
}
.math-workshop :is(button, input, select, textarea):focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 3px;
}
.math-workshop input:disabled {
  opacity: 0.7;
}
.math-condition,
.math-scope,
.math-result,
.math-score,
.math-pair article {
  padding: 14px 16px;
  border-radius: 10px;
  background: var(--vp-c-bg-soft);
  overflow-wrap: anywhere;
}
.math-score {
  border: 1px solid var(--vp-c-divider);
}
.math-score strong {
  color: var(--vp-c-brand-1);
  font-size: 19px;
}
.math-eyebrow {
  color: var(--vp-c-brand-1);
  font-size: 13px;
  font-weight: 650;
}
.math-calculation ol {
  padding-left: 22px;
}
.math-calculation li {
  margin: 12px 0;
}
.math-calculation code {
  display: block;
  margin-top: 5px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-size: 14px;
  color: var(--vp-c-text-1);
}
.math-workshop .math-consent {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 10px;
  font-size: 13px;
}
.math-consent input {
  margin-top: 5px;
  flex-shrink: 0;
}
.math-materials {
  display: flex;
  gap: 8px 18px;
  flex-wrap: wrap;
  padding-top: 8px;
  border-top: 1px solid var(--vp-c-divider);
  font-size: 13px;
}
.math-workshop a {
  color: var(--vp-c-brand-1);
}
.math-scope a {
  display: block;
  margin: 5px 0;
}
@media (max-width: 540px) {
  .math-inputs,
  .math-pair {
    grid-template-columns: 1fr;
  }
}
</style>
