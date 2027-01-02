<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useRoute } from 'vitepress'
import ReaderSources from './ReaderSources.vue'
import type { Source } from './readerSearch'
import { chat, checkCitations, createLookup, verify, type SelectionContext, type Turn, type TutorMode } from './readerAi'
import { connectPrivate, type PrivateSession } from './privateReader'
import { page, persist } from './store'
import './assistant.css'

const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))
const props = defineProps<{ selection: SelectionContext; lookup?: boolean; noSave?: boolean; initialMode?: TutorMode; initialQuestion?: string; learningHint?: string; lessons?: string[]; allowStrategy?: boolean }>()
const emit = defineEmits<{ close: []; strategy: [code: string] }>()
function strategyDraft(answer:string) {
  const block=answer.match(/\x60{3}(?:python|py)\s*\n([\s\S]*?)\x60{3}/i)?.[1]?.trim()
  return block && block.length<=4096 && block.includes('def indicator(') && block.includes('def signal(') ? block : ''
}
const route = useRoute()
const modal = ref<HTMLDialogElement>()
const scroll = ref<HTMLElement>()
const widget = ref<HTMLElement>()
const input = ref<HTMLTextAreaElement>()
const showLogin = ref(false)
const session = shallowRef<PrivateSession>()
const privateMode = ref(false)
const signingIn = ref(false)
const tutorMode = ref<TutorMode>(props.initialMode ?? 'explain')
const teaching = computed(() => !!props.initialMode || tutorMode.value !== 'explain')
const shareLearningHint = ref(false)
const tutorModes: { id: TutorMode; label: string; description: string }[] = [
  { id: 'explain', label: '讲解', description: '解释概念、给出例子，再检查理解。' },
  { id: 'guide', label: '导学', description: '梳理前置知识，安排下一步学习。' },
  { id: 'socratic', label: '引导', description: '一次一个问题，用提示帮助你自己推导。' },
  { id: 'exam', label: '考官', description: '先出题，作答后再给反馈。AI 建议不会计入掌握度。' },
  { id: 'lab', label: '实验', description: '指导已有实验，分析你主动提供的结果。' },
]
const mode = computed(() => privateMode.value ? 'private' : 'free:' + tutorMode.value)
const drafts = ref<Record<string, string>>({ [mode.value]: (props.initialQuestion ?? '').slice(0, 600) })
const question = computed({
  get: () => drafts.value[mode.value] ?? '',
  set: value => { drafts.value[mode.value] = value },
})
const context = ref(true)
const across = ref(!!props.lookup)
const search = createLookup()
const examples = props.selection.title === '量化实验室' ? [
  '为什么信号要等到次日开盘执行？','用时间切分怎样检查过拟合？','手续费为什么会影响持仓数量？'
] : [
  '注意力为什么要除以根号 d？',
  'KV Cache 缓存了什么？',
  'Agentgateway 如何审核工具调用？',
]
const status = ref('')
const error = ref('')
const remaining = ref<string | null>(null)
type Answer = Turn & { saved?: boolean; complete?: boolean; truncated?: boolean; sources?: Source[]; warning?: string }
const conversations = ref<Record<string, Answer[]>>({})
const turns = computed(() => conversations.value[mode.value] ??= [])
let controller: AbortController | undefined
const actions = [
  ['通俗解释', '请用初学者能听懂的话解释选文。'],
  ['举个例子', '请用一个具体的小例子说明选文。'],
  ['逐步推导', '请解释每个符号，逐步推导选文涉及的公式。'],
  ['代码演示', '请给出最小的 Python 示例并解释预期结果。'],
  ['前置知识', '理解这段话需要哪些前置知识？请按顺序简要讲解。'],
]
const valid = props.lookup || (props.selection.quote.length > 0 && props.selection.quote.length <= 2000)

// On mobile the on-screen keyboard changes the visible area, not the layout viewport.
function fitViewport() {
  const view = window.visualViewport
  if (!view || !modal.value) return
  modal.value.style.setProperty('--ai-height', view.height + 'px')
  modal.value.style.setProperty('--ai-offset', view.offsetTop + 'px')
}

onMounted(() => {
  showLogin.value = !teaching.value && new URLSearchParams(location.search).get('assistant') === 'private'
  try { showLogin.value ||= !teaching.value && sessionStorage.getItem('reader-show-login') === '1' } catch {}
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
  session.value?.close()
  search.close()
  modal.value?.close()
})

function chooseTutor(value: TutorMode) {
  if (status.value) return
  useFree()
  tutorMode.value = value
  showLogin.value = false
  shareLearningHint.value = false
  error.value = ''
}

async function login() {
  if (status.value || session.value) return
  controller = new AbortController()
  signingIn.value = true
  status.value = '请在新窗口完成邮箱验证，登录后保留该窗口。'
  error.value = ''
  try {
    session.value = await connectPrivate(controller.signal, () => {
      session.value = undefined
      error.value = '专属连接已断开，请重新登录或切换到免费模型。'
    })
    privateMode.value = true
    remaining.value = null
    follow(true)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '无法登录，请重试。'
  } finally {
    status.value = ''
    signingIn.value = false
    controller = undefined
  }
}

function useFree() {
  if (status.value) return
  session.value?.close()
  privateMode.value = false
  remaining.value = null
  error.value = ''
  follow(true)
}

function follow(force = false) {
  const el = scroll.value
  if (!el || (!force && el.scrollHeight - el.scrollTop - el.clientHeight > 90)) return
  nextTick(() => { el.scrollTop = el.scrollHeight })
}

async function send(value: string, local = false) {
  const q = value.trim()
  if (!q || status.value || !valid || q.length > 600) return
  if (privateMode.value && !session.value && !local) {
    error.value = '请先重新登录，或切换到免费模型。'
    return
  }
  const request = controller = new AbortController()
  let timeout = false
  const timer = setTimeout(() => { timeout = true; request.abort() }, 90000)
  const history = turns.value.filter(t => t.complete)
  error.value = ''
  if (!local) question.value = ''
  const last = turns.value[turns.value.length - 1]
  if (!last?.complete && !last?.answer && last?.question === q) turns.value.pop()
  turns.value.push({ question: q, answer: '' })
  const turn = turns.value[turns.value.length - 1]
  status.value = across.value ? '正在检索原文…' : '正在验证访问…'
  follow(true)
  try {
    if (across.value) {
      turn.sources = await search.retrieve({
        question: actions.some(a => a[1] === q) ? '' : q, path: route.path, quote: props.selection.quote,
        lessons: q === props.initialQuestion?.trim() ? props.lessons?.slice() : undefined,
        previous: history.slice(-2).map(t => t.question).join(' '),
      }, request.signal)
      request.signal.throwIfAborted()
      if (!turn.sources.length) {
        question.value = q
        return
      }
      if (local || !turn.sources.some(s => s.text)) return
      status.value = '正在验证访问…'
    }
    const access = privateMode.value ? session.value : await verify(widget.value!, request.signal)
    if (!access) throw new Error('请重新登录后再提问。')
    request.signal.throwIfAborted()
    status.value = across.value ? '正在核对原文…' : '正在阅读选文…'
    const material = context.value ? props.selection : { ...props.selection, before: '', after: '' }
    const tutor = privateMode.value ? undefined : {
      mode: tutorMode.value, shareLearningHint: shareLearningHint.value, learningHint: props.learningHint,
    }
    shareLearningHint.value = false
    const result = await chat(material, q, history, access, request.signal, s => {
      status.value = '正在回答…'
      turn.answer += s
      follow()
    }, turn.sources?.filter(s => s.text).map(source => source.id), tutor)
    if (turn.sources) Object.assign(turn, checkCitations(turn.answer, turn.sources.filter(s => s.text).length))
    turn.complete = true
    turn.truncated = result.truncated
    remaining.value = result.remaining
  } catch (err) {
    if (!turn.answer && !turn.sources) turns.value.pop()
    if (turn.answer && turn.sources) Object.assign(turn, checkCitations(turn.answer, turn.sources.filter(s => s.text).length))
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
  const refs = turn.sources?.map((s, i) => '[' + (i + 1) + '] ' + s.book + ' · ' + s.section + ' ' + location.origin + s.url)
  const note = [props.selection.quote && '选文：' + props.selection.quote, '提问：' + turn.question,
    'AI 助教：' + turn.answer, turn.warning, ...(refs ?? [])].filter(Boolean).join('\n')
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

      <div v-if="showLogin && !teaching && valid" class="ai-provider">
        <span>{{ privateMode ? (session ? 'GPT 6.3 · 已连接' : 'GPT 6.3 · 连接已断开') : 'Cloudflare · 免费' }}</span>
        <button v-if="!session" type="button" :disabled="!!status" @click="login">
          {{ privateMode ? '重新登录' : '登录 GPT 6.3' }}
        </button>
        <button v-if="privateMode" type="button" :disabled="!!status" @click="useFree">切回免费模型</button>
      </div>

      <div ref="scroll" class="ai-scroll">
        <div v-if="!props.lookup" class="ai-chapter">{{ selection.title }}</div>
        <blockquote v-if="selection.quote">{{ selection.quote }}</blockquote>
        <p v-if="!valid" class="ai-error">
          {{ selection.quote ? '选文超过 2,000 字，请重新选择短一些的段落。' : '请选取正文文字，公式图片和交互图暂不支持。' }}
        </p>
        <template v-else>
          <details v-if="!props.lookup" class="ai-context">
            <summary>{{ context ? '包含附近正文' : '仅发送选文和标题' }} · 查看范围</summary>
            <label><input v-model="context" type="checkbox" :disabled="!!status || !!turns.length" /> 附带前后各最多 280 字</label>
            <p v-if="context"><span>{{ selection.before }}</span><mark>{{ selection.quote }}</mark><span>{{ selection.after }}</span></p>
          </details>
          <div class="ai-tutor" aria-label="教学方式">
            <div class="ai-tutor-tabs">
              <button v-for="item in tutorModes" :key="item.id" type="button"
                :aria-pressed="tutorMode === item.id" :disabled="!!status" @click="chooseTutor(item.id)">{{ item.label }}</button>
            </div>
            <p>{{ tutorModes.find(item => item.id === tutorMode)?.description }} 各模式单独保留本次对话。</p>
          </div>
          <details v-if="learningHint" class="ai-context ai-learning-consent">
            <summary>可选分享学习摘要</summary>
            <p>{{ learningHint.slice(0, 600) }}</p>
            <label><input v-model="shareLearningHint" type="checkbox" :disabled="!!status" /> 本次提问向免费 AI 分享上面的摘要</label>
            <p>默认关闭。不读取私人笔记或其他学习记录，关闭窗口后清除授权。</p>
          </details>
          <div v-if="!props.lookup" class="ai-modes" aria-label="回答方式">
            <button type="button" :aria-pressed="!across" :disabled="!!status" @click="across = false">解释选文</button>
            <button type="button" :aria-pressed="across" :disabled="!!status" @click="across = true">跨书问答</button>
          </div>
          <div v-if="across" class="ai-scope">
            <strong>跨书问答</strong>
            <p>从全站课程中查找相关小节。点「查原文」只在本机搜索，不消耗 AI 额度。</p>
          </div>
          <template v-if="!turns.length">
            <h3>{{ props.lookup ? '想了解什么？' : '想怎么理解这段话？' }}</h3>
            <div v-if="props.lookup" class="ai-actions ai-examples">
              <button v-for="example in examples" :key="example" type="button"
                @click="question = example; input?.focus()">{{ example }}</button>
            </div>
            <div v-else class="ai-actions">
              <button v-for="[label, prompt] in actions" :key="label" type="button" @click="send(prompt)">{{ label }}</button>
            </div>
          </template>
          <article v-for="(turn, index) in turns" :key="index" class="ai-turn">
            <p class="ai-question">{{ turn.question }}</p>
            <ReaderAnswer v-if="turn.complete" :text="turn.answer" :sources="turn.sources?.filter(s => s.text)" />
            <div v-else-if="turn.answer" class="ai-stream">{{ turn.answer }}</div>
            <p v-if="turn.warning" class="ai-muted">{{ turn.warning }}</p>
            <ReaderSources v-if="turn.sources?.length" :sources="turn.sources" />
            <p v-else-if="turn.sources" class="ai-muted">没找到相关原文，试试补充具体术语或章节名。本次未调用 AI。</p>
            <p v-if="turn.truncated" class="ai-muted">已到单次回答长度上限，可追问「请继续」。</p>
            <button v-if="allowStrategy && turn.complete && !turn.truncated && strategyDraft(turn.answer)"
              class="ai-save" type="button" @click="emit('strategy',strategyDraft(turn.answer))">放入策略编辑器，暂不运行</button>
            <button v-if="turn.complete && !noSave && route.path !== '/'" type="button" class="ai-save" :disabled="turn.saved"
              @click="save(index)">{{ turn.saved ? '已保存到本章笔记' : '存入本章笔记' }}</button>
          </article>
        </template>
        <p v-if="status" class="ai-muted" role="status">{{ status }}</p>
      </div>

      <footer v-if="valid" class="ai-footer">
        <details class="ai-context ai-disclosure">
          <summary>{{ privateMode ? 'GPT 6.3 由 Whitzard 提供' : 'AI 请求由 Cloudflare 处理' }} · 查看发送范围</summary>
          <p>点击快捷问题、「问 AI」、「发送」或按回车后，Cloudflare 会验证访问，{{ privateMode ? '并向 Whitzard 发送' : '处理' }}问题、书名、章节、选文及所选上下文、检索原文和当前教学方式最近 4 轮对话。勾选分享后另含上方显示的学习摘要。不会读取私人笔记。关闭即清除本次对话。</p>
          <p v-if="privateMode">请保留登录窗口。切回免费模型只会断开连接。如需退出账号，请在登录窗口退出 Cloudflare Access。</p>
        </details>
        <div ref="widget" class="ai-verify"></div>
        <p v-if="error" role="alert" class="ai-error">{{ error }}</p>
        <form @submit.prevent="send(question)">
          <textarea ref="input" v-model="question" maxlength="600" rows="2" aria-label="向 AI 助教提问"
            :disabled="!!status" :placeholder="turns.length ? '继续追问…' : '输入你的问题…'" @keydown="keydown" />
          <button v-if="status" type="button" @click="controller?.abort()">{{ signingIn ? '取消登录' : '停止' }}</button>
          <template v-else>
            <button v-if="across" type="button" class="ai-local" :disabled="!question.trim()" @click="send(question, true)">查原文</button>
            <button type="submit" :disabled="!question.trim()">{{ across ? '问 AI' : '发送' }}</button>
          </template>
        </form>
        <div class="ai-footnote"><span>回答由 AI 生成，请核对关键结论。</span><span v-if="remaining !== null">{{ privateMode ? '此账号' : '此网络' }}今日剩 {{ remaining }} 次</span></div>
      </footer>
    </div>
  </dialog>
</template>
