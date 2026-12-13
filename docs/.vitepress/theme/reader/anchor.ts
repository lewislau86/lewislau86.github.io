// 把“页面上的一段选中文字”记成可以重新找回的锚点，并在页面上用 <mark> 标出来。
// 锚点是“原文 + 前后各一小段上下文”：只要这段文字还在页面里，页面其他地方改了也能找回。

// 跳过：公式、按钮、标题旁的 # 链接、Vue 组件渲染的交互图（组件重渲染会和插入的 <mark> 冲突）
const SKIP = [
  'svg', 'mjx-container', '.MathJax', 'script', 'style', 'textarea', 'input', 'button', '.header-anchor',
  '.reader-ignore', '.anim-card', '.paper-map', '.tinyllm-map', '.mr-map', '.agent-map',
  '.representation-map', '.representation-book-home', '.reader-comments',
  // 《终极 MoE 训练手册》的交互图外框和代码窗口工具条
  '.viz-box', '.code-toolbar', '.moe-headline', '.strata-widget',
].join(', ')

export interface Quote {
  text: string
  prefix: string
  suffix: string
}

/** 正文里参与计数的全部文本节点（跳过公式、按钮、标题旁的 # 链接等）。 */
export function textNodes(root: Element): Text[] {
  const out: Text[] = []
  const walker = root.ownerDocument.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      const p = n.parentElement
      if (!p || p.closest(SKIP)) return NodeFilter.FILTER_REJECT
      return NodeFilter.FILTER_ACCEPT
    },
  })
  while (walker.nextNode()) out.push(walker.currentNode as Text)
  return out
}

interface Flat {
  nodes: Text[]
  starts: number[]   // 每个文本节点在拼接全文里的起点
  text: string
}

function flatten(root: Element): Flat {
  const nodes = textNodes(root)
  const starts: number[] = []
  let text = ''
  for (const n of nodes) {
    starts.push(text.length)
    text += n.data
  }
  return { nodes, starts, text }
}

/** 选区（Range）在拼接全文里的起止位置；选区不在正文里时返回 null。 */
function offsetsOf(flat: Flat, range: Range): { start: number; end: number } | null {
  let start: number | null = null
  let end: number | null = null
  for (let i = 0; i < flat.nodes.length; i++) {
    const n = flat.nodes[i]
    if (!range.intersectsNode(n)) continue
    if (start === null) start = flat.starts[i] + (n === range.startContainer ? range.startOffset : 0)
    end = flat.starts[i] + (n === range.endContainer ? range.endOffset : n.data.length)
  }
  if (start === null || end === null || end <= start) return null
  return { start, end }
}

/** 把选区记成锚点。 */
export function describe(root: Element, range: Range, context = 32): (Quote & { start: number; end: number }) | null {
  if (!root.contains(range.commonAncestorContainer)) return null
  const flat = flatten(root)
  const off = offsetsOf(flat, range)
  if (!off) return null
  const text = flat.text.slice(off.start, off.end)
  if (!text.trim()) return null
  return {
    text,
    prefix: flat.text.slice(Math.max(0, off.start - context), off.start),
    suffix: flat.text.slice(off.end, off.end + context),
    ...off,
  }
}

function commonSuffixLen(a: string, b: string): number {
  let n = 0
  while (n < a.length && n < b.length && a[a.length - 1 - n] === b[b.length - 1 - n]) n++
  return n
}

function commonPrefixLen(a: string, b: string): number {
  let n = 0
  while (n < a.length && n < b.length && a[n] === b[n]) n++
  return n
}

/** 在当前页面里找回锚点：原文出现多次时，挑前后文最吻合的那一处。找不到返回 null。 */
export function locate(root: Element, q: Quote): { start: number; end: number } | null {
  const flat = flatten(root)
  let best: { start: number; score: number } | null = null
  for (let i = flat.text.indexOf(q.text); i >= 0; i = flat.text.indexOf(q.text, i + 1)) {
    const before = flat.text.slice(Math.max(0, i - q.prefix.length), i)
    const after = flat.text.slice(i + q.text.length, i + q.text.length + q.suffix.length)
    const score = commonSuffixLen(before, q.prefix) + commonPrefixLen(after, q.suffix)
    if (!best || score > best.score) best = { start: i, score }
  }
  return best ? { start: best.start, end: best.start + q.text.length } : null
}

/** 用 <mark> 包住全文 [start, end) 这一段（可能跨越多个文本节点），返回生成的 mark 元素。 */
export function wrap(root: Element, start: number, end: number, id: string, withNote: boolean): HTMLElement[] {
  const flat = flatten(root)
  const marks: HTMLElement[] = []
  for (let i = 0; i < flat.nodes.length; i++) {
    const s = flat.starts[i]
    const node = flat.nodes[i]
    const e = s + node.data.length
    if (e <= start || s >= end) continue
    let target = node
    const from = Math.max(start, s) - s
    const to = Math.min(end, e) - s
    if (to < target.data.length) target.splitText(to)
    if (from > 0) target = target.splitText(from)
    // 表格、列表的结构标签之间不能插入 <mark>：这些位置只有换行之类的空白，跳过
    if (!target.data.trim() && /^(TABLE|TBODY|THEAD|TFOOT|TR|UL|OL|DL)$/.test(target.parentElement?.tagName ?? '')) continue
    const mark = root.ownerDocument.createElement('mark')
    mark.className = 'reader-hl' + (withNote ? ' has-note' : '')
    mark.dataset.hl = id
    target.parentNode!.insertBefore(mark, target)
    mark.appendChild(target)
    marks.push(mark)
  }
  if (marks[0]) marks[0].id = `hl-${id}`
  return marks
}

/** 去掉某条高亮的 <mark>，把文字放回原处。 */
export function unwrap(root: Element, id: string): void {
  for (const mark of Array.from(root.querySelectorAll(`mark.reader-hl[data-hl="${id}"]`))) {
    const parent = mark.parentNode!
    while (mark.firstChild) parent.insertBefore(mark.firstChild, mark)
    parent.removeChild(mark)
    parent.normalize()
  }
}

export function setNoteFlag(root: Element, id: string, withNote: boolean): void {
  for (const mark of Array.from(root.querySelectorAll(`mark.reader-hl[data-hl="${id}"]`))) {
    mark.classList.toggle('has-note', withNote)
  }
}
