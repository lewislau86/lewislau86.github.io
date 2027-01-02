// 阅读工具（书签、划词高亮与批注、每章笔记、阅读进度）的本地存储。
// 全部数据只存在当前浏览器的 localStorage 里，不上传；换设备请用“我的笔记”页的导出与导入。
import { reactive } from 'vue'

export interface Highlight {
  id: string
  text: string          // 选中的原文
  prefix: string        // 原文前面的一小段，用来在页面改动后重新定位
  suffix: string
  note: string
  created: number
  updated?: number
}

export interface PageEntry {
  title: string
  bookmarked?: number   // 收藏时间（毫秒）；没有收藏时不存在
  note?: string         // 本章读书笔记
  noteUpdated?: number
  highlights: Highlight[]
  lastHeading?: { id: string; text: string }
  lastRead?: number
}

export interface ReaderDB {
  version: 1
  pages: Record<string, PageEntry>
}

const KEY = 'lewis-reader-v1'

export const BOOKS: [string, string][] = [
  ['/math-for-llms/', '大模型的数学底座'],
  ['/qwen3guard/', '智能体内容安全审核技术研究'],
  ['/tinyllm/', 'TinyLLM 教程'],
  ['/thinking-and-acting/', '思考与行动之间'],
  ['/learn-agent-rust/', 'Learn Agent by Rust'],
  ['/opencode-source/', 'OpenCode 源码中文详解'],
  ['/representation-learning/', '表征学习'],
  ['/understanding-deep-learning/', '理解深度学习'],
  ['/moe-handbook-zh/', '终极 MoE 训练手册'],
  ['/ontology/', '本体工程'],
  ['/gguf-quant-internals/', 'GGUF 量化内幕'],
  ['/strata-inference/', '从 Strata 学推理系统'],
  ['/deep-rl/', 'Hugging Face 深度强化学习'],
  ['/tinyzero/', 'TinyZero · 五子棋实战'],
  ['/nautilus-trader/', '深入理解 NautilusTrader'],
  ['/mini-redis/', 'mini-redis 源码分析'],
  ['/burn/', 'Burn · 深度学习框架'],
  ['/guide/', '使用指南'],
  ['/post-training/datawhale/', '大语言模型后训练 · Datawhale'],
  ['/post-training/notebooks/', '大语言模型后训练 · Datawhale'],
  ['/post-training/rlhf/', 'RLHF 中文手册'],
  ['/post-training/alignment/', '大模型后训练：对齐、推理与智能体'],
  ['/post-training/', '后训练'],
]

export function bookOf(path: string): string {
  for (const [prefix, name] of BOOKS) if (path.startsWith(prefix)) return name
  return '其他'
}

/** 统一页面路径：去掉 .html 和结尾的 index，让 /a/b 与 /a/b.html、/a/ 与 /a/index.html 指向同一条记录。
 *  目录页保留结尾的斜杠，这样记录的路径本身就是可以点开的链接。 */
export function normPath(p: string): string {
  let s = p.split('#')[0].split('?')[0]
  try {
    s = decodeURI(s)
  } catch {
    // 非法的百分号编码：按原样使用
  }
  s = s.replace(/\.html$/, '').replace(/\/index$/, '/')
  return s.replace(/^\/post-training\/deep-rl\//, '/deep-rl/') || '/'
}

function empty(): ReaderDB {
  return { version: 1, pages: {} }
}

function read(): ReaderDB {
  if (typeof localStorage === 'undefined') return empty()
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return empty()
    const db = JSON.parse(raw) as ReaderDB
    if (!db || db.version !== 1 || !db.pages) return empty()
    // 兼容课程独立前保存的书签和批注。
    for (const old of Object.keys(db.pages)) {
      if (!old.startsWith('/post-training/deep-rl/')) continue
      const current = normPath(old)
      if (db.pages[current]) continue
      db.pages[current] = db.pages[old]
      delete db.pages[old]
    }
    return db
  } catch {
    return empty()
  }
}

export const db = reactive<ReaderDB>(read())

/** 本次打开页面时没能在正文里找到原文的高亮（页面内容改过）；只在内存里。 */
export const orphans = reactive(new Set<string>())

function isEmpty(e: PageEntry): boolean {
  return !e.bookmarked && !e.note && e.highlights.length === 0 && !e.lastHeading && !e.lastRead
}

export function persist(): boolean {
  for (const [k, e] of Object.entries(db.pages)) if (isEmpty(e)) delete db.pages[k]
  try {
    localStorage.setItem(KEY, JSON.stringify(db))
    return true
  } catch {
    return false
  }
}

/** 取某页的记录；不存在时创建（只在内存里，下次 persist 时为空会被清掉）。 */
export function page(path: string, title = ''): PageEntry {
  const key = normPath(path)
  if (!db.pages[key]) db.pages[key] = { title, highlights: [] }
  const e = db.pages[key]
  if (title && e.title !== title) e.title = title
  return e
}

export function newId(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 7)
}

// 另一个标签页改了数据时同步过来
if (typeof window !== 'undefined') {
  window.addEventListener('storage', (ev) => {
    if (ev.key !== KEY) return
    const fresh = read()
    for (const k of Object.keys(db.pages)) if (!(k in fresh.pages)) delete db.pages[k]
    Object.assign(db.pages, fresh.pages)
  })
}

// ---------- 导出与导入 ----------

function fmtTime(ms?: number): string {
  if (!ms) return ''
  const d = new Date(ms)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
export { fmtTime }

export function exportMarkdown(origin = ''): string {
  const lines: string[] = ['# 我的读书笔记', '', `导出时间：${fmtTime(Date.now())}`, '']
  const byBook = new Map<string, [string, PageEntry][]>()
  for (const [path, e] of Object.entries(db.pages)) {
    if (!e.bookmarked && !e.note && e.highlights.length === 0) continue
    const b = bookOf(path)
    if (!byBook.has(b)) byBook.set(b, [])
    byBook.get(b)!.push([path, e])
  }
  for (const [book, items] of byBook) {
    lines.push(`## ${book}`, '')
    items.sort((a, b) => a[0].localeCompare(b[0]))
    for (const [path, e] of items) {
      lines.push(`### [${e.title || path}](${origin}${path})${e.bookmarked ? ' ★' : ''}`, '')
      if (e.note) lines.push(e.note.trim(), '')
      for (const h of e.highlights) {
        lines.push(`> ${h.text.replace(/\n+/g, ' ')}`)
        if (h.note) lines.push('', h.note.trim())
        lines.push('')
      }
    }
  }
  return lines.join('\n')
}

export function exportJSON(): string {
  return JSON.stringify(db, null, 2)
}

/** 合并导入：同一页的笔记取较新的一份，高亮按 id 去重合并，书签取并集。返回导入的页数。 */
export function importJSON(text: string): number {
  const incoming = JSON.parse(text) as ReaderDB
  if (!incoming || incoming.version !== 1 || typeof incoming.pages !== 'object') throw new Error('不是本站导出的笔记文件')
  let n = 0
  for (const [path, inc] of Object.entries(incoming.pages)) {
    const cur = page(path, inc.title)
    if (inc.bookmarked && !cur.bookmarked) cur.bookmarked = inc.bookmarked
    if (inc.note && (!cur.note || (inc.noteUpdated ?? 0) > (cur.noteUpdated ?? 0))) {
      cur.note = inc.note
      cur.noteUpdated = inc.noteUpdated
    }
    const ids = new Set(cur.highlights.map((h) => h.id))
    for (const h of inc.highlights ?? []) if (!ids.has(h.id)) cur.highlights.push(h)
    if (inc.lastRead && (!cur.lastRead || inc.lastRead > cur.lastRead)) {
      cur.lastRead = inc.lastRead
      cur.lastHeading = inc.lastHeading
    }
    n++
  }
  persist()
  return n
}

export function clearAll(): void {
  for (const k of Object.keys(db.pages)) delete db.pages[k]
  persist()
}

export function download(filename: string, content: string, type: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
