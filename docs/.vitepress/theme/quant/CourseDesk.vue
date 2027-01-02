<script setup lang="ts">
import { computed, ref, watch, onMounted } from 'vue'
import type { Evidence } from './models'
import { lessons, starter, numberMatches, projectQuestions } from './course'
import { download } from './review'
import { pct } from './engine'
import { usePython } from './runtime'
import PythonEditor from './PythonEditor.vue'
import MentorPractice from './MentorPractice.vue'
import MentorReview from './MentorReview.vue'
import { parseHistory, type Attempt } from './mentor'
const history = ref<Attempt[]>([])
const historyKey = 'nautilus-mentor-v1'
const mentorRemember = ref(false)
const props = defineProps<{ evidence: Evidence; active: boolean }>()
const emit = defineEmits<{ go: [string]; ask: [string, string] }>()
const index = ref(0),
  scores = ref<number[]>(lessons.map(() => 0)),
  submitted = ref(false)
const lesson = computed(() => lessons[index.value])
const answers = ref(['', '']),
  feedback = ref<string[]>([]),
  code = ref(starter),
  result = ref('')
const { request, busy, stop } = usePython()
const remember = ref(false),
  notice = ref('')
const key = 'nautilus-course-v1'
const progress = computed(() => scores.value.filter((x) => x === 100).length)
const firstOpen = computed(() => scores.value.findIndex((x) => x !== 100))
const available = (i: number) => firstOpen.value === -1 || i <= firstOpen.value
const report = computed(() => props.evidence.research)
const project = ref(false)
const values = ref(['', '', '', '']),
  explain = ref(''),
  hypothesis = ref(''),
  next = ref(''),
  projectScore = ref<number>(),
  comments = ref<string[]>([])
const needs = computed(() => {
  if (index.value === 4 && !report.value) return '请完成一次滚动验证或导入可复算的研究报告。'
  if (index.value === 5 && !props.evidence.portfolio) return '请先完成一次组合回测。'
  if (index.value === 6 && (!props.evidence.paper?.fills || props.evidence.paper.days < 2))
    return '请在模拟账户中跨两个 UTC 日，至少成交一次。'
  return ''
})
function save() {
  if (!remember.value && !mentorRemember.value) return
  try {
    if (remember.value) localStorage.setItem(key, JSON.stringify(scores.value))
    if (mentorRemember.value) {
      localStorage.setItem(historyKey, JSON.stringify(history.value))
      localStorage.setItem(historyKey + '-consent', 'yes')
    }
    notice.value = '已按你的选择保存本机成绩或不含原始作答的错因记录。'
  } catch {
    notice.value = '浏览器不允许保存，进度仅在本页有效。'
  }
}
onMounted(() => {
  try {
    if (localStorage.getItem(historyKey + '-consent') === 'yes') {
      history.value = parseHistory(JSON.parse(localStorage.getItem(historyKey) || 'null'))
      mentorRemember.value = true
    }
  } catch {
    history.value = []
  }
  try {
    const previous = JSON.parse(localStorage.getItem(key) || 'null')
    if (
      Array.isArray(previous) &&
      previous.length === lessons.length &&
      previous.every((x, i) => [0, 50, 100].includes(x) && (!i || !x || previous[i - 1] === 100))
    ) {
      scores.value = previous
      remember.value = true
      index.value = Math.max(firstOpen.value, 0)
    }
  } catch {
    notice.value = '未读取本地进度。'
  }
})
function toggle() {
  if (remember.value) save()
  else
    try {
      localStorage.removeItem(key)
      notice.value = '已移除持久化成绩，本页仍可继续。'
    } catch {
      notice.value = '无法移除浏览器存储，请检查权限。'
    }
}
function toggleMentor() {
  if (mentorRemember.value) save()
  else {
    try {
      localStorage.removeItem(historyKey)
      localStorage.removeItem(historyKey + '-consent')
      notice.value = '已撤销导师记录持久化并删除本机记录，本页可继续练习。'
    } catch {
      notice.value = '无法移除本机导师记录，请检查浏览器权限。'
    }
  }
}
function record(attempt: Attempt) {
  history.value = [...history.value, attempt].slice(-500)
  save()
}
function clearHistory() {
  history.value = []
  try {
    localStorage.removeItem(historyKey)
    notice.value = '已清除错因与练习记录，七关成绩保留。'
  } catch {
    notice.value = '本页记录已清空，浏览器存储删除失败。'
  }
}
function open(i: number) {
  stop()
  project.value = false
  index.value = i
  answers.value = ['', '']
  feedback.value = []
  result.value = ''
  submitted.value = false
}
function score(pass: boolean[], notes: string[]) {
  pass.forEach((correct, item) =>
    record({ lesson: index.value, item, correct, source: 'course', at: Date.now() }),
  )
  submitted.value = true
  feedback.value = notes.map((s, i) => (pass[i] ? '✓ 第 ' + (i + 1) + ' 项正确' : '再试一次 · ' + s))
  const total = pass.filter(Boolean).length * 50
  scores.value[index.value] = Math.max(total, scores.value[index.value])
  result.value = '本次得分 ' + total + ' / 100' + (total === 100 ? ' · 已过关' : ' · 可重试')
  save()
}
function check() {
  if (needs.value || !available(index.value)) return
  const list = lesson.value.questions
  score(
    list.map((q, i) => numberMatches(answers.value[i], Number(q[1]))),
    list.map((q) => q[2]),
  )
}
async function checkCode() {
  if (!available(2)) return
  result.value = ''
  feedback.value = []
  try {
    const pass = await request<boolean[]>({ op: 'challenge', code: code.value })
    if (index.value === 2)
      score(pass, [
        '首根返回 None，之后用今日收盘减前一日收盘。',
        '分别检查预热、上涨、下跌和相等，动作必须是整数。',
      ])
  } catch (e) {
    if (index.value === 2) result.value = '本次得分 0 / 100 · ' + (e as Error).message
  }
}
function tutor() {
  const x = lesson.value
  emit(
    'ask',
    '请用一道只考一个知识点的短题辅导我。主题是' +
      x.name +
      '。' +
      x.goal +
      '只问一个判断或一步计算，不提前给答案。等我回答后给出判断和依据。' +
      (submitted.value ? '我需要复习' + feedback.value.filter((x) => !x.startsWith('✓')).join(' ') : ''),
    x.chapter,
  )
}
const reviewInput = computed(() => ({
  student: { hypothesis: hypothesis.value.trim(), risk: explain.value.trim(), plan: next.value.trim() },
  report: report.value
    ? {
        label: report.value.job.label,
        strategy: report.value.job.settings.strategy,
        net: Number((report.value.metrics.net * 100).toFixed(2)),
        walkMean: Number((report.value.walk.mean * 100).toFixed(2)),
        benchmark: Number((report.value.walk.benchmark * 100).toFixed(2)),
        wins: report.value.walk.wins,
        rounds: report.value.walk.rounds.length,
        fee: report.value.job.settings.fee,
        slip: report.value.job.settings.slip,
        exposure: report.value.job.settings.exposure,
      }
    : ({} as Record<string, string | number>),
}))
const questions = computed(() => (report.value ? projectQuestions(report.value) : []))
const projectText = computed(() => [hypothesis.value, explain.value, next.value].map((x) => x.trim()))
watch(
  [values, projectText, report],
  () => {
    projectScore.value = undefined
    comments.value = []
  },
  { deep: true },
)
function grade() {
  if (!report.value || progress.value !== 7) return
  const correct = questions.value.map(({ n }, i) => numberMatches(values.value[i], n, 0.00501))
  const verdict = projectText.value
  const hasText = verdict.every((x) => x.length >= 8) && new Set(verdict).size === 3
  comments.value = correct.map(
    (ok, i) => '第 ' + (i + 1) + ' 项 ' + (ok ? '✓ 20 分' : questions.value[i].hint),
  )
  comments.value.push(hasText ? '三段说明齐全 · 20 分' : '请补充三段不同的说明，每段至少 8 字。')
  projectScore.value = correct.filter(Boolean).length * 20 + Number(hasText) * 20
}
function deliver() {
  const r = report.value!
  const [h, e, n] = projectText.value
  const text = [
    '# 量化研究毕业项目',
    '',
    '## 假设',
    h,
    '',
    '## 实验依据',
    r.job.label +
      ' · ' +
      r.job.settings.strategy +
      ' · ' +
      r.job.bars[0].date +
      ' 至 ' +
      r.job.bars.at(-1)!.date,
    '固定窗口 ' +
      r.job.settings.fast +
      '/' +
      r.job.settings.slow +
      '，单边费 ' +
      r.job.settings.fee +
      ' bp，滑点 ' +
      r.job.settings.slip +
      ' bp，仓位 ' +
      r.job.settings.exposure +
      '%。',
    '全段净收益 ' +
      pct(r.metrics.net) +
      '。滚动验证各段独立记账，分段平均 ' +
      pct(r.walk.mean) +
      '，同期基准平均 ' +
      pct(r.walk.benchmark) +
      '。',
    ...questions.value.map(({ q }, i) => '- ' + q + '　' + values.value[i]),
    '',
    '## 风险与反例',
    e,
    '',
    '## 未观察样本上的复核计划',
    n,
    '',
    '## 评分',
    '七关成绩 ' +
      scores.value.join(' / ') +
      '。数据核对与结构评分 ' +
      projectScore.value +
      ' / 100。文字论证另行评阅。',
    '历史模拟不代表未来表现。',
  ]
  download('graduation.md', text.join('\n'))
}
</script>
<template>
  <div class="ql-work nq nq-course">
    <aside class="ql-box controls">
      <h2>量化实战 · {{ progress }} / 7</h2>
      <progress :value="progress" max="7" />
      <button
        class="nq-level"
        v-for="(l, i) in lessons"
        :key="l.name"
        :aria-pressed="i === index && !project"
        :disabled="!available(i)"
        @click="open(i)"
      >
        L{{ i + 1 }}　{{ l.name
        }}<small>{{ scores[i] === 100 ? '✓' : available(i) ? scores[i] : '待解锁' }}</small>
      </button>
      <button class="nq-level" :aria-pressed="project" @click="project = true">
        毕业项目<small>{{ progress === 7 ? '已解锁' : '查看要求' }}</small>
      </button>
      <label><input type="checkbox" v-model="remember" @change="toggle" /> 在本机保存成绩</label>
      <label
        ><input type="checkbox" v-model="mentorRemember" @change="toggleMentor" />
        在本机保存导师错因与练习记录（单独选择）</label
      >
      <button class="ql-text" @click="clearHistory">清除导师学习记录</button>
      <small>{{ notice || '默认只在本次页面保留。不会自动提交代码、答案或成绩。' }}</small>
    </aside>
    <div class="nq-stack" v-if="!project">
      <section class="ql-box nq-panel">
        <div class="ql-row">
          <h2>L{{ index + 1 }} · {{ lesson.name }}</h2>
          <a :href="'/nautilus-trader/' + lesson.chapter" target="_blank" rel="noopener">读教材 ↗</a>
        </div>
        <p>{{ lesson.goal }}</p>
        <p class="nq-checkline">{{ lesson.example }}</p>
        <h3>动手实验</h3>
        <p>{{ lesson.experiment }}</p>
        <div class="ql-inline">
          <button v-if="index !== 2" class="ql-secondary" @click="emit('go', lesson.desk)">
            进入对应实验 →</button
          ><button class="ql-text" @click="tutor">请 AI 单题辅导 ↗</button>
        </div>
      </section>
      <section class="ql-box nq-panel">
        <h2>关卡考核</h2>
        <template v-if="index === 2">
          <p>指标与交易动作各 50 分。系统用多组价格在本机运行你的两个函数。</p>
          <PythonEditor :code="code" @edit="code = $event" />
          <button class="ql-primary" :disabled="busy" @click="checkCode">
            {{ busy ? '正在测试…' : '运行策略考核' }}
          </button>
        </template>
        <template v-else>
          <p>每题 50 分。只填数字，全部正确后解锁下一关。</p>
          <label v-for="(q, i) in lesson.questions" :key="q[0]"
            >{{ i + 1 }}. {{ q[0]
            }}<input :aria-label="'答案 ' + (i + 1)" v-model="answers[i]" maxlength="24" inputmode="decimal"
          /></label>
          <p class="ql-warn" v-if="needs">{{ needs }}</p>
          <button class="ql-primary" :disabled="!!needs" @click="check">提交本关</button>
        </template>
        <p role="status" class="nq-ok">{{ result }}</p>
        <p v-for="note in feedback" :key="note">{{ note }}</p>
        <button
          class="ql-secondary"
          v-if="scores[index] === 100"
          @click="index === 6 ? (project = true) : open(index + 1)"
        >
          {{ index === 6 ? '开始毕业项目' : '下一关 →' }}
        </button>
      </section>
      <MentorPractice
        :lesson="index"
        :history="history"
        @record="record"
        @ask="emit('ask', $event, lesson.chapter)"
      />
    </div>
    <section v-else class="ql-box nq-panel">
      <h2>毕业项目 · 策略经得起成本变化吗？</h2>
      <p>
        完成 7 关，使用一份经过复算的研究报告提交结论。四个数据项各 20 分，三段文字完整性共 20
        分。数据和结构全部通过后可下载作业。文字论证请再交由导师评阅。
      </p>
      <p v-if="progress !== 7">还需通过 {{ 7 - progress }} 关。可先了解项目要求。</p>
      <div class="ql-inline">
        <button class="ql-text" @click="emit('go', 'study')">
          {{ report ? '回看报告' : '生成或导入报告' }} →
        </button>
      </div>
      <template v-if="report">
        <p>
          当前报告 · {{ report.job.label.toUpperCase() }} · {{ report.job.settings.strategy }} ·
          {{ report.walk.rounds.length }} 轮。数据保留两位小数，百分数不带 %。
        </p>
        <fieldset :disabled="progress !== 7">
          <label
            >研究假设<textarea v-model="hypothesis" maxlength="600" placeholder="写一个能用数据检验的假设" />
          </label>
          <label v-for="({ q }, i) in questions" :key="q"
            >{{ i + 1 }}. {{ q
            }}<input v-model="values[i]" :aria-label="'项目读数 ' + (i + 1)" maxlength="25"
          /></label>
          <label
            >风险与反例<textarea v-model="explain" maxlength="600" placeholder="哪条证据不支持你的假设？" />
          </label>
          <label
            >复核计划<textarea
              v-model="next"
              maxlength="600"
              placeholder="准备用哪段新数据，只改哪个条件？"
            />
          </label>
          <button class="ql-primary" @click="grade">提交毕业项目</button>
        </fieldset>
        <div v-if="projectScore !== undefined">
          <h3>项目得分 {{ projectScore }} / 100</h3>
          <p>读数与结构合计 {{ projectScore }} / 100（文字仅检查完整性）。</p>
          <MentorReview :input="reviewInput" :disabled="progress !== 7 || projectScore !== 100 || !active" />
          <p v-for="t in comments" :key="t">{{ t }}</p>
          <div class="ql-inline" v-if="projectScore === 100">
            <button class="ql-secondary" @click="deliver">下载毕业作业</button>
            <button class="ql-text" @click="download('report.json', JSON.stringify(report))">
              下载复算依据
            </button>
            <button
              class="ql-text"
              @click="
                emit(
                  'ask',
                  '请给一个量化毕业项目的答辩问题，检查我是否区分了单因素成本压力和独立验证。一次只问一个问题。',
                  'reports-and-statistics.html#validation',
                )
              "
            >
              AI 答辩 ↗
            </button>
          </div>
          <p>
            文件留在本机。可将毕业作业与复算依据一起交给 $nautilus-lab
            评阅。网页答辩默认不附带个人作答和报告。
          </p>
        </div>
      </template>
    </section>
  </div>
</template>
