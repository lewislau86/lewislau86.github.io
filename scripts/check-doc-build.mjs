// Catch missing hydration chunks and other local script/style dependencies.
// A successful SSG build alone does not guarantee that the browser can load them.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../docs/.vitepress/dist')
const origin = 'https://build.invalid'
const checked = new Set()
const errors = []
let pages = 0

function checkAsset(value, page) {
  const url = new URL(value, `${origin}/${relative(root, page)}`)
  if (url.origin !== origin || checked.has(url.pathname)) return
  checked.add(url.pathname)
  const target = join(root, decodeURIComponent(url.pathname))
  try {
    if (statSync(target).isFile()) return
  } catch (error) {
    if (!['ENOENT', 'ENOTDIR'].includes(error.code)) throw error
  }
  errors.push(`${relative(root, page)}: missing ${url.pathname}`)
}

function walk(directory) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const file = join(directory, entry.name)
    if (entry.isDirectory()) {
      // Only generated reading pages; public assets can include standalone apps.
      if (!['assets', 'pyodide'].includes(entry.name)) walk(file)
    } else if (entry.name.endsWith('.html')) {
      const html = readFileSync(file, 'utf8')
      if (!html.includes('window.__VP_HASH_MAP__')) continue
      pages++
      for (const [tag] of html.matchAll(/<(?:script|link)\b[^>]*>/gi)) {
        if (tag.startsWith('<link') && !/\brel="[^"]*(?:modulepreload|stylesheet)[^"]*"/.test(tag)) continue
        const value = tag.match(/\b(?:src|href)="([^"]+)"/)?.[1]
        if (value) checkAsset(value, file)
      }
    }
  }
}

walk(root)
if (!pages) errors.push('No generated VitePress pages found')
if (errors.length) {
  console.error(errors.join('\n'))
  process.exitCode = 1
} else {
  console.log(`Build assets OK: ${pages} pages, ${checked.size} local script/style targets`)
}
