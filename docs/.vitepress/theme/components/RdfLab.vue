<script setup lang="ts">
import { ref, shallowRef, onBeforeUnmount } from 'vue'
import examples from './ontology-examples.json'

const props = defineProps<{ example: keyof typeof examples }>()
const source = examples[props.example]
const hints = {
  copy: '试着修改馆藏编号或语言标签，观察每条三元组的宾语。',
  batches: '删去一个批次，再看哪些命名图仍报告了这个位置。',
  domain: '用 SPARQL 展示定义域规则。删去定义域声明再运行，观察可推导的类型。这里只演示一条规则。',
  inventory: '比较逐项查询和编号去重。两件物品的编号相同，会得到几行？',
  receipts: '比较两种汇总写法。给同一行再加一张照片，箱数会怎样变？',
  dates: '按定义域选出修订版，查找结束日期超过一个的对象。这里只检查本例的数量限制，不运行完整 SHACL 校验。'
}
const queries = {
  copy: 'SELECT ?subject ?predicate ?object WHERE {\n  ?subject ?predicate ?object\n}\nORDER BY ?predicate',
  domain: 'PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\nSELECT DISTINCT ?item ?type WHERE {\n  ?property rdfs:domain ?type .\n  ?item ?property ?value .\n}',
  dates: 'PREFIX ex: <https://example.org/editions/>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\nSELECT ?revision (COUNT(DISTINCT ?end) AS ?count) WHERE {\n  { ?revision a ex:Revision } UNION {\n    ?p rdfs:domain ex:Revision . ?revision ?p ?value\n  }\n  ?revision ex:end ?end\n} GROUP BY ?revision HAVING (COUNT(DISTINCT ?end) > 1)'
}
const initial = 'query' in source ? source.query : queries[props.example as keyof typeof queries]
const comparison = props.example === 'inventory'
  ? initial.replace('?item ?id WHERE', 'DISTINCT ?id WHERE').replace('ORDER BY ?id ?item', 'ORDER BY ?id')
  : props.example === 'receipts' ? initial.replace('FILTER EXISTS { ?line w:photo ?photo }', '?line w:photo ?photo .') : ''
const data = ref(source.data)
const query = ref(initial)
const busy = ref(false)
const error = ref('')
const result = shallowRef<{ columns: string[], rows: string[][], total: number, size: number }>()
let worker: Worker | undefined
let timer: number | undefined
function stop() {
  worker?.terminate()
  worker = undefined
  window.clearTimeout(timer)
  busy.value = false
}
onBeforeUnmount(stop)
function clear() {
  error.value = ''
  result.value = undefined
}
function reset() {
  data.value = source.data
  query.value = initial
  clear()
}
function run() {
  clear()
  busy.value = true
  try {
    worker = new Worker(new URL('./ontology.worker.ts', import.meta.url), { type: 'module' })
    worker.onmessage = ({ data }) => {
      stop()
      if (data.error) error.value = data.error
      else result.value = data
    }
    worker.onerror = () => { stop(); error.value = '实验引擎加载失败，请刷新后重试。' }
    timer = window.setTimeout(() => { stop(); error.value = '运行超时，请缩小查询范围后重试。' }, 20000)
    worker.postMessage({ format: source.format, data: data.value, query: query.value })
  } catch (e) {
    stop()
    error.value = String(e)
  }
}
</script>

<template>
  <details class="anim-card rdf-lab reader-ignore">
    <summary>动手实验 · {{ ({ copy: '拆解三元组', batches: '追踪命名图', domain: '从定义域推导类型', inventory: '编号去重', receipts: '核对箱数', dates: '检查结束日期' })[example] }}</summary>
    <p>{{ hints[example] }}</p>
    <label>{{ source.format === 'trig' ? 'TriG' : 'Turtle' }} 数据
      <textarea v-model="data" :disabled="busy" spellcheck="false" :rows="Math.min(9, source.data.split('\n').length + 1)" @input="clear" />
    </label>
    <label>SPARQL 查询 · SELECT / ASK
      <textarea v-model="query" :disabled="busy" spellcheck="false" :rows="initial.split('\n').length + 1" @input="clear" />
    </label>
    <div class="tools">
      <button class="primary" @click="busy ? stop() : run()">{{ busy ? '停止运行' : '运行查询' }}</button>
      <button v-if="comparison" :disabled="busy" @click="query = comparison; run()">{{ example === 'inventory' ? '按编号去重' : '按照片连接' }}</button>
      <button :disabled="busy" @click="reset">恢复示例</button>
      <small>Oxigraph WASM · 浏览器本地运行</small>
    </div>
    <div role="status" aria-live="polite">
      <p v-if="busy">正在运行…</p>
      <p v-else-if="error" class="error">{{ error }}</p>
      <template v-else-if="result">
        <p>数据集共 {{ result.size }} 条记录 · 查询返回 {{ result.total }} 行{{ result.total > 100 ? '（仅展示前 100 行）' : '' }}</p>
        <table v-if="result.total">
          <thead><tr><th v-for="name in result.columns" :key="name">{{ name }}</th></tr></thead>
          <tbody><tr v-for="(row,i) in result.rows" :key="i"><td v-for="(value,j) in row" :key="j">{{ value }}</td></tr></tbody>
        </table>
      </template>
    </div>
  </details>
</template>

<style scoped>
.rdf-lab { padding: 16px 20px; min-width: 0; background: var(--vp-c-bg-soft); }
summary { color: var(--vp-c-brand-1); font-weight: 600; cursor: pointer; }
label { display: block; font-weight: 600; font-size: .86rem; }
textarea { display: block; width: 100%; margin: 6px 0 14px; padding: 10px; resize: vertical; border: 1px solid var(--vp-c-divider); border-radius: 6px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: 13px/1.6 var(--vp-font-family-mono); }
textarea:focus { outline: 2px solid var(--vp-c-brand-1); }
.tools { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
button { font-size: 14px; padding: 5px 12px; border-radius: 6px; background: var(--vp-c-default-soft); }
button.primary { color: var(--vp-button-brand-text); background: var(--vp-button-brand-bg); }
small { color: var(--vp-c-text-2); margin-left: auto; }
.error { color: var(--vp-c-danger-1); white-space: pre-wrap; }
td { font-family: var(--vp-font-family-mono); overflow-wrap: anywhere; white-space: pre-wrap; min-width: 9em; }
</style>
