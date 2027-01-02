import type { Concept } from './concepts.ts'

export function conceptLevels(concepts: Concept[]): Map<string, number> {
  const byId = new Map(concepts.map((c) => [c.id, c]))
  if (byId.size !== concepts.length) throw Error('Duplicate concept id')
  const levels = new Map<string, number>(),
    visiting = new Set<string>()
  const visit = (id: string): number => {
    if (visiting.has(id)) throw Error(`Concept cycle: ${id}`)
    if (levels.has(id)) return levels.get(id)!
    const concept = byId.get(id)
    if (!concept) throw Error(`Unknown prerequisite: ${id}`)
    visiting.add(id)
    const level = Math.max(-1, ...concept.prerequisites.map(visit)) + 1
    visiting.delete(id)
    levels.set(id, level)
    return level
  }
  concepts.forEach((c) => visit(c.id))
  return levels
}
