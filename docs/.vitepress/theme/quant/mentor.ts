export type Attempt = {
  lesson: number
  item: number
  correct: boolean
  source: 'course' | 'practice'
  at: number
}
export type Practice = { prompt: string; answer: number; hint: string; topic: string }
const topics = [
  ['窗口均值', '预热边界'],
  ['滑点方向与 bp', '成交手续费'],
  ['指标预热与差值', '信号映射'],
  ['峰值回撤分母', '恢复收益分母'],
  ['滚动训练边界', '留出数据污染'],
  ['组合权重贡献', '净贡献与权益'],
  ['现金与持仓权益', '拒单状态'],
]
export function weaknesses(history: Attempt[], lesson: number) {
  return [0, 1]
    .map((item) => {
      const rows = history.filter((x) => x.lesson === lesson && x.item === item)
      const tail = rows.slice(-3)
      return {
        item,
        topic: topics[lesson]?.[item] ?? '复核',
        wrong: rows.filter((x) => !x.correct).length,
        mastered: tail.length >= 2 && tail.slice(-2).every((x) => x.correct),
        attempts: rows.length,
      }
    })
    .sort((a, b) => Number(a.mastered) - Number(b.mastered) || b.wrong - a.wrong || a.attempts - b.attempts)
}
export function variant(lesson: number, item: number, serial: number): Practice {
  const k = (Math.abs(Math.floor(serial)) % 97) + 1,
    a = 10 + k,
    amount = 10000 + 1000 * k
  const pairs: [string, number, string][][] = [
    [
      [`最近两次收盘 ${a}、${a + 4}，两日均价是多少？`, a + 2, '两项相加除以 2。'],
      [`长窗 ${k + 3} 根，最早第几根收盘有完整均线？`, k + 3, '需要凑齐整个窗口。'],
    ],
    [
      [`开盘 ${100 + k}，买入滑点 10 bp，成交价是多少？`, (100 + k) * 1.001, '买入报价乘以 1 + 10/10000。'],
      [`名义金额 ${amount}，手续费 5 bp，费用是多少？`, amount * 0.0005, '名义金额乘费率，bp 除以 10000。'],
    ],
    [
      [`昨天收盘 ${a + 4}，今天 ${a}，单日动量是多少？`, -4, '今天减昨天；只有一天时不能计算。'],
      [`动量为 ${k}，正值开多规则应返回哪个整数（1/−1/0）？`, 1, '正值开多 1，负值平仓 −1，零与预热保持 0。'],
    ],
    [
      [`峰值 ${amount}，低谷 ${amount * 0.8}，回撤幅度为百分之几？`, 20, '以历史峰值为分母。'],
      [`权益从 ${amount} 跌至 ${amount * 0.8}，回到原值需上涨百分之几？`, 25, '恢复时以低谷为分母。'],
    ],
    [
      [
        `首轮训练 ${200 + k * 10} 根，每轮前推 50 根，第二轮训练末根序号是多少？`,
        250 + k * 10,
        '训练边界只推进一个步长。',
      ],
      [`同一留出段被用来调参 ${k + 1} 次，还算几份独立新验证数据？`, 0, '影响过选择的数据已不独立。'],
    ],
    [
      [`等权两资产分别涨 ${k + 4}%、跌 ${k}%，无费用组合涨百分之几？`, 2, '各自收益乘以 0.5 后相加。'],
      [
        `初始 ${amount}，两项净贡献 +${100 * k} 和 −${50 * k}，期末权益是多少？`,
        amount + 50 * k,
        '净贡献已含费用，不重复扣。',
      ],
    ],
    [
      [
        `期初现金 ${amount}，买 2 单位成交价 ${a}，总手续费 2，收盘 ${a + 3}，权益是多少？`,
        amount + 4,
        '现金减成交金额和手续费，再加持仓市值。',
      ],
      [`持仓 ${k} 单位，卖出 ${k + 1} 被整单拒绝，持仓是多少？`, k, '拒单没有成交，不改变持仓。'],
    ],
  ]
  const [prompt, answer, hint] = pairs[lesson]?.[item] ?? pairs[0][0]
  return { prompt, answer, hint, topic: topics[lesson]?.[item] ?? '复核' }
}
export function parseHistory(raw: unknown): Attempt[] {
  if (!Array.isArray(raw)) return []
  return raw
    .filter(
      (x) =>
        x &&
        Number.isInteger(x.lesson) &&
        x.lesson >= 0 &&
        x.lesson < 7 &&
        [0, 1].includes(x.item) &&
        typeof x.correct === 'boolean' &&
        ['course', 'practice'].includes(x.source) &&
        Number.isFinite(x.at),
    )
    .slice(-500)
    .map((x) => ({ lesson: x.lesson, item: x.item, correct: x.correct, source: x.source, at: x.at }))
}
export type ReviewInput = {
  student: { hypothesis: string; risk: string; plan: string }
  report: Record<string, string | number>
}
export type ArgumentReview = {
  version: 1
  criteria: {
    id: string
    score: number
    max: number
    quote: string
    evidence: { field: string; value: string | number }[]
    reason: string
  }[]
  followup: string
}
export function validateReview(raw: string, input: ReviewInput): ArgumentReview {
  const r = JSON.parse(raw)
  if (
    r.version !== 1 ||
    !Array.isArray(r.criteria) ||
    r.criteria.length !== 3 ||
    typeof r.followup !== 'string' ||
    !r.followup.trim() ||
    r.followup.length > 300 ||
    (r.followup.match(/[?？]/g)?.length ?? 0) !== 1
  )
    throw Error('评阅格式或单个追问不符合协议')
  const spec = [
    ['hypothesis', 5, 'hypothesis'],
    ['evidence', 10, 'risk'],
    ['validation', 5, 'plan'],
  ] as const
  for (const [id, max, source] of spec) {
    const c = r.criteria.filter((x: any) => x.id === id)
    if (c.length !== 1) throw Error('评阅项目缺失或重复')
    const x = c[0]
    if (
      x.max !== max ||
      !Number.isInteger(x.score) ||
      x.score < 0 ||
      x.score > max ||
      typeof x.quote !== 'string' ||
      !x.quote.trim() ||
      !input.student[source].includes(x.quote) ||
      typeof x.reason !== 'string' ||
      !x.reason.trim() ||
      x.reason.length > 1500 ||
      !Array.isArray(x.evidence) ||
      !x.evidence.length ||
      x.evidence.some(
        (e: any) => !e || !Object.hasOwn(input.report, e.field) || input.report[e.field] !== e.value,
      )
    )
      throw Error('原句、报告数据或分值未通过核验')
  }
  return r
}
