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
import partial_derivatives from '../../../../scripts/data/math-partial-derivatives.json'
import jacobian_and_hessian from '../../../../scripts/data/math-jacobian-and-hessian.json'
import backpropagation from '../../../../scripts/data/math-backpropagation.json'
import optimality_conditions from '../../../../scripts/data/math-optimality-conditions.json'
import automatic_differentiation from '../../../../scripts/data/math-automatic-differentiation.json'
import random_variables from '../../../../scripts/data/math-random-variables.json'
import common_distributions from '../../../../scripts/data/math-common-distributions.json'
import joint_distributions from '../../../../scripts/data/math-joint-distributions.json'
import expectation_and_moments from '../../../../scripts/data/math-expectation-and-moments.json'
import concentration_inequalities from '../../../../scripts/data/math-concentration-inequalities.json'
import stochastic_processes from '../../../../scripts/data/math-stochastic-processes.json'
import markov_chains from '../../../../scripts/data/math-markov-chains.json'
import descriptive_statistics from '../../../../scripts/data/math-descriptive-statistics.json'
import estimation_theory from '../../../../scripts/data/math-estimation-theory.json'
import hypothesis_testing from '../../../../scripts/data/math-hypothesis-testing.json'
import bayesian_inference from '../../../../scripts/data/math-bayesian-inference.json'
import time_series from '../../../../scripts/data/math-time-series.json'
import regression_analysis from '../../../../scripts/data/math-regression-analysis.json'
import convex_optimization from '../../../../scripts/data/math-convex-optimization.json'
import gradient_descent from '../../../../scripts/data/math-gradient-descent.json'
import second_order_methods from '../../../../scripts/data/math-second-order-methods.json'
import constrained_optimization from '../../../../scripts/data/math-constrained-optimization.json'
import stochastic_optimization from '../../../../scripts/data/math-stochastic-optimization.json'
import optimization_landscape from '../../../../scripts/data/math-optimization-landscape.json'
import adaptive_learning_rates from '../../../../scripts/data/math-adaptive-learning-rates.json'
import regularization from '../../../../scripts/data/math-regularization.json'
import hyperparameter_optimization from '../../../../scripts/data/math-hyperparameter-optimization.json'
import learning_rate_schedules from '../../../../scripts/data/math-learning-rate-schedules.json'
import entropy from '../../../../scripts/data/math-entropy.json'
import kl_divergence from '../../../../scripts/data/math-kl-divergence.json'
import mutual_information from '../../../../scripts/data/math-mutual-information.json'
import cross_entropy from '../../../../scripts/data/math-cross-entropy.json'
import fisher_information from '../../../../scripts/data/math-fisher-information.json'
import floating_point_arithmetic from '../../../../scripts/data/math-floating-point-arithmetic.json'
import numerical_linear_algebra from '../../../../scripts/data/math-numerical-linear-algebra.json'
import numerical_optimization from '../../../../scripts/data/math-numerical-optimization.json'
import interpolation_and_approximation from '../../../../scripts/data/math-interpolation-and-approximation.json'
import numerical_integration from '../../../../scripts/data/math-numerical-integration.json'
import graph_basics from '../../../../scripts/data/math-graph-basics.json'
import graph_representations from '../../../../scripts/data/math-graph-representations.json'
import graph_algorithms from '../../../../scripts/data/math-graph-algorithms.json'
import spectral_graph_theory from '../../../../scripts/data/math-spectral-graph-theory.json'
import graph_neural_networks from '../../../../scripts/data/math-graph-neural-networks.json'
import random_graphs from '../../../../scripts/data/math-random-graphs.json'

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
  'series-and-sequences': series_and_sequences,
  'partial-derivatives': partial_derivatives,
  'jacobian-and-hessian': jacobian_and_hessian,
  'backpropagation': backpropagation,
  'optimality-conditions': optimality_conditions,
  'automatic-differentiation': automatic_differentiation,
  'random-variables': random_variables,
  'common-distributions': common_distributions,
  'joint-distributions': joint_distributions,
  'expectation-and-moments': expectation_and_moments,
  'concentration-inequalities': concentration_inequalities,
  'stochastic-processes': stochastic_processes,
  'markov-chains': markov_chains,
  'descriptive-statistics': descriptive_statistics,
  'estimation-theory': estimation_theory,
  'hypothesis-testing': hypothesis_testing,
  'bayesian-inference': bayesian_inference,
  'time-series': time_series,
  'regression-analysis': regression_analysis,
  'convex-optimization': convex_optimization,
  'gradient-descent': gradient_descent,
  'second-order-methods': second_order_methods,
  'constrained-optimization': constrained_optimization,
  'stochastic-optimization': stochastic_optimization,
  'optimization-landscape': optimization_landscape,
  'adaptive-learning-rates': adaptive_learning_rates,
  'regularization': regularization,
  'hyperparameter-optimization': hyperparameter_optimization,
  'learning-rate-schedules': learning_rate_schedules,
  'entropy': entropy,
  'kl-divergence': kl_divergence,
  'mutual-information': mutual_information,
  'cross-entropy': cross_entropy,
  'fisher-information': fisher_information,
  'floating-point-arithmetic': floating_point_arithmetic,
  'numerical-linear-algebra': numerical_linear_algebra,
  'numerical-optimization': numerical_optimization,
  'interpolation-and-approximation': interpolation_and_approximation,
  'numerical-integration': numerical_integration,
  'graph-basics': graph_basics,
  'graph-representations': graph_representations,
  'graph-algorithms': graph_algorithms,
  'spectral-graph-theory': spectral_graph_theory,
  'graph-neural-networks': graph_neural_networks,
  'random-graphs': random_graphs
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
