<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { withBase } from 'vitepress'
import TinyZeroTrainer from './TinyZeroTrainer.vue'
import openings from '../../../../scripts/data/tinyzero-openings.json'

const lessons = [
  { title: '防守练习', question: '怎样挡住白棋？', text: '白棋已经连成四子。你执黑，在交叉点落子，试着让白棋下一手无法获胜。' },
  { title: '进攻练习', question: '该进攻还是防守？', text: '双方都只差一子就能获胜。轮到黑棋，看看能不能一步结束对局。' },
  { title: '自由对局', question: '从空棋盘开始', text: '你执黑先行。横、竖或斜线连续五子及以上获胜，长连有效，无禁手。' }
]
const columns = 'ABCDEFGHI'
const coords = Array.from({ length: 81 }, (_, i) => columns[i % 9] + (Math.floor(i / 9) + 1))
const boardPane = ref<HTMLElement>()
const lesson = ref(0)
const opponent = ref('rule')
const modelText = ref('')
const modelName = ref('')
const modelMessage = ref('')
async function loadModel(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  input.value = ''
  modelMessage.value = ''
  try {
    if (file.size > 512 * 1024) throw new Error()
    const raw = await file.text()
    const { format, weights } = JSON.parse(raw)
    if (format !== 'tinyzero-1') throw new Error()
    const valid = (row: unknown, n: number) => Array.isArray(row) && row.length === n &&
      row.every(x => typeof x === 'number' && Math.abs(x) <= 1000)
    for (const [layer, n, width] of [['shared', 32, 162], ['policy', 81, 32], ['value', 1, 32]] as const) {
      const matrix = weights[layer + '.weight']
      if (!valid(weights[layer + '.bias'], n) || !Array.isArray(matrix) || matrix.length !== n ||
          !matrix.every(row => valid(row, width))) throw new Error()
    }
    modelText.value = raw
    modelName.value = file.name
    opponent.value = 'custom'
    modelMessage.value = '已选用 ' + file.name + '，仅在此页面运行。'
  } catch {
    modelMessage.value = '文件无效。请使用第 12 章导出的 JSON（最大 512 KB）。'
  }
}
function useCandidate(payload: string, name: string) {
  if (busy.value) return
  reset(2)
  boardPane.value?.scrollIntoView({ block: "center" })
  modelText.value = payload
  modelName.value = name
  opponent.value = 'custom'
  modelMessage.value = '已开启新对局，本局使用' + name + '的固定副本。'
}
const moves = ref([...openings[0]])
const cursor = ref(moves.value.length)
const visible = computed(() => moves.value.slice(0, cursor.value))
const last = computed(() => visible.value.at(-1))
const review = computed(() => cursor.value < moves.value.length)
const busy = ref(false)
const error = ref(false)
const result = ref<number | null>(null)
const line = ref<string[]>([])
const finished = computed(() => result.value !== null)
const state = computed(() => {
  if (error.value) return '加载失败，请重新落子'
  if (busy.value) return '正在计算白棋…'
  if (review.value) return '回看棋谱'
  if (finished.value) return result.value === 1 ? '黑棋获胜' : result.value === -1 ? '白棋获胜' : '和棋'
  return '轮到你落子'
})
const feedback = computed(() => {
  if (error.value) return '首次对局需要加载站内 Python 运行环境，请检查网络后重试。'
  if (review.value) return '点「回到对局」继续下棋。'
  if (busy.value) return '首次落子会加载约 13 MB 的 Python 环境，随后在本机计算。'
  if (result.value === 1) return '你在 ' + last.value + ' 连成了五子。换个局面再试一次。'
  if (result.value === -1) return '白棋在 ' + last.value + ' 连成了五子。悔棋后，试试先占住这个点。'
  if (result.value === 0) return '棋盘已满，双方都没有连五。'
  if (moves.value.length <= openings[lesson.value].length) return lessons[lesson.value].text
  const previous = moves.value.at(-2)
  return '你下在 ' + previous + '，白棋回应 ' + last.value + '。' +
    (lesson.value === 0 && moves.value.length === openings[0].length + 2
      ? '观察第五行，看看白棋还有没有机会连五。' : '红点标记上一手。')
})

let worker: Worker | undefined
let timer: ReturnType<typeof setTimeout> | undefined
function stop() {
  clearTimeout(timer)
  worker?.terminate()
  worker = undefined
}
onBeforeUnmount(stop)
function reset(index: number) {
  if (busy.value) stop()
  busy.value = error.value = false
  lesson.value = index
  moves.value = [...openings[index]]
  cursor.value = moves.value.length
  line.value = []
  result.value = null
}
function undo() {
  if (busy.value || moves.value.length <= openings[lesson.value].length) return
  moves.value.splice(moves.value.length - (moves.value.length % 2 || 2))
  cursor.value = moves.value.length
  line.value = []
  result.value = null
  error.value = false
}
function fail() {
  stop()
  if (busy.value) moves.value.pop()
  cursor.value = moves.value.length
  busy.value = false
  error.value = true
}
function play(coord: string) {
  if (busy.value || review.value || finished.value || moves.value.includes(coord)) return
  moves.value.push(coord)
  cursor.value++
  busy.value = true
  error.value = false
  try {
    worker ??= new Worker(withBase('/tinyzero/engine.js'), { type: 'module' })
    worker.onerror = fail
    worker.onmessage = ({ data }) => {
      if (data.error) return fail()
      clearTimeout(timer)
      if (data.reply) moves.value.push(data.reply)
      cursor.value = moves.value.length
      line.value = data.line
      result.value = data.result
      busy.value = false
    }
    timer = setTimeout(fail, 60000)
    worker.postMessage({ record: moves.value.join(' '), opponent: opponent.value, custom: opponent.value === 'custom' ? modelText.value : '' })
  } catch {
    fail()
  }
}
function download() {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([moves.value.join(' ') + '\n'], { type: 'text/plain' }))
  a.download = 'tinyzero-game.txt'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
</script>

<template>
  <div class="tz reader-ignore">
    <header>
      <h1>TinyZero <span>五子棋实验室</span></h1>
      <nav>
        <a :href="withBase('/tinyzero/')">全书目录</a>
        <a :href="withBase('/tinyzero/setup.html')">环境准备</a>
        <a href="#studio">个人训练场</a>
        <a :href="withBase('/tinyzero/tinyzero.zip')" download>下载实验包 ↓</a>
      </nav>
    </header>
    <div class="arena">
      <section ref="boardPane" class="board-pane">
        <div class="board" aria-label="九路五子棋盘">
          <div class="grid">
            <span v-for="(letter,i) in columns" :key="letter" class="column" :style="{gridColumn:i+1}">{{ letter }}</span>
            <span v-for="i in 9" :key="i" class="row" :style="{gridRow:i}">{{ i }}</span>
            <button v-for="(coord,i) in coords" :key="coord" :style="{gridColumn: i%9+1, gridRow:Math.floor(i/9)+1}"
              :aria-label="coord + (visible.includes(coord) ? (visible.indexOf(coord)%2 ? ' 白棋' : ' 黑棋') : ' 空位')"
              :disabled="busy || review || finished || visible.includes(coord)" @click="play(coord)">
              <i v-if="visible.includes(coord)" class="stone" :class="{white: visible.indexOf(coord)%2, latest: coord===last, won: !review && line.includes(coord)}"></i>
              <i v-else-if="['C3','G3','E5','C7','G7'].includes(coord)" class="star"></i>
            </button>
          </div>
        </div>
        <div class="replay">
          <button :disabled="busy || !cursor" aria-label="上一手" @click="cursor--">‹</button>
          <input v-model.number="cursor" aria-label="棋谱进度" type="range" min="0" :max="moves.length" :disabled="busy || !moves.length">
          <button :disabled="busy || !review" aria-label="下一手" @click="cursor++">›</button>
          <span>第 {{ cursor }} / {{ moves.length }} 手</span>
        </div>
      </section>
      <aside>
        <div class="tabs">
          <button v-for="(item,i) in lessons" :key="i" :aria-pressed="lesson===i" @click="reset(i)">{{ item.title }}</button>
        </div>
        <h2>{{ lessons[lesson].question }}</h2>
        <p class="feedback" aria-live="polite">{{ feedback }}</p>
        <div class="sides"><span><i class="stone"></i>你 · 黑棋</span><span><i class="stone white"></i>白棋
          <select v-model="opponent" aria-label="白棋对手" :disabled="busy || (lesson===2 && moves.length>0 && !finished)">
            <option value="rule">规则玩家</option><option value="random">随机玩家</option>
            <option value="initial">训练前</option><option value="trained">训练后</option>
            <option v-if="modelText" value="custom">我的模型</option>
          </select>
        </span></div>
        <div class="status"><strong>{{ state }}</strong><span>{{ last ? '上一手 ' + last : '黑棋先行' }}</span></div>
        <div class="actions">
          <button v-if="review" class="primary" @click="cursor=moves.length">回到对局</button>
          <button v-else class="primary" @click="reset(lesson)">重新开始</button>
          <button :disabled="busy || review || moves.length<=openings[lesson].length" @click="undo">悔棋</button>
          <button :disabled="busy || !moves.length" @click="download">保存棋谱</button>
        </div>
        <details>
          <summary>查看棋谱与终端玩法</summary>
          <p>{{ moves.join(' ') || '尚未落子' }}</p>
          <p>解压实验包，在含有 play.command 的目录运行 <code>python3 .</code>。输入坐标下棋，输入 <code>undo</code> 悔棋。</p>
          <p>将下载的棋谱放在同一目录，用 <code>python3 . --load tinyzero-game.txt --replay</code> 逐手回放。</p>
        </details>
        <div class="note">
          <p v-if="opponent === 'rule'">规则玩家先赢，再挡，其他情况随机落子。</p>
          <p v-else-if="opponent === 'random'">随机玩家从所有空位中等概率选一个。</p>
          <p v-else>直接取网络概率最高的合法点，不加搜索和防守规则。{{ opponent === 'custom' ? modelName : '种子 7 · ' + (opponent === 'trained' ? '两轮自我对弈训练' : '初始权重') }}</p>
          <label>载入自己的模型 <input type="file" accept=".json" :disabled="busy || (lesson===2 && moves.length>0 && !finished)" @change="loadModel"></label>
          <p role="status">{{ modelMessage }}</p>
          <a :href="withBase('/tinyzero/export.html')">第 12 章 · 怎样导出模型</a>
        </div>
      </aside>
    </div>
    <TinyZeroTrainer :record="lesson===2 && finished && !review ? moves.join(' ') : ''"
      :blocked="busy || (moves.length>openings[lesson].length && !finished)"
      @activate="useCandidate" />
  </div>
</template>

<style scoped>
.tz{max-width:1060px;margin:0 auto;padding:clamp(18px,4vw,50px) 28px 60px}
header,.sides,.sides span,.status,.replay,.actions{display:flex;align-items:center;justify-content:space-between;gap:10px}
header{padding-bottom:22px;border-bottom:1px solid var(--vp-c-divider);margin-bottom:30px}
h1{font-size:30px;letter-spacing:-1px;font-weight:750;line-height:1.4}
h1 span{font-size:20px;letter-spacing:1px;margin-left:8px;font-weight:500}
header{flex-wrap:wrap}
header nav{display:flex;flex-wrap:wrap;gap:8px 16px}
header a{color:var(--vp-c-brand-1);font-size:14px;font-weight:600}
.arena{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(350px,1fr);gap:clamp(24px,5vw,60px)}
.board-pane{min-width:0}
.board{aspect-ratio:1;padding:5%;background:repeating-linear-gradient(94deg,#97551706 0px,#ffeaaf0a 1px,transparent 3px,transparent 7px),linear-gradient(125deg,#f6dcad,#edc489 55%,#e7bd84);border:1px solid #bd8a50;border-radius:15px;box-shadow:inset 0 2px 1px #fff6,inset 0 -4px 2px #8c4c2526,0 7px 16px #5a390a12}
.grid{position:relative;display:grid;grid-template-columns:repeat(9,1fr);grid-template-rows:repeat(9,1fr);height:100%;color:#62472d;font:500 clamp(11px,1.2vw,14px)/1 var(--vp-font-family-mono)}
.grid::before{content:'';position:absolute;inset:5.55556%;background:linear-gradient(to right,#704e2d 1px,transparent 1px),linear-gradient(to bottom,#704e2d 1px,transparent 1px);background-size:12.5% 12.5%;box-shadow:1px 1px #704e2d}
.column,.row{position:relative;align-self:center;justify-self:center;pointer-events:none}
.column{grid-row:1;bottom:73%}
.row{grid-column:1;right:73%}
button{cursor:pointer}
button:disabled{cursor:default}
button:focus-visible,select:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}
.grid button{position:relative;display:grid;place-items:center;touch-action:manipulation}
.stone,.grid button:enabled:hover::after{position:relative;display:block;border-radius:50%;width:82%;aspect-ratio:1;background:radial-gradient(circle at 33% 25%,#64666c 0%,#282a30 33%,#111216 70%,#08090b);box-shadow:inset 0 -2px 4px #0005,0 2px 3px #3a200b55}
.stone.white{background:radial-gradient(circle at 35% 26%,#fff 10%,#fcfaf6 42%,#dedbd6 80%);box-shadow:inset 0 -2px 3px #82745e50,0 2px 4px #3a200b55}
.stone.latest::after{content:'';position:absolute;width:22%;height:22%;left:39%;top:39%;border-radius:50%;background:#df4836}
.stone.won{outline:3px solid #bf3827;outline-offset:1px}
.star{position:absolute;border-radius:50%;width:12%;height:12%;background:#5f4224}
@media (hover:hover){.grid button:enabled:hover::after{content:'';opacity:.4}}
.replay{font-size:13px;color:var(--vp-c-text-2);margin-top:12px;white-space:nowrap}
.replay button{width:35px;height:34px;font-size:24px;line-height:1}
.replay input{flex:1;min-width:0;accent-color:var(--vp-c-brand-1);cursor:pointer}
.tabs{display:flex;background:var(--vp-c-bg-soft);padding:4px;border-radius:10px}
.tabs button,.actions button{flex:1;border-radius:7px;font-size:14px;font-weight:550;padding:9px 0;color:var(--vp-c-text-2)}
.tabs button[aria-pressed=true]{box-shadow:0 1px 5px #0002;background:var(--vp-c-bg);color:var(--vp-c-brand-1)}
h2{font-size:26px;line-height:1.4;margin:30px 0 10px;font-weight:650}
.feedback{font-size:16px;line-height:1.8;color:var(--vp-c-text-2);min-height:5.4em}
.sides,.status{font-size:14px;padding:18px 0;border-top:1px solid var(--vp-c-divider)}
.sides .stone{width:20px}
.note{overflow-wrap:anywhere}
.note label{display:block;margin-top:8px}
.note input{display:block;max-width:100%;margin:6px 0}
.note a{color:var(--vp-c-brand-1)}
.sides select{border:1px solid var(--vp-c-divider);border-radius:6px;padding:4px 8px;appearance:auto;cursor:pointer;background:var(--vp-c-bg)}
.status strong{color:var(--vp-c-brand-1);font-size:16px}
.actions button{border:1px solid var(--vp-c-divider);color:var(--vp-c-text-1)}
.actions .primary{color:var(--vp-button-brand-text);background:var(--vp-button-brand-bg);border-color:transparent}
.actions button:enabled:hover{border-color:var(--vp-c-brand-1)}
.actions button:disabled,.replay button:disabled{opacity:.45}
details,.note{font-size:14px;line-height:1.7;margin-top:24px}
details p,.note{margin-top:12px;color:var(--vp-c-text-2);overflow-wrap:anywhere}
summary{cursor:pointer;color:var(--vp-c-brand-1)}
code{font-size:13px;color:var(--vp-c-text-1)}
@media(max-width:760px){
  .tz{max-width:560px;padding:18px 16px 42px}
  header{margin-bottom:16px;padding-bottom:12px}
  h1{font-size:22px}
  h1 span{font-size:14px;letter-spacing:0;margin-left:4px}
  header a{font-size:12px}
  .arena{display:flex;flex-direction:column;gap:12px}
  aside{display:contents}
  .tabs{order:-3}
  h2{font-size:21px;margin:0;order:-2}
  .feedback{order:-1;font-size:14px;min-height:0;line-height:1.6}
  .sides,.status{padding:7px 0 0}
  .replay,details,.note{margin:0}
  .board{border-radius:10px}
}
</style>
