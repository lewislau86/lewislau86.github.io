<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import QuantModel from './QuantModel.vue'
import { validateReview, type ReviewInput, type ArgumentReview } from './mentor'
import { download } from './review'
const props = defineProps<{ input: ReviewInput; disabled?: boolean }>()
const consent = ref(false),
  review = ref<ArgumentReview>(),
  status = ref('未评 · 尚未授权 AI 论证评阅。')
const titles: Record<string, string> = {
  hypothesis: '假设可证伪性',
  evidence: '证据与反例',
  validation: '复核计划',
}
const prompt = computed(() =>
  JSON.stringify({
    kind: 'argument-review',
    version: 1,
    ...props.input,
    rubric: { hypothesis: 5, evidence: 10, validation: 5 },
  }),
)
watch(
  () => JSON.stringify(props.input),
  () => {
    review.value = undefined
    consent.value = false
    status.value = '未评 · 作答或报告已变化，请重新授权评阅。'
  },
)
watch(consent, (yes) => {
  if (!yes) {
    review.value = undefined
    status.value = '未评 · 授权已撤销，已清除本页评阅。'
  }
})
function receive(raw: string) {
  if (!consent.value || props.disabled) return
  try {
    review.value = validateReview(raw, props.input)
    status.value = '已核对三项分值、对应原句、报告引用和追问格式。AI 判断仍需人工复核。'
  } catch (e) {
    review.value = undefined
    status.value = '未评 · ' + (e as Error).message
  }
}
function failure(message: string) {
  review.value = undefined
  status.value = '未评 · ' + message
}
</script>
<template>
  <section class="nq-mentor-review">
    <h3>AI 论证评阅 · 独立 20 分</h3>
    <p>
      报告中 net、walkMean、benchmark 是百分数，fee、slip 是单边 bp，exposure 是仓位百分数。假设 5
      分、证据与反例 10 分、复核计划 5 分。论证分与读数和结构分分开记录。先检查下方材料，去除不宜外发的信息。
    </p>
    <details>
      <summary>查看即将发送的材料</summary>
      <pre>{{ JSON.stringify(input, null, 2) }}</pre>
    </details>
    <label
      ><input type="checkbox" v-model="consent" :disabled="disabled" />
      我授权本次发送上方三段作答和报告摘要用于评阅（可取消）</label
    >
    <QuantModel
      v-if="consent && !disabled"
      :key="prompt"
      :prompt="prompt"
      button-label="发送并评阅论证"
      :disabled="disabled"
      @result="receive"
      @error="failure"
    />
    <p role="status">{{ status }}</p>
    <template v-if="review">
      <strong>论证得分 {{ review.criteria.reduce((n, c) => n + c.score, 0) }} / 20</strong>
      <div v-for="c in review.criteria" :key="c.id">
        <p>{{ titles[c.id] }} {{ c.score }} / {{ c.max }} · {{ c.reason }}</p>
        <blockquote>{{ c.quote }}</blockquote>
        <p>引用字段 · {{ c.evidence.map((e) => `${e.field} = ${e.value}`).join('；') }}</p>
      </div>
      <p>导师追问 · {{ review.followup }}</p>
      <button
        class="ql-secondary"
        @click="
          download('argument-review.json', JSON.stringify({ input, review, verification: status }, null, 2))
        "
      >
        导出论证评阅与验证结果
      </button>
    </template>
  </section>
</template>
<style scoped>
.nq-mentor-review pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  max-height: 260px;
  overflow: auto;
  font-size: 12px;
}
.nq-mentor-review blockquote {
  border-left: 3px solid var(--curve);
  padding-left: 12px;
  margin: 8px 0;
  overflow-wrap: anywhere;
}
</style>
