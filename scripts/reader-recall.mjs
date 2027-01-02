import { readFileSync, readdirSync } from 'node:fs'

// A prompt pins a distinctive fragment, not a paragraph number or a copy of
// the answer. Reordering a chapter keeps the prompt tied to the right passage.
const dir = new URL('./recall/', import.meta.url)
export const prompts = new Map()
for (const file of readdirSync(dir).filter(name => name.endsWith('.json'))) {
  const book = JSON.parse(readFileSync(new URL(file, dir), 'utf8'))
  for (const [slug, rows] of Object.entries(book)) {
    if (prompts.has(slug) || !slug.startsWith(file.slice(0, -5) + '/')) throw Error('Unexpected recall key ' + slug)
    prompts.set(slug, rows)
  }
}

export function recallCards(slug, parts, rows = prompts.get(slug) ?? []) {
  return rows.map(({ question, match }) => {
    const hits = parts.filter(p => p.text.includes(match))
    const paragraphs = hits.flatMap(p => p.text.split('\n\n').filter(t => t.includes(match)))
    if (!match || hits.length !== 1 || paragraphs.length !== 1 || !hits[0].anchor) {
      throw Error('Check recall source for ' + slug + ' · ' + question)
    }
    return { recall: true, anchor: hits[0].anchor, question, answer: paragraphs[0] }
  })
}
