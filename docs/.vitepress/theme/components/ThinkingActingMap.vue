<script setup lang="ts">
import { computed } from 'vue'

// active：本章所在专题的序号（从 0 开始）；label：在高亮框里显示的本章说明。
const props = withDefaults(defineProps<{ active?: number; label?: string }>(), {
  active: 0,
  label: '本章：1.1 Transformer',
})

// 每个专题已成文的章节；新章节成文后在这里登记，顺序与 thinking-and-acting-sidebar.json 一致。
const parts = [
  { name: '注意力机制', written: ['1.0 先导数学', '1.1 Transformer', '1.2 FlashAttention', '1.3 FlashAttention 2–4', '1.4 MQA/GQA/MLA', '1.5 RoPE/YaRN', '1.6 汇聚与门控', '1.7 线性注意力', '1.8 稀疏注意力', '1.9 混合架构', '1.10 KV 压缩', '1.11 KV 推理系统', '1.12 归纳头与检索头', '1.13 前沿变体'] },
  { name: '模型架构', written: ['2.0 架构的谱系', '2.1 Block 内部', '2.2 残差流', '2.3 MoE', '2.4 输入输出与目标', '2.5 最新与未来'] },
  { name: '激活函数', written: ['3.0 导读', '3.1 正尾与离群值', '3.2 激活稀疏', '3.3 新形态'] },
  { name: 'Scaling Law 与规模化', written: ['4.0 导读', '4.1 GPT-2', '4.2 Kaplan', '4.3 GPT-3', '4.4 Chinchilla', '4.5 涌现能力', '4.6 推理时与 RL 的规模定律'] },
  { name: '推理模型与推理系统', written: ['5.0 导读', '5.1 测试时计算', '5.2 DeepSeek-R1', '5.3 GRPO 之后', '5.4 RL 教会了什么', '5.5 思考预算与 KV', '5.6 思维链可信吗', '5.7 幻觉与校准', '5.8 推理系统 101', '5.9 权重与激活量化', '5.10 投机解码', '5.11 批处理与调度', '5.12 PD 分离之后'] },
  { name: 'Agent 行动与反馈', written: ['6.1 ReAct', '6.2 Reflexion', '6.3 工具、规划与上下文'] },
  { name: 'Agent 记忆', written: ['7.1 Agent 记忆', '7.2 Claude Code 记忆', '7.3 MindMem', '7.4 Hy-Memory'] },
  { name: '自我改进：模型与 Agent', written: ['8.0 导读', '8.1 自生成数据', '8.2 零数据自博弈', '8.3 天花板', '8.4 改进训练', '8.5 改写程序', '8.6 进化搜索', '8.7 上下文进化', '8.8 Harness', '8.9 AI 做研究', '8.10 测量与阈值'] },
  { name: '评测与开放问题', written: [] as string[] },
]

const ariaLabel = computed(() => `全书专题，本章位于专题${props.active + 1}：${parts[props.active]?.name ?? ''}`)

function status(i: number) {
  if (i === props.active) return props.label
  const n = parts[i].written.length
  return n ? `已成文：${parts[i].written.join('、')}` : '规划中'
}
</script>

<template>
  <figure class="paper-map" :aria-label="ariaLabel">
    <div class="paper-map-title">全书专题 · 本章位置</div>
    <div class="paper-map-path">
      <div v-for="(part, i) in parts" :key="part.name" class="paper-map-step" :class="{ active: i === props.active }">
        <span>{{ i + 1 }}</span><strong>{{ part.name }}</strong>
        <small>{{ status(i) }}</small>
      </div>
    </div>
    <figcaption>从注意力、模型架构、激活函数与规模化出发，经过推理模型与推理系统，走向 Agent 的行动、记忆、自我改进与评测。</figcaption>
  </figure>
</template>

<style scoped>
.paper-map { margin: 1.5rem 0 2rem; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg-soft); }
.paper-map-title { font-weight: 600; margin-bottom: .8rem; }
.paper-map-path { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: .5rem; }
.paper-map-step { display: flex; flex-direction: column; gap: .25rem; padding: .7rem; border: 1px dashed var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg); font-size: .85rem; }
.paper-map-step.active { border: 2px solid var(--vp-c-brand-1); background: var(--vp-c-brand-soft); }
.paper-map-step span, .paper-map-step small, .paper-map figcaption { color: var(--vp-c-text-2); }
.paper-map figcaption { font-size: .8rem; text-align: center; margin-top: .7rem; }
</style>
