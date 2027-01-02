export interface Concept {
  id: string
  name: string
  summary: string
  skills: string[]
  prerequisites: string[]
  lessons: { title: string; url: string }[]
  difficulty: number
}
export interface LearningEntry {
  slug: string
  title: string
  book: string
  prerequisites: string[]
  conceptIds: string[]
  next?: string
  count: number
}
const lesson = (title: string, slug: string, anchor: string) => ({
  title,
  url: `/${slug}.html#${encodeURIComponent(anchor)}`,
})
const math = (title: string, anchor: string) =>
  lesson(`数学底座 · ${title}`, 'math-for-llms/attention', anchor)
const tiny = (title: string, anchor: string) => lesson(`TinyLLM · ${title}`, 'tinyllm/self-attention', anchor)
// These ten mappings are reviewed against the chapter text, rather than inferred
// from keyword overlap. Other books keep their original reading path.
export const concepts: Concept[] = [
  {
    id: 'dot-product',
    name: '点积',
    summary: '用逐项乘积的和衡量查询与键的匹配程度。',
    skills: ['计算向量点积', '区分长度与方向对分数的影响'],
    prerequisites: [],
    difficulty: 1,
    lessons: [
      lesson('数学底座 · 点积与投影', 'math-for-llms/vectors', '_5-为什么点积能找出投影'),
      tiny('注意力打分', '_1-打分-每个位置去问其他位置'),
    ],
  },
  {
    id: 'matrix-multiply',
    name: '矩阵乘法',
    summary: '把一批查询与所有键的匹配写成 QKᵀ。',
    skills: ['核对乘法形状', '按行理解批量打分'],
    prerequisites: ['dot-product'],
    difficulty: 1,
    lessons: [
      lesson('数学底座 · 批量与转置', 'math-for-llms/matrix-operations', 'batch'),
      math('一次查询', '_1-从一次查询开始'),
    ],
  },
  {
    id: 'variance',
    name: '方差',
    summary: '理解独立乘积累加后，分数尺度怎样随维度增长。',
    skills: ['计算总体方差', '说明方差相加需要的条件'],
    prerequisites: [],
    difficulty: 1,
    lessons: [
      lesson('数学底座 · 方差', 'math-for-llms/descriptive-statistics', 'variance'),
      math('缩放的方差依据', 'scale'),
    ],
  },
  {
    id: 'softmax',
    name: 'Softmax',
    summary: '沿键的位置把分数转换为和为一的非负权重。',
    skills: ['计算归一化权重', '解释温度对权重集中的影响'],
    prerequisites: [],
    difficulty: 1,
    lessons: [
      math('温度与熵', '_4-调整温度-观察熵'),
      lesson(
        'TinyLLM · log-softmax',
        'tinyllm/language-model-loss',
        '_3-交叉熵内部-log-softmax-再取正确答案那一项',
      ),
    ],
  },
  {
    id: 'qkv',
    name: 'Q、K、V 投影',
    summary: '同一输入通过三组投影分别产生查询、键和值。',
    skills: ['跟踪投影的形状', '说明打分与聚合的不同角色'],
    prerequisites: ['matrix-multiply'],
    difficulty: 2,
    lessons: [math('Q、K、V 来源', 'q、k、v-从哪里来'), tiny('三个投影', '_3-真实模型里的-q、k、v-三个投影')],
  },
  {
    id: 'attention-scaling',
    name: '注意力缩放',
    summary: '用键维度的平方根缩放点积分数，控制初始分数尺度。',
    skills: ['推导缩放因子', '说明独立同分布假设的边界'],
    prerequisites: ['dot-product', 'variance', 'softmax'],
    difficulty: 2,
    lessons: [math('为什么除以平方根', 'scale'), tiny('注意力分数', '_1-打分-每个位置去问其他位置')],
  },
  {
    id: 'causal-mask',
    name: '因果掩码',
    summary: '在 softmax 之前屏蔽未来位置，让未来权重为零。',
    skills: ['识别可见位置', '说明先掩码再归一化的原因'],
    prerequisites: ['softmax', 'qkv'],
    difficulty: 2,
    lessons: [
      math('先遮住未来', '_3-遮住未来-再做-softmax'),
      tiny('只看自己和前面', '_2-因果掩码-只许看自己和前面'),
    ],
  },
  {
    id: 'multi-head',
    name: '多头注意力',
    summary: '把投影分为多个头，各自聚合后拼接并输出投影。',
    skills: ['跟踪拆头和合头', '区分头数与每头维度'],
    prerequisites: ['qkv', 'attention-scaling', 'causal-mask'],
    difficulty: 2,
    lessons: [
      math('从一个头到多个头', '_5-从一个头到多个头'),
      tiny('分组注意力', '_4-多头-分成几组-各看各的'),
    ],
  },
  {
    id: 'kv-cache',
    name: 'KV Cache',
    summary: '解码时保存已算出的键和值，复用前缀计算。',
    skills: ['区分 prefill 与 decode', '解释缓存省下什么计算'],
    prerequisites: ['causal-mask', 'multi-head'],
    difficulty: 3,
    lessons: [
      math('解码缓存', '_6-解码器为什么要存-k-和-v'),
      lesson('TinyLLM · 前缀缓存', 'tinyllm/inference-efficiency', 'kv-cache'),
    ],
  },
  {
    id: 'flash-attention',
    name: 'FlashAttention',
    summary: '通过分块与在线 softmax 精确合并结果，避免保存完整分数矩阵。',
    skills: ['说明在线归一化的合并', '区分内存优化与近似注意力'],
    prerequisites: ['softmax', 'multi-head'],
    difficulty: 3,
    lessons: [math('分块与在线 softmax', 'blocks'), tiny('上下文平方代价', '_6-代价-上下文长度的平方')],
  },
]
