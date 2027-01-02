// Extract the site's two styles of collapsible answers and Burn's inline Q&A.
// Unknown layouts are left for the original chapter, never guessed as MCQs.
export function exercises(source) {
  const body = source.split(/^## (?:检查理解|自测)(?:\s*\{#[^}]+\})?\s*$/m)[1]?.split(/^## /m)[0]
  if (!body) return []
  const cards = []
  let start = 0
  const clean = s => s.trim().replace(/^\s*(?:\d+[.、]|[-*] )\s*/,'').replace(/\n {3}/g,'\n').trim()
  for (const match of body.matchAll(/<details>\s*<summary>(.*?)<\/summary>([\s\S]*?)<\/details>/g)) {
    const prompt = match[1].trim()
    const before = body.slice(start, match.index).trim()
    const question = clean(/^参考答案/.test(prompt) ? before.split(/\n\s*\n/).at(-1) : prompt.replace(/^\d+\s*·\s*/, ''))
    const answer = match[2].trim().replace(/\n {3}/g, '\n')
    start = match.index + match[0].length
    if (question && answer && question.length <= 900 && answer.length <= 1800
        && !/<<<|<details|<script|<img|^\s*\|/m.test(question + '\n' + answer)) cards.push({ question, answer })
  }
  if (!cards.length) {
    for (const [, q, a] of body.matchAll(/^\d+\. (.+?？)\s*(\*\*.+)$/gm)) {
      cards.push({ question: q, answer: a.trim() })
    }
  }
  return cards
}

export function prerequisites(source, slug) {
  const line = source.split('\n').find(s => /^\*\*前置/.test(s))
  const result = new Set()
  for (const [, href] of (line ?? '').matchAll(/\]\(([^)]+)\)/g)) {
    const link = new URL(href, 'https://site.invalid/' + slug)
    if (link.origin === 'https://site.invalid') result.add(link.pathname.slice(1).replace(/\.(md|html)$/, ''))
  }
  return [...result].filter(s => s !== slug)
}
