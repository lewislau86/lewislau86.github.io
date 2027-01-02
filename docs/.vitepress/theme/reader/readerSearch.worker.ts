import { candidates, lessonSources, type Chapter, type Entry, type Query } from './readerSearch'
import { loadChapter, reference } from '../../../../workers/reader-ai/sources.mjs'

let entries: Entry[] | undefined
self.onmessage = async ({ data }: MessageEvent<Query>) => {
  try {
    if (!entries) {
      const res = await fetch('/reader-rag/manifest.json', {
        referrerPolicy: 'no-referrer', credentials: 'omit', redirect: 'error', cache: 'no-cache',
      })
      if (!res.ok) throw Error('index unavailable')
      entries = await res.json() as Entry[]
    }
    const selected = candidates(entries, data)
    const chapters: Chapter[] = await Promise.all(selected.map(async ({ hash }) => ({
      ...await loadChapter(location.origin, hash), hash,
    })))
    const ids = lessonSources(chapters, data)
    const sources = ids.map(id => reference(id, chapters.find(c => c.hash === id.split(':')[0])))
    // Keep reference numbers contiguous for AI. Link-only works never enter prompts.
    sources.sort((a, b) => Number(!!b.text) - Number(!!a.text))
    self.postMessage({ sources })
  } catch {
    entries = undefined
    self.postMessage({ error: '知识库原文暂时无法加载，请检查网络或刷新页面重试。' })
  }
}
