<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'
import { canRunInBrowser } from './runtime'
import { bookOf } from '../reader/books'
import { excerpt, notebookQuestion, outputExcerpt } from './notebookTutor'
import { Notebook, type CellHandle, type Ipynb, type OutputType, type Plugin } from '@jupyter-kit/vue'
import { createEditorPlugin } from '@jupyter-kit/editor-codemirror'
import { python } from '@codemirror/lang-python'
import { EditorView } from '@codemirror/view'

const props = defineProps<{ course: string; slug: string; notebook: Ipynb }>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement>()
const ReaderAssistant = defineAsyncComponent(() => import('../reader/ReaderAssistant.vue'))
const prepareTutor = ref(false)
const tutorQuestion = ref<string>()
const includeCode = ref(false)
const includeOutput = ref(false)
const lastRun = shallowRef<{ source: string; output: string }>()
const courseName = bookOf('/' + props.course + '/')
const notebookTitle = props.notebook.cells.filter(cell => cell.cell_type === 'markdown')
  .map(cell => (Array.isArray(cell.source) ? cell.source.join('') : cell.source ?? '').match(/^#\s+(.+)$/m)?.[1])
  .find(Boolean) ?? props.slug
const tutorSelection = { title: notebookTitle.slice(0, 160), book: courseName.slice(0, 90), quote: '', before: '', after: '' }
const previewQuestion = computed(() => notebookQuestion(courseName, notebookTitle,
  includeCode.value ? lastRun.value?.source : '', includeOutput.value ? lastRun.value?.output : ''))
function openTutor() {
  tutorQuestion.value = previewQuestion.value
  prepareTutor.value = false
  includeCode.value = false
  includeOutput.value = false
}
function toggleTutor() {
  prepareTutor.value = !prepareTutor.value
  resetSharing()
  if (prepareTutor.value) dialog.value?.scrollTo(0, 0)
}
function resetSharing() {
  includeCode.value = false
  includeOutput.value = false
}

const canRun = canRunInBrowser(props.course, props.slug)
const busy = ref(false)
const dirty = ref(false)
const status = ref(canRun ? '首次运行按需加载 Python（约 13 MB）。仅运行你信任的代码。'
                         : '本实验依赖扩展库。编辑后请下载副本，在 Colab 或本地运行。')
const file = props.slug + '-edited.ipynb'
let ctx: Parameters<NonNullable<Plugin['setup']>>[0]
let worker: Worker | undefined
let cancel: (() => void) | undefined
let failed = false
const codeCells = () => ctx.cells().filter(c => c.cell.cell_type === 'code')
const original = new Map<number, string>()
const asText = (s: string | string[] | undefined) => Array.isArray(s) ? s.join('') : s || ''
const plots = new Map<OutputType, string>()
for (const cell of props.notebook.cells) {
  let i = 0
  for (const out of cell.outputs || []) {
    const plot = out.data?.['application/vnd.plotly.v1+json'] as { layout?: { meta?: { artifact?: string } } } | undefined
    if (!plot) continue
    const asset = plot.layout?.meta?.artifact || props.slug + '-experiment.svg'
    const path = props.course === 'tinyllm'
      ? '/tinyllm/notebooks/img/' + props.slug + '-' + cell.execution_count + '-' + (++i) + '.svg'
      : '/representation-learning/figures/' + asset
    plots.set(out, withBase(path))
  }
}

function stop() {
  worker?.terminate()
  worker = undefined
  cancel?.()
}

function execute(source: string): Promise<OutputType[]> {
  return new Promise(resolve => {
    if (!worker) worker = new Worker(withBase('/notebook-worker.js'), { type: 'module' })
    const current = worker
    const timeout = setTimeout(stop, 90000)
    function finish(outputs: OutputType[]) {
      clearTimeout(timeout)
      cancel = undefined
      failed = outputs.some(o => o.output_type === 'error')
      lastRun.value = { source: excerpt(source), output: outputExcerpt(outputs) }
      resetSharing()
      resolve(outputs)
    }
    cancel = () => finish([{ output_type: 'error', ename: 'Interrupted', evalue: '运行已中止',
      traceback: ['已停止或超时，Python 环境已重置。请从第一格重新运行。'] }])
    current.onerror = () => {
      current.terminate()
      worker = undefined
      finish([{ output_type: 'error', ename: 'LoadError', evalue: '无法加载 Python',
        traceback: ['无法加载 Python，请刷新重试，或下载 Notebook 在本地运行。'] }])
    }
    current.onmessage = ({ data }) => {
      if (data.ready) status.value = 'Python 已就绪，正在计算…'
      else if (Array.isArray(data.outputs)) finish(data.outputs)
    }
    current.postMessage(source)
  })
}

async function run(single?: CellHandle) {
  if (!canRun || busy.value) return
  const cells = codeCells()
  const queue = single ? [single] : cells
  if (!single) {
    stop()
    for (const cell of cells) cell.setOutputs([])
  }
  busy.value = true
  try {
    for (const cell of queue) {
      const i = cells.indexOf(cell) + 1
      status.value = worker ? '正在运行第 ' + i + ' 格…' : '正在加载 Python…'
      await cell.rerun()
      if (failed) {
        status.value = '第 ' + i + ' 格未完成，请查看下方提示。'
        cell.el.scrollIntoView({ block: 'center' })
        return
      }
    }
    status.value = single ? '第 ' + (cells.indexOf(single) + 1) + ' 格已完成。' : '已运行全部 ' + cells.length + ' 格。'
  } catch {
    stop()
    status.value = '启动失败，请刷新重试或下载到本地运行。'
  } finally {
    busy.value = false
  }
}

const editor = createEditorPlugin({
  languages: { python: python() },
  fontSize: '14px',
  extensions: [EditorView.lineWrapping, EditorView.updateListener.of(update => {
    if (update.docChanged) edited()
  })],
})
// Supply our own controls so keyboard and mouse share the same single-flight runner.
const plugins: Plugin[] = [{
  name: 'site-notebook',
  setup(context) { ctx = context },
  onMarkdownRendered(el) {
    for (const link of el.querySelectorAll('a')) {
      link.target = '_blank'
      link.rel = 'noopener noreferrer'
    }
  },
  onCodeBlock: editor.onCodeBlock,
  teardown: editor.teardown,
  cellToolbar(cell) {
    original.set(cell.index, asText(cell.cell.source))
    if (!canRun) return []
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = '▶ 运行此格'
    button.onclick = () => run(cell)
    return [button]
  },
  renderOutput(out, slot) {
    const src = plots.get(out)
    if (!src) return
    const img = document.createElement('img')
    img.src = src
    img.alt = '原实验的 Plotly 静态图'
    img.loading = 'lazy'
    slot.append(img)
    return true
  },
}]
const executor = { execute }
function shortcut(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 's') {
    event.preventDefault()
    event.stopPropagation()
    if (!busy.value) save()
    return
  }
  if (event.key !== 'Enter' || !event.shiftKey || !canRun) return
  const cell = codeCells().find(c => c.el.contains(event.target as Node))
  if (cell) {
    event.preventDefault()
    event.stopPropagation()
    run(cell)
  }
}
function edited() {
  resetSharing()
  dirty.value = codeCells().some(c => original.get(c.index) !== asText(c.cell.source))
  status.value = canRun ? '代码已修改，已有输出可能过期。建议重新运行全部。' : '代码已修改。输出仍为原实验记录，请下载后重新运行。'
}
function close() {
  if (dirty.value && !window.confirm('修改仅保留在当前窗口，请确认已下载需要的副本。现在关闭吗？')) return
  dialog.value?.close()
  emit('close')
}
function save() {
  const data = new Blob([JSON.stringify(ctx.notebook(), null, 2)], { type: 'application/x-ipynb+json' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(data)
  link.download = file
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
  status.value = '已请求下载副本，原文件保持不变。'
}
function beforeUnload(e: BeforeUnloadEvent) {
  if (dirty.value) { e.preventDefault(); e.returnValue = true }
}
onMounted(() => {
  dialog.value?.showModal()
  window.addEventListener('beforeunload', beforeUnload)
})
onBeforeUnmount(() => {
  stop()
  window.removeEventListener('beforeunload', beforeUnload)
})
</script>

<template>
  <Teleport to="body">
    <dialog ref="dialog" class="nb-lab reader-ignore" aria-label="Notebook 实验室" @cancel.prevent="close">
      <header>
        <div class="lab-actions">
          <strong>{{ slug }}.ipynb</strong>
          <button v-if="canRun && busy" @click="stop">停止并重置</button>
          <button v-else-if="canRun" class="primary" @click="run()">运行全部</button>
          <button :disabled="busy" @click="save">下载副本</button>
          <button :disabled="busy" @click="toggleTutor">AI 实验指导</button>
          <button @click="close">关闭</button>
        </div>
        <p role="status">{{ status }}</p>
      </header>
      <div v-if="prepareTutor" class="lab-tutor">
        <strong>准备实验问题 · 免费 AI</strong>
        <p>默认只带入公开课程名与标题。不会自动发送。下一步仍可编辑提问。</p>
        <template v-if="lastRun">
          <label><input v-model="includeCode" type="checkbox" /> 带入最后运行单元格的代码短摘录</label>
          <label><input v-model="includeOutput" type="checkbox" :disabled="!lastRun.output" /> 带入该次运行的输出或报错短摘录</label>
        </template>
        <p v-else>浏览器运行单元格后，可选择分享代码或输出摘录。</p>
        <p>发送前请检查密码、API Key、个人信息与本地路径。仅摘录文本，不发送整个 Notebook，摘录可能不完整。</p>
        <pre aria-label="将带入 AI 助教的提问预览">{{ previewQuestion }}</pre>
        <button :disabled="busy" @click="openTutor">预览无误，进入助教编辑</button>
        <button @click="prepareTutor = false; resetSharing()">取消</button>
      </div>
      <section @keydown.capture="shortcut" :inert="busy">
        <p v-if="canRun" class="lab-help">首次请运行全部。Shift + Enter 可运行当前格，运行全部会重置变量。每格限时 90 秒。</p>
        <Notebook :ipynb="notebook" :plugins="plugins" :executor="canRun ? executor : undefined" :filename="file" />
      </section>
    </dialog>
    <ReaderAssistant v-if="tutorQuestion !== undefined" :selection="tutorSelection" lookup no-save
      initial-mode="lab" :initial-question="tutorQuestion" @close="tutorQuestion = undefined" />
  </Teleport>
</template>

<style>
html:has(.nb-lab[open]) { overflow: hidden; }
.nb-lab { width: min(1060px, 96vw); max-width: 100vw; max-height: 96dvh; height: 94dvh; margin: auto; padding: 0; border: 1px solid var(--vp-c-divider); border-radius: 16px; background: var(--vp-c-bg); color: var(--vp-c-text-1); overscroll-behavior:contain; }
.nb-lab::backdrop { background: rgb(12 20 27 / 52%); }
.nb-lab header { position: sticky; top: 0; z-index: 5; padding: 14px 24px; border-bottom: 1px solid var(--vp-c-divider); background: var(--vp-c-bg); }
.nb-lab .lab-actions { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
.nb-lab strong { margin-right:auto; overflow-wrap:anywhere; }
.nb-lab button { border:1px solid var(--vp-c-divider); color:var(--vp-c-text-1); padding:5px 12px; border-radius:8px; font-size:14px; font-weight:550; }
.nb-lab button:hover { background:var(--vp-c-bg-soft); }
.nb-lab button.primary { background:var(--vp-button-brand-bg); color:var(--vp-button-brand-text); }
.nb-lab button:disabled { opacity:.5; }
.nb-lab header p { margin:5px 0 0; font-size:13px; color:var(--vp-c-text-2); }
.nb-lab section { padding: 10px 24px 38px; overflow-wrap:anywhere; }
.nb-lab .lab-help { font-size:13px; line-height:1.7; color:var(--vp-c-text-2); }
.nb-lab .lab-tutor { margin: 14px 24px; padding: 14px; border: 1px solid var(--vp-c-divider); border-radius: 10px; background: var(--vp-c-bg-soft); }
.nb-lab .lab-tutor p { margin: 8px 0; font-size: 13px; line-height: 1.7; color: var(--vp-c-text-2); }
.nb-lab .lab-tutor label { display: block; margin: 9px 0; font-size: 13px; cursor: pointer; }
.nb-lab .lab-tutor input { appearance: auto; accent-color: var(--vp-c-brand-1); }
.nb-lab .lab-tutor pre { white-space: pre-wrap; overflow-wrap: anywhere; background: var(--vp-c-bg); border-radius: 8px; }
.nb-lab .lab-tutor button { margin: 4px 8px 0 0; }
.nb-lab .jknb-root { max-width:none; width:100%; margin:0; }
.nb-lab .text_cell_render { line-height:1.75; }
.nb-lab .text_cell_render :is(p,ul,ol) { margin:8px 0; }
.nb-lab .text_cell_render :is(h1,h2,h3) { font-weight:650; line-height:1.4; margin:24px 0 10px; }
.nb-lab h1 { font-size:25px; }
.nb-lab h2 { font-size:20px; }
.nb-lab a, .nb-lab .tok-keyword { color:var(--vp-c-brand-1); }
.nb-lab a { text-decoration:underline; }
.nb-lab .input_prompt:not(:empty), .nb-lab .output_prompt:not(:empty) { font:13px/2 var(--vp-font-family-mono); color:var(--vp-c-text-2); margin-top:12px; }
.nb-lab .input_area { border:1px solid var(--vp-c-divider); border-radius:9px; background:var(--vp-c-bg-soft); overflow:hidden; }
.nb-lab .input_area:focus-within { border-color:var(--vp-c-brand-1); }
.nb-lab .cm-scroller { max-height:55dvh; overflow:auto; line-height:1.65; }
.nb-lab .cm-content { caret-color:var(--vp-c-text-1); }
.nb-lab .tok-comment { color:var(--vp-c-text-2); font-style:italic; }
.nb-lab :is(.tok-string,.tok-string2) { color:var(--vp-c-green-1); }
.nb-lab .tok-number { color:var(--vp-c-purple-1); }
.nb-lab .cell_toolbar { display:flex; padding:5px 10px; border-top:1px solid var(--vp-c-divider); justify-content:flex-end; }
.nb-lab .cell_toolbar button { color:var(--vp-c-brand-1); border:none; }
.nb-lab pre { overflow:auto; padding:10px 12px; max-height:44dvh; font:13px/1.65 var(--vp-font-family-mono); }
.nb-lab .output_error, .nb-lab .output_stderr { color:var(--vp-c-danger-1); }
.nb-lab img { max-width:100%; height:auto; }
@media (max-width: 640px) {
  .nb-lab { width:100vw; max-height:100dvh; height:100dvh; border:none; border-radius:0; }
  .nb-lab header, .nb-lab section { padding-inline:14px; }
  .nb-lab .lab-actions strong { flex-basis:100%; font-size:14px; }
  .nb-lab .lab-tutor { margin-inline:14px; }
  .nb-lab button { padding:5px 9px; font-size:13px; }
}
</style>
