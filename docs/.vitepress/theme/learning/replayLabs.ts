import type { Observation } from './experiments.ts'
interface ReplayLab {
  predict: string
  parameter: string
  values: number[]
  run: (n: number) => Observation
}
export const replayLabs: Record<string, ReplayLab> = {
  'nt-time': {
    predict: '记录 A 先加入，ts_init 为 10 ms。记录 B 在 8 ms 发生，延迟 n ms 后可见。哪一条先回放？',
    parameter: 'B 的延迟（ms）',
    values: [0, 1, 2, 3, 5],
    run(n) {
      const t = 8 + n
      return {
        rows: [
          ['A 的 ts_init', '10 ms'],
          ['B 的 ts_init', t + ' ms'],
          ['回放顺序', t < 10 ? 'B → A' : 'A → B'],
        ],
        note: t === 10 ? '时间相同，先加入的 A 优先。' : '先比较 ts_init，时间较小的先回放。',
        challenge: '若 B 再晚 2 ms 才初始化，两条记录中较晚一条的 ts_init 是多少 ms？',
        answer: Math.max(10, t + 2),
      }
    },
  },
  'nt-book': {
    predict: '买一为 99，卖盘为 100 元 3 手、102 元 4 手。将 100 元这一档更新为 n 手，价差会改变吗？',
    parameter: '100 元档的新数量',
    values: [0, 1, 2, 4, 6],
    run(n) {
      const ask = n ? 100 : 102
      return {
        rows: [
          ['卖一', ask + ' 元 × ' + (n || 4) + ' 手'],
          ['价差', ask - 99 + ' 元'],
          ['卖盘总量', n + 4 + ' 手'],
        ],
        note: n ? '更新数量不会叠加到原有的 3 手上。' : '零量更新移除了第一档，102 成为卖一。',
        challenge: '保持更新后的卖盘，只把买一改成 98 元，价差是多少元？',
        answer: ask - 98,
      }
    },
  },
  'nt-feed': {
    predict: '同一客户端上 4 个策略共享同一报价。退出 n 个后，上游还需要保留订阅吗？',
    parameter: '退出的策略数',
    values: [0, 1, 2, 3, 4],
    run(n) {
      return {
        rows: [
          ['剩余持有者', String(4 - n)],
          ['上游退订次数', n === 4 ? '1' : '0'],
          ['一条新报价触发的策略回调', 4 - n + ' 次'],
        ],
        note: '只统计这四个运行中的策略。最后一名持有者离开才会触发上游退订。',
        challenge: '再增加一个订阅策略，然后来 3 条报价。合计触发几次策略回调？',
        answer: 3 * (5 - n),
      }
    },
  },
  'nt-bars': {
    predict:
      '成交价依次为 100、102、99、103、101、104、100、98。每 n 笔关线，最后一笔会不会留在未完成的 K 线里？',
    parameter: '每根所需笔数',
    values: [2, 3, 4, 5],
    run(n) {
      const prices = [100, 102, 99, 103, 101, 104, 100, 98],
        first = prices.slice(0, n)
      return {
        rows: [
          [
            '首根开 / 高 / 低 / 收',
            [first[0], Math.max(...first), Math.min(...first), first.at(-1)].join(' / '),
          ],
          ['完整 K 线', Math.floor(prices.length / n) + ' 根'],
          ['未关线', (prices.length % n) + ' 笔'],
        ],
        note: '固定笔数聚合只在计数达到阈值时关线。',
        challenge: '再追加 2 笔成交，总共会有几根完整 K 线？',
        answer: Math.floor(10 / n),
      }
    },
  },
  'nt-risk': {
    predict: '可用现金 1000，已通过一张 n 元买单，账户还没反映其冻结。只检查余额，后续 400 元买单能通过吗？',
    parameter: '未入账预留（元）',
    values: [0, 300, 600, 650, 800],
    run(n) {
      const available = 1000 - n
      return {
        rows: [
          ['扣除预留后', available + ' 元'],
          ['400 元买单', available >= 400 ? '通过' : '拒绝'],
          ['检查后可用', (available >= 400 ? available - 400 : available) + ' 元'],
        ],
        note: '忽略手续费。未通过的买单不新增预留。',
        challenge: '从原始 1000 元扣除首笔预留后，若改为每单 100 元，最多再通过几张？',
        answer: Math.floor(available / 100),
      }
    },
  },
  'nt-match': {
    predict: '卖盘仅有 100 元 2 手、102 元 4 手。买入 5 手，限价为 n 元，能全部成交吗？',
    parameter: '买入限价（元）',
    values: [99, 100, 101, 102, 103],
    run(n) {
      const a = n >= 100 ? 2 : 0,
        b = n >= 102 ? 3 : 0
      return {
        rows: [
          ['100 元档', a + ' 手'],
          ['102 元档', b + ' 手'],
          ['成交均价', a + b ? (a * 100 + b * 102) / (a + b) + ' 元' : '没有成交'],
          ['剩余量', 5 - a - b + ' 手'],
        ],
        note: '两档深度可用，忽略排队、额外滑点和手续费。买入限价只限制最高可接受价。',
        challenge: '恢复原卖盘，以相同限价改买 8 手。这一次最多成交几手？',
        answer: n >= 102 ? 6 : a,
      }
    },
  },
  'nt-fill': {
    predict:
      '一张 5 手订单，A 成交 2 手。再收到 n 次与 A 完全相同的回报，之后 B 成交 1 手。累计成交量会随 n 增加吗？',
    parameter: 'A 的重发次数',
    values: [0, 1, 2, 4],
    run(n) {
      const stream = [...Array(n + 1).fill('A'), 'B'],
        sizes: Record<string, number> = { A: 2, B: 1 }
      const sum = (ids: string[]) => ids.reduce((v, id) => v + sizes[id], 0)
      const filled = sum([...new Set<string>(stream)])
      return {
        rows: [
          ['回报顺序', stream.join(' → ')],
          ['直接累加', sum(stream) + ' 手'],
          ['按成交号核对', filled + ' 手'],
          ['剩余量', 5 - filled + ' 手'],
        ],
        note: '本例同号回报所有字段相同。价格更正需要另外处理。',
        challenge: '再收到新成交 C（1 手），这张单还剩下几手？',
        answer: 5 - filled - 1,
      }
    },
  },
  'nt-position': {
    predict: '线性合约原有多仓 3 手，均价 100。按 104 卖出 n 手，何时发生反手？',
    parameter: '卖出数量（手）',
    values: [1, 2, 3, 4, 5],
    run(n) {
      return {
        rows: [
          ['平多', Math.min(3, n) + ' 手'],
          ['开空', Math.max(0, n - 3) + ' 手'],
          ['有符号净仓', 3 - n + ' 手'],
          ['平仓毛利', Math.min(n, 3) * 4 + ' 元'],
        ],
        note: '按 NETTING 模式，乘数 1、不计费用。只有平掉旧仓的部分产生已实现交易盈亏。',
        challenge: '若改为按 106 卖出同样数量，平仓毛利为多少元？',
        answer: Math.min(3, n) * 6,
      }
    },
  },
  'nt-cash': {
    predict: '现金 2000 元，买入现货花费 1000 元。另从现金收 n bp 手续费，成交后还剩多少钱？',
    parameter: '费率（bp）',
    values: [0, 5, 10, 20, 50],
    run(n) {
      const fee = (1000 * n) / 10000
      return {
        rows: [
          ['成交额', '1000 元'],
          ['手续费', fee + ' 元'],
          ['剩余现金', 1000 - fee + ' 元'],
        ],
        note: '1 bp 为万分之一。这里按成交额计费，手续费以计价币支付。',
        challenge: '如果按相同费率再卖出 1200 元，这次卖出净收到多少元？',
        answer: 1200 - (1200 * n) / 10000,
      }
    },
  },
  'nt-reconcile': {
    predict: '本地只记录了 A 买入 2 手。完整报告包含 A 和另 n 笔各买 1 手的不同成交。报告与本地差多少？',
    parameter: '漏记成交笔数',
    values: [0, 1, 2, 3, 5],
    run(n) {
      return {
        rows: [
          ['本地净仓', '2 手'],
          ['完整报告', 2 + n + ' 手'],
          ['待核对差额', n + ' 手'],
        ],
        note: '假设同一时刻、同一账户与品种、起始空仓。未收到报告时必须保留未知状态。',
        challenge: '若同一份报告还包含一笔本地漏记的 2 手买入，差额变为多少手？',
        answer: n + 2,
      }
    },
  },
}
