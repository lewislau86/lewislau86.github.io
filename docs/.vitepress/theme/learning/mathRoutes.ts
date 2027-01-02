import type { Concept } from './concepts'

export const mathRoutes = [
  {
    id: 'all',
    name: '按全书补基础',
    description: '按 25 章的知识关系逐步学习。阅读原文可展开每章的完整小节。',
    targets: [] as string[],
  },
  {
    id: 'attention',
    name: '读懂 Attention',
    description: '从点积和信息量走到注意力缩放，先补齐当前路线需要的前置。',
    targets: ['mf-attention'],
  },
  {
    id: 'training',
    name: '理解梯度与训练',
    description: '沿导数、反向传播、损失与优化检查一次参数更新。',
    targets: ['mf-descent', 'mf-losses', 'mf-networks'],
  },
  {
    id: 'precision',
    name: '定位数值问题',
    description: '理解舍入、计算稳定性和实验对照的口径。',
    targets: ['mf-numerics', 'mf-reproducibility'],
  },
  {
    id: 'evaluation',
    name: '读懂评估与因果',
    description: '从条件概率和统计检验，走到校准、泛化与因果边界。',
    targets: ['mf-testing', 'mf-calibration', 'mf-generalization', 'mf-causal'],
  },
]
export function mathRouteConcepts(id: string, concepts: Concept[]) {
  const route = mathRoutes.find((r) => r.id === id)
  if (!route || !route.targets.length) return concepts
  const needed = new Set<string>()
  const include = (key: string) => {
    if (needed.has(key)) return
    needed.add(key)
    concepts.find((c) => c.id === key)?.prerequisites.forEach(include)
  }
  route.targets.forEach(include)
  return concepts.filter((c) => needed.has(c.id))
}
