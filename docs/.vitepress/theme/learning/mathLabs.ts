import generated from '../../../../scripts/data/math-tutor-labs.json' with { type: 'json' }

export interface MathCase {
  id: string
  label: string
  input: string
  steps: { label: string; value: string }[]
  result: string
  prediction: string
  answer: number
  tolerance: number
  explanation: string
  assumption: string
}
export interface MathLab {
  id: string
  title: string
  parameter: string
  notebook: string
  conceptIds: string[]
  lessons: { title: string; url: string }[]
  cases: MathCase[]
}

// Calculation and display values share a generated Python source.
export const mathLabs: MathLab[] = generated.labs

// Only reviewed relations receive an embedded micro experiment. Other concepts
// keep their own chapter Notebook and do not inherit an unrelated exercise.
export function mathLabsForConcept(id: string): MathLab[] {
  return mathLabs.filter((item) => item.conceptIds.includes(id))
}

export function mathLabForConcept(id: string): MathLab | undefined {
  const candidates = mathLabsForConcept(id)
  // Rank is supporting material for SVD. Start that concept with its own lab.
  return candidates.find((item) => item.id === id.slice(3)) || candidates[0]
}

/** Accept finite decimal notation only. No empty values, expressions or hex. */
export function checkMathAnswer(
  raw: string,
  answer: number,
  tolerance: number,
): boolean {
  const text = raw.trim()
  if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(text)) return false
  const value = Number(text)
  return (
    Number.isFinite(value) &&
    Number.isFinite(answer) &&
    Number.isFinite(tolerance) &&
    tolerance >= 0 &&
    Math.abs(value - answer) <= tolerance
  )
}
