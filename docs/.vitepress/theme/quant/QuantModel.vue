<script setup lang="ts">
import { ref, watch, onBeforeUnmount } from 'vue'
import { quantTask } from '../reader/readerAi'

const props = defineProps<{ prompt: string; buttonLabel: string; disabled?: boolean }>()
const emit = defineEmits<{ result: [string]; error: [string]; busy: [boolean] }>()
const target = ref<HTMLElement>()
const waiting = ref(false)
const remaining = ref<string | null>(null)
let current: AbortController | undefined

function cancel() {
  current?.abort()
  current = undefined
  waiting.value = false
  emit('busy', false)
}
onBeforeUnmount(cancel)
watch(() => [props.prompt, props.disabled], cancel, { flush: 'sync' })
async function send() {
  if (current || props.disabled || !target.value) return
  const call = (current = new AbortController())
  waiting.value = true
  emit('busy', true)
  const timeout = setTimeout(() => call.abort(), 80000)
  try {
    const response = await quantTask(props.prompt, target.value, call.signal)
    if (current === call && !call.signal.aborted) {
      remaining.value = response.remaining
      emit('result', response.raw)
    }
  } catch (e) {
    if (current === call) emit('error', call.signal.aborted ? '请求超时，请稍后重试。' : (e as Error).message)
  } finally {
    clearTimeout(timeout)
    if (current === call) cancel()
  }
}
</script>
<template>
  <div>
    <div ref="target"></div>
    <div class="ql-inline">
      <button v-if="waiting" class="ql-secondary" @click="cancel">取消 AI 请求</button>
      <button v-else class="ql-primary" :disabled="disabled" @click="send">{{ buttonLabel }}</button>
    </div>
    <small
      >　Cloudflare Workers AI · 每次占用 1 次助教额度{{
        remaining === null ? '' : ' · 今日剩余 ' + remaining + ' 次'
      }}</small
    >
  </div>
</template>
