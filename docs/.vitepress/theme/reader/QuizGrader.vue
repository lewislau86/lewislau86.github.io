<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  nextTick,
  onBeforeUnmount,
  ref,
  watch,
} from 'vue'
import { answerLimit } from '../../../../workers/reader-ai/grading.mjs'
import { gradeAnswer, verify } from './readerAi'
import { gradeMathAnswer } from '../learning/mathGrade'
const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))

const props = defineProps<{
  hash?: string
  cardId?: string
  mathId?: string
  answer: string
}>()
const emit = defineEmits<{ graded: [] }>()
const answer = computed(() => props.answer.trim())
const tooLong = computed(() => answer.value.length > answerLimit)
const widget = ref<HTMLElement>()
const feedback = ref<HTMLElement>()
const grade = ref<Awaited<ReturnType<typeof gradeAnswer>>>()
const status = ref('')
const error = ref('')
let active: AbortController | undefined

function reset() {
  active?.abort()
  active = undefined
  status.value = error.value = ''
  grade.value = undefined
}
watch(
  [answer, () => props.hash, () => props.cardId, () => props.mathId],
  reset,
  { flush: 'sync' },
)
onBeforeUnmount(reset)

async function submit() {
  if (active || !answer.value || tooLong.value || grade.value || !widget.value)
    return
  const current = (active = new AbortController())
  const { signal } = current
  const { hash, cardId, mathId } = props
  const draft = answer.value
  const timer = setTimeout(() => current.abort(), 90000)
  error.value = ''
  status.value = '正在验证，请按提示操作…'
  try {
    await nextTick()
    signal.throwIfAborted()
    widget.value!.scrollIntoView({ block: 'nearest' })
    const token = await verify(widget.value!, signal)
    signal.throwIfAborted()
    status.value = '正在对照题目与评分要点评阅…'
    const result = mathId
      ? await gradeMathAnswer(mathId, draft, token, signal)
      : await gradeAnswer(hash!, cardId!, draft, token, signal)
    signal.throwIfAborted()
    grade.value = result
    emit('graded')
    await nextTick()
    feedback.value?.scrollIntoView({ block: 'nearest' })
  } catch (cause) {
    if (active !== current) return
    error.value = signal.aborted
      ? '评分超时，请重试。'
      : cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message
        : '无法连接评分服务，请检查网络。'
  } finally {
    clearTimeout(timer)
    if (active === current) {
      status.value = ''
      active = undefined
    }
  }
}
</script>

<template>
  <div class="grader">
    <div v-if="!grade" class="grade-actions">
      <button
        v-if="!status"
        type="button"
        class="grade-submit"
        :disabled="!answer || tooLong"
        aria-describedby="grade-notice"
        @click="submit"
      >
        AI 评分
      </button>
      <button v-else type="button" class="cancel" @click="reset">
        取消评分
      </button>
      <slot />
    </div>
    <div v-if="!grade" id="grade-notice" class="ai-muted">
      <template v-if="tooLong"
        >评分最多支持 {{ answerLimit }} 字，请先缩短作答。</template
      >
      <template v-else
        >点击「AI 评分」才会把本题作答发给
        Cloudflare，计入免费额度。请勿填写敏感信息。</template
      >
    </div>
    <div v-if="status" role="status">{{ status }}</div>
    <div ref="widget" class="grade-verification"></div>
    <div v-if="error" class="ai-error" role="alert">
      {{ error }}仍可对照教材自评。
    </div>
    <section
      v-if="grade"
      ref="feedback"
      class="grade-result"
      role="status"
      aria-label="AI 评分结果"
    >
      <div class="grade-head">
        <div>
          <strong>{{ grade.total }}</strong> / 100
        </div>
        <span>AI 评分 · 仅供参考</span>
      </div>
      <div class="grade-bar" aria-hidden="true">
        <i :style="{ width: grade.total + '%' }"></i>
      </div>
      <div class="grade-parts">
        <span>核心判断 {{ grade.core }}/60</span
        ><span>依据与完整性 {{ grade.reason }}/40</span>
      </div>
      <p v-if="mathId" class="ai-muted">
        数学评阅会检查本题要求的结论、推导与条件。AI
        反馈不等同于形式化证明，代码仅作阅读点评。
      </p>
      <dl>
        <template v-if="grade.total > 0"
          ><dt>答对的部分</dt>
          <dd>
            <ReaderAnswer v-if="mathId" :text="grade.correct" /><template
              v-else
              >{{ grade.correct }}</template
            >
          </dd></template
        >
        <template v-if="grade.total < 100"
          ><dt>需要补充或修正</dt>
          <dd>
            <ReaderAnswer v-if="mathId" :text="grade.missing" /><template
              v-else
              >{{ grade.missing }}</template
            >
          </dd></template
        >
        <dt>{{ grade.total === 100 ? '延伸思考' : '改进建议' }}</dt>
        <dd>
          <ReaderAnswer v-if="mathId" :text="grade.suggestion" /><template
            v-else
            >{{ grade.suggestion }}</template
          >
        </dd>
      </dl>
      <div class="ai-muted">
        修改作答可重新评分，分数不计入掌握度。<span
          v-if="grade.remaining !== null"
          >今日 AI 剩余 {{ grade.remaining }} 次。</span
        >
      </div>
    </section>
  </div>
</template>

<style scoped>
.grader {
  margin-bottom: 14px;
}
.grade-actions,
.grade-head,
.grade-parts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 14px;
}
.grade-submit {
  color: var(--vp-c-bg);
  background: var(--vp-c-brand-1);
  border-radius: 9px;
  font-weight: 600;
  padding: 7px 16px;
}
.grade-submit:disabled {
  opacity: 0.5;
}
.cancel {
  color: var(--vp-c-brand-1);
  font-weight: 600;
}
.ai-muted {
  margin: 8px 0 0;
}
.grade-verification {
  overflow-x: auto;
  scroll-margin-block-end: 90px;
}
.grade-result {
  padding: 12px 15px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  scroll-margin-block: 14px;
}
.grade-head {
  color: var(--vp-c-text-2);
  font-size: 13px;
}
.grade-head strong {
  font-size: 29px;
  line-height: 1.3;
  color: var(--vp-c-brand-1);
  font-weight: 680;
}
.grade-bar {
  background: var(--vp-c-default-soft);
  height: 5px;
  border-radius: 5px;
  margin: 8px 0;
}
.grade-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--vp-c-brand-1);
}
.grade-parts {
  color: var(--vp-c-text-2);
  font-size: 12px;
}
dt {
  font-weight: 600;
  margin-top: 10px;
}
dd {
  font-size: 13px;
  margin: 0;
}
</style>
