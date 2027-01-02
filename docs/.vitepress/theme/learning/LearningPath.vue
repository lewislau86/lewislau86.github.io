<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import type { Track } from './tracks'
import { mathRoutes, mathRouteConcepts } from './mathRoutes'
import {
  hasLab,
  recordAttempt,
  recordLab,
  stateOf,
  dueAt,
  isDue,
  type Progress,
  type Attempt,
} from './mastery'
import { plan, stats, names, type Activity } from './path'
import type { TutorMode } from '../reader/readerAi'
import './learning.css'

const KnowledgeGraph = defineAsyncComponent(
  () => import('./KnowledgeGraph.vue'),
)
const ConceptQuiz = defineAsyncComponent(() => import('./ConceptQuiz.vue'))
const ExperimentGuide = defineAsyncComponent(
  () => import('./ExperimentGuide.vue'),
)
const MathWorkshop = defineAsyncComponent(() => import('./MathWorkshop.vue'))
const MathChallenge = defineAsyncComponent(() => import('./MathChallenge.vue'))
const CodeProject = defineAsyncComponent(() => import('./CodeProject.vue'))
const ReaderAssistant = defineAsyncComponent(
  () => import('../reader/ReaderAssistant.vue'),
)
type View = Activity | 'path' | 'graph' | 'project' | 'pretest' | 'report'
const props = defineProps<{
  track: Track
  progress: Progress
  saved: boolean
  completed: boolean
  start: string
  startActivity?: Activity
}>()
const { track } = props
const math = track.projectKey === 'mathAt'
const goal = ref('all')
const concepts = computed(() =>
  math ? mathRouteConcepts(goal.value, track.concepts) : track.concepts,
)
const replay = track.projectKey === 'replayAt'
const started = computed(() =>
  concepts.value.some((c) => props.progress.concepts[c.id]),
)
const emit = defineEmits<{
  update: [p: Progress]
  project: []
  privacy: []
  top: []
}>()
const now = ref(Date.now())
const steps = computed(() => plan(props.progress, now.value, concepts.value))
const counts = computed(() => stats(props.progress, now.value, concepts.value))
const states = computed<Record<string, keyof typeof names>>(() =>
  Object.fromEntries(
    concepts.value.map((c) => [c.id, stateOf(props.progress, c.id)] as const),
  ),
)
const selected = ref(props.start || steps.value[0]?.id || concepts.value[0].id)
const current = computed(
  () =>
    concepts.value.find((c) => c.id === selected.value) ?? concepts.value[0],
)
const index = computed(() => concepts.value.indexOf(current.value))
const active = ref<View>(
  props.start ? (props.startActivity ?? 'lesson') : 'path',
)
const openProject = ref(false)
const tutor = ref<{ mode: TutorMode; prompt: string }>()
const exam = ref<Attempt[]>([])
const tabs = [
  ['path', '学习路线'],
  ['graph', '知识图谱'],
  ['project', '结课挑战'],
] as const
const training = [
  ['lesson', '读教材'],
  ['quiz', '分级练习'],
  ['lab', '动手实验'],
] as const
const label = (id: string) => concepts.value.find((c) => c.id === id)?.name
const review = (id: string) => {
  const date = dueAt(props.progress, id)
  if (!date) return ''
  return isDue(props.progress, id, now.value)
    ? '到期复习'
    : new Date(date).toLocaleDateString('zh-CN', {
        month: 'short',
        day: 'numeric',
      }) + '复习'
}
const hint = computed(() => {
  const id = current.value.id
  const missed = current.value.prerequisites
    .filter((k) => states.value[k] === 'weak')
    .map(label)
  return (
    '当前知识点：' +
    current.value.name +
    '，' +
    names[states.value[id]] +
    '。实验挑战' +
    (hasLab(props.progress, id) ? '已通过' : '尚未通过') +
    (missed.length ? '。待巩固的前置知识：' + missed.join('、') : '')
  )
})
function show(view: View) {
  if (view === 'project') openProject.value = true
  active.value = view
  now.value = Date.now()
  emit('top')
}
function select(id: string, action: Activity = 'lesson') {
  selected.value = id
  show(action)
}
function changeGoal() {
  exam.value = []
  if (!concepts.value.some((c) => c.id === selected.value))
    selected.value = concepts.value[0].id
  show('path')
}
function pretest() {
  exam.value = []
  selected.value = concepts.value[0].id
  show('pretest')
}
function answer(result: Attempt) {
  if (active.value === 'pretest') exam.value[index.value] = result
  now.value = Date.now()
  emit('update', recordAttempt(props.progress, result, now.value))
}
function advance() {
  if (index.value === concepts.value.length - 1) show('report')
  else {
    selected.value = concepts.value[index.value + 1].id
    emit('top')
  }
}
function ask(mode: TutorMode, prompt?: string) {
  tutor.value = {
    mode,
    prompt:
      prompt ||
      '我在学习' +
        track.area +
        '中的' +
        current.value.name +
        '。请结合教材，' +
        (mode === 'exam'
          ? '给出具体条件，只考一个判断或一步计算，先等我作答。'
          : '用小例子带我完成以下目标：' +
            current.value.skills.join('、') +
            '。'),
  }
}
watch(
  () => props.start,
  (id) => {
    if (id) select(id)
    else show('path')
  },
)
</script>

<template>
  <div class="learning reader-ignore">
    <nav class="learn-tabs" :aria-label="track.title + '导航'">
      <button
        v-for="[view, label] in tabs"
        :key="view"
        :aria-pressed="active === view"
        @click="show(view)"
      >
        {{ label }}
      </button>
      <button class="settings" @click="emit('privacy')">
        {{ saved ? '记录设置' : '开启记录' }}
      </button>
    </nav>
    <template v-if="active === 'path'">
      <div class="learn-cover">
        <span class="eyebrow">{{ track.source }}</span>
        <h3>{{ track.heading }}</h3>
        <p>{{ track.intro }}</p>
        <label v-if="math" class="math-route"
          >我的学习目标
          <select
            v-model="goal"
            aria-label="我的数学学习目标"
            @change="changeGoal"
          >
            <option
              v-for="route in mathRoutes"
              :key="route.id"
              :value="route.id"
            >
              {{ route.name }}
            </option>
          </select>
          <small>{{
            mathRoutes.find((r) => r.id === goal)?.description
          }}</small>
        </label>
        <div class="learn-actions">
          <button
            v-if="steps[0]"
            class="solid"
            @click="select(steps[0].id, steps[0].action)"
          >
            {{ started ? '继续学习' : '开始学习' }} · {{ label(steps[0].id) }} →
          </button>
          <button v-else class="solid" @click="show('project')">
            去结课挑战 →
          </button>
          <button @click="pretest">学前测评 · {{ concepts.length }} 题</button>
        </div>
      </div>
      <div v-if="replay" class="learn-read">
        <a href="/nautilus-trader/lab.html" target="_blank" rel="noopener"
          >量化实验室 · 比较同一段行情的两组回测 <span>↗</span></a
        >
      </div>
      <section class="learn-metrics" aria-label="知识点档案">
        <div>
          <b>{{ counts.mastered }} / {{ concepts.length }}</b
          >已掌握
        </div>
        <div>
          <b>{{ counts.labs }}</b>实验通过
        </div>
        <div>
          <b>{{ counts.weak }}</b>待巩固
        </div>
        <div>
          <b>{{ counts.due }}</b>到期复习
        </div>
      </section>
      <p class="subtle">
        {{
          saved
            ? '记录保存在本浏览器，可在设置中导出或清除。'
            : '临时练习，关闭学习中心后清除。开启本机记录可保留本次进度。'
        }}
      </p>
      <section v-if="steps.length && started" class="learn-suggest">
        <h4>今天先学什么</h4>
        <button
          v-for="step in steps.slice(0, 3)"
          :key="step.id"
          @click="select(step.id, step.action)"
        >
          {{ label(step.id) }} <span>{{ step.reason }} →</span>
        </button>
      </section>
      <div class="learn-caption">
        <h4>知识点档案</h4>
        <span>按依赖顺序排列</span>
      </div>
      <button
        v-for="(c, i) in concepts"
        :key="c.id"
        class="learn-item"
        @click="select(c.id)"
      >
        <span class="learn-no">{{ String(i + 1).padStart(2, '0') }}</span>
        <span class="learn-info"
          ><strong>{{ c.name }}</strong>
          <small
            >{{ c.skills[0]
            }}{{ hasLab(progress, c.id) ? ' · 实验通过' : '' }}</small
          >
        </span>
        <span class="learn-state" :class="states[c.id]"
          >{{ names[states[c.id]] }}<small>{{ review(c.id) }}</small></span
        >
        <span aria-hidden="true">›</span>
      </button>
      <div class="learn-actions">
        <button @click="show('project')">
          {{ completed ? '✓ 已通过' : '结课挑战' }} · {{ track.task }} →
        </button>
      </div>
    </template>
    <KnowledgeGraph
      v-else-if="active === 'graph'"
      :area="math ? track.area : replay ? track.area : 'Attention'"
      :concepts="concepts"
      :active="selected"
      :states="states"
      @select="select"
    />
    <section v-else-if="active === 'report'">
      <h3>测评结果</h3>
      <p>
        独立答对 {{ exam.filter((a) => a.correct && !a.hinted).length }} /
        {{
          concepts.length
        }}
        题。摸底只检查理解，完成实验和间隔复习后再评估掌握度。
      </p>
      <div class="learn-suggest">
        <button
          v-for="a in exam"
          :key="a.conceptId"
          @click="select(a.conceptId)"
        >
          {{ label(a.conceptId) }}
          <span
            >{{
              !a.correct ? '需要补习' : a.hinted ? '用过提示' : '独立答对'
            }}
            →</span
          >
        </button>
      </div>
      <div class="learn-actions">
        <button class="solid" @click="show('path')">查看学习建议</button>
      </div>
    </section>
    <section v-else-if="active !== 'project'" :key="selected">
      <div class="learn-caption">
        <span
          >{{ active === 'pretest' ? '学前测评' : '知识点' }}　{{ index + 1 }} /
          {{ concepts.length }}</span
        >
        <span>{{ names[states[current.id]] }}　{{ review(current.id) }}</span>
      </div>
      <h3>{{ current.name }}</h3>
      <template v-if="active !== 'pretest'">
        <nav class="learn-tabs section-tabs" aria-label="本节学习方式">
          <button
            v-for="[view, title] in training"
            :key="view"
            :aria-pressed="active === view"
            @click="show(view)"
          >
            {{ title }}
          </button>
        </nav>
        <template v-if="active === 'lesson'">
          <div class="learn-cover">
            <span class="eyebrow"
              >难度 {{ current.difficulty }} / 3　·　学习目标</span
            >
            <p>{{ current.summary }}</p>
            <ul>
              <li v-for="skill of current.skills" :key="skill">{{ skill }}</li>
            </ul>
            <div class="learn-actions">
              <button class="solid" @click="ask('guide')">AI 导学</button>
              <button @click="ask('socratic')">
                {{ replay ? '引导我分析' : '引导我推导' }}
              </button>
              <button @click="ask('exam')">请 AI 出题</button>
            </div>
          </div>
          <div v-if="current.prerequisites.length" class="learn-actions">
            <span>前置知识</span>
            <button
              v-for="dep of current.prerequisites"
              :key="dep"
              @click="select(dep)"
            >
              {{ label(dep) }} · {{ names[states[dep]] }}
            </button>
          </div>
          <p class="subtle">
            打开教材后可回到这里继续练习。点击导学仅准备问题，发送前可以修改。
          </p>
        </template>
      </template>
      <ConceptQuiz
        v-if="active === 'quiz' || active === 'pretest'"
        :key="current.id"
        :concept-id="current.id"
        :progress="progress"
        :pretest="active === 'pretest'"
        @result="answer"
        @tutor="ask"
        @select="select"
        @finish="advance"
      />
      <ExperimentGuide
        v-if="active === 'lab' && !math"
        :id="current.id"
        :name="current.name"
        :done="hasLab(progress, current.id)"
        @tutor="ask('lab', $event)"
        @pass="emit('update', recordLab(progress, current.id))"
      />
      <MathWorkshop
        v-if="active === 'lab' && math"
        :key="current.id"
        :concept-id="current.id"
        :done="hasLab(progress, current.id)"
        @pass="emit('update', recordLab(progress, current.id))"
        @tutor="ask('lab', $event)"
      />
      <template v-if="active !== 'pretest'">
        <div class="learn-read">
          <a
            v-for="lesson of current.lessons"
            :key="lesson.url"
            :href="lesson.url"
            target="_blank"
            rel="noopener"
            >{{ lesson.title }} <span>↗</span></a
          >
        </div>
        <div class="learn-actions">
          <button v-if="active !== 'quiz'" class="solid" @click="show('quiz')">
            开始练习
          </button>
          <button v-if="active !== 'lab'" @click="show('lab')">开始实验</button>
          <button
            v-if="concepts[index + 1]"
            @click="select(concepts[index + 1].id)"
          >
            下一节 · {{ concepts[index + 1].name }} →
          </button>
          <button v-else @click="show('project')">去结课挑战 →</button>
        </div>
      </template>
    </section>
    <CodeProject
      v-if="openProject && !math"
      v-show="active === 'project'"
      :replay="replay"
      :completed="completed"
      @pass="emit('project')"
      @tutor="ask('lab', $event)"
    />
    <MathChallenge
      v-if="math && openProject"
      v-show="active === 'project'"
      :completed="completed"
      @pass="emit('project')"
      @tutor="ask('lab', $event)"
    />
    <Teleport to="body">
      <ReaderAssistant
        v-if="tutor"
        lookup
        no-save
        :initial-mode="tutor.mode"
        :initial-question="tutor.prompt"
        :selection="{
          title: track.title,
          book: track.book,
          quote:
            active === 'project'
              ? track.quote
              : current.name + ' · ' + current.summary,
          before: '',
          after: '',
        }"
        :lessons="
          active === 'project'
            ? track.lessons
            : current.lessons.map((l) => l.url)
        "
        :learning-hint="active === 'project' ? undefined : hint"
        @close="tutor = undefined"
      />
    </Teleport>
  </div>
</template>
