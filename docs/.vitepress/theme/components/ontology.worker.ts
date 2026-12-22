import init, { Store } from 'oxigraph/web.js'
import wasm from 'oxigraph/web_bg.wasm?url'

self.onmessage = async ({ data: { data, format, query } }) => {
  let stage = '加载 Oxigraph'
  try {
    await init({ module_or_path: wasm })
    const db = new Store()
    stage = '解析 ' + format
    db.load(data, { format: format === 'trig' ? 'application/trig' : 'text/turtle' })
    stage = '运行查询'
    const result = db.query(query, { results_format: 'application/sparql-results+json' })
    const { head, results, boolean } = JSON.parse(String(result))
    const columns = head.vars ?? ['ASK']
    const bindings = results?.bindings ?? [{ ASK: { value: String(boolean) } }]
    const rows = bindings.slice(0, 100).map((row: Record<string, any>) =>
      columns.map((name: string) => {
        const term = row[name]
        if (!term) return '—'
        if (term.type === 'uri') return '<' + term.value + '>'
        if (term.type === 'bnode') return '_:' + term.value
        const lang = term['xml:lang']
        const type = term.datatype?.replace('http://www.w3.org/2001/XMLSchema#', 'xsd:')
        return JSON.stringify(term.value) + (lang ? '@' + lang : type && type !== 'xsd:string' ? '^^' + type : '')
      }))
    self.postMessage({ columns, rows, total: bindings.length, size: db.size })
  } catch (e) {
    self.postMessage({ error: stage + '失败。' + String(e) })
  }
}
