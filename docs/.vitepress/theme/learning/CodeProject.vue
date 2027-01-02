<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { withBase } from 'vitepress'
const emit = defineEmits<{ tutor: [prompt: string]; pass: [] }>()
const props = defineProps<{ completed: boolean; replay: boolean }>()
const starter = props.replay
  ? `def replay(total, fills):
    # 单张已接受的买单，初始累计量为 0
    # 每条回报是 (trade_id, size, price)
    # 检查重复、冲突和超额，再累计
    return (0, total, 0)`
  : `import math

def attention(q, k, v, causal=True):
    # 1. 对每个查询计算它与可见键的缩放点积
    # 2. 减去行最大值后计算 Softmax
    # 3. 对 V 加权求和，返回二维列表
    return []`
const code = ref(starter)
const source = withBase(props.replay ? '/learning/order_replay.py' : '/learning/attention.py')
const title = props.replay ? '订单回放' : '单头注意力'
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
      passed.value = !logs.some((x) => x.output_type === 'error') && text.endsWith('全部通过 · ' + title)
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
    <h3>结课挑战 · {{ replay ? '重放成交回报' : '实现单头注意力' }}</h3>
    <template v-if="replay">
      <p>
        为一张已接受的买单实现 replay(total, fills)。总手数、每笔手数和以分为单位的单价均为正整数，乘数为
        1，不计费用。回报按到达顺序给出，每项依次为成交号、手数和单价。返回三元组（累计手数，剩余手数，累计成交额分）。
      </p>
      <p>
        完全相同的回报只计一次。若同号的价格或数量发生变化，或累计量超过订单总量，请抛出
        ValueError。本练习遇到冲突先停下来核对。真实执行引擎还会处理价格更正。
      </p>
      <p>
        例：总量 5 手，依次收到 A（2 手 × 10000 分）、相同的 A、B（3 手 × 10100 分）。预期返回 (5, 0, 50300)。
      </p>
    </template>
    <p v-else>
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
      :aria-label="title + ' Python 实现'"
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
            replay
              ? '请为单张订单的重复成交回放提供一个边界测试提示，不写完整实现。'
              : '如何用纯 Python 实现带因果掩码的单头注意力？先给一个边界条件提示，暂时不要写完整实现。',
          )
        "
      >
        请 AI 提示
      </button>
      <a :href="source" download>下载参考实现与测试</a>
    </div>
    <pre v-if="output" role="status">{{ output }}</pre>
    <p v-if="passed && replay">
      六组样例全部通过。继续到
      <a href="/nautilus-trader/lab.html" target="_blank" rel="noopener">量化实验室 ↗</a
      >，对照成交明细检查现金变化。
    </p>
    <p v-else-if="passed">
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
