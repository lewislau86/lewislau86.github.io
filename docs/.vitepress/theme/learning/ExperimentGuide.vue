<script setup lang="ts">
import { ref, computed } from 'vue'
import { replayLabs } from './replayLabs'
import { labs, runLab, fmt, checkNumber, type Observation } from './experiments'
const props = defineProps<{ id: string; name: string; done: boolean }>()
const emit = defineEmits<{ pass: []; tutor: [prompt: string] }>()
const id = props.id as keyof typeof labs
const replay = replayLabs[props.id]
const lab = replay ?? labs[id]
const parameter = ref(lab.values[Math.floor(lab.values.length / 2)])
const mode = ref(1)
const prediction = ref('')
const observation = ref<Observation>()
const answer = ref('')
const correct = ref<boolean>()
const comparison = computed(() => observation.value?.comparison)
function reset() {
  observation.value = undefined
  correct.value = undefined
  answer.value = ''
}
function setMode(index: number) {
  mode.value = index
  reset()
}
function run() {
  reset()
  observation.value = replay ? replay.run(parameter.value) : runLab(id, parameter.value, mode.value)
}
function grade() {
  if (!observation.value || !answer.value.trim()) return
  correct.value = checkNumber(answer.value, observation.value.answer)
  if (correct.value) emit('pass')
}
function ask() {
  const o = observation.value!
  const rows = o.rows.map(([name, value]) => name + ' ' + value)
  if (o.weights) rows.push('权重 ' + o.weights.map(fmt).join(', '))
  if (o.comparison)
    rows.push(
      ...o.comparison.map(
        (x) =>
          x.label +
          ' 方差 ' +
          fmt(x.variance) +
          ' 平均熵 ' +
          fmt(x.entropy) +
          ' 平均对角导数 ' +
          fmt(x.gradient),
      ),
    )
  emit(
    'tutor',
    '请结合教材解释' +
      props.name +
      '实验。' +
      lab.predict +
      ' 本次' +
      lab.parameter +
      ' = ' +
      parameter.value +
      (o.comparison ? '，首行采用' + o.comparison[mode.value].label : '') +
      '。' +
      rows.join('。') +
      '。请给一个新的验证思路。',
  )
}
</script>

<template>
  <section class="experiment" aria-label="动手实验">
    <h4>01　先预测</h4>
    <p>{{ lab.predict }}</p>
    <input v-model="prediction" aria-label="我的预测" placeholder="写一个猜想，仅本次可见" maxlength="200" />
    <h4>02　改变参数</h4>
    <label
      >{{ lab.parameter }} = <b>{{ parameter }}</b>
      <select v-model.number="parameter" :aria-label="lab.parameter" @change="reset">
        <option v-for="value in lab.values" :key="value" :value="value">{{ value }}</option>
      </select>
    </label>
    <div v-if="id === 'attention-scaling'" class="learn-actions" aria-label="首行缩放方式">
      <button
        v-for="(label, i) in ['不缩放', '除以 √d', '除以 d']"
        :key="label"
        :aria-pressed="mode === i"
        @click="setMode(i)"
      >
        {{ label }}
      </button>
    </div>
    <div class="learn-actions">
      <button class="solid" @click="run">运行实验</button>
      <a v-if="replay" href="/nautilus-trader/lab.html" target="_blank" rel="noopener">量化实验室 ↗</a>
      <a v-else :href="'/' + labs[id].notebook + '.html'" target="_blank" rel="noopener">完整 Notebook ↗</a>
    </div>
    <p class="subtle">
      {{ replay ? '本地合成数据，只演示题设中的规则。' : labs[id].notebook.startsWith('tinyllm') ? '完整实验需在 Colab 或本地运行。' : '完整实验也可在站内运行。'
      }}{{ done ? ' 本知识点挑战已通过。' : '' }}
    </p>
    <div v-if="observation" aria-live="polite">
      <h4>03　对照结果</h4>
      <dl>
        <div v-for="[key, value] of observation.rows" :key="key">
          <dt>{{ key }}</dt>
          <dd>{{ value }}</dd>
        </div>
      </dl>
      <figure v-if="observation.weights">
        <figcaption>每个位置的注意力权重</figcaption>
        <div class="weight" v-for="(p, i) in observation.weights" :key="i">
          <small>{{ i + 1 }}</small><span><i :style="{ width: p * 100 + '%' }"></i></span
          ><code>{{ fmt(p) }}</code>
        </div>
      </figure>
      <table v-if="comparison">
        <thead>
          <tr>
            <th>方法</th>
            <th>分数方差</th>
            <th>熵 / nat</th>
            <th>梯度</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, i) in comparison" :key="item.label" :class="{ picked: mode === i }">
            <th>{{ item.label }}</th>
            <td>{{ fmt(item.variance) }}</td>
            <td>{{ fmt(item.entropy) }}</td>
            <td>{{ fmt(item.gradient) }}</td>
          </tr>
        </tbody>
      </table>
      <p>{{ observation.note }}</p>
      <div class="learn-actions"><button @click="ask">请 AI 分析这组数据</button></div>
      <p class="subtle">仅预填公开实验参数和计算结果。预测和作答留在本页。</p>
      <h4>04　换个条件试试</h4>
      <p>{{ observation.challenge }}</p>
      <form @submit.prevent="grade">
        <input
          v-model="answer"
          aria-label="挑战答案"
          inputmode="text"
          placeholder="填数字，必要时保留四位小数"
          @input="correct = undefined"
        />
        <button :disabled="!answer.trim()" class="solid">验证挑战</button>
      </form>
      <p v-if="correct !== undefined" role="status">
        {{
          correct
            ? '挑战通过，已计入本次实验进度。'
            : '再试一次，注意题目中的新条件。允许绝对误差小于 0.0001。'
        }}
      </p>
    </div>
  </section>
</template>

<style scoped>
.experiment h4 {
  margin: 16px 0 6px;
  color: var(--vp-c-brand-1);
  font-weight: 650;
}
.experiment label {
  display: flex;
  align-items: center;
  gap: 8px;
}
.experiment select {
  margin-left: auto;
  appearance: auto;
}
.experiment input {
  width: 100%;
  min-width: 0;
}
.experiment form {
  display: flex;
  align-items: center;
  gap: 8px;
}
form button {
  flex-shrink: 0;
}
dl,
figure {
  margin: 12px 0;
  background: var(--vp-c-bg-soft);
  padding: 12px 14px;
  border-radius: 10px;
}
dl div {
  display: grid;
  grid-template-columns: minmax(4em, 26%) 1fr;
  gap: 8px;
}
dt,
figcaption {
  color: var(--vp-c-text-2);
  font-size: 13px;
}
dd {
  font-family: var(--vp-font-family-mono);
  font-size: 13px;
  margin: 0;
}
.weight {
  display: grid;
  grid-template-columns: 1em 1fr 6em;
  gap: 6px;
  align-items: center;
  font-size: 12px;
}
.weight span,
.weight i {
  display: block;
  height: 8px;
  border-radius: 8px;
  background: var(--vp-c-divider);
}
.weight i {
  background: var(--vp-c-brand-1);
}
.weight code {
  text-align: right;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: clamp(11px, 3vw, 14px);
  text-align: right;
  font-variant-numeric: tabular-nums;
}
th,
td {
  padding: 6px 3px;
}
th:first-child {
  text-align: left;
}
.picked {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
}
</style>
