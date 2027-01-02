// The lab and local skill use identical Python files. User text is an input to
// the numerical strategy compiler. Never interpolate it into the Python driver.
import { loadPyodide } from '../pyodide/pyodide.mjs'

const ready = loadPyodide({ indexURL: new URL('../pyodide/', import.meta.url).href })
let loaded = false
self.onmessage = async ({ data }) => {
  try {
    const py = await ready
    if (!loaded) {
      for (const name of ['quant_lab', 'research', 'lab', 'performance', 'study', 'allocation', 'paper', 'advisor']) {
        py.FS.writeFile(name + '.py', data.modules[name])
      }
      py.FS.mkdirTree('/home/assets')
      for (const [key, source] of Object.entries(data.modules.templates)) {
        py.FS.writeFile('/home/assets/' + key + '.py', source)
      }
      py.runPython(`
import json, lab, study, allocation, paper, advisor
# Resolve bundled templates independently of the virtual working directory.
study.ROOT=allocation.ROOT=lab.Path("/home")
def request(text):
    x = json.loads(text)
    if x["op"] == "advisor":
        evidence=advisor.run(x["job"], x["action"], x.get("code", ""))
        # Preserve Python numeric types when exporting a cross-runtime bundle.
        return json.dumps(json.dumps(evidence, ensure_ascii=False, allow_nan=False))
    if x["op"] == "audit-bundle":
        data=json.loads(x["raw"])
        team=data.get("schema")=="advisor-team/1"
        bundle=data["bundle"] if team else data
        evidence=advisor.verify(bundle, x.get("code", ""))
        rows=evidence if isinstance(evidence, list) else [evidence]
        records=advisor.check_team(rows,data["records"]) if team else []
        return json.dumps(dict(lines=[json.dumps(e, ensure_ascii=False, allow_nan=False) for e in rows],records=records))
    if x["op"] == "challenge":
        import research
        return json.dumps(research.challenge(x["code"]))
    if x["op"] == "paper":
        return json.dumps(paper.daily(x["tape"]),allow_nan=False)
    if x["op"] == "portfolio":
        return json.dumps(allocation.portfolio(**x["args"]),allow_nan=False)
    if x["op"] in ("preview","study","verify"):
        source=x.get("code","")
        if x["op"]=="verify":
            report=study.verify(x["report"],source)
        else:
            job=study.new_job(**x["args"],code=source)
            if x["op"]=="preview":
                return json.dumps(dict(job=job,train=study.analyse(job,source,True)), allow_nan=False)
            report=study.analyse(job,source)
        return json.dumps(dict(report=report,markdown=study.markdown(report)),allow_nan=False)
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
