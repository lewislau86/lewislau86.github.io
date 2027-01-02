<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
  nextTick,
} from 'vue'
import { useData } from 'vitepress'
import { studyScope } from './studyScope'
import { loadChapter } from '../../../../workers/reader-ai/sources.mjs'
import {
  emptyStudy,
  parseStudy,
  mergeStudy,
  record,
  type Card,
  type Review,
  type Study,
} from './study'
import type { Entry as SearchEntry } from './readerSearch'
import BookSource from '../components/BookSource.vue'
import QuizGrader from './QuizGrader.vue'
import { trackFor } from '../learning/tracks'
import { type LearningEntry } from '../learning/concepts'
import { emptyProgress } from '../learning/mastery'
import { stats } from '../learning/path'
type Entry = Omit<SearchEntry, 'headings' | 'keywords' | 'links'> &
  LearningEntry
import './assistant.css'

const props = defineProps<{
  initial?: 'home' | 'path' | 'lesson'
  concept?: string
  activity?: 'lesson' | 'quiz' | 'lab'
}>()
const LessonPanel = defineAsyncComponent(
  () => import('../learning/LessonPanel.vue'),
)
const LearningPath = defineAsyncComponent(
  () => import('../learning/LearningPath.vue'),
)
const ReaderAnswer = defineAsyncComponent(() => import('./ReaderAnswer.vue'))
const ReaderAssistant = defineAsyncComponent(
  () => import('./ReaderAssistant.vue'),
)
const emit = defineEmits<{ close: [] }>()
const scope = studyScope(useData().page.value.relativePath)
const { slug } = scope
const track = trackFor(slug)
const concepts = track?.concepts ?? []
const modal = ref<HTMLDialogElement>()
const entries = ref<Entry[]>([])
const bySlug = computed(() => new Map(entries.value.map((c) => [c.slug, c])))
const here = computed(() => bySlug.value.get(slug))
const overview = computed(
  () => scope.name && !here.value && entries.value.length > 0,
)
const bookCount = computed(() => new Set(entries.value.map((e) => e.book)).size)
const exerciseCount = computed(() =>
  entries.value.reduce((n, e) => n + e.cardIds.length, 0),
)
const readCount = computed(
  () => entries.value.filter((e) => data.value?.read[e.slug]).length,
)
const startLesson = computed(
  () =>
    entries.value.find((e) => !data.value?.read[e.slug]) ?? entries.value[0],
)
const view = ref<'home' | 'quiz' | 'privacy' | 'path' | 'lesson'>(
  props.initial === 'path' && !track ? 'home' : (props.initial ?? 'home'),
)
const start = ref(props.concept ?? '')
const rememberPath = ref(false)
const fromLesson = ref(false)
const temporary = ref<Study>(emptyStudy())
const progress = computed(
  () => data.value?.progress ?? temporary.value.progress ?? emptyProgress(),
)
const counts = computed(() => stats(progress.value, now.value, concepts))
const chapterConcepts = computed(() =>
  concepts.filter((c) => here.value?.conceptIds?.includes(c.id)),
)
function updateProgress(updates: Partial<Study>) {
  if (data.value) write({ ...data.value, ...updates })
  else temporary.value = { ...temporary.value, ...updates }
  now.value = Date.now()
}
function top() {
  nextTick(() => modal.value?.querySelector('.ai-scroll')?.scrollTo(0, 0))
}
watch(view, top)
function openPath(id = '') {
  if (!track) return
  start.value = id
  view.value = 'path'
}
function privacy() {
  fromLesson.value = view.value === 'lesson'
  rememberPath.value = view.value === 'path'
  view.value = 'privacy'
}
function leaveSettings() {
  if (rememberPath.value) {
    rememberPath.value = false
    status.value = ''
    confirmDelete.value = false
    view.value = 'path'
  } else if (fromLesson.value) {
    fromLesson.value = false
    view.value = 'lesson'
  } else home()
}
function enable() {
  if (write(temporary.value)) {
    temporary.value = emptyStudy()
    leaveSettings()
  }
}
const busy = ref(false)
const error = ref('')
const status = ref('')
const abort = new AbortController()
const key = 'lewis-study-v1'
const data = ref<Study>()
const confirmDelete = ref(false)
const now = ref(Date.now())
const reviews = computed(() =>
  Object.values(data.value?.reviews ?? {})
    .filter((r) => bySlug.value.get(r.slug)?.cardIds.includes(r.card))
    .sort((a, b) => a.due - b.due),
)
const due = computed(() => reviews.value.filter((r) => r.due <= now.value))
const weak = computed(() => reviews.value.filter((r) => r.result !== 'good'))
const mastered = computed(() => reviews.value.filter((r) => r.streak >= 3))
const recent = computed(() => {
  const stamps = { ...data.value?.read }
  for (const r of reviews.value)
    stamps[r.slug] = Math.max(stamps[r.slug] ?? 0, r.last)
  return Object.keys(stamps)
    .filter((s) => bySlug.value.has(s))
    .sort((a, b) => stamps[b] - stamps[a])
    .slice(0, 5)
})
const prerequisites = computed(() => {
  const required = here.value?.prerequisites ?? []
  return required
    .map((s) => {
      const gaps = weak.value.filter((r) => r.slug === s).length
      const done = data.value?.read[s]
      return {
        slug: s,
        order: gaps ? 0 : done ? 2 : 1,
        label: gaps
          ? '建议复习'
          : done
            ? '已读'
            : data.value
              ? '未标记'
              : '前置',
      }
    })
    .sort((a, b) => a.order - b.order)
})
// On the home page, resume the latest explicit activity. For a chapter,
// suggest its unmet dependencies first, then the next unread lesson.
const nextStep = computed(() => {
  if (!data.value) return
  const current = here.value ?? bySlug.value.get(recent.value[0])
  if (!current) return
  const targets = current.prerequisites.concat(current.slug)
  const difficult = weak.value.find((r) => targets.includes(r.slug))
  if (difficult)
    return {
      lesson: bySlug.value.get(difficult.slug)!,
      reason: '这章还有待加强的题目，建议先复习。',
    }
  const gap = current.prerequisites.find((s) => !data.value!.read[s])
  if (gap)
    return {
      lesson: bySlug.value.get(gap)!,
      reason: '这篇前置章节尚未标记已读。',
    }
  if (!data.value.read[current.slug])
    return here.value
      ? undefined
      : { lesson: current, reason: '从最近练习的章节继续。' }
  const next = entries.value
    .slice(entries.value.indexOf(current) + 1)
    .find((e) => e.book === current.book && !data.value!.read[e.slug])
  if (next) return { lesson: next, reason: '按课程目录，接下来可以读这一章。' }
})
const filter = ref('')
const choices = computed(() => {
  const term = filter.value.trim().toLowerCase()
  const matches = entries.value.filter((e) =>
    (e.book + e.title).toLowerCase().includes(term),
  )
  if (overview.value) return matches
  const exercises = matches.filter(
    (e) => e.cardIds.length && (term || scope.name || e.count > 0),
  )
  if (scope.home && !term) {
    // Keep the homepage preview cross-book even when the index is sorted by course.
    const preview: Entry[] = []
    for (const entry of exercises) {
      if (!preview.some((e) => e.book === entry.book)) preview.push(entry)
      if (preview.length === 6) break
    }
    return preview
  }
  return exercises.slice(0, 6)
})
const url = (s: string) => '/' + s + '.html'
const date = (t: number) =>
  new Date(t).toLocaleDateString('zh-CN', { month: 'long', day: 'numeric' })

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
  if (event.key === key || !event.key) {
    const wasEnabled = !!data.value
    restore()
    if (wasEnabled && !data.value) {
      temporary.value = emptyStudy()
      home()
    }
  }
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
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(data.value)], { type: 'application/json' }),
  )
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
    if (write(mergeStudy(data.value, imported)))
      status.value =
        '已合并本机记录，章节自测保留较新一次，专题练习按时间去重。'
  } catch {
    error.value = '无法导入，请选择学习中心导出的 JSON 文件。'
  }
}
function home() {
  fromLesson.value = false
  rememberPath.value = false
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
    // The legacy index remains usable during a rolling Pages update.
    for (const file of ['learning', 'study']) {
      try {
        const response = await fetch('/reader-rag/' + file + '.json', {
          cache: 'no-cache',
          signal: abort.signal,
        })
        if (!response.ok) throw Error()
        const list = await response.json()
        if (
          !Array.isArray(list) ||
          !list.length ||
          !list.every((e) => Array.isArray(e.cardIds))
        )
          throw Error()
        entries.value = list.filter(scope.includes)
        if (view.value === 'lesson' && !here.value) home()
        break
      } catch (cause) {
        if (abort.signal.aborted || file === 'study') throw cause
      }
    }
  } catch {
    error.value = '未能加载课程目录，请关闭后重试。'
  } finally {
    busy.value = false
  }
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
const practice = computed(() =>
  card.value && entry.value
    ? {
        book: entry.value.book,
        title: entry.value.title.slice(0, 160),
        quote: [
          card.value.question,
          ...(card.value.choices ?? []),
          card.value.answer,
        ]
          .join('\n')
          .slice(0, 2000),
        before: '',
        after: '',
      }
    : undefined,
)
function begin(items: { slug: string; card: string }[]) {
  queue.value = items
  showCard(0)
}
function chapter(e: Entry) {
  begin(e.cardIds.map((card) => ({ slug: e.slug, card })))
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
  } catch {
    error.value = '题目加载失败，请刷新后重试。'
  } finally {
    busy.value = false
  }
}
function rate(result: Review['result']) {
  if (rated.value || !entry.value || !card.value) return
  rated.value = true
  if (!data.value) return
  const review = record(data.value, entry.value.slug, card.value.id, result)
  if (write(data.value))
    status.value =
      result === 'retry' ? '已加入今日复习。' : '下次复习 · ' + date(review.due)
}
function reveal() {
  revealed.value = true
  if (card.value?.key) rate(draft.value === card.value.key ? 'good' : 'retry')
}
</script>

<template>
  <dialog
    ref="modal"
    class="reader-ai reader-ignore study"
    :class="{ 'learn-wide': view === 'path' }"
    aria-labelledby="study-title"
    @close="emit('close')"
    @click.self="emit('close')"
  >
    <div class="ai-panel">
      <header class="ai-head">
        <button
          v-if="view !== 'home'"
          type="button"
          :aria-label="
            rememberPath
              ? '返回专题'
              : fromLesson
                ? '返回本章导学'
                : '返回学习中心'
          "
          @click="view === 'privacy' ? leaveSettings() : home()"
        >
          ‹
        </button>
        <h2 id="study-title">
          {{
            view === 'lesson'
              ? '本章导学'
              : view === 'path' && track
                ? track.title
                : view === 'privacy'
                  ? '学习记录设置'
                  : view === 'quiz'
                    ? '章节自测'
                    : '学习中心'
          }}
        </h2>
        <button type="button" aria-label="关闭学习中心" @click="emit('close')">
          ×
        </button>
      </header>
      <div class="ai-scroll">
        <p v-if="error" role="alert" class="ai-error">{{ error }}</p>
        <p v-if="busy" class="ai-muted" role="status">正在读取课程…</p>
        <LessonPanel
          v-if="view === 'lesson' && here"
          :chapter="here"
          :catalog="entries"
          :study="data"
          @quiz="chapter(here)"
          @mark="markRead(slug)"
          @select="openPath"
          @privacy="privacy"
        />
        <LearningPath
          v-if="track && (view === 'path' || rememberPath)"
          v-show="view === 'path'"
          :track="track"
          :progress="progress"
          :start="start"
          :start-activity="props.activity"
          :saved="!!data"
          :completed="
            !!(data?.[track.projectKey] || temporary[track.projectKey])
          "
          @update="updateProgress({ progress: $event })"
          @project="updateProgress({ [track.projectKey]: Date.now() })"
          @privacy="privacy"
          @top="top"
        />
        <template v-if="view === 'home'">
          <div v-if="scope.home && entries.length" class="ai-chapter">
            全站学习 · {{ bookCount }} 门课程 · {{ entries.length }} 篇
          </div>
          <section v-if="overview" class="course-overview">
            <div class="ai-chapter">
              {{ bookCount > 1 ? bookCount + ' 门课程' : '课程总览' }} ·
              {{ entries.length }} 篇<template v-if="exerciseCount">
                · {{ exerciseCount }} 道练习</template
              >
            </div>
            <h3>{{ scope.name }}</h3>
            <div v-if="data" class="course-meter">
              <progress
                :value="readCount"
                :max="entries.length"
                aria-label="课程阅读进度"
              ></progress>
              <span>已读 {{ readCount }} / {{ entries.length }}</span>
            </div>
            <a
              v-if="!nextStep"
              class="course-start"
              :href="url(startLesson.slug)"
            >
              <small>{{
                readCount === entries.length
                  ? '从头回顾'
                  : readCount
                    ? '继续学习'
                    : '从这里开始'
              }}</small>
              {{ startLesson.title }} →
            </a>
          </section>
          <div
            v-if="
              track && (chapterConcepts.length ||
                (scope.name && track.projectKey === 'mathAt') ||
                (overview && track.projectKey === 'replayAt'))
            "
            class="topic-link"
          >
            <button class="study-row" @click="openPath()">
              <span
                ><strong>{{ track.title }}</strong
                ><small
                  >{{ track.source }} · {{ concepts.length }} 个知识点</small
                ></span
              >
              <span
                >{{
                  counts.due
                    ? counts.due + ' 项待复习'
                    : counts.mastered + ' 已掌握'
                }}
                ›</span
              >
            </button>
            <div v-if="chapterConcepts.length" class="topic-chips">
              <button
                v-for="c of chapterConcepts"
                :key="c.id"
                @click="openPath(c.id)"
              >
                {{ c.name }}
              </button>
            </div>
          </div>
          <a
            v-if="track?.projectKey === 'replayAt'"
            class="study-row"
            href="/nautilus-trader/lab.html"
            ><strong>量化实验室</strong><span>打开策略回测 →</span></a
          >
          <div v-if="data" class="study-stats">
            <div>
              <b>{{ due.length }}</b
              >今日复习
            </div>
            <div>
              <b>{{ weak.length }}</b
              >待加强
            </div>
            <div>
              <b>{{ mastered.length }}</b
              >已掌握
            </div>
          </div>
          <div v-if="data" class="study-row">
            <button
              v-if="due.length"
              class="primary"
              :disabled="busy"
              @click="begin(due)"
            >
              开始复习
            </button>
            <span v-else>{{
              reviews.length
                ? '下次复习 · ' + date(reviews[0].due)
                : '自测后可安排复习'
            }}</span>
            <button class="plain" @click="privacy">记录设置</button>
          </div>
          <div v-else class="ai-scope">
            <strong>{{
              overview && !exerciseCount
                ? '按目录阅读，或开启本机记录'
                : '先试一题，或开启复习计划'
            }}</strong>
            <p>默认不记录。开启后，已读标记和自测结果只保存在这个浏览器里。</p>
            <button class="plain" @click="privacy">了解并设置学习记录 →</button>
          </div>
          <template v-if="here">
            <h3>{{ here.title }}</h3>
            <div class="study-row">
              <button
                v-if="here.cardIds.length"
                class="primary"
                :disabled="busy"
                @click="chapter(here)"
              >
                {{ here.count ? '本章自测' : '回忆本章' }} ·
                {{ here.cardIds.length }} 题
              </button>
              <button class="plain" @click="view = 'lesson'">本章导学</button>
              <button v-if="data" class="plain" @click="markRead(slug)">
                {{ data.read[slug] ? '已读 · 撤销' : '标记已读' }}
              </button>
            </div>
            <template v-if="prerequisites.length">
              <h3>建议先读</h3>
              <a
                v-for="p in prerequisites"
                :key="p.slug"
                class="study-row"
                :href="url(p.slug)"
              >
                {{ bySlug.get(p.slug)?.title }}<small>{{ p.label }}</small>
              </a>
            </template>
          </template>
          <section v-if="nextStep" class="ai-scope study-next">
            <strong>建议下一步</strong>
            <p>{{ nextStep.reason }}</p>
            <a :href="url(nextStep.lesson.slug)"
              >{{ nextStep.lesson.title }} →</a
            >
          </section>
          <template v-if="data && recent.length">
            <h3>学习进度</h3>
            <button
              v-if="weak.length"
              class="plain"
              :disabled="busy"
              @click="begin(weak)"
            >
              练习待加强的 {{ weak.length }} 道题 →
            </button>
            <a v-for="s in recent" :key="s" class="study-row" :href="url(s)">
              {{ bySlug.get(s)?.title
              }}<small
                >{{ data.read[s] ? '已读 · ' : '' }}已练
                {{ reviews.filter((r) => r.slug === s).length }} 题</small
              >
            </a>
          </template>
          <h3>{{ overview ? '学习路线' : '找一章练习' }}</h3>
          <input
            v-model="filter"
            type="search"
            :placeholder="scope.name ? '搜索本课程章节' : '搜索书名或章节名'"
            :aria-label="overview ? '搜索课程章节' : '搜索自测章节'"
          />
          <template v-if="overview">
            <div
              v-for="e in choices"
              :key="e.slug"
              class="study-row course-lesson"
            >
              <a :href="url(e.slug)"
                ><small v-if="bookCount > 1">{{ e.book }}</small
                >{{ e.title }}<small v-if="data?.read[e.slug]">已读</small></a
              >
              <button
                v-if="e.cardIds.length"
                class="plain"
                :disabled="busy"
                :aria-label="e.title + (e.count ? ' 自测' : ' 回忆')"
                @click="chapter(e)"
              >
                {{ e.count ? '自测' : '回忆' }} · {{ e.cardIds.length }} 题
              </button>
            </div>
          </template>
          <template v-else>
            <button
              v-for="e in choices"
              :key="e.slug"
              class="study-row lesson"
              :disabled="busy"
              @click="chapter(e)"
            >
              <span
                ><small>{{ e.book }}</small
                >{{ e.title }}</span
              ><small>{{ e.count ? e.count + ' 题' : '回忆' }} ›</small>
            </button>
          </template>
          <p v-if="!busy && !choices.length" class="ai-muted">
            {{
              overview
                ? '没有匹配的章节，请换一个关键词。'
                : '没有匹配的练习，请换一个关键词。'
            }}
          </p>
        </template>
        <template v-if="view === 'privacy'">
          <h3>在本机安排复习</h3>
          <p>
            开启后，本浏览器会保存已读标记、题号、对错、提示使用情况、自评、时间和通过的实验与项目。包含本次专题练习的结果。不会保存预测、代码、作答草稿或对话，也不会自动跨设备同步。
          </p>
          <p>
            私人笔记不会交给导师。只有你主动勾选时，才会把预览的学习摘要随问题发给免费
            AI。
          </p>
          <h3>专题掌握度</h3>
          <p>
            需独立通过 L1 至 L3、完成实验挑战，并有相隔至少 24
            小时的独立答题。使用提示后 24
            小时内的同级重试和开放题自评不计独立证据。按表现安排 1、3、7、14 或
            30 天后复习。
          </p>
          <h3>章节自测</h3>
          <p>
            答错或选「再练」的题当天复习，「模糊」隔一天。选「理解」后间隔
            3、7、14、30 天。按期连续答对或自评理解 3
            次，标记为已掌握。提前重复练习不增加连续次数。
          </p>
          <p>
            开放题按自评记录。点击「AI 评分」才会将本题标识和作答发给
            Cloudflare，分数和评语不会写入学习记录。清理浏览器数据会删除记录，可先导出备份。
          </p>
          <button v-if="!data" class="primary" @click="enable()">
            同意并开启本机记录
          </button>
          <template v-else>
            <div class="study-row">
              <button class="plain" @click="download">导出记录</button>
              <label class="plain"
                >合并导入<input type="file" accept=".json" @change="merge"
              /></label>
            </div>
            <button
              v-if="!confirmDelete"
              class="plain danger"
              @click="confirmDelete = true"
            >
              撤回授权并清除学习记录
            </button>
            <div v-else>
              <p>
                将删除本机所有课程的自测、已读、专题练习与实验记录，保留原有书签、阅读位置和笔记。
              </p>
              <div class="study-row">
                <button
                  class="plain danger"
                  @click="write(undefined) && home()"
                >
                  确认清除
                </button>
                <button class="plain" @click="confirmDelete = false">
                  取消
                </button>
              </div>
            </div>
          </template>
        </template>
        <template v-if="view === 'quiz' && card && entry">
          <div class="ai-chapter">
            {{ entry.book }} · {{ index + 1 }} / {{ queue.length }}
          </div>
          <a
            class="plain"
            :href="
              url(entry.slug) +
              (card.anchor ? '#' + encodeURIComponent(card.anchor) : '')
            "
            target="_blank"
            rel="noopener"
            >{{ entry.title }} ↗</a
          >
          <div :key="entry.slug + card.id + index" class="study-card">
            <ReaderAnswer :text="card.question" />
            <template v-if="card.choices">
              <label
                v-for="option in card.choices"
                :key="option"
                class="option"
              >
                <input
                  v-model="draft"
                  type="radio"
                  :value="option[0]"
                  :disabled="revealed"
                />
                {{ option }}
              </label>
            </template>
            <template v-else>
              <textarea
                v-model="draft"
                placeholder="直接回答题目，问到原因时再写理由"
                rows="3"
                aria-label="我的作答"
              />
              <QuizGrader
                v-if="!entry.slug.startsWith('understanding-deep-learning/')"
                :hash="entry.hash"
                :card-id="card.id"
                :answer="draft"
                @graded="reveal"
              >
                <button v-if="!revealed" class="plain" @click="reveal">
                  {{ card.recall ? '对照原文' : '查看参考答案' }}
                </button>
              </QuizGrader>
              <button v-else-if="!revealed" class="primary" @click="reveal">
                {{ card.recall ? '对照原文' : '查看参考答案' }}
              </button>
            </template>
            <button
              v-if="card.key && !revealed"
              class="primary"
              :disabled="!draft"
              @click="reveal"
            >
              提交答案
            </button>
            <template v-if="revealed">
              <div class="ai-scope">
                <strong>{{
                  card.key
                    ? draft === card.key
                      ? '答对了'
                      : '再看一下'
                    : card.recall
                      ? '原文摘录'
                      : '参考答案'
                }}</strong>
                <ReaderAnswer :text="card.answer" />
              </div>
              <div v-if="!rated" class="study-row">
                <span>我的自评</span>
                <button class="plain" @click="rate('retry')">再练</button>
                <button class="plain" @click="rate('hard')">模糊</button>
                <button class="plain" @click="rate('good')">理解</button>
              </div>
              <div v-if="rated" class="study-row">
                <button
                  class="primary"
                  :disabled="busy"
                  @click="
                    index + 1 < queue.length ? showCard(index + 1) : home()
                  "
                >
                  {{ index + 1 < queue.length ? '下一题' : '完成练习' }}
                </button>
                <button class="plain" @click="explain = true">
                  请 AI 讲解
                </button>
              </div>
            </template>
          </div>
          <BookSource :path="'/' + entry.slug" />
          <p class="ai-muted">
            {{ data ? '记录已开启' : '本次不记录' }} ·
            讲解仅带入公开题目和参考材料，发送前可以查看。
          </p>
        </template>
        <p v-if="status" role="status" class="ai-muted">{{ status }}</p>
      </div>
    </div>
  </dialog>
  <ReaderAssistant
    v-if="explain && practice"
    :selection="practice"
    :no-save="entry?.slug !== slug"
    @close="explain = false"
  />
</template>

<style scoped>
.course-overview {
  margin-bottom: 16px;
}
.study .course-overview h3 {
  font-size: 21px;
  font-weight: 650;
  line-height: 1.4;
  margin: 0 0 12px;
}
.course-start {
  display: block;
  padding: 11px 14px;
  border-radius: 10px;
  background: var(--vp-c-bg-soft);
}
.course-start small {
  display: block;
  color: var(--vp-c-text-2);
  font-size: 12px;
  margin-bottom: 3px;
}
.course-meter {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  margin-bottom: 10px;
}
.course-meter progress {
  flex: 1;
  min-width: 0;
  height: 8px;
  accent-color: var(--vp-c-brand-1);
}
.study .course-lesson a {
  color: var(--vp-c-text-1);
  font-weight: 500;
}
.study .course-lesson a:hover {
  color: var(--vp-c-brand-1);
}
.course-lesson button {
  flex-shrink: 0;
  font-size: 12px;
  padding: 7px 10px;
  background: var(--vp-c-brand-soft);
  border-radius: 8px;
}
.topic-link {
  background: var(--vp-c-bg-soft);
  padding: 4px 14px;
  margin-bottom: 16px;
  border-radius: 12px;
}
.topic-link .study-row {
  border: 0;
  color: var(--vp-c-brand-1);
}
.topic-link strong {
  font-weight: 650;
  font-size: 16px;
}
.topic-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-bottom: 10px;
}
.topic-chips button {
  font-size: 12px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  padding: 4px 8px;
}
.topic-chips button:hover {
  color: var(--vp-c-brand-1);
  border-color: currentColor;
}
.study .ai-head button:first-child {
  margin: 0;
  font-size: 26px;
}
.study h3 {
  margin: 22px 0 9px;
}
.study p {
  margin: 10px 0;
}
.study-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  text-align: center;
  background: var(--vp-c-brand-soft);
  border-radius: 12px;
  padding: 12px;
  color: var(--vp-c-text-2);
  font-size: 12px;
}
.study-stats b {
  display: block;
  color: var(--vp-c-brand-1);
  font-size: 23px;
}
.study-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  padding: 10px 0;
  text-align: left;
  border-bottom: 1px solid var(--vp-c-divider);
}
.study-row small {
  display: block;
  color: var(--vp-c-text-2);
  font-size: 12px;
  flex-shrink: 0;
}
.study :is(a, .plain, .lesson:hover) {
  color: var(--vp-c-brand-1);
  font-weight: 550;
  cursor: pointer;
}
.study .danger {
  color: var(--vp-c-danger-1);
  margin-top: 18px;
}
.study .primary {
  background: var(--vp-c-brand-1);
  color: var(--vp-c-bg);
  padding: 7px 14px;
  border-radius: 9px;
  font-weight: 600;
}
.study .primary:disabled {
  opacity: 0.5;
}
.study input[type='file'] {
  display: block;
  font-size: 12px;
  width: 175px;
}
.study input[type='search'],
.study textarea {
  width: 100%;
  padding: 10px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  font-size: 16px;
  background: var(--vp-c-bg);
  color: inherit;
}
.study textarea {
  resize: vertical;
  margin: 12px 0;
}
.study .option {
  display: block;
  margin: 12px 0;
  cursor: pointer;
}
.study input[type='radio'] {
  appearance: auto;
  accent-color: var(--vp-c-brand-1);
}
.study-next,
.study .study-card {
  margin-top: 16px;
}
</style>
