import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { allConcepts as concepts } from '../docs/.vitepress/theme/learning/tracks.ts'
import { mathChapterForSlug } from '../docs/.vitepress/theme/learning/mathConcepts.ts'
import { conceptLevels } from '../docs/.vitepress/theme/learning/graph.ts'

const root = fileURLToPath(new URL('../', import.meta.url))
const read = (path) => JSON.parse(readFileSync(path, 'utf8'))
export function learningEntries(manifest, reviewed = concepts) {
  conceptLevels(reviewed)
  const slugs = new Set(manifest.map((e) => e.slug))
  if (slugs.size !== manifest.length) throw Error('Duplicate chapter slug')
  return manifest.map((entry, i) => {
    const next = manifest.slice(i + 1).find((e) => e.book === entry.book)?.slug
    // Reading recommendations only use explicit prerequisites already encountered
    // in this book. Later extension links stay available in the original RAG.
    const prerequisites = [...new Set(entry.prerequisites ?? [])].filter(
      (slug) =>
        manifest
          .slice(0, i)
          .some((e) => e.slug === slug && e.book === entry.book),
    )
    for (const slug of prerequisites)
      if (!slugs.has(slug)) throw Error(`Missing prerequisite ${slug}`)
    return {
      slug: entry.slug,
      title: entry.title,
      book: entry.book,
      hash: entry.hash,
      cardIds: entry.cardIds,
      prerequisites,
      conceptIds: [
        ...new Set([
          ...reviewed
            .filter((c) =>
              c.lessons.some(
                (l) => l.url.split('#')[0] === `/${entry.slug}.html`,
              ),
            )
            .map((c) => c.id),
          ...(mathChapterForSlug(entry.slug) &&
          reviewed.some((c) => c.id === mathChapterForSlug(entry.slug).id)
            ? [mathChapterForSlug(entry.slug).id]
            : []),
        ]),
      ],
      ...(next ? { next } : {}),
      count: entry.count ?? 0,
    }
  })
}
export function validateConceptLinks(manifest, chapter, reviewed = concepts) {
  const bySlug = new Map(manifest.map((e) => [e.slug, e]))
  for (const concept of reviewed)
    for (const lesson of concept.lessons) {
      const [path, fragment] = lesson.url.split('#')
      const slug = path.slice(1).replace(/\.html$/, '')
      const entry = bySlug.get(slug)
      if (!entry || !fragment)
        throw Error(`Missing concept chapter: ${lesson.url}`)
      const anchor = decodeURIComponent(fragment)
      if (!chapter(entry).parts.some((p) => p.anchor === anchor))
        throw Error(`Missing concept anchor: ${lesson.url}`)
    }
}
export function validatePrerequisiteCycles(entries) {
  const bySlug = new Map(entries.map((e) => [e.slug, e])),
    done = new Set(),
    pending = new Set()
  const visit = (slug) => {
    if (pending.has(slug)) throw Error(`Chapter prerequisite cycle: ${slug}`)
    if (done.has(slug)) return
    pending.add(slug)
    for (const p of bySlug.get(slug)?.prerequisites ?? []) visit(p)
    pending.delete(slug)
    done.add(slug)
  }
  entries.forEach((e) => visit(e.slug))
}
export function buildLearningData(dir) {
  const manifest = read(resolve(dir, 'manifest.json'))
  validateConceptLinks(manifest, (e) => read(resolve(dir, e.hash + '.json')))
  const entries = learningEntries(manifest)
  validatePrerequisiteCycles(entries)
  return entries
}
export function checkLearningData(dist) {
  const dir = resolve(dist, 'reader-rag'),
    expected = buildLearningData(dir)
  if (
    JSON.stringify(read(resolve(dir, 'learning.json'))) !==
    JSON.stringify(expected)
  )
    throw Error('Stale learning index')
  for (const entry of expected)
    readFileSync(resolve(dist, entry.slug + '.html'), 'utf8')
  for (const concept of concepts)
    for (const lesson of concept.lessons) {
      const [path, hash] = lesson.url.split('#')
      const html = readFileSync(resolve(dist, path.slice(1)), 'utf8')
      if (!html.includes(`id="${decodeURIComponent(hash)}"`))
        throw Error(`Missing built anchor: ${lesson.url}`)
    }
  return expected.length
}
if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  if (process.argv.includes('--check'))
    console.log(
      'Learning links OK:',
      checkLearningData(resolve(root, 'docs/.vitepress/dist')),
      'chapters',
    )
  else {
    const dir = resolve(root, 'docs/public/reader-rag'),
      entries = buildLearningData(dir)
    writeFileSync(resolve(dir, 'learning.json'), JSON.stringify(entries))
    console.log(
      'Learning paths:',
      entries.length,
      'chapters;',
      concepts.length,
      'reviewed concepts',
    )
  }
}
