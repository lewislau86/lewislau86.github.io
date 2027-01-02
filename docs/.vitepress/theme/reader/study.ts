import {
  parseProgress,
  mergeProgress,
  emptyProgress,
  type Progress,
} from '../learning/mastery.ts'
export interface Card {
  id: string
  question: string
  answer: string
  key?: string
  choices?: string[]
  recall?: boolean
  anchor?: string
}
export interface Review {
  slug: string
  card: string
  due: number
  last: number
  attempts: number
  streak: number
  result: 'retry' | 'hard' | 'good'
}
export interface Study {
  version: 1
  progress?: Progress
  projectAt?: number
  replayAt?: number
  mathAt?: number
  read: Record<string, number>
  reviews: Record<string, Review>
}

export function emptyStudy(): Study {
  return { version: 1, read: {}, reviews: {} }
}

export function parseStudy(json: string): Study {
  const data = JSON.parse(json)
  const validSlug = (slug: string) =>
    /^[a-z0-9_-]+(?:\/[a-z0-9_-]+)+$/.test(slug)
  const time = (v: number) =>
    Number.isSafeInteger(v) && v > 0 && v < 8640000000000000
  if (
    data?.version !== 1 ||
    !data.read ||
    !data.reviews ||
    Array.isArray(data.read) ||
    Array.isArray(data.reviews) ||
    typeof data.read !== 'object' ||
    typeof data.reviews !== 'object'
  )
    throw Error()
  const clean = emptyStudy()
  if (data.progress) clean.progress = parseProgress(data.progress)
  if (time(data.projectAt)) clean.projectAt = data.projectAt
  if (time(data.replayAt)) clean.replayAt = data.replayAt
  if (time(data.mathAt)) clean.mathAt = data.mathAt
  for (const [slug, value] of Object.entries<number>(data.read)) {
    if (!validSlug(slug) || !time(value)) throw Error()
    clean.read[slug] = value
  }
  for (const [id, value] of Object.entries<Review>(data.reviews)) {
    const { slug, card, due, last, attempts, streak, result } = value
    if (
      !validSlug(slug) ||
      !/^[a-f0-9]{24}$/.test(card) ||
      id !== slug + ':' + card ||
      !time(last) ||
      !time(due) ||
      !Number.isSafeInteger(attempts) ||
      attempts < 1 ||
      !Number.isSafeInteger(streak) ||
      streak < 0 ||
      streak > attempts ||
      !['retry', 'hard', 'good'].includes(result)
    )
      throw Error()
    clean.reviews[id] = { slug, card, due, last, attempts, streak, result }
  }
  return clean
}

// Local calendar dates, including across DST. Repeating a question early
// cannot earn additional spaced repetitions.
export function record(
  data: Study,
  slug: string,
  card: string,
  result: Review['result'],
  now = Date.now(),
) {
  const id = slug + ':' + card
  const old = data.reviews[id]
  let streak = 0
  if (result === 'good') {
    streak = old?.streak ?? 0
    if (!streak || !old || now >= old.due) streak++
  }
  const days =
    result === 'retry'
      ? 0
      : result === 'hard'
        ? 1
        : [3, 7, 14, 30][Math.min(streak, 4) - 1]
  const next = new Date(now)
  next.setDate(next.getDate() + days)
  next.setHours(0, 0, 0, 0)
  const due =
    result === 'good' && old?.streak && old.due > now ? old.due : next.getTime()
  data.reviews[id] = {
    slug,
    card,
    result,
    attempts: (old?.attempts ?? 0) + 1,
    streak,
    due,
    last: now,
  }
  return data.reviews[id]
}

export function mergeStudy(a: Study, b: Study): Study {
  const merged: Study = {
    version: 1,
    read: { ...a.read },
    reviews: { ...a.reviews },
  }
  for (const [slug, t] of Object.entries(b.read))
    merged.read[slug] = Math.max(merged.read[slug] ?? 0, t)
  for (const [id, review] of Object.entries(b.reviews)) {
    if ((merged.reviews[id]?.last ?? 0) < review.last)
      merged.reviews[id] = review
  }
  if (a.progress || b.progress)
    merged.progress = mergeProgress(
      a.progress ?? emptyProgress(),
      b.progress ?? emptyProgress(),
    )
  if (a.projectAt || b.projectAt)
    merged.projectAt = Math.max(a.projectAt ?? 0, b.projectAt ?? 0)
  if (a.replayAt || b.replayAt)
    merged.replayAt = Math.max(a.replayAt ?? 0, b.replayAt ?? 0)
  if (a.mathAt || b.mathAt)
    merged.mathAt = Math.max(a.mathAt ?? 0, b.mathAt ?? 0)
  return merged
}
