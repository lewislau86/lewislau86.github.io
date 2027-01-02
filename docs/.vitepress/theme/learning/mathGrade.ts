import {
  checkedGrade,
  answerLimit,
} from '../../../../workers/reader-ai/grading.mjs'
import { mathQuestions } from './mathQuestions.ts'
export async function gradeMathAnswer(
  mathId: string,
  answer: string,
  token: string,
  signal: AbortSignal,
) {
  const q = mathQuestions.find((q) => q.id === mathId && q.level >= 4)
  if (!q || !answer.trim() || answer.length > answerLimit)
    throw Error('请检查数学题目和作答长度。')
  const response = await fetch(
    'https://lewis-reader-ai.lewislau86.workers.dev/grade',
    {
      method: 'POST',
      signal,
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      redirect: 'error',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mathId, answer: answer.trim(), token }),
    },
  )
  const data = await response.json().catch(() => null)
  if (!response.ok)
    throw Error(data?.error || '数学评阅暂时不可用。可继续对照原文检查。')
  const grade = checkedGrade(data)
  if (!grade || grade.total !== data.total)
    throw Error('数学评阅返回不完整，请重试。')
  return { ...grade, remaining: response.headers.get('X-Questions-Remaining') }
}
