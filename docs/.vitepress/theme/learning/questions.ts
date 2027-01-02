import { replayQuestions } from './replayQuestions.ts'
import { mathQuestions } from './mathQuestions.ts'
import { ATTENTION_IDS } from './mastery.ts'
import { concepts } from './concepts.ts'
export interface Question {
  id: string
  conceptId: string
  level: number
  prompt: string
  options?: string[]
  answer?: number
  numeric?: number
  tolerance?: number
  hint: string
  hints?: string[]
  explanation: string
  prerequisite: string
  rubric?: string[]
  reference?: string
  variant: number
}
const learningHints: Record<string, [string, string]> = {
  'dot-product': [
    '先检查两个向量是否有相同的分量个数。',
    '把对应位置的乘积逐项列出，最后再求和；方向问题可对照单位向量夹角。',
  ],
  'matrix-multiply': [
    '先写出左右矩阵的行数和列数。',
    '检查内部维度；求某个元素时，只取左边对应行和右边对应列。',
  ],
  variance: [
    '先区分均值、方差和标准差，并列出独立性假设。',
    '缩放因子需要平方；求和时想一想是否还存在协方差项。',
  ],
  softmax: [
    '先写每个 logit 的指数，但暂时不要算最终概率。',
    '把所有指数加起来作分母；可先减去相同常数来简化或稳定计算。',
  ],
  qkv: [
    '分别标注谁负责查询、谁负责匹配、谁提供待聚合内容。',
    '先固定权重再观察 V；输出的每个分量都用同一组权重求和。',
  ],
  'attention-scaling': [
    '先确认 dₖ 是每个头的键维度。',
    '从点积各项的方差相加出发，再把方差转换为标准差，最后确定除数。',
  ],
  'causal-mask': [
    '先列出当前位置和每个 key 的位置编号。',
    '只保留不晚于当前位置的 key；再检查屏蔽发生在归一化之前还是之后。',
  ],
  'multi-head': [
    '先标出 batch、头数、序列长度和每头维度四个轴。',
    '模型宽度在各头之间分配；合头时检查各头拼接后的总宽度是否恢复。',
  ],
  'kv-cache': [
    '先列出每个历史位置保存的 K 和 V 的形状。',
    '统计单层单 batch 后，再乘层数和 batch；别把 query 缓存或完整分数矩阵算进去。',
  ],
  'flash-attention': [
    '区分算术量、内存占用和内存读写量三个指标。',
    '完整分数矩阵有两个序列轴；分块组织会改变是否物化矩阵，但不要据此跳过复杂度分析。',
  ],
}
// Each row is reviewed against the site's Attention lessons. Numeric examples are exact small calculations.
const bank: Record<
  string,
  {
    name: string
    prerequisite: string
    items: [string, string[], number, string][]
    lab: string
    transfer: string
    rubric: string[]
  }
> = {
  'dot-product': {
    name: '点积',
    prerequisite: 'matrix-multiply',
    items: [
      [
        '[1,2] 与 [3,4] 的点积是多少？',
        ['7', '11', '21'],
        1,
        '逐元素相乘再求和：1×3+2×4=11。',
      ],
      [
        '两个单位向量的点积为 0，表示什么？',
        ['正交', '方向相同', '长度都为零'],
        0,
        '单位向量的点积等于夹角余弦；0 表示正交。',
      ],
      [
        '把 q 和 k 都乘以 2，q·k 如何变化？',
        ['不变', '变成 2 倍', '变成 4 倍'],
        2,
        '双线性使两个缩放因子相乘。',
      ],
    ],
    lab: '在现有 Notebook 用逐元素乘加和向量 API 两种方法计算点积，再对照结果。',
    transfer: '解释为什么仅比较未归一化点积时，向量长度可能影响相似度排序。',
    rubric: [
      '给出可复算的小向量',
      '区分方向与模长',
      '说明归一化改变了比较口径',
    ],
  },
  'matrix-multiply': {
    name: '矩阵乘法',
    prerequisite: 'dot-product',
    items: [
      [
        'A 为 2×3，B 为 3×4，AB 的形状是？',
        ['2×4', '3×3', '4×2'],
        0,
        '中间维度匹配，保留外侧维度。',
      ],
      [
        'Q 为 T×d，K 为 T×d，QKᵀ 的形状是？',
        ['T×d', 'T×T', 'd×d'],
        1,
        'K 转置后是 d×T。',
      ],
      [
        '矩阵乘法通常满足哪条关系？',
        ['AB=BA', 'AB 的每个元素是 A 的行与 B 的列的点积', 'A 和 B 必须是方阵'],
        1,
        '行列点积定义不要求方阵，也不保证交换律。',
      ],
    ],
    lab: '在 Notebook 为小矩阵手算一个输出元素，再与矩阵 API 对照，记录输入输出形状。',
    transfer:
      '解释 Attention 为什么转置 K，以及省略转置在什么形状下可能静默得到错误语义。',
    rubric: [
      '写出 Q/K 形状',
      '区分 token 与特征轴',
      '说明形状能运行不代表语义正确',
    ],
  },
  variance: {
    name: '方差',
    prerequisite: 'dot-product',
    items: [
      [
        'X 均值为 0、方差为 1，则 2X 的方差为？',
        ['2', '4', '1'],
        1,
        'Var(aX)=a²Var(X)。',
      ],
      [
        '独立且各自方差为 1 的 d 项之和，方差是？',
        ['d', '√d', '1'],
        0,
        '独立项的协方差为零，方差可以相加。',
      ],
      [
        '独立零均值单位方差的 qᵢ、kᵢ，其乘积方差为？',
        ['0', '1', '2'],
        1,
        'E[qᵢ²kᵢ²]=E[qᵢ²]E[kᵢ²]=1，乘积均值为 0。',
      ],
    ],
    lab: '固定随机种子采样独立单位方差向量，测量多个维度的点积方差，并注明样本误差。',
    transfer: '当 Q/K 分量相关时，为什么不能直接断言点积方差等于 d？',
    rubric: ['写明独立和零均值假设', '提到协方差项', '区分理论值与采样估计'],
  },
  softmax: {
    name: 'Softmax',
    prerequisite: 'variance',
    items: [
      [
        'softmax([0,0]) 是？',
        ['[0,0]', '[0.5,0.5]', '[1,1]'],
        1,
        '相同 logits 产生相同权重，权重和为 1。',
      ],
      [
        '为全部 logits 减去最大值会怎样？',
        ['改变概率排序', '使概率和变为 0', '概率不变且更稳定'],
        2,
        '分子分母同时消去相同指数因子。',
      ],
      [
        '将 [0,1] 的 logits 乘以较大的正数，分布通常如何变化？',
        ['更尖锐', '必然均匀', '出现负概率'],
        0,
        '相对差距增大，高 logit 获得更多概率。',
      ],
    ],
    lab: '实现减最大值的稳定 softmax，对照框架结果，并测试 [1000,1001]。',
    transfer:
      '解释全被屏蔽的一行为什么需要单独定义处理，不能盲目使用普通 softmax。',
    rubric: ['说明 -∞ 减 -∞ 的问题', '检查非有限值', '给出明确边界处理策略'],
  },
  qkv: {
    name: 'Q/K/V',
    prerequisite: 'matrix-multiply',
    items: [
      [
        'Attention 中用于最终加权求和的是？',
        ['Q', 'K', 'V'],
        2,
        'Q 和 K 决定权重，V 提供聚合内容。',
      ],
      [
        '自注意力中 Q/K/V 通常来自哪里？',
        ['同一输入的不同投影', '三个互不相关的语料库', 'softmax 的三个输出'],
        0,
        '自注意力使用同一序列，投影参数可不同。',
      ],
      [
        '只改变 V、固定 Q 和 K，注意力权重如何变化？',
        ['必然改变', '不变', '全部变零'],
        1,
        '权重由 QKᵀ 和 mask 决定；输出内容会改变。',
      ],
    ],
    lab: '在现有 Attention Notebook 固定 Q/K、替换 V，核对权重与输出变化。',
    transfer:
      '用检索类比解释交叉注意力的 Q 与 K/V 来源，但指出类比不能替代张量计算。',
    rubric: [
      '区分查询与被检索序列',
      '指出 K/V 的 token 对齐',
      '明确输出仍是加权和',
    ],
  },
  'attention-scaling': {
    name: 'Attention 缩放',
    prerequisite: 'variance',
    items: [
      [
        '标准缩放点积注意力除以什么？',
        ['dₖ', '√dₖ', 'token 数'],
        1,
        '除以键/查询每个头的维度平方根。',
      ],
      [
        '独立零均值单位方差假设下，qᵀk 的标准差是？',
        ['dₖ', '1', '√dₖ'],
        2,
        '方差为 dₖ，因此标准差为 √dₖ。',
      ],
      [
        'dₖ=64，未缩放分数为 16，缩放后是多少？',
        ['2', '4', '8'],
        0,
        '16/√64=2。',
      ],
    ],
    lab: '固定同一组 Q/K，比较缩放前后权重熵；注明初始化和维度条件。',
    transfer:
      '解释为什么除以 √dₖ 是常见初始化假设下的稳定化方法，而不是对所有训练后分布的保证。',
    rubric: ['明确方差假设', '联系 softmax 饱和', '不宣称训练后方差恒为 1'],
  },
  'causal-mask': {
    name: '因果掩码',
    prerequisite: 'softmax',
    items: [
      [
        '自回归位置 t 可以关注哪些位置？',
        ['所有未来位置', '位置 ≤t', '仅位置 >t'],
        1,
        '因果掩码允许当前位置和历史，阻止未来信息。',
      ],
      [
        '屏蔽未来位置的标准操作顺序是？',
        [
          '先 softmax 后直接置零且不归一化',
          '先将未来 logits 设为 -∞ 再 softmax',
          '将未来 logits 设为 0 再 softmax',
        ],
        1,
        'mask 应在 softmax 前作用，保证允许位置的权重和为 1。',
      ],
      [
        '训练时不加因果 mask 可能造成什么？',
        ['偷看未来导致训练指标失真', '自动提高真实生成质量', '只影响运行速度'],
        0,
        'teacher forcing 中未来 token 可泄露预测目标。',
      ],
    ],
    lab: '在 Notebook 打印三位置权重矩阵，检查严格上三角为零且每行和为 1。',
    transfer:
      '解释增量解码中只有一个新 query 时，mask 与缓存长度及位置对齐的关系。',
    rubric: [
      '列出 query/key 位置',
      '不把矩形 mask 当成普通方形 mask',
      '检查缓存历史可见性',
    ],
  },
  'multi-head': {
    name: '多头注意力',
    prerequisite: 'qkv',
    items: [
      ['D=64、8 个头，每头维度是？', ['8', '16', '512'], 0, '均分时 dₕ=D/H。'],
      [
        '[B,T,D]=[2,10,64] 拆为 8 头后的常见形状是？',
        ['[2,10,8,64]', '[2,8,10,8]', '[8,2,64,10]'],
        1,
        '常见布局为 [B,H,T,dₕ]。',
      ],
      [
        '不同头输出通常如何组合？',
        ['只保留第一个头', '对所有头做 softmax', '拼接后经输出投影'],
        2,
        '拼接恢复模型宽度，再由输出投影混合信息。',
      ],
    ],
    lab: '在 Notebook 打印 reshape/transpose 每一步形状，并核对拼接恢复原维度。',
    transfer: '为什么多头不保证每个头都有可解释且互不重复的语言功能？',
    rubric: [
      '区分结构容量与实测功能',
      '避免头功能固定化',
      '提出可检验的注意力或消融证据',
    ],
  },
  'kv-cache': {
    name: 'KV Cache',
    prerequisite: 'causal-mask',
    items: [
      [
        '增量解码通常缓存哪些张量？',
        ['历史 K 和 V', '所有未来 Q', '仅 softmax 权重'],
        0,
        '历史 K/V 可复用，新 query 与历史键交互。',
      ],
      [
        'KV Cache 主要减少什么？',
        ['生成 token 数', '重复计算历史 token 的 K/V 等工作', '词表大小'],
        1,
        '缓存以内存换计算，不减少输出序列长度。',
      ],
      [
        '普通 MHA 的缓存存储量随上下文长度如何增长？',
        ['线性增长', '保持常数', '必然平方增长'],
        0,
        '层数、头数和维度固定时，K/V 元素数随 T 线性增长。',
      ],
    ],
    lab: '用同一模型与输入比较缓存/无缓存逐 token logits，记录误差与缓存形状。',
    transfer:
      '解释共享多用户缓存为什么必须隔离会话，且不能只按 token 位置复用。',
    rubric: [
      '包含会话和模型上下文边界',
      '说明历史前缀必须一致',
      '区分正确性与性能收益',
    ],
  },
  'flash-attention': {
    name: 'FlashAttention',
    prerequisite: 'softmax',
    items: [
      [
        'FlashAttention 主要避免显式保存什么？',
        ['完整 T×T 注意力矩阵', '模型全部参数', '所有输入 token'],
        0,
        '分块与在线 softmax 避免物化完整注意力矩阵。',
      ],
      [
        '普通密集注意力序列长度扩大 8 倍，分数矩阵元素数变成？',
        ['8 倍', '16 倍', '64 倍'],
        2,
        'T² 随长度平方增长。',
      ],
      [
        'FlashAttention 是否将一般密集注意力的算术复杂度改为线性？',
        ['是', '否，主要改善 IO 和中间存储', '只要关闭 mask 就是'],
        1,
        '它是精确注意力的计算组织优化，密集算术仍是二次量级。',
      ],
    ],
    lab: '在现有实验比较参考 Attention 与可用的 SDPA 后端输出，记录设备、精度与实际后端。',
    transfer: '解释小张量或 CPU 上没加速为何不能反驳 GPU IO 优化的设计目标。',
    rubric: [
      '记录实际后端与硬件',
      '控制 dtype/形状/预热',
      '不把 API 名称当作内核执行证据',
    ],
  },
}
const reviewChecks: Record<string, [string, boolean][]> = {
  'dot-product': [
    ['[1,0] 与 [-1,0] 的点积为 -1。', true],
    ['向量长度相同就一定有相同点积。', false],
  ],
  'matrix-multiply': [
    ['3×2 矩阵可以右乘 2×5 矩阵。', true],
    ['Q 为 6×4 时，QKᵀ 的行对应 query token。', true],
  ],
  variance: [
    ['把变量减去常数会改变方差。', false],
    ['不独立的变量求和时，不能忽略协方差项。', true],
  ],
  softmax: [
    ['softmax([2,2,2]) 每项都等于 1/3。', true],
    ['对全部 logits 加 100 会改变 softmax 结果。', false],
  ],
  qkv: [
    ['固定 V 但改变 Q，聚合结果可能变化。', true],
    ['自注意力要求 Q、K、V 的投影参数完全相同。', false],
  ],
  'attention-scaling': [
    ['标准多头注意力使用每头维度，而不是总模型宽度进行缩放。', true],
    ['独立单位方差的 16 项乘积求和，标准差是 16。', false],
  ],
  'causal-mask': [
    ['位置 0 在标准因果注意力中只能关注自己。', true],
    ['未来 logits 设为 0 就必然得到 0 概率。', false],
  ],
  'multi-head': [
    ['模型宽度 48 均分 6 头，每头宽度 8。', true],
    ['头数增加就能保证每个头学到不同的语言学功能。', false],
  ],
  'kv-cache': [
    ['增量解码的新 token 仍需计算自己的 Q/K/V。', true],
    ['不同用户只要当前位置相同，就可以直接共享历史 K/V。', false],
  ],
  'flash-attention': [
    ['分块精确注意力可以避免物化完整分数矩阵。', true],
    ['序列长度翻倍时，密集注意力的算术量总能保持不变。', false],
  ],
}
const calculations: Record<string, [string, number, string][]> = {
  'dot-product': [
    ['计算 [2,3]·[4,1]。', 11, '2×4+3×1=11。'],
    ['计算 [1,-2]·[3,4]。', -5, '1×3-2×4=-5。'],
  ],
  'matrix-multiply': [
    [
      'A=[[1,2],[3,4]]，B=[[2,0],[1,3]]，计算 AB 的第一行第二列。',
      6,
      '[1,2]·[0,3]=6。',
    ],
    [
      'A=[[2,1],[0,3]]，B=[[1,4],[2,1]]，计算 AB 的第一行第二列。',
      9,
      '[2,1]·[4,1]=9。',
    ],
  ],
  variance: [
    ['独立变量 X/Y 的方差分别是 2 和 3，计算 Var(2X+Y)。', 11, '4×2+3=11。'],
    ['独立变量 X/Y 的方差分别是 1 和 2，计算 Var(X+3Y)。', 19, '1+9×2=19。'],
  ],
  softmax: [
    ['softmax([0,ln(3)]) 中第二项概率是多少？', 0.75, '3/(1+3)=0.75。'],
    ['softmax([ln(2),ln(3)]) 中第一项概率是多少？', 0.4, '2/(2+3)=0.4。'],
  ],
  qkv: [
    [
      '固定注意力权重 [0.25,0.75]，标量 V=[2,6]，输出是多少？',
      5,
      '0.25×2+0.75×6=5。',
    ],
    ['固定权重 [0.6,0.4]，标量 V=[3,8]，输出是多少？', 5, '0.6×3+0.4×8=5。'],
  ],
  'attention-scaling': [
    ['dₖ=64，未缩放分数为 16，缩放后是多少？', 2, '16/√64=2。'],
    ['dₖ=16，未缩放分数为 12，缩放后是多少？', 3, '12/√16=3。'],
  ],
  'causal-mask': [
    [
      '位置从 0 开始编号。5 个 token 的序列中，位置 2 允许关注多少个位置（含自己）？',
      3,
      '允许 0、1、2，共 3 个。',
    ],
    [
      '位置从 0 开始编号。6 个 token 的序列中，位置 3 允许关注多少个位置（含自己）？',
      4,
      '允许 0、1、2、3，共 4 个。',
    ],
  ],
  'multi-head': [
    ['模型宽度 D=96，均分为 12 个头，每头维度是多少？', 8, '96/12=8。'],
    ['模型宽度 D=120，均分为 6 个头，每头维度是多少？', 20, '120/6=20。'],
  ],
  'kv-cache': [
    [
      '单层单 batch MHA，T=10、2 头、每头维度 4，K/V 合计缓存多少个标量？',
      160,
      '2(K/V)×10×2×4=160。',
    ],
    [
      '单层单 batch MHA，T=12、3 头、每头维度 2，K/V 合计缓存多少个标量？',
      144,
      '2×12×3×2=144。',
    ],
  ],
  'flash-attention': [
    [
      '密集注意力长度从 1000 增加到 4000，完整分数矩阵元素数变成原来的多少倍？',
      16,
      '(4000/1000)²=16。',
    ],
    [
      '密集注意力长度从 2000 增加到 6000，完整分数矩阵元素数变成原来的多少倍？',
      9,
      '(6000/2000)²=9。',
    ],
  ],
}
const authoredQuestions: Question[] = ATTENTION_IDS.flatMap((id) => {
  const b = bank[id]
  const objective = b.items.flatMap((item, i) =>
    [0, 1].map((variant) => {
      const [prompt, options, answer, explanation] = item
      // Numeric and conceptual reviews use different content from the first attempt.
      if (i === 2) {
        const [numericPrompt, numeric, worked] = calculations[id][variant]
        return {
          id: `${id}-l3-v${variant}`,
          conceptId: id,
          level: 3,
          prompt: numericPrompt,
          numeric,
          tolerance: 1e-4,
          hint: '先写下公式和中间步骤；保留至少四位小数。',
          explanation: worked,
          prerequisite: b.prerequisite,
          variant,
        }
      }
      if (variant && i < 2) {
        const [statement, truth] = reviewChecks[id][i]
        return {
          id: `${id}-l${i + 1}-v1`,
          conceptId: id,
          level: i + 1,
          prompt: `判断：${statement}`,
          options: ['正确', '错误'],
          answer: truth ? 0 : 1,
          hint: '回忆定义，找一个小例子检验这个判断。',
          explanation: `该判断${truth ? '正确' : '错误'}。请对照本知识点定义与公式检查。`,
          prerequisite: b.prerequisite,
          variant,
        }
      }
      return {
        id: `${id}-l${i + 1}-v${variant}`,
        conceptId: id,
        level: i + 1,
        prompt,
        options,
        answer,
        hint: explanation,
        explanation,
        prerequisite: b.prerequisite,
        variant,
      }
    }),
  )
  return [
    ...objective,
    ...[4, 5].map((level) => ({
      id: `${id}-l${level}`,
      conceptId: id,
      level,
      prompt: level === 4 ? b.lab : b.transfer,
      hint: '先列出输入、假设和可以复核的证据，再逐项对照标准。',
      explanation: '本题由你按明确标准自评，不属于自动验证。',
      prerequisite: b.prerequisite,
      rubric:
        level === 4
          ? [
              '提交可重复运行的实验与固定输入',
              '写出预期值或参考实现，并比较实际输出和误差',
              '检查形状或边界条件，注明设备与精度等实验限制',
            ]
          : b.rubric,
      variant: 0,
    })),
  ]
})
const attentionQuestions: Question[] = authoredQuestions.map((question) => {
  const prerequisites =
    concepts.find((concept) => concept.id === question.conceptId)
      ?.prerequisites || []
  const hints = learningHints[question.conceptId]
  return {
    ...question,
    prerequisite: prerequisites[0] || question.conceptId,
    hint: hints[0],
    hints,
  }
})
export const questions = [
  ...attentionQuestions,
  ...replayQuestions,
  ...mathQuestions,
]
export function questionFor(
  conceptId: string,
  level: number,
  variant = 0,
): Question | undefined {
  return questions.find(
    (q) =>
      q.conceptId === conceptId &&
      q.level === level &&
      q.variant === (level <= 3 ? variant % 2 : 0),
  )
}
export function grade(q: Question, response: unknown): boolean | null {
  if (q.options)
    return (
      typeof response === 'number' &&
      Number.isInteger(response) &&
      response === q.answer
    )
  if (q.numeric !== undefined)
    return (
      typeof response === 'number' &&
      Number.isFinite(response) &&
      Math.abs(response - q.numeric) <= (q.tolerance || 1e-6)
    )
  return null
}
