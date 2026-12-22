<script setup lang="ts">
import { computed, reactive } from 'vue'
import { withBase } from 'vitepress'
import { usePlayer } from './usePlayer'
import PlayerControls from './PlayerControls.vue'
import mask from '../../../../scripts/data/math-sets-and-logic.json'
import maps from '../../../../scripts/data/math-functions-and-mappings.json'
import sums from '../../../../scripts/data/math-sums-and-products.json'
import dot from '../../../../scripts/data/math-index-notation.json'
import proof from '../../../../scripts/data/math-proof-techniques.json'
import vectors from '../../../../scripts/data/math-vectors.json'
import matrices from '../../../../scripts/data/math-matrix-operations.json'
import systems from '../../../../scripts/data/math-linear-systems.json'
import areas from '../../../../scripts/data/math-determinants.json'
import ranks from '../../../../scripts/data/math-matrix-rank.json'
import spaces from '../../../../scripts/data/math-subspaces.json'
import eigenvalues from '../../../../scripts/data/math-eigenvalues.json'
import svd from '../../../../scripts/data/math-svd.json'
import pca from '../../../../scripts/data/math-pca.json'
import linear_transformations from '../../../../scripts/data/math-linear-transformations.json'
import orthogonality from '../../../../scripts/data/math-orthogonality.json'
import matrix_norms from '../../../../scripts/data/math-matrix-norms.json'
import positive_definite from '../../../../scripts/data/math-positive-definite.json'
import matrix_decompositions from '../../../../scripts/data/math-matrix-decompositions.json'
import limits_and_continuity from '../../../../scripts/data/math-limits-and-continuity.json'
import derivatives from '../../../../scripts/data/math-derivatives.json'
import integration from '../../../../scripts/data/math-integration.json'
import series_and_sequences from '../../../../scripts/data/math-series-and-sequences.json'

const experiments = {
  'sets-and-logic': mask,
  'functions-and-mappings': maps,
  'sums-and-products': sums,
  'index-notation': dot,
  'proof-techniques': proof,
  'vectors': vectors,
  'matrix-operations': matrices,
  'linear-systems': systems,
  'determinants': areas,
  'matrix-rank': ranks,
  'subspaces': spaces,
  'eigenvalues': eigenvalues,
  'svd': svd,
  'pca': pca,
  'linear-transformations': linear_transformations,
  'orthogonality': orthogonality,
  'matrix-norms': matrix_norms,
  'positive-definite': positive_definite,
  'matrix-decompositions': matrix_decompositions,
  'limits-and-continuity': limits_and_continuity,
  'derivatives': derivatives,
  'integration': integration,
  'series-and-sequences': series_and_sequences
}
const props = defineProps<{ lesson: keyof typeof experiments; title: string }>()
const frames = computed(() => experiments[props.lesson])
const p = reactive(usePlayer(() => frames.value.length, { start: 'last', interval: 1600 }))
const step = computed(() => frames.value[p.frame])
</script>

<template>
  <figure class="anim-card math-experiment">
    <strong>{{ title }}</strong>
    <div class="grid" :class="{ mask: lesson === 'sets-and-logic' }">
      <div v-for="[name, value] in step.cells" :key="name" :class="{ blocked: value === '屏蔽' }">
        <small>{{ name }}</small>
        <b>{{ value }}</b>
      </div>
    </div>
    <div class="anim-caption">{{ step.caption }}</div>
    <PlayerControls :p="p" />
    <figcaption>
      <slot />
      <a :href="withBase('/math-for-llms/figures/' + lesson + '.svg')" target="_blank" rel="noopener">打开静态图</a>
    </figcaption>
  </figure>
</template>

<style scoped>
.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .45rem; margin: 1rem 0; }
.grid.mask { grid-template-columns: repeat(6, minmax(0, 1fr)); }
.grid > div { text-align: center; padding: .4rem .1rem; background: var(--vp-c-brand-soft); border-radius: 6px; }
.grid small { display: block; color: var(--vp-c-text-2); }
.grid b { font-size: .94rem; font-variant-numeric: tabular-nums; color: var(--vp-c-brand-1); }
.grid .blocked { background: var(--vp-c-bg-soft); }
.grid .blocked b { color: var(--vp-c-text-2); font-weight: 400; }
@media (max-width: 540px) {
  .grid.mask { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
</style>
