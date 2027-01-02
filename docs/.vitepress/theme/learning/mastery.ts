import { replayConcepts } from './tracks.ts'
import { mathConcepts } from './mathConcepts.ts'
export const ATTENTION_IDS = [
  'dot-product',
  'matrix-multiply',
  'variance',
  'softmax',
  'qkv',
  'attention-scaling',
  'causal-mask',
  'multi-head',
  'kv-cache',
  'flash-attention',
] as const
export const CONCEPT_IDS = [
  ...ATTENTION_IDS,
  ...replayConcepts.map((c) => c.id),
  ...mathConcepts.map((c) => c.id),
]
export interface Attempt {
  conceptId: string
  questionId: string
  level: number
  correct: boolean
  hinted: boolean
  selfAssessed?: boolean
  at?: number
}
export interface RecordEntry {
  attempts: Attempt[]
  labAt?: number
}
export interface Progress {
  version: 1
  concepts: Record<string, RecordEntry>
}
export function emptyProgress(): Progress {
  return { version: 1, concepts: {} }
}
const validId = (id: string) => (CONCEPT_IDS as readonly string[]).includes(id)
const validTime = (v: unknown): v is number =>
  typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 8640000000000000
function cleanAttempt(v: any): Attempt | null {
  if (
    !v ||
    !validId(v.conceptId) ||
    typeof v.questionId !== 'string' ||
    !Number.isInteger(v.level) ||
    v.level < 1 ||
    v.level > 5 ||
    !(v.level <= 3
      ? [0, 1].some(
          (i) => v.questionId === v.conceptId + '-l' + v.level + '-v' + i,
        )
      : v.questionId === v.conceptId + '-l' + v.level) ||
    typeof v.correct !== 'boolean' ||
    typeof v.hinted !== 'boolean' ||
    !validTime(v.at)
  )
    return null
  return {
    conceptId: v.conceptId,
    questionId: v.questionId,
    level: v.level,
    correct: v.correct,
    hinted: v.hinted,
    selfAssessed: v.selfAssessed === true,
    at: v.at,
  }
}
export function parseProgress(value: unknown): Progress {
  const p = emptyProgress(),
    v = value as any
  if (!v || v.version !== 1 || !v.concepts || typeof v.concepts !== 'object')
    return p
  for (const id of CONCEPT_IDS) {
    const r = v.concepts[id]
    if (!r || !Array.isArray(r.attempts)) continue
    const attempts = r.attempts
      .slice(-200)
      .map(cleanAttempt)
      .filter((a: Attempt | null): a is Attempt => !!a && a.conceptId === id)
    p.concepts[id] = {
      attempts,
      ...(validTime(r.labAt) ? { labAt: r.labAt } : {}),
    }
  }
  return p
}
export function recordAttempt(
  p: Progress,
  event: Attempt,
  now = Date.now(),
): Progress {
  const result = parseProgress(p),
    a = cleanAttempt({ ...event, at: now })
  if (!a) return result
  const r = (result.concepts[a.conceptId] ||= { attempts: [] })
  r.attempts = [...r.attempts, a].slice(-200)
  return result
}
export function recordLab(p: Progress, id: string, now = Date.now()): Progress {
  const result = parseProgress(p)
  if (validId(id) && validTime(now))
    (result.concepts[id] ||= { attempts: [] }).labAt = now
  return result
}
export function hasLab(p: Progress, id: string): boolean {
  return validTime(p.concepts[id]?.labAt)
}
function independent(p: Progress, id: string) {
  const attempts = p.concepts[id]?.attempts || []
  return attempts.filter(
    (a) =>
      a.correct &&
      !a.hinted &&
      !a.selfAssessed &&
      a.level <= 3 &&
      !attempts.some(
        (prior) =>
          prior.hinted &&
          prior.level === a.level &&
          prior.at! <= a.at! &&
          a.at! - prior.at! < 86400000,
      ),
  )
}
export function levelOf(p: Progress, id: string): number {
  const passed = new Set(independent(p, id).map((a) => a.level))
  let level = 1
  while (level <= 3 && passed.has(level)) level++
  if (level === 4 && hasLab(p, id)) level = 5
  return level
}
export function stateOf(
  p: Progress,
  id: string,
): 'new' | 'learning' | 'weak' | 'mastered' {
  const a = p.concepts[id]?.attempts || []
  if (!a.length && !hasLab(p, id)) return 'new'
  if (a.length && !a[a.length - 1].correct) return 'weak'
  const evidence = independent(p, id).map((v) => v.at!)
  const spaced =
    evidence.length > 0 &&
    Math.max(...evidence) - Math.min(...evidence) >= 86400000
  if (levelOf(p, id) >= 5 && spaced) return 'mastered'
  return 'learning'
}
function localDay(at: number): string {
  const d = new Date(at)
  return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`
}
const DAY = 86400000
export function dueAt(p: Progress, id: string): number | undefined {
  const attempts = p.concepts[id]?.attempts || []
  if (!attempts.length) return undefined
  const last = attempts[attempts.length - 1]
  if (!last.correct) return (last.at || 0) + DAY
  const days = new Set(independent(p, id).map((a) => localDay(a.at!))).size
  return (last.at || 0) + [1, 1, 3, 7, 14, 30][Math.min(days, 5)] * DAY
}
export function isDue(p: Progress, id: string, now = Date.now()): boolean {
  const due = dueAt(p, id)
  return due !== undefined && now >= due
}
export function mergeProgress(a: Progress, b: Progress): Progress {
  const x = parseProgress(a),
    y = parseProgress(b),
    out = emptyProgress()
  for (const id of CONCEPT_IDS) {
    const ar = x.concepts[id],
      br = y.concepts[id]
    if (!ar && !br) continue
    const all = [...(ar?.attempts || []), ...(br?.attempts || [])]
    const unique = [...new Map(all.map((v) => [JSON.stringify(v), v])).values()]
      .sort((u, v) => u.at! - v.at!)
      .slice(-200)
    const labAt = Math.max(ar?.labAt || 0, br?.labAt || 0)
    out.concepts[id] = { attempts: unique, ...(labAt ? { labAt } : {}) }
  }
  return out
}

/** Select an objective review after the first three levels are complete. */
export function practiceStart(
  p: Progress | undefined,
  id: string,
  pretest = false,
): { level: number; variant: number } {
  const attempts = p?.concepts[id]?.attempts || []
  const last = attempts.at(-1)
  const level = pretest
    ? 2
    : last && !last.correct
      ? Math.max(1, Math.min(3, last.level - 1))
      : Math.min(3, p ? levelOf(p, id) : 1)
  return {
    level,
    variant: attempts.filter((a) => a.level === level).length % 2,
  }
}
