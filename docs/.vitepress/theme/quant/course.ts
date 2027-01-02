import type { StudyReport } from './models'
export const lessons = [
  {
    name: '读懂收盘信号',
    chapter: 'indicators.html#warmup',
    goal: '区分预热、观察和信号。',
    example:
      '假设短窗为 2、长窗为 3，收盘价依次为 9、10、14。第三天短均价 12，长均价 11。前两天长窗还没满，第三天收盘后才知道短均线在上方。',
    experiment: '在单策略里把短窗设为 2、长窗设为 3。拖动行情回放日期，找第一个同时出现两条均线的位置。',
    desk: 'lab',
    questions: [
      ['收盘价依次为 10、11、15，最后两天的均价是多少？', '13', '把最近两项相加再除以 2。'],
      ['长窗为 5，最早在第几根日线收盘后得到完整长均线？', '5', '完整窗口需要收齐全部 5 个收盘价。'],
    ],
  },
  {
    name: '核算一笔成交',
    chapter: 'behavioral-models.html#fee',
    goal: '从信号推到成交和现金。',
    example:
      '收盘发出买入信号，下一次开盘报价 50。单边滑点 10 bp 相当于 0.1%，买入价为 50.05。成交量乘成交价得到名义金额，再乘费率并四舍五入到分。',
    experiment: '在单策略里选择跳空与修复。点击成交明细，比较前日收盘、开盘和成交价。',
    desk: 'lab',
    questions: [
      ['次日开盘价 100，买入滑点 20 bp。成交价是多少？', '100.2', '买入滑点加在开盘价上，20 bp 等于 0.2%。'],
      ['成交金额 20,000，单边手续费 5 bp，费用是多少？', '10', '用金额乘 5 再除以 10,000。'],
    ],
  },
  {
    name: '写一条策略',
    chapter: 'python-backtest.html#strategy-lab',
    goal: '用当前可见的价格独立完成两个函数。',
    example:
      '在下方实现单日动量。指标为今天收盘减昨天收盘，只有一天时返回 None。差值为正开多，为负平仓，为零或预热时保持。信号分别是 1、−1、0。无需用到窗口参数。',
    experiment:
      '修改两个 return。可在 Python 编辑器里使用切片、条件和四则运算。检查器会在多条不同价格序列上分别测试指标和动作。',
    desk: 'lab',
    questions: [],
  },
  {
    name: '识别回撤风险',
    chapter: 'reports-and-statistics.html#examples',
    goal: '区分净收益、最大回撤和恢复时间。',
    example:
      '权益从 100 升至 120，跌到 90，最后回升到 108。期末净收益为 8%，但从 120 到 90 的回撤是 25%，尚未收复高点。',
    experiment: '在策略体检中锁定首轮规则，再观察水下曲线。先找到最深的位置，再找是否回到零。',
    desk: 'study',
    questions: [
      ['账户从历史峰值 150 跌至 120。回撤幅度是百分之几？填正数。', '20', '跌幅以峰值为分母，30 除以 150。'],
      ['账户从 100 跌至 80，回到 100 需要上涨百分之几？', '25', '恢复时从低谷起算，20 除以 80。'],
    ],
  },
  {
    name: '验证参数稳定性',
    chapter: 'reports-and-statistics.html#walk-forward',
    goal: '分清用于选择的训练期和用于复核的验证期。',
    example:
      '一段 600 根行情，前 300 根用于第一次选参。后 300 根切成三段，每次只向前推进 100 根。第二轮可以把已经结束的第一轮验证行情用于训练，不能看到第二轮的验证价格。',
    experiment: '在策略体检运行一次滚动验证。选择不同轮次，观察入选参数和相邻格子的差距。完成后返回这里。',
    desk: 'study',
    questions: [
      ['上述第二轮训练的最后一根序号是多少？从 1 开始计数。', '400', '前 300 根再向前推进 100 根。'],
      [
        '反复用同一个留出段调整窗口后，这段还能算几份独立的新验证数据？',
        '0',
        '它已经影响参数选择，需要另一段未看过的数据。',
      ],
    ],
  },
  {
    name: '分配组合资金',
    chapter: 'reports-and-statistics.html#portfolio',
    goal: '验证不同资产如何共同影响组合收益。',
    example:
      '不考虑费用，初始权重各半，资产 A 涨 10%、资产 B 跌 6%。静态组合涨 2%。价格同步变化时，增加资产个数并不保证降低回撤。',
    experiment: '在组合回测里选择两个资产。比较策略与静态基准，检查净贡献合计，再回来作答。',
    desk: 'portfolio',
    questions: [
      [
        '无费用、无调仓，60% 资产涨 10%，40% 资产跌 5%。组合涨百分之几？',
        '4',
        '两项贡献分别为 +6 与 −2 个百分点。',
      ],
      [
        '起始 100,000，两项净贡献为 3,000 和 −1,200。期末权益是多少？',
        '101800',
        '初始资金加总净贡献，贡献已扣费用。',
      ],
    ],
  },
  {
    name: '模拟交易复盘',
    chapter: 'positions.html#paper-review',
    goal: '用实际成交和期末持仓解释一天的净变动。',
    example:
      '从 10,000 现金买入两单位，每单位成交价 100，共付手续费 1。现金为 9,799，若收盘价 104，权益为 10,007。未成交委托仍然不计入持仓。',
    experiment: '进入模拟交易，用历史回放完成至少一次成交，查看跨两日的账户变化。然后回到这里提交复盘。',
    desk: 'paper',
    questions: [
      [
        '期初现金 1,000，买入 2 单位，每单位成交价 90，手续费合计 2，收盘价 95。期末权益是多少？',
        '1008',
        '剩余现金 818，加持仓市值 190。',
      ],
      ['只有 1 单位持仓。模拟卖出 2 单位被整单拒绝后，持仓是多少？', '1', '拒单不改变持仓，不收取成交费。'],
    ],
  },
]
export const starter = `def indicator(close, fast, slow):
    # 先检查是否已经有两根日线
    return None

def signal(close, fast, slow, value):
    # 根据指标决定动作
    return 0`
export function numberMatches(text: string, n: number, tolerance = 1e-7) {
  const raw = text.trim().replace('−', '-')
  return /^[-+]?(?:\d+\.?\d*|\.\d+)$/.test(raw) && Math.abs(Number(raw) - n) <= tolerance
}
export function projectQuestions(r: StudyReport) {
  const high = r.stress.fee.find((x) => x.bp === 20)!
  return [
    {
      q: '全样本最大回撤的幅度（正数，%）',
      n: Math.abs(r.metrics.worst * 100),
      hint: '使用固定参数的历史峰谷跌幅。',
    },
    { q: '跑赢基准的验证轮数', n: r.walk.wins, hint: '数出验证收益严格高于同段基准的轮次。' },
    {
      q: '20 bp 手续费档的超额收益（带正负号，百分点）',
      n: high.excess * 100,
      hint: '使用手续费压力表的策略减基准，滑点保持不变。',
    },
    {
      q: '最后一轮验证段的成交笔数',
      n: r.walk.rounds.at(-1)!.fills,
      hint: '查看最后一轮的验证段，区分单笔成交和完整买卖轮次。',
    },
  ]
}

// Keep all three retrieved passages on the topic of the active exercise.
const related: Record<string, string[]> = {
  'indicators.html#warmup': ['indicators.html#anatomy', 'python-backtest.html#strategy-lab'],
  'behavioral-models.html#fee': ['positions.html#paper-review', 'orders.html#state-machine'],
  'python-backtest.html#strategy-lab': ['indicators.html#warmup', 'indicators.html#custom'],
  'reports-and-statistics.html#examples': [
    'reports-and-statistics.html#returns',
    'reports-and-statistics.html#walk-forward',
  ],
  'reports-and-statistics.html#walk-forward': [
    'reports-and-statistics.html#validation',
    'python-backtest.html#research-report',
  ],
  'reports-and-statistics.html#portfolio': [
    'reports-and-statistics.html#returns',
    'reports-and-statistics.html#examples',
  ],
  'positions.html#paper-review': ['positions.html#walkthrough', 'orders.html#state-machine'],
  'reports-and-statistics.html#validation': [
    'reports-and-statistics.html#walk-forward',
    'python-backtest.html#research-report',
  ],
}
export function lessonLinks(chapter: string) {
  return [chapter, ...(related[chapter] ?? [])].map((link) => '/nautilus-trader/' + link)
}
