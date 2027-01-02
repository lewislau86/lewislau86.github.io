import type { Query, Source } from './readerSearch'
import type { PrivateSession } from './privateReader'
import { checkedGrade, answerLimit } from '../../../../workers/reader-ai/grading.mjs'

export interface SelectionContext {
  title: string
  book: string
  quote: string
  before: string
  after: string
}
export type TutorMode = 'explain' | 'guide' | 'socratic' | 'exam' | 'lab'
export interface TutorOptions { mode: TutorMode; learningHint?: string; shareLearningHint?: boolean }
export function tutorPayload(options?: TutorOptions) {
  if (!options) return {}
  const modes: TutorMode[] = ['explain', 'guide', 'socratic', 'exam', 'lab']
  if (!modes.includes(options.mode)) throw new Error('请选择有效的教学方式。')
  const hint = options.shareLearningHint === true ? options.learningHint?.slice(0, 600) : undefined
  return { tutorMode: options.mode, ...(hint ? { shareLearningHint: true, learningHint: hint } : {}) }
}
export interface Turn { question: string; answer: string }

const endpoint = 'https://lewis-reader-ai.lewislau86.workers.dev'
// Public Turnstile site key. The corresponding secret only exists on the Worker.
const sitekey = '0x4AAAAAAHNQEn4h_jTmpTTT'
interface Turnstile {
  render: (target: HTMLElement, options: Record<string, unknown>) => string
  remove: (id: string) => void
}
let loader: Promise<Turnstile> | undefined

function loadTurnstile() {
  if (!loader) {
    loader = new Promise<Turnstile>((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
      script.async = true
      script.onload = () => {
        const api = (window as Window & { turnstile?: Turnstile }).turnstile
        if (api) resolve(api)
        else reject(new Error('无法初始化验证组件。'))
      }
      script.onerror = () => {
        script.remove()
        loader = undefined
        reject(new Error('无法加载 Cloudflare 验证组件，请检查网络或拦截设置。'))
      }
      document.head.appendChild(script)
    })
  }
  return loader
}

// Each token is short lived and single use. Never reuse one for a follow-up.
export async function verify(target: HTMLElement, signal: AbortSignal) {
  const api = await new Promise<Turnstile>((resolve, reject) => {
    const abort = () => reject(signal.reason)
    signal.addEventListener('abort', abort, { once: true })
    loadTurnstile().then(resolve, reject).finally(() => signal.removeEventListener('abort', abort))
  })
  signal.throwIfAborted()
  let id: string | undefined
  let resolve!: (value: string) => void
  let reject!: (error: unknown) => void
  const promise = new Promise<string>((ok, fail) => { resolve = ok; reject = fail })
  const cancel = () => reject(signal.reason)
  const fail = () => reject(new Error('验证未完成，请检查网络并重试。'))
  signal.addEventListener('abort', cancel, { once: true })
  try {
    id = api.render(target, {
      sitekey, action: 'reader_ask', appearance: 'interaction-only', size: target.clientWidth < 300 ? 'compact' : 'flexible',
      theme: document.documentElement.classList.contains('dark') ? 'dark' : 'light',
      callback: resolve, 'error-callback': fail, 'expired-callback': fail, 'timeout-callback': fail,
    })
    return await promise
  } finally {
    signal.removeEventListener('abort', cancel)
    if (id !== undefined) api.remove(id)
  }
}

// A fixed task, independent of chat history, private providers and retrieved text.
export async function quantTask(prompt: string, target: HTMLElement, signal: AbortSignal) {
  const task = JSON.parse(prompt)
  const token = await verify(target, signal)
  signal.throwIfAborted()
  const response = await fetch(endpoint + '/quant', {
    method: 'POST', signal, credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token, task }),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) throw Error(data?.error || '模型暂时不可用，仍可在本机研究。')
  return { raw: JSON.stringify(data), remaining: response.headers.get('X-Questions-Remaining') }
}

// Separate from chat: no selection, learning profile, conversation, or private provider.
export async function gradeAnswer(hash: string, cardId: string, draft: string, token: string, signal: AbortSignal) {
  const answer = draft.trim()
  if (!answer || answer.length > answerLimit) throw new Error('请检查作答长度。')
  const response = await fetch(endpoint + '/grade', {
    method: 'POST', signal, credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ hash, cardId, answer, token }),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(data?.error || '评分暂时不可用，请稍后重试。')
  const grade = checkedGrade(data)
  if (!grade || data.total !== grade.total) throw new Error('评分不完整，请稍后重试。')
  return { ...grade, remaining: response.headers.get('X-Questions-Remaining') }
}

export async function chat(context: SelectionContext, question: string, history: Turn[], access: string | PrivateSession,
  signal: AbortSignal, append: (s: string) => void, sourceIds?: string[], tutor?: TutorOptions) {
  if (tutor && typeof access !== 'string') throw new Error('教学模式使用免费模型，请切回免费模型。')
  const { title, book, quote, before, after } = context
  const body = JSON.stringify({ ...tutorPayload(tutor), title, book, quote, before, after, question, sourceIds,
    token: typeof access === 'string' ? access : undefined,
    history: history.slice(-4).map(t => ({ question: t.question, answer: t.answer.slice(0, 1200) })) })
  const response = typeof access !== 'string' ? await access.ask(body, signal) : await fetch(endpoint + '/ask', {
    method: 'POST', signal, credentials: 'omit', referrerPolicy: 'no-referrer',
    headers: { 'Content-Type': 'application/json' }, body,
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(error?.error || '助教暂时无法回答，请稍后重试。')
  }
  if (!response.body) throw new Error('没有收到回答。')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let complete = false
  let truncated = false
  let hasText = false
  try {
    while (!complete) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const lines = buffer.split('\n')
      buffer = done ? '' : lines.pop()!
      for (const line of lines) {
        if (!line.startsWith('data:')) continue
        const data = line.slice(5).trim()
        if (data === '[DONE]') { complete = true; break }
        if (!data) continue
        const event = JSON.parse(data)
        if (event.error) throw new Error('模型服务中断，请稍后重试。')
        // Workers AI may send either native or OpenAI-compatible events. Ignore reasoning.
        const choice = event.choices?.[0]
        const part = choice?.delta?.content ?? event.response
        if (choice?.finish_reason === 'length') truncated = true
        if (typeof part === 'string' && part) {
          append(part)
          hasText = true
        }
      }
      if (done) break
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
  if (!complete || !hasText) throw new Error('回答未完整返回，请重试。')
  return { truncated, remaining: response.headers.get('X-Questions-Remaining') }
}

// A panel allows only one request at a time. Drop the index on close or abort.
export function createLookup() {
  let worker: Worker | undefined
  function close() {
    worker?.terminate()
    worker = undefined
  }
  function retrieve(query: Query, signal: AbortSignal) {
    return new Promise<Source[]>((resolve, reject) => {
      signal.throwIfAborted()
      worker ??= new Worker(new URL('./readerSearch.worker.ts', import.meta.url), { type: 'module' })
      const cancel = () => { close(); reject(signal.reason) }
      signal.addEventListener('abort', cancel, { once: true })
      worker.onmessage = ({ data }) => {
        signal.removeEventListener('abort', cancel)
        if (data.error) reject(new Error(data.error))
        else resolve(data.sources)
      }
      worker.onerror = () => {
        signal.removeEventListener('abort', cancel)
        close()
        reject(new Error('无法启动本地检索，请刷新页面重试。'))
      }
      worker.postMessage(query)
    })
  }
  return { retrieve, close }
}

export function checkCitations(text: string, count: number) {
  let invalid = false
  let cited = false
  // Keep code samples and TeX (including matrix indices) intact.
  const answer = text.replace(/```[\s\S]*?```|`[^`\n]*`|\$\$[\s\S]*?\$\$|\$[^$\n]+\$|\[(\d+(?:\s*[,，]\s*\d+)*)\]/g,
    (raw, group) => {
      if (!group) return raw
      return group.split(/[,，]/).map((n: string) => {
        if (+n < 1 || +n > count) { invalid = true; return '' }
        cited = true
        return '[' + Number(n) + ']'
      }).join('')
    })
  return { answer, warning: invalid ? '已移除无法核对的引用编号，请对照原文。'
    : cited ? '' : '这条回答没有标明出处，请对照检索原文。' }
}
