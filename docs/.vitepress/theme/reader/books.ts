export const BOOKS: [string, string][] = [
  ['/math-for-llms/', '大模型的数学底座'],
  ['/qwen3guard/', '智能体内容安全审核技术研究'],
  ['/tinyllm/', 'TinyLLM 教程'],
  ['/thinking-and-acting/', '思考与行动之间'],
  ['/learn-agent-rust/', 'Learn Agent by Rust'],
  ['/opencode-source/', 'OpenCode 源码中文详解'],
  ['/representation-learning/', '表征学习'],
  ['/understanding-deep-learning/', '理解深度学习'],
  ['/moe-handbook-zh/', '终极 MoE 训练手册'],
  ['/ontology/', '本体工程'],
  ['/gguf-quant-internals/', 'GGUF 量化内幕'],
  ['/strata-inference/', '从 Strata 学推理系统'],
  ['/deep-rl/', 'Hugging Face 深度强化学习'],
  ['/tinyzero/', 'TinyZero · 五子棋实战'],
  ['/nautilus-trader/', '深入理解 NautilusTrader'],
  ['/mini-redis/', 'mini-redis 源码分析'],
  ['/burn/', 'Burn · 深度学习框架'],
  ['/guide/', '使用指南'],
  ['/post-training/datawhale/', '大语言模型后训练 · Datawhale'],
  ['/post-training/notebooks/', '大语言模型后训练 · Datawhale'],
  ['/post-training/rlhf/', 'RLHF 中文手册'],
  ['/post-training/alignment/', '大模型后训练：对齐、推理与智能体'],
  ['/post-training/', '后训练'],
]

export function bookOf(path: string): string {
  for (const [prefix, name] of BOOKS) if (path.startsWith(prefix)) return name
  return '其他'
}
