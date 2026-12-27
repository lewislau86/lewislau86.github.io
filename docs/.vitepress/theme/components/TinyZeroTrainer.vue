<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const props = defineProps<{record: string, blocked: boolean}>()
const emit = defineEmits<{ activate: [text: string, name: string] }>()
type Agent = { weights: Record<string, number[] | number[][]>, pool: unknown[] }
type Session = {
  version: number, round: number, title: number, used: string[], main: Agent, champion: Agent,
  last: {record: string, source: string, action: string, prior?: number, votes?: number, result: number},
  evaluation?: {round: number, points: number, passed: boolean, games: {result: number, record: string}[]}
}
type Mode = 'self' | 'dual' | 'human'
const studio = ref<HTMLElement>()
const session = shallowRef<Session>()
const mode = ref<Mode>('self')
const count = ref(1)
const running = ref(false)
const pause = ref(false)
const ready = ref(false)
const status = ref('正在检查本机记录…')
const last = computed(() => session.value?.last)
const evaluation = computed(() => session.value?.evaluation)
const used = computed(() => !!session.value?.used.includes(props.record))
let db: IDBDatabase | undefined
let worker: Worker | undefined
let disposed = false
let timer: ReturnType<typeof setTimeout> | undefined

function store(value?: Session): Promise<Session | undefined> {
  return new Promise((resolve, reject) => {
    if (!db) return reject(new Error('本机数据库不可用'))
    const tx = db.transaction('sessions', value ? 'readwrite' : 'readonly')
    const records = tx.objectStore('sessions')
    const req = value ? records.put(value, 'current') : records.get('current')
    tx.oncomplete = () => resolve(value ?? req.result)
    tx.onabort = () => reject(new Error('本机保存失败，已保留上次记录'))
  })
}

onMounted(() => {
  // 训练场随异步棋盘组件挂载，初次路由定位时锚点可能还不在文档里。
  if (location.hash === '#studio') {
    requestAnimationFrame(() => {
      if (location.hash === '#studio') studio.value?.scrollIntoView({ block: 'start' })
    })
  }
  try {
    const open = indexedDB.open('tinyzero-studio', 1)
    open.onupgradeneeded = () => open.result.createObjectStore('sessions')
    open.onerror = () => { status.value = '请允许浏览器访问 IndexedDB，再刷新页面。' }
    open.onsuccess = async () => {
      if (disposed) return open.result.close()
      db = open.result
      try {
        session.value = await store()
        ready.value = true
        status.value = session.value ? '已恢复上次完成的训练。' : '从种子 7 的初始网络起步。只在本机训练和保存。'
      } catch { status.value = '无法读取本机记录，请检查浏览器存储权限。' }
    }
  } catch { status.value = '此浏览器无法打开本机数据库。' }
})
onBeforeUnmount(() => {
  disposed = true
  clearTimeout(timer)
  worker?.terminate()
  db?.close()
})

function compute(job: string, record: string): Promise<Session> {
  return new Promise((resolve, reject) => {
    worker ??= new Worker(withBase('/tinyzero/engine.js'), { type: 'module' })
    const fail = () => {
      clearTimeout(timer)
      worker?.terminate()
      worker = undefined
      reject(new Error('计算中断，保留上次已保存的进度。请检查网络与棋谱后重试。'))
    }
    timer = setTimeout(fail, 90000)
    worker.onerror = fail
    worker.onmessage = ({ data }) => {
      clearTimeout(timer)
      if (data.error || data.version !== 1) return fail()
      resolve(data)
    }
    worker.postMessage({ job, record, custom: JSON.stringify(session.value) })
  })
}

async function run(job: Mode | 'restore' | 'challenge') {
  if (!ready.value || running.value) return
  const total = (job === 'self' || job === 'dual') ? Math.max(1, Math.min(20, Math.floor(count.value) || 1)) : 1
  const record = props.record
  running.value = true
  pause.value = false
  try {
    for (let i = 0; i < total; i++) {
      status.value = job === 'challenge' ? '正在交换先后手，评测八局…' : job === 'restore' ?
        '正在恢复冠军…' : '本机计算中 · 第 ' + (i+1) + ' / ' + total + ' 局，完成后自动保存。'
      const next = await compute(job, record)
      if (disposed) return
      await store(next)
      session.value = next
      if (pause.value || disposed) break
    }
    status.value = job === 'restore' ? '已恢复冠军的参数、动量和经验池，保留累计局数。' :
      job === 'challenge' ? '已保存本次挑战结果。' : pause.value ? '已暂停。下次从本局结束处继续。' : '训练完成，已存入本机。'
  } catch (e) {
    status.value = e instanceof Error ? e.message : '本次操作未完成。'
  } finally { running.value = false }
}

function model(champion = false) {
  const agent = champion ? session.value!.champion : session.value!.main
  return JSON.stringify({format: 'tinyzero-1', weights: agent.weights})
}
function download() {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([model()], {type: 'application/json'}))
  link.download = 'tinyzero-local-' + session.value!.round + '.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
</script>

<template>
  <section ref="studio" id="studio" class="studio">
    <header>
      <h2>个人训练场</h2>
      <a :href="withBase('/tinyzero/training-lab.html')">第 33 章 · 如何选版 →</a>
    </header>
    <div class="stats">
      <div>已训练<strong>{{ session?.round ?? 0 }} 局</strong></div>
      <div>候选经验池<strong>{{ session?.main.pool.length ?? 0 }} 手</strong></div>
      <div>冠军版本<strong>第 {{ session?.title ?? 0 }} 轮</strong></div>
    </div>
    <div class="row">
      <label>训练方式
        <select v-model="mode" :disabled="running">
          <option value="self">自我对弈</option><option value="dual">双模型对抗</option>
          <option value="human">学习本局黑棋</option>
        </select>
      </label>
      <label v-if="mode!=='human'">局数
        <input v-model.number="count" type="number" min="1" max="20" :disabled="running">
      </label>
      <button v-if="running" :disabled="pause" @click="pause=true">{{ pause ? '正在收尾' : '本局后暂停' }}</button>
      <button v-else class="primary" :disabled="!ready || (mode==='human' && (!record || used))"
        @click="run(mode)">开始训练</button>
    </div>
    <p v-if="mode==='human'">{{ used ? '本盘已经学过。回放或悔棋不会重复导入同一棋谱。' :
      record ? '只模仿本盘黑方的实际落点，保留经验池中的旧样本。' : '请先在上方完成一盘自由对局，并回到最后一手。' }}</p>
    <p v-else>每手搜索 4 次，每次训练 1–20 局。{{ mode==='dual' ? '两套参数轮换执黑，分开更新。' : '黑白共享一套参数。' }}关闭页面后停止，已完成的局会保留。</p>
    <p class="message" role="status">{{ status }}</p>
    <template v-if="session">
      <div class="row">
        <button :disabled="running" @click="run('challenge')">挑战冠军</button>
        <button :disabled="running" @click="run('restore')">回退到冠军</button>
        <button :disabled="running" @click="download">导出候选模型</button>
      </div>
      <p v-if="evaluation">第 {{ evaluation.round }} 轮挑战 · {{ evaluation.points }} / {{ evaluation.games.length }} 分 · {{ evaluation.passed ? '候选版晋级' : '保留原冠军' }}</p>
      <div class="row">
        <button :disabled="running || blocked" @click="emit('activate', model(), '第 ' + session.round + ' 轮候选版')">与候选版下棋</button>
        <button :disabled="running || blocked" @click="emit('activate', model(true), '第 ' + session.title + ' 轮冠军')">与冠军下棋</button>
      </div>
      <p v-if="blocked">请先结束或重新开始当前棋局，再切换对手。</p>
      <details v-if="last">
        <summary>最近训练棋谱与挑战败局</summary>
        <p>{{ last.result===1 ? '黑胜' : last.result===-1 ? '白胜' : '和棋' }} · 末手 {{ last.action }}
          <template v-if="last.prior != null"> · 先验 {{ (last.prior*100).toFixed(2) }}% · {{ last.votes }} / 4 票</template></p>
        <code>{{ last.record }}</code>
        <p v-for="(g,i) in evaluation?.games.filter(g=>g.result<0)" :key="i">候选败局 {{ i+1 }} · {{ g.record }}</p>
      </details>
    </template>
  </section>
</template>

<style scoped>
.studio{margin-top:34px;padding:22px;border:1px solid var(--vp-c-divider);border-radius:14px;font-size:14px;line-height:1.75;scroll-margin-top:90px}
header,.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
header{justify-content:space-between}
h2{font-size:21px;font-weight:650}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin:17px 0}
.stats div{background:var(--vp-c-bg-soft);border-radius:10px;padding:12px;color:var(--vp-c-text-2)}
strong{display:block;color:var(--vp-c-text-1);font-size:18px}
a,.message,summary{color:var(--vp-c-brand-1)}
label{display:flex;align-items:center;gap:8px}
button,input,select{background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);padding:6px 12px;border-radius:7px;appearance:auto;color:inherit}
input{width:76px}
.primary{background:var(--vp-button-brand-bg);color:var(--vp-button-brand-text)}
button,summary,select{cursor:pointer}
button:disabled{opacity:.5;cursor:default}
p,.row,details{margin:12px 0}
code{overflow-wrap:anywhere}
@media(max-width:550px){.studio{padding:12px}.stats div{padding:7px;font-size:12px}strong{font-size:15px}.stats{gap:5px}}
</style>
