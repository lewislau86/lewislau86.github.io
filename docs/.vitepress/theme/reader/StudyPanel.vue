<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vitepress'
import { loadChapter } from '../../../../workers/reader-ai/sources.mjs'
import { emptyStudy, parseStudy, record, type Card, type Review, type Study } from './study'
import type { Entry as SearchEntry } from './readerSearch'
import BookSource from '../components/BookSource.vue'
type Entry = Omit<SearchEntry, 'headings' | 'keywords' | 'links'>
import './assistant.css'

const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))
const ReaderAssistant = defineAsyncComponent(() => import('./ReaderAssistant.vue'))
const emit = defineEmits<{ close: [] }>()
const route = useRoute()
const slug = route.path.replace(/^\//, '').replace(/\.html$/, '').replace('/notebooks/', '/')
const modal = ref<HTMLDialogElement>()
const entries = ref<Entry[]>([])
const bySlug = computed(() => new Map(entries.value.map(c => [c.slug, c])))
const here = computed(() => bySlug.value.get(slug))
const view = ref<'home' | 'quiz' | 'privacy'>('home')
const busy = ref(false)
const error = ref('')
const status = ref('')
const abort = new AbortController()
const key = 'lewis-study-v1'
const data = ref<Study>()
const confirmDelete = ref(false)
const now = ref(Date.now())
const reviews = computed(() => Object.values(data.value?.reviews ?? {})
  .filter(r => bySlug.value.get(r.slug)?.cardIds.includes(r.card)).sort((a, b) => a.due - b.due))
const due = computed(() => reviews.value.filter(r => r.due <= now.value))
const weak = computed(() => reviews.value.filter(r => r.result !== 'good'))
const mastered = computed(() => reviews.value.filter(r => r.streak >= 3))
const recent = computed(() => {
  const stamps = { ...data.value?.read }
  for (const r of reviews.value) stamps[r.slug] = Math.max(stamps[r.slug] ?? 0, r.last)
  return Object.keys(stamps).filter(s => bySlug.value.has(s)).sort((a, b) => stamps[b] - stamps[a]).slice(0, 5)
})
const prerequisites = computed(() => {
  const required = here.value?.prerequisites ?? []
  return required.map(s => {
    const gaps = weak.value.filter(r => r.slug === s).length
    const done = data.value?.read[s]
    return { slug: s, order: gaps ? 0 : done ? 2 : 1,
      label: gaps ? '建议复习' : done ? '已读' : data.value ? '未标记' : '前置' }
  }).sort((a, b) => a.order - b.order)
})
// On the home page, resume the latest explicit activity. For a chapter,
// suggest its unmet dependencies first, then the next unread lesson.
const nextStep = computed(() => {
  if (!data.value) return
  const current = here.value ?? bySlug.value.get(recent.value[0])
  if (!current) return
  const targets = current.prerequisites.concat(current.slug)
  const difficult = weak.value.find(r => targets.includes(r.slug))
  if (difficult) return { lesson: bySlug.value.get(difficult.slug)!, reason: '这章还有待加强的题目，建议先复习。' }
  const gap = current.prerequisites.find(s => !data.value!.read[s])
  if (gap) return { lesson: bySlug.value.get(gap)!, reason: '这篇前置章节尚未标记已读。' }
  if (!data.value.read[current.slug]) return here.value ? undefined : { lesson: current, reason: '从最近练习的章节继续。' }
  const next = entries.value.slice(entries.value.indexOf(current) + 1)
    .find(e => e.book === current.book && !data.value!.read[e.slug])
  if (next) return { lesson: next, reason: '按课程目录，接下来可以读这一章。' }
})
const filter = ref('')
const choices = computed(() => {
  const term = filter.value.trim().toLowerCase()
  return entries.value.filter(e => e.cardIds.length && (term
    ? (e.book + e.title).toLowerCase().includes(term)
    : here.value ? e.book === here.value.book : e.count > 0)).slice(0, 6)
})
const url = (s: string) => '/' + s + '.html'
const date = (t: number) => new Date(t).toLocaleDateString('zh-CN', { month: 'long', day: 'numeric' })

function restore() {
  try {
    const raw = localStorage.getItem(key)
    data.value = raw ? parseStudy(raw) : undefined
  } catch {
    data.value = undefined
    error.value = '无法读取本机学习记录，仍可进行本次自测。'
  }
}
function sync(event: StorageEvent) {
  if (event.key === key || !event.key) restore()
}
function write(next: Study | undefined) {
  try {
    if (next) localStorage.setItem(key, JSON.stringify(next))
    else localStorage.removeItem(key)
    data.value = next
    error.value = ''
    return true
  } catch {
    restore()
    error.value = '浏览器未能保存更改，请检查本机存储权限和可用空间。'
    return false
  }
}
function markRead(s: string) {
  if (!data.value) return
  if (data.value.read[s]) delete data.value.read[s]
  else data.value.read[s] = Date.now()
  write(data.value)
}
function download() {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data.value)], { type: 'application/json' }))
  link.download = 'lewis-study.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
async function merge(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  try {
    if (file.size > 2 * 1024 * 1024) throw Error()
    const imported = parseStudy(await file.text())
    if (!data.value) return
    for (const [s, t] of Object.entries(imported.read)) data.value.read[s] = Math.max(data.value.read[s] ?? 0, t)
    for (const [id, r] of Object.entries(imported.reviews)) {
      if ((data.value.reviews[id]?.last ?? 0) < r.last) data.value.reviews[id] = r
    }
    if (write(data.value)) status.value = '已合并本机记录，同一题保留较新一次。'
  } catch { error.value = '无法导入，请选择学习中心导出的 JSON 文件。' }
}
function home() {
  view.value = 'home'
  now.value = Date.now()
  confirmDelete.value = false
  status.value = ''
  draft.value = ''
  queue.value = []
}
onMounted(async () => {
  modal.value?.showModal()
  restore()
  window.addEventListener('storage', sync)
  busy.value = true
  try {
    const response = await fetch('/reader-rag/study.json', { cache: 'no-cache', signal: abort.signal })
    if (!response.ok) throw Error()
    entries.value = await response.json()
  } catch { error.value = '未能加载课程目录，请关闭后重试。' }
  finally { busy.value = false }
})
onBeforeUnmount(() => {
  window.removeEventListener('storage', sync)
  abort.abort()
  modal.value?.close()
})

const queue = ref<{ slug: string; card: string }[]>([])
const index = ref(0)
const entry = ref<Entry>()
const card = ref<Card>()
const draft = ref('')
const revealed = ref(false)
const rated = ref(false)
const explain = ref(false)
const practice = computed(() => card.value && entry.value ? {
  book: entry.value.book, title: entry.value.title.slice(0, 160),
  quote: [card.value.question, ...(card.value.choices ?? []), card.value.answer].join('\n').slice(0, 2000),
  before: '', after: '',
} : undefined)
function begin(items: { slug: string; card: string }[]) {
  queue.value = items
  showCard(0)
}
function chapter(e: Entry) {
  begin(e.cardIds.map(card => ({ slug: e.slug, card })))
}
async function showCard(i: number) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const item = queue.value[i]
    const e = bySlug.value.get(item.slug)!
    const source = await loadChapter(location.origin, e.hash, abort.signal)
    const next = source.quiz.find((q: Card) => q.id === item.card)
    if (!next) throw Error()
    entry.value = e
    card.value = next
    index.value = i
    draft.value = status.value = ''
    rated.value = revealed.value = false
    view.value = 'quiz'
    modal.value?.querySelector('.ai-scroll')?.scrollTo(0, 0)
  } catch { error.value = '题目加载失败，请刷新后重试。' }
  finally { busy.value = false }
}
function rate(result: Review['result']) {
  if (rated.value || !entry.value || !card.value) return
  rated.value = true
  if (!data.value) return
  const review = record(data.value, entry.value.slug, card.value.id, result)
  if (write(data.value)) status.value = result === 'retry' ? '已加入今日复习。' : '下次复习 · ' + date(review.due)
}
function reveal() {
  revealed.value = true
  if (card.value?.key) rate(draft.value === card.value.key ? 'good' : 'retry')
}
</script>

<template>
  <dialog ref="modal" class="reader-ai reader-ignore study" aria-labelledby="study-title" @close="emit('close')" @click.self="emit('close')">
    <div class="ai-panel">
      <header class="ai-head">
        <button v-if="view !== 'home'" type="button" aria-label="返回学习中心" @click="home">‹</button>
        <h2 id="study-title">{{ view === 'privacy' ? '学习记录设置' : view === 'quiz' ? '章节自测' : '学习中心' }}</h2>
        <button type="button" aria-label="关闭学习中心" @click="emit('close')">×</button>
      </header>
      <div class="ai-scroll">
        <p v-if="error" role="alert" class="ai-error">{{ error }}</p>
        <p v-if="busy" class="ai-muted" role="status">正在读取课程…</p>
        <template v-if="view === 'home'">
          <div v-if="data" class="study-stats">
            <div><b>{{ due.length }}</b>今日复习</div>
            <div><b>{{ weak.length }}</b>待加强</div>
            <div><b>{{ mastered.length }}</b>已掌握</div>
          </div>
          <div v-if="data" class="study-row">
            <button v-if="due.length" class="primary" :disabled="busy" @click="begin(due)">开始复习</button>
            <span v-else>{{ reviews.length ? '下次复习 · ' + date(reviews[0].due) : '自测后可安排复习' }}</span>
            <button class="plain" @click="view = 'privacy'">记录设置</button>
          </div>
          <div v-else class="ai-scope">
            <strong>先试一题，或开启复习计划</strong>
            <p>默认不记录。开启后，已读标记和自测结果只保存在这个浏览器里。</p>
            <button class="plain" @click="view = 'privacy'">了解并设置学习记录 →</button>
          </div>
          <template v-if="here">
            <h3>{{ here.title }}</h3>
            <div class="study-row">
              <button v-if="here.cardIds.length" class="primary" :disabled="busy" @click="chapter(here)">
                {{ here.count ? '本章自测' : '回忆本章' }} · {{ here.cardIds.length }} 题
              </button>
              <button v-if="data" class="plain" @click="markRead(slug)">{{ data.read[slug] ? '已读 · 撤销' : '标记已读' }}</button>
            </div>
            <template v-if="prerequisites.length">
              <h3>建议先读</h3>
              <a v-for="p in prerequisites" :key="p.slug" class="study-row" :href="url(p.slug)">
                {{ bySlug.get(p.slug)?.title }}<small>{{ p.label }}</small>
              </a>
            </template>
          </template>
          <section v-if="nextStep" class="ai-scope study-next">
            <strong>建议下一步</strong>
            <p>{{ nextStep.reason }}</p>
            <a :href="url(nextStep.lesson.slug)">{{ nextStep.lesson.title }} →</a>
          </section>
          <template v-if="data && recent.length">
            <h3>学习进度</h3>
            <button v-if="weak.length" class="plain" :disabled="busy" @click="begin(weak)">练习待加强的 {{ weak.length }} 道题 →</button>
            <a v-for="s in recent" :key="s" class="study-row" :href="url(s)">
              {{ bySlug.get(s)?.title }}<small>{{ data.read[s] ? '已读 · ' : '' }}已练 {{ reviews.filter(r => r.slug === s).length }} 题</small>
            </a>
          </template>
          <h3>找一章练习</h3>
          <input v-model="filter" type="search" placeholder="搜索书名或章节名" aria-label="搜索自测章节" />
          <button v-for="e in choices" :key="e.slug" class="study-row lesson" :disabled="busy" @click="chapter(e)">
            <span><small>{{ e.book }}</small>{{ e.title }}</span><small>{{ e.count ? e.count + ' 题' : '回忆' }} ›</small>
          </button>
          <p v-if="!busy && !choices.length" class="ai-muted">没有匹配的练习，请换一个关键词。</p>
        </template>
        <template v-if="view === 'privacy'">
          <h3>在本机安排复习</h3>
          <p>只记录你标记已读的章节、题号、自测结果、次数和时间。作答草稿、私人笔记和学习记录不会发给 AI，也不会自动跨设备同步。</p>
          <p>答错或选「再练」的题当天复习，「模糊」隔一天。选「理解」后间隔 3、7、14、30 天。按期连续答对或自评理解 3 次，标记为已掌握。提前重复练习不增加连续次数。</p>
          <p>开放题按自评记录，掌握度仅供参考。清理浏览器数据会删除记录，可先导出备份。</p>
          <button v-if="!data" class="primary" @click="write(emptyStudy()) && home()">同意并开启本机记录</button>
          <template v-else>
            <div class="study-row">
              <button class="plain" @click="download">导出记录</button>
              <label class="plain">合并导入<input type="file" accept=".json" @change="merge" /></label>
            </div>
            <button v-if="!confirmDelete" class="plain danger" @click="confirmDelete = true">撤回授权并清除学习记录</button>
            <div v-else>
              <p>将删除本机自测和已读记录，保留原有书签、阅读位置和笔记。</p>
              <div class="study-row">
                <button class="plain danger" @click="write(undefined) && home()">确认清除</button>
                <button class="plain" @click="confirmDelete = false">取消</button>
              </div>
            </div>
          </template>
        </template>
        <template v-if="view === 'quiz' && card && entry">
          <div class="ai-chapter">{{ entry.book }} · {{ index + 1 }} / {{ queue.length }}</div>
          <a class="plain" :href="url(entry.slug) + (card.anchor ? '#' + encodeURIComponent(card.anchor) : '')" target="_blank" rel="noopener">{{ entry.title }} ↗</a>
          <div :key="entry.slug + card.id + index" class="study-card">
            <ReaderAnswer :text="card.question" />
            <template v-if="card.choices">
              <label v-for="option in card.choices" :key="option" class="option">
                <input v-model="draft" type="radio" :value="option[0]" :disabled="revealed" /> {{ option }}
              </label>
            </template>
            <textarea v-else v-model="draft" placeholder="先写下你的理解，也可以在心里作答" rows="3" aria-label="我的作答" :readonly="revealed" />
            <button v-if="!revealed" class="primary" :disabled="!!card.key && !draft" @click="reveal">
              {{ card.key ? '提交答案' : card.recall ? '对照原文' : '查看参考答案' }}
            </button>
            <template v-else>
              <div class="ai-scope">
                <strong>{{ card.key ? (draft === card.key ? '答对了' : '再看一下') : card.recall ? '原文摘录' : '参考答案' }}</strong>
                <ReaderAnswer :text="card.answer" />
              </div>
              <div v-if="!rated" class="study-row">
                <span>我的自评</span>
                <button class="plain" @click="rate('retry')">再练</button>
                <button class="plain" @click="rate('hard')">模糊</button>
                <button class="plain" @click="rate('good')">理解</button>
              </div>
              <div v-if="rated" class="study-row">
                <button class="primary" :disabled="busy" @click="index + 1 < queue.length ? showCard(index + 1) : home()">
                  {{ index + 1 < queue.length ? '下一题' : '完成练习' }}
                </button>
                <button class="plain" @click="explain = true">请 AI 讲解</button>
              </div>
            </template>
          </div>
          <BookSource :path="'/' + entry.slug" />
          <p class="ai-muted">{{ data ? '记录已开启' : '本次不记录' }} · 讲解仅带入公开题目和参考材料，发送前可以查看。</p>
        </template>
        <p v-if="status" role="status" class="ai-muted">{{ status }}</p>
      </div>
    </div>
  </dialog>
  <ReaderAssistant v-if="explain && practice" :selection="practice" :no-save="entry?.slug !== slug" @close="explain = false" />
</template>

<style scoped>
.study .ai-head button:first-child { margin: 0; font-size: 26px; }
.study h3 { margin: 22px 0 9px; }
.study p { margin: 10px 0; }
.study-stats { display: grid; grid-template-columns: repeat(3, 1fr); text-align: center; background: var(--vp-c-brand-soft); border-radius: 12px; padding: 12px; color: var(--vp-c-text-2); font-size: 12px; }
.study-stats b { display: block; color: var(--vp-c-brand-1); font-size: 23px; }
.study-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%; padding: 10px 0; text-align: left; border-bottom: 1px solid var(--vp-c-divider); }
.study-row small { display: block; color: var(--vp-c-text-2); font-size: 12px; flex-shrink: 0; }
.study :is(a, .plain, .lesson:hover) { color: var(--vp-c-brand-1); font-weight: 550; cursor: pointer; }
.study .danger { color: var(--vp-c-danger-1); margin-top: 18px; }
.study .primary { background: var(--vp-c-brand-1); color: var(--vp-c-bg); padding: 7px 14px; border-radius: 9px; font-weight: 600; }
.study .primary:disabled { opacity: .5; }
.study input[type=file] { display: block; font-size: 12px; width: 175px; }
.study input[type=search], .study textarea { width: 100%; padding: 10px; border: 1px solid var(--vp-c-divider); border-radius: 8px; font-size: 16px; background: var(--vp-c-bg); color: inherit; }
.study textarea { resize: vertical; margin: 12px 0; }
.study .option { display: block; margin: 12px 0; cursor: pointer; }
.study input[type=radio] { appearance: auto; accent-color: var(--vp-c-brand-1); }
.study-next, .study .study-card { margin-top: 16px; }
</style>
