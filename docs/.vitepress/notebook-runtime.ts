import { createRequire } from 'node:module'
import { createReadStream } from 'node:fs'
import { copyFile, mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import type { Plugin } from 'vite'

// Keep the Python binary out of Rollup and the docs source tree.
const resolve = createRequire(import.meta.url).resolve
const files = new Map([
  ['pyodide.mjs', 'text/javascript'],
  ['pyodide.asm.mjs', 'text/javascript'],
  ['pyodide.asm.wasm', 'application/wasm'],
  ['pyodide-lock.json', 'application/json'],
  ['python_stdlib.zip', 'application/zip'],
])
const source = (file: string) => resolve('pyodide/' + file)

export const servePython: Plugin = {
  name: 'notebook-python',
  apply: 'serve',
  configureServer(server) {
    server.middlewares.use('/pyodide', (req, res, next) => {
      const name = req.url?.slice(1).split('?')[0] || ''
      const mime = files.get(name)
      if (!mime) return next()
      res.setHeader('Content-Type', mime)
      createReadStream(source(name)).on('error', next).pipe(res)
    })
  },
}

export async function copyPython(outDir: string) {
  const dir = join(outDir, 'pyodide')
  await mkdir(dir, { recursive: true })
  for (const file of files.keys()) await copyFile(source(file), join(dir, file))
}
