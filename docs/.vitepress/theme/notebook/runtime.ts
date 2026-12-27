// 仅开放已在站内 Pyodide 验证过的纯 Python 实验。
export function canRunInBrowser(course: string, slug: string) {
  return course === 'math-for-llms' || (course === 'tinyzero' && ['setup', 'board', 'players', 'rollout', 'mcts'].includes(slug))
}
