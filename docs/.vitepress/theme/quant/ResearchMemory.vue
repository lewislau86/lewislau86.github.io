<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  actions,
  actionLabels,
  failureLabels,
  JOURNAL_KEY,
  MAX_ENTRIES,
  recordEntry,
  serializeJournal,
  parseJournal,
  filterJournal,
  canResume,
  differences,
  isPublic,
  type JournalEntry,
  type JournalInput,
} from './journal'
const props = defineProps<{ currentKey: string }>()
const emit = defineEmits<{ resume: [entry: JournalEntry] }>()
const entries = ref<JournalEntry[]>([])
const consent = ref(false),
  search = ref(''),
  action = ref(''),
  outcome = ref(''),
  same = ref(false),
  status = ref(''),
  compare = ref('')
let sequence = 0
const shown = computed(() =>
  filterJournal(
    entries.value,
    search.value,
    action.value,
    outcome.value,
    same.value ? props.currentKey || 'invalid' : '',
  ),
)
const selected = computed(() => entries.value.find((e) => e.id === compare.value))
const labels = { passed: '已完成', failed: '未通过', inconclusive: '待补证据' }
function persist() {
  if (!consent.value) return
  try {
    localStorage.setItem(JOURNAL_KEY, serializeJournal(entries.value, true)!)
    status.value = '仅公开枚举和数值摘要已保存到此浏览器。'
  } catch {
    status.value = '浏览器保存失败；记录仍在本次内存。'
  }
}
function toggle() {
  if (!consent.value) {
    try {
      localStorage.removeItem(JOURNAL_KEY)
      status.value = '已关闭保存并删除此浏览器中的研究摘要。'
    } catch {
      status.value = '浏览器拒绝删除，请在浏览器设置中清除此站点数据。'
    }
    return
  }
  try {
    const raw = localStorage.getItem(JOURNAL_KEY)
    if (raw) {
      const loaded = parseJournal(raw)
      if (loaded.corrupt) {
        consent.value = false
        status.value = '已忽略损坏或不兼容的保存内容；可点击清除全部。'
        return
      }
      const ids = new Set(entries.value.map((e) => e.id))
      entries.value = [...entries.value, ...loaded.entries.filter((e) => !ids.has(e.id))].slice(
        0,
        MAX_ENTRIES,
      )
    }
    persist()
  } catch {
    consent.value = false
    status.value = '浏览器存储不可用；继续使用本次内存。'
  }
}
function record(input: JournalInput) {
  const entry = recordEntry(input, Date.now(), sequence++)
  if (!entry) {
    status.value = '记录字段无效，已跳过。'
    return null
  }
  entries.value = [entry, ...entries.value].slice(0, MAX_ENTRIES)
  persist()
  return JSON.parse(JSON.stringify(entry)) as JournalEntry
}
function history(key: string) {
  return JSON.parse(
    JSON.stringify(filterJournal(entries.value, '', '', '', key || 'invalid')),
  ) as JournalEntry[]
}
function remove(id: string) {
  entries.value = entries.value.filter((e) => e.id !== id)
  persist()
}
function clear() {
  entries.value = []
  compare.value = ''
  consent.value = false
  try {
    localStorage.removeItem(JOURNAL_KEY)
    status.value = '本次记录和浏览器摘要已清除。'
  } catch {
    status.value = '内存已清除；浏览器拒绝删除，请清除此站点数据。'
  }
}
function resume(e: JournalEntry) {
  if (!canResume(e, props.currentKey)) return
  emit('resume', JSON.parse(JSON.stringify(e)) as JournalEntry)
  status.value = '已请求载入同条件并重新复核；历史摘要不计作新证据。'
}
function exportSummary() {
  const raw = serializeJournal(entries.value, true)!
  const url = URL.createObjectURL(new Blob([raw], { type: 'application/json' }))
  const a = document.createElement('a')
  a.href = url
  a.download = 'research-memory-summary.json'
  a.click()
  URL.revokeObjectURL(url)
  status.value = '已导出公开摘要；私有实验留在本次内存。'
}
defineExpose({ record, history })
</script>

<template>
  <section class="ql-box nq-panel research-memory" aria-label="研究记忆">
    <h3>研究记忆 · 从上次的证据继续</h3>
    <p class="ql-text">
      默认只在本次页面内记忆，最多 {{ MAX_ENTRIES }} 条。历史摘要仅作线索，恢复同条件后必须重新计算与复核。
    </p>
    <label class="memory-consent"
      ><input v-model="consent" type="checkbox" @change="toggle" />
      明确同意在此浏览器保存公开实验的枚举摘要和数值</label
    >
    <p class="ql-text">
      私有行情、自定义代码、提问、笔记及原始行情均不保存或导出。关闭保存会删除本浏览器摘要；再次进入页面后，需重新勾选才读取历史。
    </p>
    <div class="memory-tools">
      <label
        >搜索记录<input v-model="search" maxlength="100" placeholder="策略、失败原因、任务指纹" type="search"
      /></label>
      <label
        >实验动作<select v-model="action">
          <option value="">所有动作</option>
          <option v-for="a in actions" :key="a" :value="a">{{ actionLabels[a] }}</option>
        </select></label
      >
      <label
        >研究状态<select v-model="outcome">
          <option value="">所有状态</option>
          <option v-for="(label, k) in labels" :key="k" :value="k">{{ label }}</option>
        </select></label
      >
      <label><input v-model="same" type="checkbox" /> 仅同一任务指纹</label>
    </div>
    <div class="memory-buttons">
      <button class="ql-secondary" :disabled="!entries.length" @click="exportSummary">手动导出公开摘要</button
      ><button class="ql-secondary" @click="clear">清除全部研究记忆</button>
    </div>
    <p role="status" aria-live="polite">{{ status }}</p>
    <p v-if="!shown.length" class="ql-text">
      暂无匹配记录。运行一个实验后，完成情况、失败原因和续做动作会出现在这里。
    </p>
    <ol v-else class="memory-list">
      <li v-for="e in shown" :key="e.id">
        <div class="memory-heading">
          <strong>{{ actionLabels[e.action] }} · {{ labels[e.outcome] }}</strong
          ><span>{{ new Date(e.at).toLocaleString() }}</span>
        </div>
        <p>
          {{ e.snapshot.symbol }} · {{ e.snapshot.strategy }} ·
          {{ isPublic(e) ? '公开摘要' : '仅当次内存' }} ·
          {{ e.origin === 'stored' ? '浏览器历史，待重新复核' : '本次运行摘要，恢复仍须复核' }}
        </p>
        <p class="memory-key">任务指纹：{{ e.key }}</p>
        <p>
          条件：<span v-for="(v, k) in e.snapshot.params" :key="k">{{ k }}={{ v }}　</span>
        </p>
        <p>
          数值摘要：<span v-for="(v, k) in e.metrics" :key="k">{{ k }}={{ v }}　</span>
        </p>
        <p>
          失败原因：{{
            e.failures?.length ? e.failures.map((f) => failureLabels[f]).join('；') : '未记录失败原因'
          }}
        </p>
        <p>
          续做动作：{{
            e.next?.length ? e.next.map((a) => actionLabels[a]).join(' → ') : '此阶段已完成，可重新复核'
          }}
        </p>
        <div class="memory-buttons">
          <button class="ql-secondary" :disabled="!canResume(e, currentKey)" @click="resume(e)">
            同条件载入并重新复核</button
          ><button class="ql-secondary" @click="compare = compare === e.id ? '' : e.id">
            {{ compare === e.id ? '取消差异基准' : '选为差异基准' }}</button
          ><button class="ql-secondary" @click="remove(e.id)">删除此项</button>
        </div>
        <p v-if="!canResume(e, currentKey)" class="ql-text">
          与当前完整任务指纹不符；先载入原实验条件，避免误用历史。
        </p>
        <ul v-if="selected && selected.id !== e.id" class="memory-diff">
          <li v-for="line in differences(selected, e)" :key="line">{{ line }}</li>
        </ul>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.research-memory {
  margin-top: 1rem;
}
.research-memory h3 {
  margin-top: 0;
}
.memory-consent {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
}
.memory-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: 0.75rem;
  margin: 1rem 0;
}
.memory-tools label {
  display: grid;
  gap: 0.25rem;
  font-size: 0.85rem;
}
.memory-tools label:last-child {
  display: flex;
  align-items: center;
}
.memory-tools input[type='search'],
.memory-tools select {
  max-width: 100%;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  padding: 0.4rem;
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
}
.memory-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.memory-buttons button {
  cursor: pointer;
}
.memory-buttons button:disabled {
  opacity: 0.5;
  cursor: default;
}
.memory-list {
  list-style: none;
  padding: 0;
  margin: 0;
}
.memory-list > li {
  border-top: 1px solid var(--vp-c-divider);
  padding: 1rem 0;
}
.memory-list p {
  margin: 0.5rem 0;
  font-size: 0.85rem;
}
.memory-heading {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
}
.memory-heading span {
  font-size: 0.8rem;
  color: var(--vp-c-text-2);
}
.memory-key {
  overflow-wrap: anywhere;
  font-family: var(--vp-font-family-mono);
}
.memory-diff {
  font-size: 0.85rem;
}
@media (max-width: 600px) {
  .memory-tools {
    display: grid;
  }
}
</style>
