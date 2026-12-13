<script setup lang="ts">
// 《从 Strata 学推理系统》各页的交互：交互图按需嵌入（iframe 里运行原书的教学代码）、术语浮窗。
// 正文由 scripts/import-strata-textbook.py 生成；交互图挂载页是 docs/public/strata-inference/widget/widget.html。
import { nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { onContentUpdated, useData } from 'vitepress'

const BASE = '/strata-inference'
const { isDark } = useData()

// ---------- 交互图：进入视口附近才加载，离开很远就卸掉 ----------
let observers: IntersectionObserver[] = []
let boxes: HTMLElement[] = []

function widgetSrc(box: HTMLElement) {
  const q = box.dataset.viz ? `viz=${box.dataset.viz}` : `lab=${box.dataset.lab}`
  return `${BASE}/widget/widget.html?${q}&theme=${isDark.value ? 'dark' : 'light'}`
}

function load(box: HTMLElement) {
  if (box.querySelector('iframe')) return
  const f = document.createElement('iframe')
  f.src = widgetSrc(box)
  f.title = '交互图'
  f.loading = 'lazy'
  f.setAttribute('scrolling', 'no')
  f.style.height = `${box.dataset.h || 360}px`
  f.addEventListener('load', () => box.classList.add('loaded'))
  box.append(f)
}

function unload(box: HTMLElement) {
  box.querySelector('iframe')?.remove()
  box.classList.remove('loaded')
}

function setupWidgets() {
  observers.forEach((o) => o.disconnect())
  boxes = Array.from(document.querySelectorAll<HTMLElement>('.strata-body .strata-widget'))
  if (!boxes.length) {
    observers = []
    return
  }
  const near = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && load(e.target as HTMLElement)), { rootMargin: '100% 0px' })
  const far = new IntersectionObserver((es) => es.forEach((e) => !e.isIntersecting && unload(e.target as HTMLElement)), { rootMargin: '400% 0px' })
  observers = [near, far]
  boxes.forEach((b) => observers.forEach((o) => o.observe(b)))
}

function onMessage(e: MessageEvent) {
  if (!e.data?.strataWidget) return
  const box = boxes.find((b) => b.querySelector('iframe')?.contentWindow === e.source)
  const f = box?.querySelector('iframe')
  if (!box || !f || !(e.data.h > 0)) return
  box.dataset.h = String(e.data.h)
  f.style.height = `${e.data.h}px`
}

// 切换深浅色：已加载的交互图按新主题重载
watch(isDark, () => boxes.forEach((b) => {
  const f = b.querySelector('iframe')
  if (f) f.src = widgetSrc(b)
}))

// ---------- 术语浮窗 ----------
type Term = { term: string; en?: string; meaning: string; url: string; chapter: string; chapterTitle: string }
const pop = reactive({ show: false, x: 0, y: 0, t: null as Term | null })
const popEl = ref<HTMLElement | null>(null)
let terms: Record<string, Term> | null = null
let termsLoading: Promise<void> | null = null
let cur: HTMLElement | null = null
let hideTimer: ReturnType<typeof setTimeout> | undefined
const hover = typeof matchMedia !== 'undefined' && matchMedia('(hover: hover)').matches

function loadTerms() {
  termsLoading ??= fetch(`${BASE}/terms.json`).then((r) => r.json()).then((d) => { terms = d })
  return termsLoading
}

async function show(el: HTMLElement) {
  await loadTerms()
  const t = terms?.[el.dataset.term ?? '']
  if (!t) return
  clearTimeout(hideTimer)
  cur = el
  pop.t = t
  pop.show = true
  await nextTick()
  const r = el.getBoundingClientRect()
  const w = popEl.value!.offsetWidth
  const h = popEl.value!.offsetHeight
  pop.x = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, innerWidth - w - 8))
  pop.y = r.top - h - 8 > 0 ? r.top - h - 8 : Math.min(r.bottom + 8, innerHeight - h - 8)
}

function close() {
  pop.show = false
  cur = null
}
function later() {
  clearTimeout(hideTimer)
  hideTimer = setTimeout(close, 250)
}
function keep() {
  clearTimeout(hideTimer)
}

const termOf = (t: EventTarget | null) => (t as Element | null)?.closest?.('.strata-body [data-term]') as HTMLElement | null

function onOver(e: MouseEvent) {
  const el = termOf(e.target)
  if (el && hover) show(el)
}
function onOut(e: MouseEvent) {
  if ((e.target as Element)?.closest?.('.strata-body [data-term], .strata-term-pop')) later()
}
function onFocusIn(e: FocusEvent) {
  const el = termOf(e.target)
  if (el) show(el)
}
function onClick(e: MouseEvent) {
  const el = termOf(e.target)
  if (el) {
    if (el !== cur || !pop.show) show(el)
    return
  }
  if (!(e.target as Element)?.closest?.('.strata-term-pop')) close()
}
const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close() }

function setup() {
  close()
  setupWidgets()
}

onContentUpdated(() => requestAnimationFrame(setup))

onMounted(() => {
  addEventListener('message', onMessage)
  addEventListener('scroll', close, { passive: true })
  document.addEventListener('mouseover', onOver)
  document.addEventListener('mouseout', onOut)
  document.addEventListener('focusin', onFocusIn)
  document.addEventListener('click', onClick)
  document.addEventListener('keydown', onKey)
  requestAnimationFrame(setup)
})

onBeforeUnmount(() => {
  observers.forEach((o) => o.disconnect())
  removeEventListener('message', onMessage)
  removeEventListener('scroll', close)
  document.removeEventListener('mouseover', onOver)
  document.removeEventListener('mouseout', onOut)
  document.removeEventListener('focusin', onFocusIn)
  document.removeEventListener('click', onClick)
  document.removeEventListener('keydown', onKey)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-show="pop.show && pop.t"
      ref="popEl"
      class="strata-term-pop"
      role="tooltip"
      :style="{ left: pop.x + 'px', top: pop.y + 'px' }"
      @mouseover="keep"
    >
      <template v-if="pop.t">
        <p class="tp-head"><strong>{{ pop.t.term }}</strong><span v-if="pop.t.en && pop.t.en !== pop.t.term" class="tp-en">{{ pop.t.en }}</span></p>
        <p class="tp-meaning">{{ pop.t.meaning }}</p>
        <a class="tp-link" :href="pop.t.url">第 {{ Number(pop.t.chapter) }} 章 · {{ pop.t.chapterTitle }} →</a>
      </template>
    </div>
  </Teleport>
</template>
