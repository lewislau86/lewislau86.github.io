// Shared by the browser's search worker and the offline retrieval checks.
export interface Passage { section: string; anchor: string; text: string; links: string[] }
export interface Chapter { slug: string; title: string; book: string; hash: string; parts: Passage[] }
export interface Entry extends Omit<Chapter, 'parts'> {
  headings: string; keywords: string; links: string[]; prerequisites: string[]; count: number; cardIds: string[]
}
export interface Source { id: string; book: string; title: string; section: string; url: string; text: string }
export interface Query { question: string; quote: string; path: string; previous?: string; lessons?: string[] }

function normalize(s: string) {
  return s.toLowerCase().normalize('NFKC')
    .replace(/(?:根号|√|\\sqrt)\s*\{?d(?:_?k)?\b/g, ' 维度 平方根 ')
    .replace(/根号|√|\\sqrt/g, ' 平方根 ')
    .replace(/\bkv[ -]?(?:cache|缓存)|kv\s*缓存/g, ' kv 缓存 ')
    .replace(/\brope\b|旋转位置编码/g, ' rope 旋转位置 ')
    .replace(/因果遮罩|causal[ _-]?mask/g, ' 因果掩码 ')
    .replace(/cross[ _-]?entropy/g, ' 交叉熵 ')
    .replace(/\b(?:perplexity|ppl)\b/g, ' 困惑度 ')
    .replace(/\b(?:self[ -]?)?attention\b/g, ' 注意力 ')
    .replace(/\b(?:embedding|embeddings)\b/g, ' 词嵌入 ')
    .replace(/\b(?:q\s*[、,和与]?\s*k|qk)\b/g, ' 注意力 点积 ')
}

export function terms(s: string) {
  const words = normalize(s)
    .replace(/为什么|怎么|是什么|如何|能不能|可以|需要|有没有|区别|帮我|请用|解释|一下|举个|例子|涉及|原文|选文|这段|这里|这个|那个|哪些|什么|和|跟|的|了|而不是|干嘛|关系|时候|一个|问题|请问|还有|能否|一下子|为何|要用|参考|\b(?:the|in|is|and|or|for|of|what|how|why)\b/g, ' ')
    .match(/[a-z][a-z0-9_]+|[\p{Script=Han}]{2,}/gu) ?? []
  const tokens = new Set<string>()
  for (const word of words) {
    if (/^[a-z]/.test(word)) tokens.add(word)
    else for (let i = 1; i < word.length; i++) tokens.add(word.slice(i - 1, i + 1))
  }
  return [...tokens]
}

// First rank titles, section names and frequent words from the entire site.
// Then fetch and score only the best matching chapters, including the current one.
export function candidates(entries: Entry[], query: Query) {
  const slug = query.path.replace(/^\//, '').replace(/\.html$/, '')
  const catalog = entries.map(e => ({ ...e,
    parts: [{ section: e.headings, text: e.keywords, links: e.links, anchor: '' }] }))
  const ids = createSearch(catalog, true)(query)
  const preferred = (query.lessons ?? []).slice(0, 3).map(url => url.split('#')[0])
  if (!ids.length && !preferred.length) return []
  return entries.filter(e => ids.includes(e.hash + ':0') || e.slug === slug || preferred.includes('/' + e.slug + '.html'))
}

export function createSearch(chapters: Chapter[], catalog = false) {
  const docs = chapters.flatMap(c => c.parts.map((p, i) => ({
    book: c.book, id: c.hash + ':' + i, slug: c.slug, anchor: p.anchor, links: p.links,
    title: normalize(c.title + ' ' + c.book), heading: normalize(p.section), text: normalize(p.text),
  })))
  const linked = new Map<string, Set<string>>()
  for (const doc of docs) {
    if (!linked.has(doc.slug)) linked.set(doc.slug, new Set())
    for (const link of doc.links) {
      linked.get(doc.slug)!.add(link)
      linked.get(doc.slug)!.add(link.split('#')[0])
    }
  }
  return ({ question, quote, path, previous = '' }: Query) => {
    const slug = path.replace(/^\//, '').replace(/\.html$/, '')
    const related = linked.get(slug)
    const query = terms(question).slice(0, 32)
    const context = terms(quote).slice(0, 16)
    // A short follow-up such as “再举个例子” can reuse the previous question.
    if (/^(再举|继续|请继续|换个例子|展开讲)/.test(question)) query.length = 0
    if (!query.length || /^(再|那么|那它|继续|换个|还有|举个|展开|它|这|请继续)/.test(question)) {
      context.push(...terms(previous).slice(0, 12))
    }
    if (!query.length && !context.length) return []
    const scores = new Float64Array(docs.length)
    const hits = new Uint8Array(docs.length)
    const main = new Set(query.length ? query : context)
    const words = new Set([...main, ...context])
    for (const term of words) {
      const matches: [number, number][] = []
      const latin = /^[a-z]/.test(term) ? new RegExp('\\b' + term + '\\b') : null
      const has = (s: string) => latin ? latin.test(s) : s.includes(term)
      docs.forEach((d, i) => {
        const weight = (has(d.heading) ? 2 : 0) + (has(d.title) ? 1.7 : 0) + (has(d.text) ? 1 : 0)
        if (weight) matches.push([i, weight])
      })
      const idf = Math.log(1 + docs.length / (1 + matches.length))
      for (const [i, weight] of matches) {
        scores[i] += weight * idf * (main.has(term) ? 1 : 0.45)
        if (main.has(term)) hits[i]++
      }
    }

    const ranked = docs.map((d, i) => {
      const url = d.slug + '#' + d.anchor
      const namedBook = d.book.match(/^[A-Za-z][A-Za-z0-9-]{2,}/)?.[0]
      const named = namedBook && question.toLowerCase().includes(namedBook.toLowerCase())
      const boost = named ? 3 : related?.has(url) ? 1.8 : d.slug === slug ? 1.32 : related?.has(d.slug) ? 1.14 : 1
      return { ...d, url, score: scores[i] * boost * hits[i], hits: hits[i] }
    }).filter(d => d.hits >= Math.min(3, Math.ceil(main.size * 0.32)))
      .sort((a, b) => b.score - a.score)
    const result: string[] = []
    const sections = new Set<string>()
    const counts = new Map<string, number>()
    for (const d of ranked) {
      if (result.length >= (catalog ? 9 : 3)) break
      if (!catalog && (d.score < ranked[0].score * 0.3 || d.hits < ranked[0].hits * 0.72)) continue
      if (sections.has(d.url) || (counts.get(d.slug) ?? 0) >= 2) continue
      result.push(d.id)
      sections.add(d.url)
      counts.set(d.slug, (counts.get(d.slug) ?? 0) + 1)
    }
    return result
  }
}

// Course presets have reviewed links. Resolve them against the same verified
// chapters, never fetching a URL from a prompt. Free text keeps normal ranking.
export function lessonSources(chapters: Chapter[], query: Query) {
  const ranked = createSearch(chapters)(query)
  if (!query.lessons?.length) return ranked
  const selected = new Map<string,string>()
  function add(c: Chapter, i: number) {
    const key = c.slug+'#'+c.parts[i].anchor
    if (!selected.has(key)) selected.set(key,c.hash+':'+i)
  }
  for (const url of query.lessons.slice(0,3)) {
    const [path, anchor] = url.split('#')
    const c = chapters.find(ch => '/' + ch.slug + '.html' === path)
    if (!c) continue
    if (anchor) {
      const i = c.parts.findIndex(p => encodeURIComponent(p.anchor) === anchor)
      if (i >= 0) add(c,i)
    } else {
      for (const [i,p] of c.parts.entries()) {
        if (p.text && p.text.length >= 40) add(c,i)
        if (selected.size >= 2) break
      }
      if (!selected.size && c.parts.length) add(c,0)
    }
  }
  for (const id of ranked) {
    const [hash,index] = id.split(':')
    add(chapters.find(c => c.hash === hash)!,Number(index))
  }
  return [...selected.values()].slice(0,3)
}
