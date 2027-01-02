<script setup lang="ts">
import { defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vitepress'
import { chat, verify, type SelectionContext, type Turn } from './readerAi'
import { page, persist } from './store'
import './assistant.css'

const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))
const props = defineProps<{ selection: SelectionContext }>()
const emit = defineEmits<{ close: [] }>()
const route = useRoute()
const modal = ref<HTMLDialogElement>()
const scroll = ref<HTMLElement>()
const widget = ref<HTMLElement>()
const input = ref<HTMLTextAreaElement>()
const question = ref('')
const context = ref(true)
const status = ref('')
const error = ref('')
const remaining = ref<string | null>(null)
const turns = ref<(Turn & { saved?: boolean; complete?: boolean; truncated?: boolean })[]>([])
let controller: AbortController | undefined
const actions = [
  ['通俗解释', '请用初学者能听懂的话解释选文。'],
  ['举个例子', '请用一个具体的小例子说明选文。'],
  ['逐步推导', '请解释每个符号，逐步推导选文涉及的公式。'],
  ['代码演示', '请给出最小的 Python 示例并解释预期结果。'],
  ['前置知识', '理解这段话需要哪些前置知识？请按顺序简要讲解。'],
]
const valid = props.selection.quote.length > 0 && props.selection.quote.length <= 2000

// On mobile the on-screen keyboard changes the visible area, not the layout viewport.
function fitViewport() {
  const view = window.visualViewport
  if (!view || !modal.value) return
  modal.value.style.setProperty('--ai-height', view.height + 'px')
  modal.value.style.setProperty('--ai-offset', view.offsetTop + 'px')
}

onMounted(() => {
  fitViewport()
  window.visualViewport?.addEventListener('resize', fitViewport)
  window.visualViewport?.addEventListener('scroll', fitViewport)
  modal.value?.showModal()
  if (valid && matchMedia('(pointer: fine)').matches) input.value?.focus()
})
onBeforeUnmount(() => {
  window.visualViewport?.removeEventListener('resize', fitViewport)
  window.visualViewport?.removeEventListener('scroll', fitViewport)
  controller?.abort()
  modal.value?.close()
})

function follow(force = false) {
  const el = scroll.value
  if (!el || (!force && el.scrollHeight - el.scrollTop - el.clientHeight > 90)) return
  nextTick(() => { el.scrollTop = el.scrollHeight })
}

async function send(value: string) {
  const q = value.trim()
  if (!q || status.value || !valid || q.length > 600) return
  const request = controller = new AbortController()
  let timeout = false
  const timer = setTimeout(() => { timeout = true; request.abort() }, 90000)
  const history = turns.value.filter(t => t.complete)
  error.value = ''
  question.value = ''
  turns.value.push({ question: q, answer: '' })
  const turn = turns.value[turns.value.length - 1]
  status.value = '正在验证访问…'
  follow(true)
  try {
    const token = await verify(widget.value!, request.signal)
    request.signal.throwIfAborted()
    status.value = '正在阅读选文…'
    const material = context.value ? props.selection : { ...props.selection, before: '', after: '' }
    const result = await chat(material, q, history, token, request.signal, s => {
      status.value = '正在回答…'
      turn.answer += s
      follow()
    })
    turn.complete = true
    turn.truncated = result.truncated
    remaining.value = result.remaining
  } catch (err) {
    if (!turn.answer) turns.value.pop()
    question.value = q
    error.value = timeout ? '等待超时，请重试。' : request.signal.aborted ? '已停止回答。'
      : err instanceof TypeError ? '无法连接助教，请检查网络后重试。'
      : err instanceof Error ? err.message : '助教暂时不可用。'
  } finally {
    clearTimeout(timer)
    status.value = ''
    controller = undefined
    follow()
  }
}

function save(index: number) {
  const turn = turns.value[index]
  if (!turn.complete || turn.saved) return
  const entry = page(route.path, props.selection.title)
  const note = ['选文：' + props.selection.quote, '提问：' + turn.question, 'AI 助教：' + turn.answer].join('\n')
  const old = entry.note
  const updated = entry.noteUpdated
  entry.note = [old, note].filter(Boolean).join('\n\n')
  entry.noteUpdated = Date.now()
  if (!persist()) {
    entry.note = old
    entry.noteUpdated = updated
    error.value = '本机存储不可用，请复制回答后保存。'
    return
  }
  turn.saved = true
}
function keydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
    e.preventDefault()
    send(question.value)
  }
}
</script>

<template>
  <dialog ref="modal" class="reader-ai reader-ignore" aria-labelledby="ai-title"
    @close="emit('close')" @click.self="emit('close')">
    <div class="ai-panel">
      <header class="ai-head">
        <svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M10 4c.9 6 2 7 8 8-6 1-7.1 2-8 8-1-6-2-7-8-8 6-1 7-2 8-8Z M19 2v5m-2.5-2.5h5"/>
        </svg>
        <h2 id="ai-title">AI 助教</h2>
        <button type="button" aria-label="关闭 AI 助教" @click="emit('close')">×</button>
      </header>

      <div ref="scroll" class="ai-scroll">
        <div class="ai-chapter">{{ selection.title }}</div>
        <blockquote v-if="selection.quote">{{ selection.quote }}</blockquote>
        <p v-if="!valid" class="ai-error">
          {{ selection.quote ? '选文超过 2,000 字，请重新选择短一些的段落。' : '请选取正文文字，公式图片和交互图暂不支持。' }}
        </p>
        <template v-else>
          <details class="ai-context">
            <summary>{{ context ? '包含附近正文' : '仅发送选文和标题' }} · 查看范围</summary>
            <label><input v-model="context" type="checkbox" :disabled="!!status || !!turns.length" /> 附带前后各最多 280 字</label>
            <p v-if="context"><span>{{ selection.before }}</span><mark>{{ selection.quote }}</mark><span>{{ selection.after }}</span></p>
          </details>
          <template v-if="!turns.length">
            <h3>想怎么理解这段话？</h3>
            <div class="ai-actions">
              <button v-for="[label, prompt] in actions" :key="label" type="button" @click="send(prompt)">{{ label }}</button>
            </div>
            <p class="ai-muted">点击上方选项或发送问题后，Cloudflare 会验证访问并处理选文、书名、章节、所选上下文和最近 4 轮对话。不会读取私人笔记。关闭即清除本次对话，手动保存的回答留在本机。</p>
          </template>
          <article v-for="(turn, index) in turns" :key="index" class="ai-turn">
            <p class="ai-question">{{ turn.question }}</p>
            <ReaderAnswer v-if="turn.complete" :text="turn.answer" />
            <div v-else class="ai-stream">{{ turn.answer }}</div>
            <p v-if="turn.truncated" class="ai-muted">已到单次回答长度上限，可追问「请继续」。</p>
            <button v-if="turn.complete" type="button" class="ai-save" :disabled="turn.saved"
              @click="save(index)">{{ turn.saved ? '已保存到本章笔记' : '存入本章笔记' }}</button>
          </article>
        </template>
        <p v-if="status" class="ai-muted" role="status">{{ status }}</p>
      </div>

      <footer v-if="valid" class="ai-footer">
        <div ref="widget" class="ai-verify"></div>
        <p v-if="error" role="alert" class="ai-error">{{ error }}</p>
        <form @submit.prevent="send(question)">
          <textarea ref="input" v-model="question" maxlength="600" rows="2" aria-label="向 AI 助教提问"
            :disabled="!!status" :placeholder="turns.length ? '继续追问…' : '输入你的问题…'" @keydown="keydown" />
          <button v-if="status" type="button" @click="controller?.abort()">停止</button>
          <button v-else type="submit" :disabled="!question.trim()">发送</button>
        </form>
        <div class="ai-footnote"><span>回答由 AI 生成，请核对关键结论。</span><span v-if="remaining !== null">此网络今日剩 {{ remaining }} 次</span></div>
      </footer>
    </div>
  </dialog>
</template>
