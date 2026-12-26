<script setup lang="ts">
// “我的笔记”页：按书汇总收藏、每章笔记和高亮批注；最近阅读；导出、导入与清空。
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import {
  BOOKS, bookOf, clearAll, db, download, exportJSON, exportMarkdown, fmtTime, importJSON, persist,
  type PageEntry,
} from './store'

type Item = { path: string; e: PageEntry }

const filter = ref('')
const message = ref('')

const all = computed<Item[]>(() => Object.entries(db.pages).map(([path, e]) => ({ path, e })))

const recent = computed(() =>
  all.value
    .filter((x) => x.e.lastRead)
    .sort((a, b) => (b.e.lastRead ?? 0) - (a.e.lastRead ?? 0))
    .slice(0, 8),
)

const bookmarks = computed(() =>
  all.value.filter((x) => x.e.bookmarked).sort((a, b) => (b.e.bookmarked ?? 0) - (a.e.bookmarked ?? 0)),
)

function matches(x: Item, q: string): boolean {
  if (!q) return true
  const hay = [x.e.title, x.e.note ?? '', ...x.e.highlights.flatMap((h) => [h.text, h.note])].join('\n').toLowerCase()
  return hay.includes(q)
}

/** 有笔记或高亮的页面，按书分组；书的顺序与站点导航一致。 */
const groups = computed(() => {
  const q = filter.value.trim().toLowerCase()
  const order = [...new Set(BOOKS.map(([, name]) => name)), '其他']
  const map = new Map<string, Item[]>()
  for (const x of all.value) {
    if (!x.e.note && x.e.highlights.length === 0) continue
    if (!matches(x, q)) continue
    const b = bookOf(x.path)
    if (!map.has(b)) map.set(b, [])
    map.get(b)!.push(x)
  }
  for (const items of map.values()) items.sort((a, b) => a.path.localeCompare(b.path, 'zh-CN', { numeric: true }))
  return order.filter((b) => map.has(b)).map((b) => ({ book: b, items: map.get(b)! }))
})

const stats = computed(() => {
  let notes = 0
  let hls = 0
  for (const x of all.value) {
    if (x.e.note) notes++
    hls += x.e.highlights.length
  }
  return { bookmarks: bookmarks.value.length, notes, hls }
})

function href(path: string, hash = '') {
  return withBase(path) + hash
}

function unbookmark(x: Item) {
  delete x.e.bookmarked
  persist()
}

function stamp() {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}`
}

function exportMd() {
  download(`读书笔记-${stamp()}.md`, exportMarkdown(location.origin), 'text/markdown;charset=utf-8')
}

function exportBackup() {
  download(`读书笔记备份-${stamp()}.json`, exportJSON(), 'application/json')
}

const fileInput = ref<HTMLInputElement | null>(null)
async function onImport(ev: Event) {
  const f = (ev.target as HTMLInputElement).files?.[0]
  if (!f) return
  try {
    const n = importJSON(await f.text())
    message.value = `已导入 ${n} 页的记录（与本机已有的记录合并）。`
  } catch (err) {
    message.value = `导入失败：${(err as Error).message}`
  }
  if (fileInput.value) fileInput.value.value = ''
}

function onClear() {
  if (!confirm('确定清空本机保存的全部书签、笔记和高亮？建议先导出备份。此操作不能撤销。')) return
  clearAll()
  message.value = '已清空。'
}
</script>

<template>
  <div class="my-notes">
    <p class="my-notes-stats">
      收藏 <strong>{{ stats.bookmarks }}</strong> 章 · 笔记 <strong>{{ stats.notes }}</strong> 篇 · 高亮
      <strong>{{ stats.hls }}</strong> 处
    </p>

    <div class="my-notes-actions">
      <button type="button" @click="exportMd">导出 Markdown</button>
      <button type="button" @click="exportBackup">导出备份（JSON）</button>
      <button type="button" @click="fileInput?.click()">导入备份</button>
      <input ref="fileInput" type="file" accept="application/json,.json" hidden @change="onImport" />
      <button type="button" class="danger" @click="onClear">清空</button>
    </div>
    <p v-if="message" class="my-notes-message">{{ message }}</p>

    <h2 id="recent">最近阅读</h2>
    <p v-if="!recent.length" class="my-notes-empty">还没有阅读记录。打开任意一章往下读，这里会记下你读到的位置。</p>
    <ul v-else class="my-notes-plain">
      <li v-for="x in recent" :key="x.path">
        <a :href="href(x.path, x.e.lastHeading ? '#' + encodeURIComponent(x.e.lastHeading.id) : '')">{{ x.e.title || x.path }}</a>
        <span class="muted">
          <template v-if="x.e.lastHeading"> · 读到「{{ x.e.lastHeading.text }}」</template>
          · {{ fmtTime(x.e.lastRead) }} · {{ bookOf(x.path) }}
        </span>
      </li>
    </ul>

    <h2 id="bookmarks">收藏的章节</h2>
    <p v-if="!bookmarks.length" class="my-notes-empty">还没有收藏。在章节顶部点“☆ 收藏本章”。</p>
    <ul v-else class="my-notes-plain">
      <li v-for="x in bookmarks" :key="x.path">
        <a :href="href(x.path)">{{ x.e.title || x.path }}</a>
        <span class="muted"> · {{ bookOf(x.path) }} · {{ fmtTime(x.e.bookmarked) }}</span>
        <button type="button" class="link danger" @click="unbookmark(x)">取消收藏</button>
      </li>
    </ul>

    <h2 id="notes">笔记与高亮</h2>
    <input v-model="filter" class="my-notes-filter" type="search" placeholder="在笔记和高亮里查找……" />
    <p v-if="!groups.length" class="my-notes-empty">
      {{ filter ? '没有找到匹配的内容。' : '还没有笔记。在正文里选中文字可以高亮、写批注；每章末尾有“本章笔记”。' }}
    </p>
    <section v-for="g in groups" :key="g.book" class="my-notes-book">
      <h3>{{ g.book }}</h3>
      <article v-for="x in g.items" :key="x.path" class="my-notes-page">
        <h4>
          <a :href="href(x.path)">{{ x.e.title || x.path }}</a>
          <span v-if="x.e.bookmarked" class="star" title="已收藏">★</span>
        </h4>
        <p v-if="x.e.note" class="my-notes-note">{{ x.e.note }}</p>
        <ul v-if="x.e.highlights.length" class="my-notes-hls">
          <li v-for="h in x.e.highlights" :key="h.id">
            <a class="quote" :href="href(x.path, '#hl-' + h.id)">{{ h.text }}</a>
            <p v-if="h.note" class="note">{{ h.note }}</p>
          </li>
        </ul>
      </article>
    </section>
  </div>
</template>
