export interface SelectionContext {
  title: string
  book: string
  quote: string
  before: string
  after: string
}
export interface Turn { question: string; answer: string }

const endpoint = 'https://lewis-reader-ai.lewislau86.workers.dev/ask'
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
      sitekey, action: 'reader_ask', appearance: 'interaction-only', size: 'flexible',
      theme: document.documentElement.classList.contains('dark') ? 'dark' : 'light',
      callback: resolve, 'error-callback': fail, 'expired-callback': fail, 'timeout-callback': fail,
    })
    return await promise
  } finally {
    signal.removeEventListener('abort', cancel)
    if (id !== undefined) api.remove(id)
  }
}

export async function chat(context: SelectionContext, question: string, history: Turn[], token: string,
  signal: AbortSignal, append: (s: string) => void) {
  const response = await fetch(endpoint, {
    method: 'POST', signal, credentials: 'omit', referrerPolicy: 'no-referrer',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...context, question, token,
      history: history.slice(-4).map(t => ({ question: t.question, answer: t.answer.slice(0, 1200) })) }),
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
