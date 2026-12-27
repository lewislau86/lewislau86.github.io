<script setup lang="ts">
import { onBeforeUnmount, ref, shallowRef, type Component } from 'vue'
import { withBase } from 'vitepress'
import { canRunInBrowser } from './runtime'

const props = defineProps<{ course: string; slug: string }>()
const editor = shallowRef<Component>()
const loading = ref(false)
const error = ref(false)
const request = new AbortController()
const notebook = shallowRef()
async function open() {
  if (loading.value) return
  loading.value = true
  error.value = false
  try {
    const url = withBase('/' + props.course + '/notebooks/' + props.slug + '.ipynb')
    const [module, response] = await Promise.all([
      import('./NotebookLab.vue'),
      fetch(url, { signal: request.signal }),
    ])
    if (!response.ok) throw new Error('Notebook unavailable')
    const data = await response.json()
    if (!Array.isArray(data.cells)) throw new Error('Invalid notebook')
    notebook.value = data
    editor.value = module.default
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}
onBeforeUnmount(() => request.abort())
</script>

<template>
  <div class="nb-launch reader-ignore">
    <div>
      <strong>Notebook 实验室</strong>
      <p v-if="error" role="alert">打开失败，请重试或使用下方的预览与下载。</p>
      <p v-else-if="canRunInBrowser(course, slug)">在浏览器里改参数、逐格运行，结果留在本机。</p>
      <p v-else>在线编辑并下载副本。完整实验请在 Colab 或本地运行。</p>
    </div>
    <button type="button" :disabled="loading" @click="open">{{ loading ? '正在打开…' : '打开实验室' }}</button>
    <component :is="editor" v-if="editor" v-bind="props" :notebook="notebook" @close="editor = undefined" />
  </div>
</template>

<style scoped>
.nb-launch { display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between; margin:16px 0 24px; padding:16px 18px; border:1px solid var(--vp-c-divider); border-radius:12px; background:var(--vp-c-bg-soft); }
.nb-launch p { margin:3px 0 0; color:var(--vp-c-text-2); font-size:14px; line-height:1.6; }
.nb-launch button { padding:8px 16px; border-radius:8px; font-size:14px; font-weight:600; color:var(--vp-button-brand-text); background:var(--vp-button-brand-bg); }
.nb-launch button:hover { background:var(--vp-button-brand-hover-bg); }
</style>
