// Use VitePress's own tokens for both explicit and generated anchors. Parsing,
// unlike rendering the HTML, keeps the original TeX and skips Vue widgets.
import { createHash } from 'node:crypto'
import { globSync, mkdirSync, readFileSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createMarkdownRenderer } from 'vitepress'
import { load } from 'cheerio'
import { bookOf, BOOKS } from '../docs/.vitepress/theme/reader/books.ts'
import { terms } from '../docs/.vitepress/theme/reader/readerSearch.ts'
import { exercises, prerequisites } from './reader-exercises.mjs'

const docs = fileURLToPath(new URL('../docs/', import.meta.url))
const dist = resolve(docs, '.vitepress/dist')
const out = resolve(docs, 'public/reader-rag')
const roots = new Set(BOOKS.map(([prefix]) => prefix.split('/')[1]))
const read = path => readFileSync(path, 'utf8')
const digest = text => createHash('sha256').update(text).digest('hex').slice(0, 24)

function inline(token) {
  return token.children.map(t => {
    if (t.type === 'math_inline') return '$' + t.content + '$'
    if (t.type === 'code_inline') return '`' + t.content + '`'
    if (t.type.endsWith('break')) return ' '
    return t.type === 'text' ? t.content : ''
  }).join('').trim()
}

function extract(md, slug) {
  const relativePath = slug + '.md'
  const path = resolve(docs, relativePath)
  const source = read(path)
  const front = source.match(/^---\r?\n([\s\S]+?)\r?\n---\r?\n/)
  if (front && /^(search:\s*false|status:\s*planned|.*http-equiv:.*refresh)/m.test(front[1])) return
  const content = source.slice(front?.[0].length ?? 0)
  const tokens = md.parse(content, { path, relativePath })
  const onlyLinks = slug.startsWith('understanding-deep-learning/')
  const cards = onlyLinks || slug.startsWith('guide/') ? [] : exercises(content)
  const parts = []
  let title, section, anchor, text = '', links = new Set()
  function flush() {
    if (text.length >= 20 || (anchor?.startsWith('term-') && text)) parts.push({ section, anchor, text, links: [...links] })
    text = ''
    links = new Set()
  }
  let skip = false
  function add(line) {
    if (!line || line.length > 720 || /^(上一[章节]|下一[章节]|打开静态图|下载 |参考答案|全书目录|课程总览|全书总览|前置|实践方式|[本这]章学习目标)/.test(line)) return
    if (text && text.length + line.length + 2 > 480) flush()
    text += (text ? '\n\n' : '') + line
  }
  for (const [i, t] of tokens.entries()) {
    if (t.type === 'heading_open' && /^h[123]$/.test(t.tag)) {
      flush()
      section = inline(tokens[i + 1])
      if (t.tag === 'h1') title = section
      if (t.tag === 'h2') skip = /^(检查理解|自测|参考资料|参考文献|下一[章节]|在真实模型里)/.test(section)
      anchor = skip ? null : t.attrGet('id')
      if (t.tag === 'h1') section = '开篇'
      if (onlyLinks && anchor) parts.push({ section, anchor, links: [], text: '' })
      continue
    }
    if (!anchor || onlyLinks) continue
    const paragraph = t.type === 'inline' && tokens[i-1].type === 'paragraph_open'
    if (!paragraph && t.type !== 'math_block') continue
    const line = paragraph ? inline(t) : '$$' + t.content.trim() + '$$'
    // Never cut a formula or copy a partial paragraph as an original quote.
    add(line)
    for (const item of t.children ?? []) {
      if (item.type !== 'link_open') continue
      const link = new URL(item.attrGet('href'), 'https://site.invalid/' + slug)
      if (link.origin === 'https://site.invalid' && /^\/[a-z0-9_/-]+(\.md|\.html)?$/.test(link.pathname)) {
        links.add(link.pathname.slice(1).replace(/\.(md|html)$/, '') + decodeURIComponent(link.hash))
      }
    }
  }
  flush()
  // These books embed their chapters as HTML. Only read static prose and
  // explicit heading IDs. Never execute or index interactive widgets.
  if (/^<(?:div|section) [^>]*class="(?:moe|strata)-body"/m.test(content)) {
    const $ = load(content)
    $('.strata-quiz').each((_, el) => {
      const choices = $(el).find('ol li').map((_, li) => $(li).text()).get()
      const question = $(el).children('p').first().text()
      const answer = $(el).find('.strata-answer p').text().trim()
      const key = answer.match(/^([A-Z])\./)?.[1]
      if (question && choices.length && choices.some(c => c.startsWith(key + '.'))) {
        cards.push({ question, answer, choices, key })
      }
    })
    $('.header-anchor,figure,details,.strata-card,.strata-quiz,script,style,svg,.katex-html').remove()
    // HTML-only introductions can have paragraphs before the first H2.
    anchor = tokens.find(t => t.type === 'heading_open' && t.tag === 'h1')?.attrGet('id')
    section = '开篇'
    $('.strata-terms dd a').remove()
    $('h2[id],h3[id],p,.strata-terms dt[id]').each((_, el) => {
      if (el.name !== 'p') {
        flush()
        anchor = $(el).attr('id')
        section = $(el).text().trim()
        if (el.name === 'dt') {
          const definition = $(el).next('dd').text().trim()
          if (definition) add(section + ' · ' + definition)
        } else if (/检查理解|参考资料/.test(section)) anchor = null
      } else if (anchor) add($(el).text().trim())
    })
    flush()
  }
  if (!title || !parts.length) return
  // Chapters without exercises can still be reviewed. Keep these prompts
  // separate from the author's questions and label the comparison as prose.
  if (!cards.length && !onlyLinks) {
    const seen = new Set()
    for (const p of parts) {
      if (seen.has(p.anchor) || p.text.length < 60 || /^(开篇|参考|动手实验|本章实验|图$)/.test(p.section)) continue
      seen.add(p.anchor)
      cards.push({ recall: true, anchor: p.anchor, question: '请用自己的话概括「' + p.section + '」，并举一个例子。', answer: p.text })
      if (cards.length === 3) break
    }
  }
  const quiz = cards.map(c => ({ ...c, id: digest(JSON.stringify(c)) }))
  return { slug, title, book: bookOf('/' + slug), parts, quiz, prerequisites: prerequisites(content, slug) }
}

async function generate() {
  // Sidebar order is for navigation only. Prerequisites are extracted
  // separately from the author's explicit links.
  const order = new Map()
  for (const sidebar of globSync('.vitepress/*-sidebar.json', { cwd: docs }).sort()) {
    const visit = item => {
      if (item.link && !order.has(item.link)) order.set(item.link, order.size)
      item.items?.forEach(visit)
    }
    JSON.parse(read(resolve(docs, sidebar))).forEach(visit)
  }
  const rank = path => order.get('/' + path.slice(0, -3)) ?? Infinity
  const md = await createMarkdownRenderer(docs, { math: true })
  const files = new Map()
  const manifest = []
  for (const root of roots) {
    const pages = globSync(root + '/**/*.md', { cwd: docs }).sort().sort((a, b) => rank(a) - rank(b))
    for (const path of pages) {
      if (path.endsWith('/index.md') || path.includes('/notebooks/')) continue
      const chapter = extract(md, path.slice(0, -3))
      if (!chapter) continue
      const json = JSON.stringify(chapter)
      if (Buffer.byteLength(json) > 256 * 1024) throw Error('Split oversized chapter ' + path)
      const hash = digest(json)
      files.set(hash + '.json', json)
      const { slug, title, book, parts, quiz, prerequisites } = chapter
      const counts = new Map()
      for (const p of parts) {
        for (const token of terms(p.text)) counts.set(token, (counts.get(token) ?? 0) + 1)
      }
      const headings = [...new Set(parts.map(p => p.section))].join(' ')
      const keywords = [...counts].sort((a, b) => b[1] - a[1]).slice(0, 120).map(([k]) => k).join(' ')
      const links = [...new Set(parts.flatMap(p => p.links))]
      manifest.push({ slug, title, book, hash, headings, keywords, links, prerequisites, count: quiz.filter(q => !q.recall).length, cardIds: quiz.map(q => q.id) })
    }
  }
  const slugs = new Set(manifest.map(m => m.slug))
  for (const m of manifest) m.prerequisites = m.prerequisites.filter(p => slugs.has(p))
  console.log(new Set(manifest.map(m => m.book)).size, 'books,', manifest.length, 'chapters,',
    manifest.filter(m => m.count).length, 'with', manifest.reduce((n,m) => n + m.count, 0), 'questions')
  mkdirSync(out, { recursive: true })
  files.set('manifest.json', JSON.stringify(manifest))
  files.set('study.json', JSON.stringify(manifest.map(({ slug, book, title, hash, cardIds, prerequisites, count }) =>
    ({ slug, book, title, hash, cardIds, prerequisites, count }))))
  for (const [name, contents] of files) writeFileSync(resolve(out, name), contents)
  for (const name of readdirSync(out)) {
    if (/^[a-f0-9]{24}\.json$/.test(name) && !files.has(name)) unlinkSync(resolve(out, name))
  }
}

function check() {
  const dir = resolve(dist, 'reader-rag')
  let count = 0
  const manifest = JSON.parse(read(resolve(dir, 'manifest.json')))
  const study = JSON.parse(read(resolve(dir, 'study.json')))
  if (manifest.length !== study.length || study.some((e, i) => e.hash !== manifest[i].hash)) throw Error('Stale study index')
  for (const chapter of manifest) {
    const json = read(resolve(dir, chapter.hash + '.json'))
    if (digest(json) !== chapter.hash) throw Error('Stale chapter ' + chapter.slug)
    const html = read(resolve(dist, chapter.slug + '.html'))
    const ids = new Set([...html.matchAll(/<(?:h[123]|dt) [^>]*?\bid="([^"]+)"/g)].map(m => m[1]))
    for (const part of JSON.parse(json).parts) {
      if (!ids.has(part.anchor)) throw Error('Missing heading ' + chapter.slug + '#' + part.anchor)
      count++
    }
  }
  if (!count) throw Error('Empty reader index')
  console.log('Reader citations OK:', count, 'passages')
}

if (process.argv.includes('--check')) check()
else await generate()
