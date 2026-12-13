<script setup lang="ts">
// 正文末尾的“本章笔记”：一段自由笔记（自动保存）+ 本章全部高亮与批注的列表。
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useData, useRoute, withBase } from 'vitepress'
import { db, fmtTime, normPath, orphans, page, persist } from './store'

const route = useRoute()
const { page: pageData } = useData()

const key = computed(() => normPath(route.path))
const current = computed(() => db.pages[key.value])
const highlights = computed(() => current.value?.highlights ?? [])

const draft = ref(current.value?.note ?? '')
const savedAt = ref(current.value?.noteUpdated)
let timer: ReturnType<typeof setTimeout> | undefined

function save() {
  clearTimeout(timer)
  timer = undefined
  const e = page(route.path, pageData.value.title)
  const text = draft.value.trim() ? draft.value : ''
  if ((e.note ?? '') === text) return
  if (text) e.note = text
  else delete e.note
  e.noteUpdated = Date.now()
  savedAt.value = e.noteUpdated
  persist()
}

watch(draft, () => {
  clearTimeout(timer)
  timer = setTimeout(save, 500)
})

// 另一个标签页改了这一章的笔记、且这边没有正在输入时，同步过来
watch(
  () => current.value?.note,
  (v) => {
    if (!timer && (v ?? '') !== draft.value) {
      draft.value = v ?? ''
      savedAt.value = current.value?.noteUpdated
    }
  },
)

onBeforeUnmount(() => {
  if (timer) save()
})

function jump(id: string) {
  window.dispatchEvent(new CustomEvent('reader:jump', { detail: id }))
}

function remove(id: string) {
  const e = current.value
  if (!e) return
  const i = e.highlights.findIndex((h) => h.id === id)
  if (i >= 0) e.highlights.splice(i, 1)
  orphans.delete(id)
  persist()
  // 页面上的 <mark> 交给高亮组件下次定位时处理；这里直接移除
  for (const m of Array.from(document.querySelectorAll(`mark.reader-hl[data-hl="${id}"]`))) {
    const p = m.parentNode!
    while (m.firstChild) p.insertBefore(m.firstChild, m)
    p.removeChild(m)
    p.normalize()
  }
}
</script>

<template>
  <section class="reader-notes reader-ignore" aria-label="本章读书笔记">
    <div class="reader-notes-head">
      <h2>本章笔记</h2>
      <span class="reader-notes-meta">
        <template v-if="savedAt">已保存 {{ fmtTime(savedAt) }} · </template>只保存在本机浏览器 ·
        <a :href="withBase('/notes')">全部笔记与导出</a>
      </span>
    </div>
    <textarea
      v-model="draft"
      class="reader-notes-text"
      rows="4"
      placeholder="读完这一章，记下要点、疑问或想做的实验……"
      @blur="save"
    />
    <div v-if="highlights.length" class="reader-notes-list">
      <h3>本章高亮（{{ highlights.length }}）</h3>
      <ul>
        <li v-for="h in highlights" :key="h.id" :class="{ orphan: orphans.has(h.id) }">
          <button type="button" class="quote" :disabled="orphans.has(h.id)" @click="jump(h.id)">
            {{ h.text.length > 160 ? h.text.slice(0, 160) + '…' : h.text }}
          </button>
          <p v-if="h.note" class="note">{{ h.note }}</p>
          <p class="meta">
            {{ fmtTime(h.updated ?? h.created) }}
            <template v-if="orphans.has(h.id)"> · 原文已改动，页面上找不到这段文字</template>
            · <button type="button" class="link danger" @click="remove(h.id)">删除</button>
          </p>
        </li>
      </ul>
    </div>
  </section>
</template>
