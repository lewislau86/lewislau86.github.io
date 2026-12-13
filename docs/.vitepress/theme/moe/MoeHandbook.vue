<script setup lang="ts">
// 《终极 MoE 训练手册》各页的交互：交互图懒加载、脚注浮窗、复制代码、旧单页地址的锚点跳转。
// 正文是 scripts/import-moe-handbook.py 从上游构建结果导入的静态 HTML；这里接上原来由内联脚本完成的功能。
import { nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onContentUpdated, useRoute, useRouter } from 'vitepress'
import anchors from './anchors.json'

const BASE = '/moe-handbook-zh'
const route = useRoute()
const router = useRouter()

// ---------- 交互图：进入视口附近才加载 iframe，离开很远就卸掉 ----------
let observers: IntersectionObserver[] = []
let boxes: HTMLElement[] = []

function fit(box: HTMLElement) {
  const f = box.querySelector('iframe')
  if (!f) return
  const w = +box.dataset.w! + 2
  const h = +box.dataset.h! + 2
  const col = box.parentElement!.clientWidth
  box.parentElement!.style.setProperty('--w', `${w}px`)
  f.style.width = `${w}px`
  f.style.height = `${h}px`
  // 图比正文栏宽时整体缩小
  f.style.zoom = String(Math.min(1, col / w))
  box.style.maxWidth = `${w}px`
  box.style.aspectRatio = `${w}/${h}`
}

function tellVisible(box: HTMLElement) {
  box.querySelector('iframe')?.contentWindow?.postMessage({ moevizVisible: box.dataset.vis === '1' }, '*')
}

function load(box: HTMLElement) {
  if (box.querySelector('iframe')) return
  const f = document.createElement('iframe')
  f.src = `${BASE}/viz/index.html?c=${box.dataset.name}${box.dataset.q ?? ''}`
  f.title = box.dataset.name ?? ''
  f.setAttribute('scrolling', 'no')
  f.addEventListener('load', () => {
    box.classList.add('loaded')
    tellVisible(box)
  })
  box.append(f)
  fit(box)
}

function setupViz() {
  observers.forEach((o) => o.disconnect())
  boxes = Array.from(document.querySelectorAll<HTMLElement>('.moe-body .viz-box'))
  if (!boxes.length) {
    observers = []
    return
  }
  const near = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && load(e.target as HTMLElement)), { rootMargin: '150% 0px' })
  const far = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) return
    const box = e.target as HTMLElement
    box.querySelector('iframe')?.remove()
    box.classList.remove('loaded')
  }), { rootMargin: '400% 0px' })
  const vis = new IntersectionObserver((es) => es.forEach((e) => {
    const box = e.target as HTMLElement
    box.dataset.vis = e.isIntersecting ? '1' : ''
    tellVisible(box)
  }), { threshold: 0.3 })
  observers = [near, far, vis]
  boxes.forEach((b) => observers.forEach((o) => o.observe(b)))
}

function goAnchor(id: string) {
  const page = (anchors as Record<string, string>)[id]
  if (!page) return
  const el = document.getElementById(id)
  if (el && route.path.replace(/\.html$/, '').endsWith(`/${page}`)) el.scrollIntoView({ behavior: 'smooth' })
  else router.go(`${BASE}/${page}#${id}`)
}

function onMessage(e: MessageEvent) {
  const d = e.data
  if (d && d.moevizNav) return goAnchor('s-' + String(d.moevizNav).replace('.', '-'))
  if (!d || !d.moeviz) return
  const box = boxes.find((b) => b.querySelector('iframe')?.contentWindow === e.source)
  if (box && (+box.dataset.w! !== d.w || +box.dataset.h! !== d.h)) {
    box.dataset.w = d.w
    box.dataset.h = d.h
    fit(box)
  }
}
const onResize = () => boxes.forEach(fit)

// ---------- 脚注浮窗：数据按需加载 ----------
const pop = reactive({ show: false, html: '', x: 0, y: 0 })
const popEl = ref<HTMLElement | null>(null)
let fnData: Record<string, string> | null = null
let fnLoading: Promise<void> | null = null
let hideTimer: ReturnType<typeof setTimeout> | undefined
let cur: Element | null = null
let pinned = false
const hover = typeof matchMedia !== 'undefined' && matchMedia('(hover: hover)').matches

function loadFn() {
  fnLoading ??= fetch(`${BASE}/fn-data.json`).then((r) => r.json()).then((d) => { fnData = d })
  return fnLoading
}

function close() {
  pop.show = false
  cur = null
  pinned = false
}

async function show(a: HTMLElement) {
  await loadFn()
  const keys = (a.dataset.ks || a.parentElement?.dataset.k || '').split(' ').filter((k) => fnData![k])
  if (!keys.length) return
  clearTimeout(hideTimer)
  cur = a
  pop.html = keys.map((k) => `<div class="fp-card">${fnData![k]}</div>`).join('')
  pop.show = true
  await nextTick()
  const r = a.getBoundingClientRect()
  const w = popEl.value!.offsetWidth
  const h = popEl.value!.offsetHeight
  pop.x = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, innerWidth - w - 8))
  pop.y = r.top - h - 8 > 0 ? r.top - h - 8 : Math.min(r.bottom + 8, innerHeight - h - 8)
}

function keep() {
  clearTimeout(hideTimer)
}

function later() {
  if (pinned) return
  clearTimeout(hideTimer)
  hideTimer = setTimeout(close, 250)
}

const footRef = (t: EventTarget | null) => (t as Element | null)?.closest?.('.moe-body a[data-footnote-ref]') as HTMLElement | null

function onOver(e: MouseEvent) {
  const a = footRef(e.target)
  if (a && hover && !pinned) show(a)
}
function onOut(e: MouseEvent) {
  if ((e.target as Element)?.closest?.('.moe-body a[data-footnote-ref], .moe-fn-pop')) later()
}
async function onClick(e: MouseEvent) {
  const t = e.target as Element
  // 复制代码
  const b = t?.closest?.('.moe-body .copy-code') as HTMLButtonElement | null
  if (b) {
    try {
      await navigator.clipboard.writeText(b.closest('.code-window')!.querySelector('code')!.textContent ?? '')
      b.textContent = '已复制'
    } catch {
      b.textContent = '选择并复制'
    }
    setTimeout(() => { b.textContent = '复制' }, 1600)
    return
  }
  const a = footRef(t)
  if (a) {
    e.preventDefault()
    e.stopPropagation()
    if (a === cur && pinned) close()
    else {
      await show(a)
      pinned = true
    }
  } else if (!t?.closest?.('.moe-fn-pop')) close()
}
const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close() }

// ---------- 旧的单页地址：/moe-handbook-zh/#s-3-3 → 对应的新页面 ----------
function redirectOldAnchor() {
  const p = route.path.replace(/index\.html$/, '').replace(/\.html$/, '')
  if (p !== `${BASE}/` && p !== BASE) return
  const id = decodeURIComponent(location.hash.slice(1))
  const page = (anchors as Record<string, string>)[id]
  if (page) router.go(`${BASE}/${page}#${id}`)
}

function setup() {
  close()
  setupViz()
  redirectOldAnchor()
}

onContentUpdated(() => requestAnimationFrame(setup))

onMounted(() => {
  addEventListener('message', onMessage)
  addEventListener('resize', onResize)
  addEventListener('scroll', close, { passive: true })
  document.addEventListener('mouseover', onOver)
  document.addEventListener('mouseout', onOut)
  // 捕获阶段：先于 VitePress 路由处理脚注链接
  document.addEventListener('click', onClick, true)
  document.addEventListener('keydown', onKey)
  requestAnimationFrame(setup)
})

onBeforeUnmount(() => {
  observers.forEach((o) => o.disconnect())
  removeEventListener('message', onMessage)
  removeEventListener('resize', onResize)
  removeEventListener('scroll', close)
  document.removeEventListener('mouseover', onOver)
  document.removeEventListener('mouseout', onOut)
  document.removeEventListener('click', onClick, true)
  document.removeEventListener('keydown', onKey)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-show="pop.show"
      ref="popEl"
      class="moe-fn-pop"
      role="dialog"
      aria-label="来源"
      :style="{ left: pop.x + 'px', top: pop.y + 'px' }"
      @mouseover="keep"
      v-html="pop.html"
    />
  </Teleport>
</template>
