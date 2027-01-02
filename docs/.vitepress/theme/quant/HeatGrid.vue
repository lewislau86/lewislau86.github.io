<script setup lang="ts">
import { computed } from 'vue'
import { pct } from './engine'
import type { Training } from './models'
const props = defineProps<{ train: Training }>()
const windows = (k: 'fast' | 'slow') => [...new Set(props.train.rows.map((r) => r[k]))].sort((a, b) => a - b)
const scale = computed(() => Math.max(0.001, ...props.train.rows.map((r) => Math.abs(r.net))))
const find = (a: number, b: number) => props.train.rows.find((r) => r.fast === a && r.slow === b)
function tint(a: number, b: number) {
  const r = find(a, b)
  return r
    ? {
        background:
          'color-mix(in srgb, var(--' +
          (r.net >= 0 ? 'rise' : 'fall') +
          ') ' +
          (7 + (26 * Math.abs(r.net)) / scale.value) +
          '%, transparent)',
      }
    : {}
}
</script>
<template>
  <div>
    <div class="ql-table">
      <table class="nq-heat">
        <thead>
          <tr>
            <th>短 ＼ 长</th>
            <th v-for="b in windows('slow')" :key="b">{{ b }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="a in windows('fast')" :key="a">
            <th>{{ a }}</th>
            <td
              v-for="b in windows('slow')"
              :key="b"
              :style="tint(a, b)"
              :class="{ best: find(a, b) === train.rows[0] }"
            >
              {{ find(a, b) ? pct(find(a, b)!.net) : '—' }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      方框标出训练第一名，红涨绿跌，颜色深浅表示绝对幅度。中位数 {{ pct(train.median) }}。相邻窗口中位数
      {{ train.adjacent === null ? '不可用' : pct(train.adjacent) }}。
    </p>
  </div>
</template>
