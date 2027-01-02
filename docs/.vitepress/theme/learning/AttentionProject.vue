<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { withBase } from 'vitepress'
const emit = defineEmits<{ tutor: [prompt: string]; pass: [] }>()
const props = defineProps<{ completed: boolean }>()
const starter = `import math

def attention(q, k, v, causal=True):
    # 1. 对每个查询计算它与可见键的缩放点积
    # 2. 减去行最大值后计算 Softmax
    # 3. 对 V 加权求和，返回二维列表
    return []`
const code = ref(starter)
const source = withBase('/learning/attention.py')
const output = ref('')
const running = ref(false)
const passed = ref(false)
let job: AbortController | undefined
let worker: Worker | undefined
let timer: ReturnType<typeof setTimeout>
function stop(message = '') {
  clearTimeout(timer)
  job?.abort()
  worker?.terminate()
  job = undefined
  worker = undefined
  running.value = false
  if (message) output.value = message
}
function invalidate() {
  passed.value = false
  output.value = ''
}
async function run() {
  if (running.value) return
  invalidate()
  running.value = true
  output.value = '正在加载测试与 Python…'
  timer = setTimeout(() => stop('运行超时，请检查循环或下载到本地验证。'), 90000)
  const current = (job = new AbortController())
  try {
    const response = await fetch(source, { signal: current.signal })
    const tests = (await response.text()).split('# region checks')[1]?.split('# endregion checks')[0]
    if (current.signal.aborted) return
    if (!response.ok || !tests) throw Error()
    worker = new Worker(withBase('/notebook-worker.js'), { type: 'module' })
    worker.onerror = () => stop('未能加载 Python。请重试或下载完整脚本。')
    worker.onmessage = ({ data }) => {
      if (data.ready) {
        output.value = '正在检验实现…'
        return
      }
      if (!Array.isArray(data.outputs)) return
      const logs: { output_type: string; text?: string; evalue?: string }[] = data.outputs
      const text = logs
        .map((x) => x.evalue || x.text || '')
        .join('')
        .trim()
      passed.value = !logs.some((x) => x.output_type === 'error') && text.endsWith('全部通过 · 单头注意力')
      stop(text.slice(-1600) || '没有得到测试结果，请检查函数。')
      if (passed.value) emit('pass')
    }
    worker.postMessage(code.value + '\n\n' + tests)
  } catch {
    if (!current.signal.aborted) stop('加载失败，请重试或下载脚本到本地运行。')
  }
}
onBeforeUnmount(() => stop())
</script>

<template>
  <section class="project">
    <h3>结课挑战 · 实现单头注意力</h3>
    <p>
      用标准库实现 attention。Q、K 的形状为 n × d，V 为 n × dᵥ，返回 n × dᵥ 的二维列表。按 √d 缩放。causal
      为真时，第 i 行只能访问 0 至 i。
    </p>
    <p class="subtle">
      首次运行按需加载约 13 MB 的 Python 环境。只运行可信代码。草稿随专题关闭而丢弃，可先复制保存。{{
        completed ? '已有通过记录。' : ''
      }}
    </p>
    <textarea
      v-model="code"
      aria-label="单头注意力 Python 实现"
      :readonly="running"
      spellcheck="false"
      autocapitalize="off"
      rows="11"
      @input="invalidate"
    />
    <div class="learn-actions">
      <button v-if="running" @click="stop('已停止运行。')">停止运行</button>
      <button v-else class="solid" @click="run">运行 6 组测试</button>
      <button
        :disabled="running"
        @click="
          emit(
            'tutor',
            '如何用纯 Python 实现带因果掩码的单头注意力？先给一个边界条件提示，暂时不要写完整实现。',
          )
        "
      >
        请 AI 提示
      </button>
      <a :href="source" download>下载参考实现与测试</a>
    </div>
    <pre v-if="output" role="status">{{ output }}</pre>
    <p v-if="passed">
      六组样例全部通过。可以继续在
      <a href="/tinyllm/notebooks/self-attention.html" target="_blank" rel="noopener">TinyLLM Notebook ↗</a>
      中实现多头版本。
    </p>
  </section>
</template>
<style scoped>
.project textarea,
.project pre {
  width: 100%;
  background: var(--vp-c-bg-soft);
  color: inherit;
  padding: 14px;
  border-radius: 12px;
  font: 14px/1.65 var(--vp-font-family-mono);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.project textarea {
  border: 1px solid var(--vp-c-divider);
  resize: vertical;
}
.project pre {
  max-height: 220px;
  overflow: auto;
}
</style>
