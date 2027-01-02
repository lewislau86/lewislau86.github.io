<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { mathLabs } from './mathLabs'
import MathWorkshop from './MathWorkshop.vue'
const props = defineProps<{ completed: boolean }>()
const emit = defineEmits<{ pass: []; tutor: [prompt: string] }>()
const tasks = ['dot-product', 'gradient-descent', 'causal-mask'].map((id) =>
  mathLabs.find((item) => item.id === id)!,
)
const root = ref<HTMLElement>()
const index = ref(0)
const resetKey = ref(0)
const passed = ref<string[]>([])
const current = computed(() => tasks[index.value])
const allPassed = computed(() =>
  tasks.every((item) => passed.value.includes(item.id)),
)
function finish() {
  if (!passed.value.includes(current.value.id))
    passed.value.push(current.value.id)
  if (allPassed.value) emit('pass')
}
async function select(step: number) {
  index.value = step
  await nextTick()
  root.value?.scrollIntoView({ block: 'start' })
}
function restart() {
  passed.value = []
  void select(0)
  resetKey.value++
}
</script>
<template>
  <section
    ref="root"
    class="math-challenge reader-ignore"
    aria-label="数学三项验证挑战"
  >
    <div class="learn-cover">
      <span class="eyebrow">三项验证挑战</span>
      <h3>从向量打分到训练更新，再检查因果边界</h3>
      <p>
        每次只求一个数。在查看计算步骤和条件对照前提交正确预测，依次通过三项验证。结果来自配套
        Python 微实验。
      </p>
    </div>
    <ol class="math-stages">
      <li
        v-for="(task, i) in tasks"
        :key="task.id"
        :aria-current="i === index ? 'step' : undefined"
      >
        <button @click="select(i)">
          <small>{{ i + 1 }} / {{ tasks.length }}</small
          ><strong>{{ task.title }}</strong
          ><span>{{ passed.includes(task.id) ? '本次已通过' : '待验证' }}</span>
        </button>
      </li>
    </ol>
    <KeepAlive
      ><MathWorkshop
        :key="current.id"
        :lab-id="current.id"
        :reset-key="resetKey"
        locked
        :done="passed.includes(current.id)"
        @pass="finish"
        @tutor="emit('tutor', $event)"
    /></KeepAlive>
    <div
      v-if="passed.includes(current.id) && index < tasks.length - 1"
      class="learn-actions"
    >
      <button class="solid" @click="select(index + 1)">继续下一项验证 →</button>
    </div>
    <div v-if="allPassed" class="math-complete" role="status">
      <strong>本次三项验证全部通过</strong>
      <p>
        已验证小向量计算、一次梯度更新和因果掩码的一个数值例子。可以返回知识图谱继续巩固其余主题。
      </p>
    </div>
    <p v-else-if="props.completed" class="subtle">
      已有结课挑战通过记录。本次重新挑战按上方三项单独检查。
    </p>
    <div class="learn-actions">
      <button @click="restart">重新开始本次挑战</button>
    </div>
    <p class="subtle">
      重新开始会清除本次进展。已查看计算的情景仍记作练习核对，可换一个情景再验证。
    </p>
  </section>
</template>
<style scoped>
.math-stages {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin: 18px 0;
  list-style: none;
  padding: 0;
}
.math-stages li {
  margin: 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
}
.math-stages button {
  width: 100%;
  height: 100%;
  text-align: left;
  padding: 12px;
  display: grid;
  gap: 5px;
}
.math-stages :is(small, span) {
  color: var(--vp-c-text-2);
  font-size: 12px;
}
.math-stages strong {
  font-size: 14px;
}
.math-stages [aria-current] {
  background: var(--vp-c-brand-soft);
  border-color: var(--vp-c-brand-1);
}
.math-complete {
  padding: 14px 16px;
  background: var(--vp-c-brand-soft);
  border-radius: 10px;
}
.math-complete strong {
  color: var(--vp-c-brand-1);
}
.math-challenge button:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 3px;
}
@media (max-width: 540px) {
  .math-stages {
    grid-template-columns: 1fr;
  }
  .math-stages button {
    grid-template-columns: auto 1fr auto;
    align-items: center;
  }
}
</style>
