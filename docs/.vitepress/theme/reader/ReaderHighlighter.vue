<script setup lang="ts">
// 划词高亮与批注：选中正文 → 浮出工具条；点已有高亮 → 编辑批注或删除。
// 高亮按“原文 + 前后文”存进 localStorage，每次进入页面时重新定位并标出。
import { nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onContentUpdated, useData, useRoute } from 'vitepress'
import { describe, locate, setNoteFlag, unwrap, wrap } from './anchor'
import { newId, orphans, page, persist, type Highlight } from './store'

const route = useRoute()
const { page: pageData } = useData()

const toolbar = reactive({ show: false, x: 0, y: 0 })
const pop = reactive({ show: false, x: 0, y: 0, id: '', text: '', note: '' })
const noteBox = ref<HTMLTextAreaElement | null>(null)
let pendingRange: Range | null = null

function contentRoot(): HTMLElement | null {
  return document.querySelector('.VPDoc main .vp-doc')
}

function entry() {
  return page(route.path, pageData.value.title)
}

/** 把本页存过的高亮重新标到页面上；找不到原文的标成 orphan。 */
function applyAll() {
  const root = contentRoot()
  if (!root) return
  const e = entry()
  for (const h of e.highlights) {
    if (root.querySelector(`mark.reader-hl[data-hl="${h.id}"]`)) continue
    const at = locate(root, h)
    if (at) {
      wrap(root, at.start, at.end, h.id, !!h.note)
      orphans.delete(h.id)
    } else {
      orphans.add(h.id)
    }
  }
  const hash = decodeURIComponent(location.hash)
  if (hash.startsWith('#hl-')) {
    const el = document.getElementById(hash.slice(1))
    if (el) {
      el.scrollIntoView({ block: 'center' })
      flash(hash.slice(4))
    }
  }
}

function flash(id: string) {
  const root = contentRoot()
  if (!root) return
  const marks = root.querySelectorAll(`mark.reader-hl[data-hl="${id}"]`)
  marks.forEach((m) => m.classList.add('reader-flash'))
  setTimeout(() => marks.forEach((m) => m.classList.remove('reader-flash')), 1600)
}

function hideAll() {
  toolbar.show = false
  pop.show = false
  pendingRange = null
}

function onSelectionDone() {
  const sel = window.getSelection()
  const root = contentRoot()
  if (!sel || sel.isCollapsed || sel.rangeCount === 0 || !root) {
    toolbar.show = false
    return
  }
  const range = sel.getRangeAt(0)
  if (!root.contains(range.commonAncestorContainer)) {
    toolbar.show = false
    return
  }
  if (!sel.toString().trim()) return
  const rect = range.getBoundingClientRect()
  pendingRange = range.cloneRange()
  pop.show = false
  toolbar.x = rect.left + rect.width / 2 + window.scrollX
  toolbar.y = rect.top + window.scrollY - 8
  toolbar.show = true
}

let timer: ReturnType<typeof setTimeout> | undefined
function scheduleCheck(delay: number) {
  clearTimeout(timer)
  timer = setTimeout(onSelectionDone, delay)
}
const onMouseUp = (ev: MouseEvent) => {
  if ((ev.target as Element)?.closest?.('.reader-float')) return
  scheduleCheck(10)
}
const onTouchEnd = (ev: TouchEvent) => {
  if ((ev.target as Element)?.closest?.('.reader-float')) return
  scheduleCheck(350)
}
const onKeyUp = (ev: KeyboardEvent) => {
  if (ev.key === 'Escape') return hideAll()
  if (ev.shiftKey) scheduleCheck(10)
}
const onSelectionChange = () => {
  const sel = window.getSelection()
  if (toolbar.show && (!sel || sel.isCollapsed)) toolbar.show = false
}

function create(withNote: boolean) {
  const root = contentRoot()
  if (!root || !pendingRange) return
  const q = describe(root, pendingRange)
  if (!q) return hideAll()
  const h: Highlight = { id: newId(), text: q.text, prefix: q.prefix, suffix: q.suffix, note: '', created: Date.now() }
  entry().highlights.push(h)
  persist()
  const marks = wrap(root, q.start, q.end, h.id, false)
  window.getSelection()?.removeAllRanges()
  toolbar.show = false
  pendingRange = null
  if (withNote && marks[0]) openPopover(h.id, marks[0])
}

function openPopover(id: string, mark: Element) {
  const h = entry().highlights.find((x) => x.id === id)
  if (!h) return
  const rect = mark.getBoundingClientRect()
  pop.id = id
  pop.text = h.text
  pop.note = h.note
  pop.x = Math.min(Math.max(rect.left + window.scrollX, 8 + window.scrollX), window.scrollX + window.innerWidth - 328)
  pop.y = rect.bottom + window.scrollY + 6
  pop.show = true
  toolbar.show = false
  nextTick(() => noteBox.value?.focus())
}

const onClick = (ev: MouseEvent) => {
  const t = ev.target as Element
  if (t?.closest?.('.reader-float')) return
  const mark = t?.closest?.('mark.reader-hl') as HTMLElement | null
  const sel = window.getSelection()
  if (mark && (!sel || sel.isCollapsed)) {
    openPopover(mark.dataset.hl!, mark)
    return
  }
  if (pop.show) pop.show = false
}

function saveNote() {
  const h = entry().highlights.find((x) => x.id === pop.id)
  if (!h) return
  h.note = pop.note.trim()
  h.updated = Date.now()
  persist()
  const root = contentRoot()
  if (root) setNoteFlag(root, h.id, !!h.note)
  pop.show = false
}

function removeHighlight() {
  const e = entry()
  const i = e.highlights.findIndex((x) => x.id === pop.id)
  if (i >= 0) e.highlights.splice(i, 1)
  orphans.delete(pop.id)
  persist()
  const root = contentRoot()
  if (root) unwrap(root, pop.id)
  pop.show = false
}

// 供“本章笔记”列表调用：滚到某条高亮并闪一下
function onJump(ev: Event) {
  const id = (ev as CustomEvent<string>).detail
  const el = document.getElementById(`hl-${id}`)
  if (!el) return
  el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  flash(id)
}

onContentUpdated(() => {
  hideAll()
  // 等 Vue 把正文和其中的组件都挂好
  requestAnimationFrame(() => requestAnimationFrame(applyAll))
})

onMounted(() => {
  document.addEventListener('mouseup', onMouseUp)
  document.addEventListener('touchend', onTouchEnd)
  document.addEventListener('keyup', onKeyUp)
  document.addEventListener('selectionchange', onSelectionChange)
  document.addEventListener('click', onClick)
  window.addEventListener('reader:jump', onJump)
  requestAnimationFrame(applyAll)
})

onBeforeUnmount(() => {
  clearTimeout(timer)
  document.removeEventListener('mouseup', onMouseUp)
  document.removeEventListener('touchend', onTouchEnd)
  document.removeEventListener('keyup', onKeyUp)
  document.removeEventListener('selectionchange', onSelectionChange)
  document.removeEventListener('click', onClick)
  window.removeEventListener('reader:jump', onJump)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="toolbar.show"
      class="reader-float reader-toolbar"
      :style="{ left: toolbar.x + 'px', top: toolbar.y + 'px' }"
      @mousedown.prevent
    >
      <button type="button" @click="create(false)">高亮</button>
      <button type="button" @click="create(true)">高亮并写批注</button>
    </div>
    <div
      v-if="pop.show"
      class="reader-float reader-popover"
      :style="{ left: pop.x + 'px', top: pop.y + 'px' }"
    >
      <blockquote>{{ pop.text.length > 120 ? pop.text.slice(0, 120) + '…' : pop.text }}</blockquote>
      <textarea
        ref="noteBox"
        v-model="pop.note"
        rows="4"
        placeholder="写下你的批注（只保存在本机浏览器）"
        @keydown.meta.enter="saveNote"
        @keydown.ctrl.enter="saveNote"
      />
      <div class="reader-popover-actions">
        <button type="button" class="primary" @click="saveNote">保存</button>
        <button type="button" class="danger" @click="removeHighlight">删除高亮</button>
        <button type="button" @click="pop.show = false">关闭</button>
      </div>
    </div>
  </Teleport>
</template>
