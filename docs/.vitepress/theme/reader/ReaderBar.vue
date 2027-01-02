<script setup lang="ts">
// 正文上方的一行阅读工具：收藏本章、回到上次读到的位置、进入“我的笔记”。
// 同时记录阅读进度：滚动时把视口上方最近的二、三级标题存为“读到这里”。
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useData, useRoute, withBase } from 'vitepress'
import StudyLauncher from './StudyLauncher.vue'
import ReaderLookup from './ReaderLookup.vue'
import { db, normPath, page, persist } from './store'

const route = useRoute()
const { page: pageData } = useData()

const key = computed(() => normPath(route.path))
const current = computed(() => db.pages[key.value])
const bookmarked = computed(() => !!current.value?.bookmarked)
const noteCount = computed(() => {
  const e = current.value
  return e ? e.highlights.length + (e.note ? 1 : 0) : 0
})

// 进入页面时记下的“上次读到”，之后滚动会覆盖存储里的值，但按钮仍指向进入时的位置
const resume = ref<{ id: string; text: string } | null>(null)

function toggleBookmark() {
  const e = page(route.path, pageData.value.title)
  if (e.bookmarked) delete e.bookmarked
  else e.bookmarked = Date.now()
  persist()
}

function goResume() {
  if (!resume.value) return
  const el = document.getElementById(resume.value.id)
  // 让出顶部固定导航栏的高度
  if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 80, behavior: 'smooth' })
  history.replaceState(history.state, '', `#${encodeURIComponent(resume.value.id)}`)
  resume.value = null
}

function headings(): HTMLElement[] {
  return Array.from(document.querySelectorAll<HTMLElement>('.VPDoc main .vp-doc :is(h2, h3)[id]'))
}

function track() {
  let last: HTMLElement | null = null
  for (const h of headings()) {
    if (h.getBoundingClientRect().top < 120) last = h
    else break
  }
  const e = page(route.path, pageData.value.title)
  const now = Date.now()
  if (!last) {
    // 回到了页首：只记时间，不记标题
    if (e.lastHeading) {
      delete e.lastHeading
      e.lastRead = now
      persist()
    }
    return
  }
  const text = Array.from(last.childNodes)
    .filter((n) => !(n instanceof Element && n.classList.contains('header-anchor')))
    .map((n) => n.textContent ?? '')
    .join('')
    .replace(/\u200b/g, '')
    .trim()
  if (e.lastHeading?.id === last.id) return
  e.lastHeading = { id: last.id, text }
  e.lastRead = now
  persist()
}

let ticking: ReturnType<typeof setTimeout> | undefined
const onScroll = () => {
  if (ticking) return
  ticking = setTimeout(() => {
    ticking = undefined
    track()
  }, 800)
}

onMounted(() => {
  const saved = db.pages[key.value]?.lastHeading
  // 带锚点打开（比如从目录或笔记页跳来）时不提示
  requestAnimationFrame(() => {
    if (saved && !location.hash && document.getElementById(saved.id)) resume.value = { ...saved }
  })
  window.addEventListener('scroll', onScroll, { passive: true })
})

onBeforeUnmount(() => {
  clearTimeout(ticking)
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <div class="reader-bar reader-ignore">
    <button
      type="button"
      class="reader-chip"
      :class="{ active: bookmarked }"
      :aria-pressed="bookmarked"
      :title="bookmarked ? '取消收藏' : '收藏本章，在“我的笔记”里可以找到'"
      @click="toggleBookmark"
    >
      {{ bookmarked ? '★ 已收藏' : '☆ 收藏本章' }}
    </button>
    <button v-if="resume" type="button" class="reader-chip resume" @click="goResume">
      上次读到：{{ resume.text }} →
    </button>
    <a class="reader-chip link" :href="withBase('/notes')">
      我的笔记<template v-if="noteCount">（本章 {{ noteCount }} 条）</template>
    </a>
    <ReaderLookup />
    <StudyLauncher />
    <span v-if="!resume" class="reader-hint">选中正文可高亮、写批注或问 AI</span>
  </div>
</template>
