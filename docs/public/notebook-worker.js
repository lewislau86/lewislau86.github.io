// A fresh worker per session. No automatic package downloads or notebook startup code.
import { loadPyodide } from './pyodide/pyodide.mjs'

const ready = loadPyodide({ indexURL: new URL('./pyodide/', import.meta.url).href })
self.onmessage = async ({ data: source }) => {
  const outputs = []
  let remaining = 100000
  function stream(name, text) {
    if (!text || remaining < 0) return
    const value = text.slice(0, remaining) + (text.length > remaining ? '\n… 输出已截断\n' : '')
    remaining -= text.length
    const last = outputs.at(-1)
    if (last?.name === name) last.text += value
    else outputs.push({ output_type: 'stream', name, text: value })
  }
  try {
    const py = await ready
    self.postMessage({ ready: true })
    py.setStdout({ batched: line => stream('stdout', line + '\n') })
    py.setStderr({ batched: line => stream('stderr', line + '\n') })
    const result = await py.runPythonAsync(source)
    try {
      if (result !== undefined) stream('stdout', String(result) + '\n')
    } finally {
      result?.destroy?.()
    }
    py.runPython('import sys as _sys; _sys.stdout.flush(); _sys.stderr.flush()')
  } catch (error) {
    const message = String(error).slice(-6000)
    outputs.push({ output_type: 'error', ename: error.name || 'Error', evalue: message, traceback: message.split('\n') })
  }
  self.postMessage({ outputs })
}
