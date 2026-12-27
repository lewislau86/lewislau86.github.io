// The board uses the Python implementation from the same package as the lessons.
import { loadPyodide } from '../pyodide/pyodide.mjs'

async function setup() {
  const [py, response] = await Promise.all([
    loadPyodide({ indexURL: new URL('../pyodide/', import.meta.url).href }),
    fetch(new URL('./tinyzero.zip', import.meta.url))
  ])
  if (!response.ok) throw new Error('无法读取 TinyZero 实验包')
  py.unpackArchive(await response.arrayBuffer(), 'zip')
  return py.runPython(`
import json, sys
from pathlib import Path
sys.path.insert(0, 'tinyzero')
from tinyzero.match import browser_turn
from tinyzero.board import Board
from tinyzero.local import new_session, train_game, select_version, restore_champion
from tinyzero.portable import portable_predict, read_model

def respond(record, opponent, custom, inspect, job):
    if job:
        state = json.loads(custom) if custom else new_session(
            read_model(Path("tinyzero/models/initial.json").read_text()))
        if job == "challenge":
            select_version(state)
        elif job == "restore":
            restore_champion(state)
        elif job in ("human", "self", "dual"):
            train_game(state, job, record)
        else:
            raise ValueError("未知训练指令")
        return json.dumps(state, allow_nan=False)
    params = None
    if opponent in ("trained", "initial"):
        params = read_model(Path("tinyzero/models", opponent + ".json").read_text())
    elif opponent == "custom":
        params = read_model(custom)
    if inspect:
        board = Board.from_record(record)
        p, v = portable_predict(params, board)
        return json.dumps(dict(legal=board.legal_moves(), policy=p, value=v))
    return json.dumps(browser_turn(record, opponent, params))

respond
`)
}

let ready
self.onmessage = async ({ data }) => {
  try {
    ready ??= setup()
    const respond = await ready
    self.postMessage(JSON.parse(respond(data.record, data.opponent, data.custom || '', !!data.inspect, data.job || '')))
  } catch (error) {
    console.error(error)
    self.postMessage({ error: true })
  }
}
