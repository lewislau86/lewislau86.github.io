import { concepts as defaults } from './concepts.ts'
import { stateOf, isDue, dueAt, levelOf, hasLab, type Progress } from './mastery.ts'
export const names = { new: '未开始', learning: '学习中', weak: '待巩固', mastered: '已掌握' }
export type Activity = 'lesson' | 'quiz' | 'lab'
export interface Step {
  id: string
  action: Activity
  reason: string
}
export function plan(p: Progress, now = Date.now(), concepts = defaults): Step[] {
  const actions: Step[] = []
  function add(id: string, action: Activity, reason: string) {
    if (!actions.some((s) => s.id === id)) actions.push({ id, action, reason })
  }
  const due = concepts.filter((c) => isDue(p, c.id, now)).sort((a, b) => dueAt(p, a.id)! - dueAt(p, b.id)!)
  for (const c of due) add(c.id, 'quiz', '到期复习')
  for (const c of concepts.filter((c) => stateOf(p, c.id) === 'weak')) {
    const gap = concepts.find(
      (k) => c.prerequisites.includes(k.id) && ['weak', 'new'].includes(stateOf(p, k.id)),
    )
    if (gap) add(gap.id, 'lesson', '补上「' + c.name + '」的前置知识')
    add(c.id, 'quiz', '纠正上次的错误')
  }
  for (const c of concepts) {
    if (stateOf(p, c.id) !== 'learning') continue
    if (levelOf(p, c.id) < 4) add(c.id, 'quiz', '继续分级练习')
    else if (!hasLab(p, c.id)) add(c.id, 'lab', '完成实验挑战')
  }
  for (const c of concepts) if (stateOf(p, c.id) === 'new') add(c.id, 'lesson', '按前置关系学习')
  return actions
}
export function stats(p: Progress, now = Date.now(), concepts = defaults) {
  const count = (f: (id: string) => boolean) => concepts.filter((c) => f(c.id)).length
  return {
    mastered: count((id) => stateOf(p, id) === 'mastered'),
    weak: count((id) => stateOf(p, id) === 'weak'),
    due: count((id) => isDue(p, id, now)),
    labs: count((id) => hasLab(p, id)),
  }
}
