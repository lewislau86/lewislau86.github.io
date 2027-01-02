// Deterministic teaching examples, calculated locally. The same inputs are
// reused for each paired comparison. These are not model benchmarks.
import type { ATTENTION_IDS } from './mastery.ts'
type Id = (typeof ATTENTION_IDS)[number]
export interface Experiment {
  parameter: string
  values: number[]
  predict: string
  notebook: string
}
const math = 'math-for-llms/notebooks/'
const tiny = 'tinyllm/notebooks/'
export const labs: Record<Id, Experiment> = {
  'dot-product': {
    parameter: '第二个分量 t',
    values: [-2, -1, 0, 1, 2],
    notebook: math + 'vectors',
    predict: 'q = [2, −1]，k = [1, t]。t 增大，点积会变大还是变小？',
  },
  'matrix-multiply': {
    parameter: '键的个数 n',
    values: [2, 3, 4, 5],
    notebook: math + 'matrix-operations',
    predict: '两个查询各有 3 个分量，与 n 个键两两打分。QKᵀ 有几行几列？',
  },
  variance: {
    parameter: '求和项数 d',
    values: [4, 16, 64, 256],
    notebook: math + 'random-variables',
    predict: '每一项等概率取 ±1。独立求和后，方差与标准差分别会如何变化？',
  },
  softmax: {
    parameter: '温度 T',
    values: [0.25, 0.5, 1, 2, 4],
    notebook: math + 'attention',
    predict: '分数固定为 [−1, 0, 1, 2]。调高温度后，最大的权重会如何变化？',
  },
  qkv: {
    parameter: '查询投影系数 t',
    values: [-1, 0, 1, 2],
    notebook: tiny + 'self-attention',
    predict: '输入 X = [[1, 2], [2, 1]]。Wq = diag(t, 1)，Wk 为单位阵，Wv 交换两列。只改变 t，哪些矩阵会变？',
  },
  'attention-scaling': {
    parameter: '头维度 d',
    values: [16, 32, 64, 128, 256, 512, 1024],
    notebook: math + 'attention',
    predict: '维度增加时，点积不缩放、除以 √d、除以 d，哪一种最能保持打分的方差？',
  },
  'causal-mask': {
    parameter: '未来位置的值 v₃',
    values: [-20, 0, 20, 100],
    notebook: tiny + 'self-attention',
    predict: '第二个位置的原始打分是 [0, 1, 2]，值是 [2, 4, v₃]。改变未来的值，当前位置的输出应该改变吗？',
  },
  'multi-head': {
    parameter: '头数 h',
    values: [1, 2, 4, 8],
    notebook: tiny + 'self-attention',
    predict: '把一个 8 维向量均分给 h 个头，再按原顺序拼回去。每头的宽度和总宽度会怎么变？',
  },
  'kv-cache': {
    parameter: '解码步数 n',
    values: [4, 8, 16, 32, 64],
    notebook: tiny + 'kv-memory',
    predict:
      '从第 1 步开始，每步新增一个 token。逐步重算整个前缀和缓存历史 K、V，各需要为多少个 token 做投影？',
  },
  'flash-attention': {
    parameter: '每块键的数量 B',
    values: [1, 2, 3, 4, 7],
    notebook: tiny + 'attention-kernels',
    predict: '把一行分数分块，逐块更新最大值、分母和加权和。最后结果会随分块大小变化吗？',
  },
}
export const fmt = (x: number) =>
  !x ? '0' : Math.abs(x) < 0.0001 ? x.toExponential(2) : String(+x.toFixed(4))
const list = (v: number[]) => '[' + v.map(fmt).join(', ') + ']'
const matrix = (m: number[][]) => m.map(list).join('  ')
const sum = (v: number[]) => v.reduce((s, x) => s + x, 0)
const dot = (q: number[], k: number[]) => sum(q.map((x, i) => x * k[i]))
const mean = (v: number[]) => sum(v) / v.length
function variance(v: number[]) {
  const m = mean(v)
  return mean(v.map((x) => (x - m) ** 2))
}
export function softmax(v: number[]) {
  const m = Math.max(...v)
  const e = v.map((x) => Math.exp(x - m))
  const total = sum(e)
  return e.map((x) => x / total)
}
const entropy = (p: number[]) => -sum(p.map((x) => (x ? x * Math.log(x) : 0)))

// Seeded Rademacher products. One row represents one query against eight
// independent keys. Each coordinate product is again an independent sign.
function draw(d: number, n: number) {
  let seed = 87361
  return Array.from({ length: n }, () => {
    let score = 0
    for (let j = 0; j < d; j++) {
      seed ^= seed << 13
      seed ^= seed >>> 17
      seed ^= seed << 5
      score += seed < 0 ? -1 : 1
    }
    return score
  })
}
export function compareScaling(d: number) {
  const dots = draw(d, 4096)
  return [1, Math.sqrt(d), d].map((divisor, i) => {
    const scores = dots.map((x) => x / divisor)
    const weights = Array.from({ length: 512 }, (_, j) => softmax(scores.slice(j * 8, j * 8 + 8)))
    return {
      label: ['不缩放', '除以 √d', '除以 d'][i],
      dots: dots.slice(0, 8),
      scores: scores.slice(0, 8),
      weights: weights[0],
      variance: variance(scores),
      entropy: mean(weights.map(entropy)),
      // Mean diagonal derivative of softmax w.r.t. its input logits.
      gradient: mean(weights.map((row) => mean(row.map((p) => p * (1 - p))))),
    }
  })
}
export function onlineAttention(scores: number[], values: number[], size: number) {
  if (scores.length !== values.length || !scores.length || !Number.isInteger(size) || size < 1)
    throw Error('非法分块')
  let m = -Infinity,
    z = 0,
    y = 0
  const trace: number[][] = []
  for (let i = 0; i < scores.length; i += size) {
    const block = scores.slice(i, i + size)
    const next = Math.max(m, ...block)
    const scale = Math.exp(m - next)
    const e = block.map((x) => Math.exp(x - next))
    z = z * scale + sum(e)
    y = y * scale + dot(e, values.slice(i, i + size))
    m = next
    trace.push([m, z, y])
  }
  return { value: y / z, trace }
}
export interface Observation {
  rows: [string, string][]
  note: string
  challenge: string
  answer: number
  weights?: number[]
  comparison?: ReturnType<typeof compareScaling>
}
export function runLab(id: Id, n: number, mode = 1): Observation {
  if (!labs[id]?.values.includes(n)) throw Error('请选择实验参数')
  switch (id) {
    case 'dot-product': {
      const value = dot([2, -1], [1, n])
      return {
        rows: [
          ['逐项相乘', list([2, -n])],
          ['点积', fmt(value)],
        ],
        note: '点积是对应分量乘积之和。这里 t 的系数是 −1。',
        challenge: '保持 q 不变，把 t 再增加 1，新的点积是多少？',
        answer: value - 1,
      }
    }
    case 'matrix-multiply': {
      const q = [
        [1, 2, 0],
        [0, 1, 1],
      ]
      const k = Array.from({ length: n }, (_, i) => [i, 1, 2])
      const scores = q.map((v) => k.map((w) => dot(v, w)))
      return {
        rows: [
          ['Q', matrix(q)],
          ['K', matrix(k)],
          ['QKᵀ', matrix(scores)],
          ['形状', '2 × ' + n],
        ],
        note: '每个查询与每个键做一次点积。相乘的内部维度 3 被求和消掉。',
        challenge: '再新增一个键后，分数矩阵共有多少个元素？',
        answer: 2 * (n + 1),
      }
    }
    case 'variance': {
      const v = draw(n, 4096)
      return {
        rows: [
          ['前 8 次求和', list(v.slice(0, 8))],
          ['均值', fmt(mean(v))],
          ['经验方差', fmt(variance(v))],
          ['经验标准差', fmt(Math.sqrt(variance(v)))],
        ],
        note: '固定种子做 4096 次采样，经验方差以 4096 为分母。独立、零均值、单位方差的 n 项之和，理论方差为 n。',
        challenge: '若每项都乘 2，求和结果的理论方差是多少？',
        answer: 4 * n,
      }
    }
    case 'softmax': {
      const logits = [-1, 0, 1, 2].map((x) => x / n)
      const weights = softmax(logits)
      return {
        rows: [
          ['分数 ÷ T', list(logits)],
          ['熵（nat）', fmt(entropy(weights))],
        ],
        weights,
        note: '温度越高，分数差越小，分布越均匀。给所有分数加同一个常数不会改变概率。',
        challenge: '给所有原始分数加 100，保持 T 不变。新的最大权重是多少？',
        answer: Math.max(...weights),
      }
    }
    case 'qkv': {
      const x = [
        [1, 2],
        [2, 1],
      ]
      const q = x.map(([a, b]) => [a * n, b])
      const v = x.map(([a, b]) => [b, a])
      return {
        rows: [
          ['Q', matrix(q)],
          ['K', matrix(x)],
          ['V', matrix(v)],
          ['QKᵀ', matrix(q.map((r) => x.map((k) => dot(r, k))))],
        ],
        note: '这里每一行是一个 token。改变 Wq 只直接改变 Q，打分也跟着改变。',
        challenge: '将 t 增加 1 后，第一行 Q 与第二行 K 的点积是多少？',
        answer: 2 * (n + 1) + 2,
      }
    }
    case 'attention-scaling': {
      const comparison = compareScaling(n)
      const row = comparison[mode]
      return {
        rows: [
          ['原始点积', list(row.dots)],
          ['缩放后分数', list(row.scores)],
        ],
        weights: row.weights,
        comparison,
        note: '固定种子模拟独立 ±1 的分量乘积。上方显示首行，表中方差用全部 4096 个分数计算，熵取 512 行均值。梯度是 ∂pᵢ/∂sᵢ = pᵢ(1−pᵢ) 的均值，s 为缩放后分数。它只描述 Softmax 的局部敏感度。',
        challenge: '每项独立、方差为 1。若改为除以 2√d，分数的理论方差是多少？',
        answer: 0.25,
      }
    }
    case 'causal-mask': {
      const v = [2, 4, n]
      const unmasked = softmax([0, 1, 2])
      const weights = softmax([0, 1, -Infinity])
      return {
        rows: [
          ['未掩码权重', list(unmasked)],
          ['未掩码输出', fmt(dot(unmasked, v))],
          ['掩码后输出', fmt(dot(weights, v))],
        ],
        weights,
        note: '在 Softmax 之前把未来位置的分数设成负无穷。下方是掩码后的权重。',
        challenge: '仅将 v₃ 增加 10，掩码后的输出变化量是多少？',
        answer: 0,
      }
    }
    case 'multi-head': {
      const x = [1, 2, 3, 4, 5, 6, 7, 8],
        w = x.length / n
      const heads = Array.from({ length: n }, (_, i) => x.slice(i * w, (i + 1) * w))
      return {
        rows: [
          ['拆头', matrix(heads)],
          ['每头宽度', fmt(w)],
          ['拼接', list(heads.flat())],
        ],
        note: '这里只验证拆分和拼接，省略各头内部的注意力与输出投影。总维度固定时，每头宽度随头数反向变化。',
        challenge: '保持头数不变，总宽度变成 24，每头多少维？',
        answer: 24 / n,
      }
    }
    case 'kv-cache': {
      const steps = Array.from({ length: n }, (_, i) => i + 1)
      return {
        rows: [
          ['全部重算', sum(steps) + ' 个 token'],
          ['复用 K、V', n + ' 个 token'],
          ['最后一步仍需读取', n + ' 组 K、V'],
        ],
        note: '仅统计一层生成 K、V 所处理的 token 数，忽略预填充与缓存读写。计数比例不能直接当作硬件加速比。',
        challenge: '若用缓存再解码一步，累计少为多少个 token 做投影？',
        answer: sum(steps),
      }
    }
    case 'flash-attention': {
      const scores = [3, -1, 0, 5, 2, 8, 1],
        v = [1, 2, 3, 4, 5, 6, 7]
      const full = dot(softmax(scores), v),
        result = onlineAttention(scores, v, n)
      return {
        rows: [
          ['分数', list(scores)],
          ['值', list(v)],
          ['逐块 [最大值, 分母, 加权和]', matrix(result.trace)],
          ['整行 / 分块', fmt(full) + ' / ' + fmt(result.value)],
          ['绝对误差', fmt(Math.abs(result.value - full))],
        ],
        note: '最大值升高时，旧分母和加权和都要乘 exp(旧最大值 − 新最大值)。这里只复现在线归一化，不衡量 GPU 性能。',
        challenge: '若改成 13 个键，按当前块大小至少需要多少块？',
        answer: Math.ceil(13 / n),
      }
    }
  }
}
export function checkNumber(input: string, answer: number) {
  return (
    /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(input.trim()) &&
    Math.abs(Number(input) - answer) < 0.0001
  )
}
