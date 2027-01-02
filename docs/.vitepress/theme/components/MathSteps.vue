<script setup lang="ts">
import { computed, reactive } from 'vue'
import { withBase } from 'vitepress'
import { usePlayer } from './usePlayer'
import PlayerControls from './PlayerControls.vue'
import MathFrameTutor from './MathFrameTutor.vue'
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
import loss_functions from '../../../../scripts/data/math-loss-functions.json'
import activation_functions from '../../../../scripts/data/math-activation-functions.json'
import normalization_techniques from '../../../../scripts/data/math-normalization-techniques.json'
import sampling_methods from '../../../../scripts/data/math-sampling-methods.json'
import tokenization from '../../../../scripts/data/math-tokenization.json'
import embedding_space from '../../../../scripts/data/math-embedding-space.json'
import positional_encoding from '../../../../scripts/data/math-positional-encoding.json'
import language_model_probability from '../../../../scripts/data/math-language-model-probability.json'
import training_at_scale from '../../../../scripts/data/math-training-at-scale.json'
import fine_tuning from '../../../../scripts/data/math-fine-tuning.json'
import scaling_laws from '../../../../scripts/data/math-scaling-laws.json'
import efficient_inference from '../../../../scripts/data/math-efficient-inference.json'
import expert_routing from '../../../../scripts/data/math-expert-routing.json'
import quantization_and_distillation from '../../../../scripts/data/math-quantization-and-distillation.json'
import retrieval_and_rag from '../../../../scripts/data/math-retrieval-and-rag.json'
import serving_tradeoffs from '../../../../scripts/data/math-serving-tradeoffs.json'
import data_formats from '../../../../scripts/data/math-data-formats.json'
import jsonl_generation from '../../../../scripts/data/math-jsonl-generation.json'
import data_quality from '../../../../scripts/data/math-data-quality.json'
import dataset_assembly from '../../../../scripts/data/math-dataset-assembly.json'
import contamination_audit from '../../../../scripts/data/math-contamination-audit.json'
import data_governance from '../../../../scripts/data/math-data-governance.json'
import data_mixtures from '../../../../scripts/data/math-data-mixtures.json'
import capability_benchmarks from '../../../../scripts/data/math-capability-benchmarks.json'
import calibration_and_uncertainty from '../../../../scripts/data/math-calibration-and-uncertainty.json'
import robustness_and_distribution_shift from '../../../../scripts/data/math-robustness-and-distribution-shift.json'
import error_analysis_and_ablations from '../../../../scripts/data/math-error-analysis-and-ablations.json'
import online_experimentation_and_ab_testing from '../../../../scripts/data/math-online-experimentation-and-ab-testing.json'
import instruction_tuning from '../../../../scripts/data/math-instruction-tuning.json'
import preference_optimization from '../../../../scripts/data/math-preference-optimization.json'
import safety_evaluations from '../../../../scripts/data/math-safety-evaluations.json'
import policy_and_guardrails from '../../../../scripts/data/math-policy-and-guardrails.json'
import human_review_and_monitoring from '../../../../scripts/data/math-human-review-and-monitoring.json'
import data_versioning_and_lineage from '../../../../scripts/data/math-data-versioning-and-lineage.json'
import experiment_tracking_and_reproducibility from '../../../../scripts/data/math-experiment-tracking-and-reproducibility.json'
import feature_stores_and_data_contracts from '../../../../scripts/data/math-feature-stores-and-data-contracts.json'
import model_serving_and_inference_optimization from '../../../../scripts/data/math-model-serving-and-inference-optimization.json'
import monitoring_drift_and_retraining from '../../../../scripts/data/math-monitoring-drift-and-retraining.json'
import llm_evaluation_and_observability from '../../../../scripts/data/math-llm-evaluation-and-observability.json'
import structural_causal_models from '../../../../scripts/data/math-structural-causal-models.json'
import do_calculus from '../../../../scripts/data/math-do-calculus.json'
import counterfactuals from '../../../../scripts/data/math-counterfactuals.json'
import causal_discovery from '../../../../scripts/data/math-causal-discovery.json'
import nash_equilibria from '../../../../scripts/data/math-nash-equilibria.json'
import minimax_theorem from '../../../../scripts/data/math-minimax-theorem.json'
import multi_agent_systems from '../../../../scripts/data/math-multi-agent-systems.json'
import adversarial_game_theory from '../../../../scripts/data/math-adversarial-game-theory.json'
import manifolds from '../../../../scripts/data/math-manifolds.json'
import riemannian_geometry from '../../../../scripts/data/math-riemannian-geometry.json'
import geodesics from '../../../../scripts/data/math-geodesics.json'
import optimization_on_manifolds from '../../../../scripts/data/math-optimization-on-manifolds.json'
import linear_models from '../../../../scripts/data/math-linear-models.json'
import neural_networks from '../../../../scripts/data/math-neural-networks.json'
import probabilistic_models from '../../../../scripts/data/math-probabilistic-models.json'
import rnn_and_lstm from '../../../../scripts/data/math-rnn-and-lstm.json'
import transformer_architecture from '../../../../scripts/data/math-transformer-architecture.json'
import reinforcement_learning from '../../../../scripts/data/math-reinforcement-learning.json'
import generative_models from '../../../../scripts/data/math-generative-models.json'
import convolutional_networks from '../../../../scripts/data/math-convolutional-networks.json'
import random_graphs from '../../../../scripts/data/math-random-graphs.json'
import normed_spaces from '../../../../scripts/data/math-normed-spaces.json'
import hilbert_spaces from '../../../../scripts/data/math-hilbert-spaces.json'
import kernel_methods from '../../../../scripts/data/math-kernel-methods.json'
import fourier_series from '../../../../scripts/data/math-fourier-series.json'
import fourier_transform from '../../../../scripts/data/math-fourier-transform.json'
import dft_and_fft from '../../../../scripts/data/math-dft-and-fft.json'
import convolution_theorem from '../../../../scripts/data/math-convolution-theorem.json'
import wavelets from '../../../../scripts/data/math-wavelets.json'
import pac_learning from '../../../../scripts/data/math-pac-learning.json'
import vc_dimension from '../../../../scripts/data/math-vc-dimension.json'
import bias_variance_tradeoff from '../../../../scripts/data/math-bias-variance-tradeoff.json'
import generalization_bounds from '../../../../scripts/data/math-generalization-bounds.json'
import rademacher_complexity from '../../../../scripts/data/math-rademacher-complexity.json'
import sigma_algebras from '../../../../scripts/data/math-sigma-algebras.json'
import lebesgue_integration from '../../../../scripts/data/math-lebesgue-integration.json'
import probability_measure_spaces from '../../../../scripts/data/math-probability-measure-spaces.json'
import radon_nikodym_theorem from '../../../../scripts/data/math-radon-nikodym-theorem.json'

const experiments = {
  'pac-learning': pac_learning,
  'vc-dimension': vc_dimension,
  'bias-variance-tradeoff': bias_variance_tradeoff,
  'generalization-bounds': generalization_bounds,
  'rademacher-complexity': rademacher_complexity,
  'sigma-algebras': sigma_algebras,
  'lebesgue-integration': lebesgue_integration,
  'probability-measure-spaces': probability_measure_spaces,
  'radon-nikodym-theorem': radon_nikodym_theorem,
  'fourier-series': fourier_series,
  'fourier-transform': fourier_transform,
  'dft-and-fft': dft_and_fft,
  'convolution-theorem': convolution_theorem,
  wavelets: wavelets,
  'sets-and-logic': mask,
  'functions-and-mappings': maps,
  'sums-and-products': sums,
  'index-notation': dot,
  'proof-techniques': proof,
  vectors: vectors,
  'matrix-operations': matrices,
  'linear-systems': systems,
  determinants: areas,
  'matrix-rank': ranks,
  subspaces: spaces,
  eigenvalues: eigenvalues,
  svd: svd,
  pca: pca,
  'linear-transformations': linear_transformations,
  orthogonality: orthogonality,
  'matrix-norms': matrix_norms,
  'positive-definite': positive_definite,
  'matrix-decompositions': matrix_decompositions,
  'limits-and-continuity': limits_and_continuity,
  derivatives: derivatives,
  integration: integration,
  'series-and-sequences': series_and_sequences,
  'partial-derivatives': partial_derivatives,
  'jacobian-and-hessian': jacobian_and_hessian,
  backpropagation: backpropagation,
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
  regularization: regularization,
  'hyperparameter-optimization': hyperparameter_optimization,
  'learning-rate-schedules': learning_rate_schedules,
  entropy: entropy,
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
  'loss-functions': loss_functions,
  'activation-functions': activation_functions,
  'normalization-techniques': normalization_techniques,
  'sampling-methods': sampling_methods,
  tokenization: tokenization,
  'embedding-space': embedding_space,
  'positional-encoding': positional_encoding,
  'language-model-probability': language_model_probability,
  'training-at-scale': training_at_scale,
  'fine-tuning': fine_tuning,
  'scaling-laws': scaling_laws,
  'efficient-inference': efficient_inference,
  'expert-routing': expert_routing,
  'quantization-and-distillation': quantization_and_distillation,
  'retrieval-and-rag': retrieval_and_rag,
  'serving-tradeoffs': serving_tradeoffs,
  'data-formats': data_formats,
  'jsonl-generation': jsonl_generation,
  'data-quality': data_quality,
  'dataset-assembly': dataset_assembly,
  'contamination-audit': contamination_audit,
  'data-governance': data_governance,
  'data-mixtures': data_mixtures,
  'capability-benchmarks': capability_benchmarks,
  'calibration-and-uncertainty': calibration_and_uncertainty,
  'robustness-and-distribution-shift': robustness_and_distribution_shift,
  'error-analysis-and-ablations': error_analysis_and_ablations,
  'online-experimentation-and-ab-testing':
    online_experimentation_and_ab_testing,
  'instruction-tuning': instruction_tuning,
  'preference-optimization': preference_optimization,
  'safety-evaluations': safety_evaluations,
  'policy-and-guardrails': policy_and_guardrails,
  'human-review-and-monitoring': human_review_and_monitoring,
  'data-versioning-and-lineage': data_versioning_and_lineage,
  'experiment-tracking-and-reproducibility':
    experiment_tracking_and_reproducibility,
  'feature-stores-and-data-contracts': feature_stores_and_data_contracts,
  'model-serving-and-inference-optimization':
    model_serving_and_inference_optimization,
  'monitoring-drift-and-retraining': monitoring_drift_and_retraining,
  'llm-evaluation-and-observability': llm_evaluation_and_observability,
  'structural-causal-models': structural_causal_models,
  'do-calculus': do_calculus,
  counterfactuals: counterfactuals,
  'causal-discovery': causal_discovery,
  'nash-equilibria': nash_equilibria,
  'minimax-theorem': minimax_theorem,
  'multi-agent-systems': multi_agent_systems,
  'adversarial-game-theory': adversarial_game_theory,
  manifolds: manifolds,
  'riemannian-geometry': riemannian_geometry,
  geodesics: geodesics,
  'optimization-on-manifolds': optimization_on_manifolds,
  'linear-models': linear_models,
  'neural-networks': neural_networks,
  'probabilistic-models': probabilistic_models,
  'rnn-and-lstm': rnn_and_lstm,
  'transformer-architecture': transformer_architecture,
  'reinforcement-learning': reinforcement_learning,
  'generative-models': generative_models,
  'convolutional-networks': convolutional_networks,
  'normed-spaces': normed_spaces,
  'hilbert-spaces': hilbert_spaces,
  'kernel-methods': kernel_methods,
  'random-graphs': random_graphs,
}
const props = defineProps<{ lesson: keyof typeof experiments; title: string }>()
const frames = computed(() => experiments[props.lesson])
const p = reactive(
  usePlayer(() => frames.value.length, { start: 'last', interval: 1600 }),
)
const step = computed(() => frames.value[p.frame])

type SignalPlot = {
  values: number[]
  low: number
  high: number
  left: string
  right: string
  bars?: boolean
}
const plot = computed<SignalPlot | undefined>(() =>
  'plot' in step.value ? step.value.plot : undefined,
)
const trace = computed(() => {
  const data = plot.value
  if (!data) return
  const { values, low, high, bars } = data
  const dx = 480 / (bars ? values.length : Math.max(1, values.length - 1))
  const y = (v: number) => 106 - ((v - low) * 100) / (high - low)
  const points = values.map((v, i) => ({
    x: 10 + dx * (bars ? i + 0.5 : i),
    y: y(v),
  }))
  return {
    zero: y(0),
    points,
    width: dx * 0.66,
    line: bars ? '' : points.map((pt) => pt.x + ',' + pt.y).join(' '),
  }
})
</script>

<template>
  <figure class="anim-card math-experiment">
    <strong>{{ title }}</strong>
    <div v-if="plot && trace" class="signal">
      <svg viewBox="0 0 500 112" role="img" :aria-label="step.caption">
        <line
          x1="10"
          x2="490"
          :y1="trace.zero"
          :y2="trace.zero"
          stroke="var(--vp-c-text-2)"
        />
        <template v-if="plot.bars">
          <line
            v-for="(pt, i) in trace.points"
            :key="i"
            :x1="pt.x"
            :x2="pt.x"
            :y1="trace.zero"
            :y2="pt.y"
            stroke="currentColor"
            :stroke-width="trace.width"
          />
        </template>
        <polyline
          v-else
          :points="trace.line"
          fill="none"
          stroke="currentColor"
          stroke-width="2.5"
        />
      </svg>
      <div>
        <span>{{ plot.left }}</span
        ><span>{{ plot.right }}</span>
      </div>
    </div>
    <div class="grid" :class="{ mask: lesson === 'sets-and-logic' }">
      <div
        v-for="[name, value] in step.cells"
        :key="name"
        :class="{ blocked: value === '屏蔽' }"
      >
        <small>{{ name }}</small>
        <b>{{ value }}</b>
      </div>
    </div>
    <div class="anim-caption">{{ step.caption }}</div>
    <PlayerControls :p="p" />
    <MathFrameTutor
      :lesson="lesson"
      :title="title"
      :context="
        step.cells.map(([k, v]) => k + '=' + v).join('，') + '。' + step.caption
      "
      @open="p.stop()"
    />

    <figcaption>
      <slot />
      <a
        :href="withBase('/math-for-llms/figures/' + lesson + '.svg')"
        target="_blank"
        rel="noopener"
        >打开静态图</a
      >
    </figcaption>
  </figure>
</template>

<style scoped>
.signal {
  margin-top: 0.75rem;
  color: var(--vp-c-brand-1);
}
.signal svg {
  display: block;
  width: 100%;
}
.signal div {
  display: flex;
  justify-content: space-between;
  color: var(--vp-c-text-2);
  font-size: 0.8rem;
}
.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.45rem;
  margin: 1rem 0;
}
.grid.mask {
  grid-template-columns: repeat(6, minmax(0, 1fr));
}
.grid > div {
  text-align: center;
  padding: 0.4rem 0.1rem;
  background: var(--vp-c-brand-soft);
  border-radius: 6px;
}
.grid small {
  display: block;
  color: var(--vp-c-text-2);
}
.grid b {
  font-size: 0.94rem;
  font-variant-numeric: tabular-nums;
  color: var(--vp-c-brand-1);
}
.grid .blocked {
  background: var(--vp-c-bg-soft);
}
.grid .blocked b {
  color: var(--vp-c-text-2);
  font-weight: 400;
}
@media (max-width: 540px) {
  .grid.mask {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
</style>
