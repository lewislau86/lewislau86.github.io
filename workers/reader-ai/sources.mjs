// Same resolver in the browser and the Worker. No user URL, passage or title
// enters the reference list. One content hash pins each chapter version.
export function validIds(ids) {
  return Array.isArray(ids) && ids.length > 0 && ids.length <= 3 &&
    new Set(ids).size === ids.length &&
    ids.every(id => typeof id === 'string' && /^[a-f0-9]{24}:(0|[1-9]\d{0,2})$/.test(id))
}

export async function loadChapter(origin, hash, signal) {
  if (!/^[a-f0-9]{24}$/.test(hash)) throw Error('invalid chapter')
  const response = await fetch(origin + '/reader-rag/' + hash + '.json', {
    redirect: 'error', credentials: 'omit', referrerPolicy: 'no-referrer', signal,
  })
  if (!response.ok || !response.body) throw Error('missing chapter')
  const reader = response.body.getReader()
  const buf = new Uint8Array(256 * 1024)
  let size = 0
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    if (size + value.length > buf.length) {
      await reader.cancel()
      throw Error('oversize chapter')
    }
    buf.set(value, size)
    size += value.length
  }
  const bytes = buf.subarray(0, size)
  const digest = await crypto.subtle.digest('SHA-256', bytes)
  if (Array.from(new Uint8Array(digest, 0, 12), b => b.toString(16).padStart(2, '0')).join('') !== hash) {
    throw Error('chapter changed')
  }
  return JSON.parse(new TextDecoder().decode(bytes))
}

export function reference(id, { slug, title, book, parts }) {
  const part = parts[id.split(':')[1]]
  if (!/^[a-z0-9_-]+(?:\/[a-z0-9_-]+)+$/.test(slug) || !part?.anchor ||
      typeof part.text !== 'string' || part.text.length > 720 || !title || !book || !part.section) {
    throw Error('invalid passage')
  }
  return { id, book, title, section: part.section, text: part.text,
    url: '/' + slug + '.html#' + encodeURIComponent(part.anchor) }
}

export async function loadSources(ids, origin, signal) {
  if (!validIds(ids)) throw Error('invalid references')
  const chapters = new Map()
  return Promise.all(ids.map(async id => {
    const [hash] = id.split(':')
    if (!chapters.has(hash)) chapters.set(hash, loadChapter(origin, hash, signal))
    const source = reference(id, await chapters.get(hash))
    if (!source.text || source.url.startsWith('/understanding-deep-learning/')) throw Error('link only')
    return source
  }))
}
