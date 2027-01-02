<script setup lang="ts">
import { computed, reactive } from 'vue'
import { withBase } from 'vitepress'
import { usePlayer } from './usePlayer'
import PlayerControls from './PlayerControls.vue'
import MathFrameTutor from './MathFrameTutor.vue'
import sums from '../../../../scripts/data/math-number-systems.json'
import temps from '../../../../scripts/data/math-attention.json'

const props = defineProps<{ lesson: 'number-systems' | 'attention' }>()
const isSum = props.lesson === 'number-systems'
const p = reactive(
  usePlayer(() => (isSum ? sums.length : temps.length), {
    start: 'last',
    interval: 1200,
  }),
)
const sum = computed(() => sums[p.frame])
const temp = computed(() => temps[p.frame])
const rows = computed(() =>
  isSum
    ? Object.entries(sum.value.values).map(([name, value]) => ({
        name,
        value,
        fraction: value - 1,
      }))
    : temp.value.weights.map((value, i) => ({
        name: '键 ' + (i + 1),
        value,
        fraction: value,
      })),
)
</script>

<template>
  <figure class="anim-card math-experiment">
    <strong>{{
      isSum ? '逐次写回低精度，结果差多少？' : '只改变温度，第二行会读谁？'
    }}</strong>
    <div class="measure" v-for="row in rows" :key="row.name">
      <span>{{ row.name }}</span>
      <span class="track"
        ><i :style="{ width: Math.min(100, row.fraction * 100) + '%' }"
      /></span>
      <span>{{ row.value.toFixed(isSum ? 7 : 4) }}</span>
    </div>
    <div class="anim-caption" v-if="isSum">
      加了 <b>{{ sum.step }}</b> 次，精确和为
      {{ sum.exact.toFixed(3) }}。条形表示相对起点 1 的增量，右侧是存回的和。
    </div>
    <div class="anim-caption" v-else>
      温度 <b>{{ temp.t }}</b>，熵 {{ temp.entropy.toFixed(4) }} 奈特，输出 [{{
        temp.y.map((x) => x.toFixed(4)).join('，')
      }}]。键 3 始终被遮住。
    </div>
    <PlayerControls :p="p" />
    <MathFrameTutor
      :lesson="lesson"
      :title="isSum ? '逐次写回低精度' : '注意力温度实验'"
      :context="
        isSum
          ? '累加次数=' +
            sum.step +
            '，精确和=' +
            sum.exact +
            '，各精度=' +
            JSON.stringify(sum.values)
          : '温度=' +
            temp.t +
            '，熵=' +
            temp.entropy +
            '，权重=' +
            temp.weights.join(',') +
            '，输出=' +
            temp.y.join(',')
      "
      @open="p.stop()"
    />

    <figcaption>
      {{
        isSum
          ? '拖动查看不同的累加次数，采样间隔不等。'
          : '拖动到第 5 帧，对照正文中温度为 1 的手算结果。'
      }}
      <a
        :href="withBase('/math-for-llms/figures/' + lesson + '.svg')"
        target="_blank"
        rel="noopener"
      >
        {{ isSum ? '查看位布局图' : '查看完整权重图' }}
      </a>
    </figcaption>
  </figure>
</template>

<style scoped>
.measure {
  display: grid;
  grid-template-columns: 3.4rem 1fr auto;
  align-items: center;
  gap: 0.6rem;
  margin: 0.75rem 0;
  font-size: 0.86rem;
  font-variant-numeric: tabular-nums;
}
.track {
  background: var(--vp-c-divider);
  height: 0.7rem;
  border-radius: 4px;
}
.track i {
  display: block;
  height: 100%;
  background: var(--vp-c-brand-1);
  border-radius: inherit;
}
</style>
