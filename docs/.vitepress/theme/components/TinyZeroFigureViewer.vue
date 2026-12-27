<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

// 正文始终是指向原图的普通链接。只接管当前页的单击，保留在新标签打开的操作。
const dialog = ref<HTMLDialogElement>()
const viewport = ref<HTMLDivElement>()
const src = ref('')
const alt = ref('')
const fit = ref(false)

function open(event: MouseEvent) {
  if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey ||
      event.shiftKey || event.altKey || !(event.target instanceof Element)) return
  const link = event.target.closest<HTMLAnchorElement>('.tinyzero-course .vp-doc a[href*="/tinyzero/figures/"], .tinyllm-course .vp-doc a[href*="/tinyllm/figures/"], .math-book .vp-doc a[href*="/math-for-llms/figures/"], .qwen3guard-course .vp-doc a[href*="/qwen3guard/figures/"]')
  const img = link?.querySelector('img')
  if (!link || !img || !dialog.value) return
  event.preventDefault()
  src.value = link.href
  alt.value = img.alt
  fit.value = false
  dialog.value.showModal()
  nextTick(() => viewport.value?.scrollTo(0, 0))
}

onMounted(() => document.addEventListener('click', open))
onBeforeUnmount(() => {
  document.removeEventListener('click', open)
  dialog.value?.close()
})
</script>

<template>
  <dialog ref="dialog" class="zero-viewer reader-ignore" aria-label="放大查看配图"
          @click.self="dialog?.close()" @close="src = ''">
    <div class="tools">
      <button type="button" @click="fit = !fit">{{ fit ? '放大' : '适应窗口' }}</button>
      <a :href="src" target="_blank" rel="noopener">原图 ↗</a>
      <button type="button" autofocus @click="dialog?.close()">关闭</button>
    </div>
    <div ref="viewport" class="viewport" tabindex="0" aria-label="可滚动查看全图">
      <img v-if="src" :src="src" :alt="alt" :class="{ fit }">
    </div>
  </dialog>
</template>

<style>
:is(.tinyzero-course, .tinyllm-course, .math-book, .qwen3guard-course) .vp-doc a[href*="/figures/"]:has(> img) {
  display: block;
  cursor: zoom-in;
  border-radius: 8px;
}
:is(.tinyzero-course, .tinyllm-course, .math-book, .qwen3guard-course) .vp-doc a[href*="/figures/"]:is(:hover, :focus-visible):has(> img) {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
html:has(dialog.zero-viewer[open]) { overflow: hidden; }
</style>

<style scoped>
.zero-viewer {
  margin: auto;
  padding: 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
  width: min(96vw, 1180px);
  max-width: 96vw;
  max-height: 94dvh;
}
.zero-viewer::backdrop { background: rgb(15 23 42 / 72%); }
.tools { display: flex; align-items: center; justify-content: flex-end; gap: 8px; padding: 4px 8px; }
.tools :is(button, a) { font-size: 14px; font-weight: 500; color: var(--vp-c-brand-1); padding: 10px; line-height: 24px; }
.viewport { overflow: auto; max-height: calc(94dvh - 56px); overscroll-behavior: contain; background: #f8fafc; }
.viewport img { display: block; width: max(100%, 680px); max-width: none; }
.viewport img.fit { width: 100%; max-height: calc(94dvh - 56px); object-fit: contain; }
</style>
