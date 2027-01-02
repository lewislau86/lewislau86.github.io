import { concepts, type Concept } from './concepts.ts'
import { mathConcepts } from './mathConcepts.ts'
const source = (title: string, chapter: string, anchor: string) => ({
  title,
  url: '/nautilus-trader/' + chapter + '.html#' + encodeURIComponent(anchor),
})
export const replayConcepts: Concept[] = [
  {
    id: 'nt-time',
    name: '回放时序',
    summary: '同一条成交有发生时间和初始化时间。确定策略最早能读到它的时刻。',
    skills: ['按 ts_init 合并数据流', '处理两条流同一时间到达的情况'],
    prerequisites: [],
    difficulty: 1,
    lessons: [
      source('第 24 章 · 数据流归并', 'backtest-engine', 'streams'),
      source('第 2 章 · 两种时间戳', 'value-types', 'time'),
    ],
  },
  {
    id: 'nt-book',
    name: '买卖盘口',
    summary: '从卖一和买一读出价差，维护一份按价位聚合的订单簿。',
    skills: ['从两档报价求价差', '区分数量更新与删除价位'],
    prerequisites: [],
    difficulty: 1,
    lessons: [
      source('第 4 章 · 两档订单簿', 'market-data', 'walkthrough'),
      source('第 4 章 · 增量动作', 'market-data', 'deltas'),
    ],
  },
  {
    id: 'nt-feed',
    name: '行情分发',
    summary: '追踪两个策略共用一条上游行情时，订阅和回调各发生几次。',
    skills: ['区分上游订阅与下游回调', '确定缓存更新的时机'],
    prerequisites: ['nt-time'],
    difficulty: 1,
    lessons: [
      source('第 18 章 · 按持有者计数', 'data-engine', '_2-3-按持有者计数'),
      source(
        '第 10 章 · 报价回调',
        'callbacks',
        '_3-一条报价怎样走到-on-quote',
      ),
    ],
  },
  {
    id: 'nt-bars',
    name: 'K 线聚合',
    summary: '用固定笔数的成交序列生成 K 线，区分已关闭的 K 线和未完成的尾部。',
    skills: ['计算完整 K 线根数', '判断指标何时预热完成'],
    prerequisites: ['nt-feed'],
    difficulty: 2,
    lessons: [
      source('第 11 章 · K 线构造', 'bar-aggregation', 'bar-builder'),
      source('第 12 章 · 指标预热', 'indicators', 'warmup'),
    ],
  },
  {
    id: 'nt-risk',
    name: '余额风控',
    summary: '模拟买单连续到达、账户还没反映冻结时的余额检查。',
    skills: ['扣除尚未入账的预留', '识别会被拒绝的下一张订单'],
    prerequisites: ['nt-book'],
    difficulty: 2,
    lessons: [
      source('第 19 章 · 风控预留', 'risk-engine', 'reservations'),
      source('第 7 章 · 余额约束', 'accounts', 'balance'),
    ],
  },
  {
    id: 'nt-match',
    name: '限价撮合',
    summary:
      '一张买单进入两档卖盘，按价格从低到高吃单，遇到超出限价的报价就停。',
    skills: ['算出每档可成交量', '区分成交均价和限价'],
    prerequisites: ['nt-book', 'nt-risk', 'nt-bars'],
    difficulty: 2,
    lessons: [
      source('第 26 章 · 多档撮合', 'simulated-exchange', '_5-2-l2、l3-订单簿'),
      source('第 5 章 · 订单指令', 'orders', 'instructions'),
    ],
  },
  {
    id: 'nt-fill',
    name: '成交去重',
    summary:
      '按订单核对成交编号、方向、价格和数量，区分重复回报、价格更正和新成交。',
    skills: ['从回报重建成交量', '区分剩余量和累计量'],
    prerequisites: ['nt-match'],
    difficulty: 2,
    lessons: [
      source('第 20 章 · 成交校验', 'execution-engine', 'fills'),
      source('第 5 章 · 重复与更正', 'orders', '_3-2-重复成交和价格更正'),
    ],
  },
  {
    id: 'nt-position',
    name: '净仓与盈亏',
    summary: '在线性合约的 NETTING 模式下，跟踪同向加仓、反向减仓和反手。',
    skills: ['计算持仓成本和已实现盈亏', '将反手拆成平仓和新开仓'],
    prerequisites: ['nt-fill'],
    difficulty: 3,
    lessons: [
      source('第 6 章 · 成交记账', 'positions', 'walkthrough'),
      source('第 20 章 · 反手', 'execution-engine', 'flip'),
    ],
  },
  {
    id: 'nt-cash',
    name: '现金与费用',
    summary: '对照现货成交前后的现金和资产数量，识别手续费扣在哪个币种。',
    skills: ['按成交金额核算手续费', '检查可用额加冻结额是否守恒'],
    prerequisites: ['nt-fill'],
    difficulty: 2,
    lessons: [
      source('第 7 章 · 现金账户', 'accounts', '_3-2-成交'),
      source('第 27 章 · 手续费', 'behavioral-models', 'fee'),
    ],
  },
  {
    id: 'nt-reconcile',
    name: '重连对账',
    summary: '将同一时点的本地记录和完整报告逐项比对，保留证据不足的状态。',
    skills: ['定位漏记的成交', '区别报告缺失和明确空仓'],
    prerequisites: ['nt-position', 'nt-cash'],
    difficulty: 3,
    lessons: [
      source('第 34 章 · 启动对账', 'reconciliation', 'startup'),
      source('第 8 章 · 重建状态', 'events', 'event-sourced'),
    ],
  },
]
export const allConcepts = [...concepts, ...replayConcepts, ...mathConcepts]
export const attentionTrack = {
  concepts,
  title: 'Attention 专题',
  area: '注意力机制',
  book: '大模型的数学底座',
  source: '数学底座 × TinyLLM',
  heading: '从点积到手写 Attention',
  intro: '用小矩阵理解注意力，最后独立实现带因果掩码的单头注意力。',
  task: '手写单头注意力',
  quote: '单头注意力与因果掩码',
  lessons: ['/math-for-llms/attention.html', '/tinyllm/self-attention.html'],
  projectKey: 'projectAt' as const,
}
export const replayTrack = {
  concepts: replayConcepts,
  title: '订单回放专题',
  area: 'NautilusTrader 订单回放',
  book: '深入理解 NautilusTrader',
  source: '深入理解 NautilusTrader',
  heading: '从一条报价到成交对账',
  intro:
    '5 手买单先成交 2 手，重连后又收到了同一笔回报。为什么不能再加 2 手？沿着订单逐步核对，最后用 Python 重放整张单。',
  task: '重放成交回报',
  quote: '订单成交去重、剩余量与事件重放',
  lessons: replayConcepts
    .find((c) => c.id === 'nt-fill')!
    .lessons.map((l) => l.url),
  projectKey: 'replayAt' as const,
}
export const mathTrack = {
  concepts: mathConcepts,
  title: '数学推导与验证',
  area: '大模型的数学基础',
  book: '大模型的数学底座',
  source: '大模型的数学底座 · 25 章',
  heading: '从一个数值，走到完整推导',
  intro:
    '先诊断前置知识，再手算、检查条件、用 Python 核对。一次只推进一个判断或一步计算，错在哪里就从哪里补起。',
  task: '完成三项数学验证',
  quote: '点积、梯度和注意力的数值核验',
  lessons: [
    '/math-for-llms/vectors.html',
    '/math-for-llms/backpropagation.html',
    '/math-for-llms/attention.html',
  ],
  projectKey: 'mathAt' as const,
}
export type Track =
  typeof attentionTrack | typeof replayTrack | typeof mathTrack
// A site-wide or unrelated page has no default learning track.
export function trackFor(slug: string): Track | undefined {
  if (slug.startsWith('nautilus-trader/')) return replayTrack
  if (slug.startsWith('math-for-llms/')) return mathTrack
  if (slug.startsWith('tinyllm/')) return attentionTrack
}
