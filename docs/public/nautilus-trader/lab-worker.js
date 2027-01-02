// The lab and local skill use identical Python files. User text is an input to
// the numerical strategy compiler. Never interpolate it into the Python driver.
import { loadPyodide } from '../pyodide/pyodide.mjs'

const ready = loadPyodide({ indexURL: new URL('../pyodide/', import.meta.url).href })
let loaded = false
self.onmessage = async ({ data }) => {
  try {
    const py = await ready
    if (!loaded) {
      for (const name of ['quant_lab', 'research', 'lab']) {
        py.FS.writeFile(name + '.py', data.modules[name])
      }
      py.runPython(`
import json, lab
def request(text):
    x = json.loads(text)
    bars = x["bars"]
    lab.check_bars(bars)
    cfg, code = x["settings"], x["code"]
    if x["op"] == "strategy":
        result = lab.evaluate(code, tuple(b["close"] / 100 for b in bars), cfg["fast"], cfg["slow"])
    else:
        result = lab.scan(bars, cfg, code, x["short"], x["long"], x["split"], x["op"] == "validate")
        if "validation" in result and cfg["strategy"] == "python":
            winner = result["rows"][0]
            closes = tuple(b["close"] / 100 for b in bars[result["cut"]:])
            result["testSeries"] = lab.evaluate(code, closes, winner["fast"], winner["slow"])
    return json.dumps(result, allow_nan=False)
`)
      loaded = true
    }
    py.globals.set('payload', data.payload)
    const answer = py.runPython('request(payload)')
    self.postMessage({ value: JSON.parse(answer) })
  } catch (e) {
    const message = String(e).trim().split('\n').slice(-2).join(' ').slice(-320)
    self.postMessage({ error: message || '无法载入 Python，请刷新重试。' })
  } finally {
    if (loaded) (await ready).globals.delete('payload')
  }
}
