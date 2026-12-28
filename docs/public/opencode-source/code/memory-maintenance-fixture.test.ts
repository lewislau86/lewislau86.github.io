// Teaching fixture. The Python wrapper copies this into packages/core/test/
// temporarily, runs the official isolated runner, then removes the copy.
// Calls the actual pinned runMaintenance; no model or personal files.
import { expect } from "bun:test"
import { AbsolutePath } from "@opencode/schema/schema"
import { Effect, type Schema } from "effect"
import { TestClock } from "effect/testing"
import { HomeMemoryPlugin } from "../src/plugin/home-memory.js"
import { it } from "./lib/effect.js"

const HOUR = 60 * 60 * 1000

const fixture = (initial?: Schema.Json) => {
  const state = new Map<string, Schema.Json>()
  if (initial !== undefined) state.set("state/global", initial)
  let listed = 0
  const storage: HomeMemoryPlugin.MaintenanceStorage = {
    get: (key) => Effect.sync(() => state.get(key)),
    set: (key, value) => Effect.sync(() => void state.set(key, value)),
  }
  const session: HomeMemoryPlugin.MaintenanceSession = {
    list: () => Effect.sync(() => { listed++; return { data: [] } }),
    context: () => Effect.die("empty list must not read any session"),
    get: () => Effect.die("must not prepare a maintenance session"),
    create: () => Effect.die("must not create a maintenance session"),
    update: () => Effect.die("must not update a maintenance session"),
    prompt: () => Effect.die("must not submit a maintenance prompt"),
  }
  const tick = HomeMemoryPlugin.runMaintenance({
    storage, session,
    directory: "/synthetic/files", skills: "/synthetic/skills",
    home: AbsolutePath.make("/synthetic/home"),
  })
  return { tick, state, listed: () => listed }
}

it.effect("book fixture: first activation initializes the watermark without backfill", () =>
  Effect.gen(function* () {
    yield* TestClock.setTime(25 * HOUR)
    const f = fixture()
    yield* f.tick
    expect(f.state.get("state/global")).toEqual({ last: 25 * HOUR })
    expect(f.listed()).toBe(0)
  }),
)

it.effect("book fixture: less than 24 hours does not collect or submit", () =>
  Effect.gen(function* () {
    yield* TestClock.setTime(23 * HOUR)
    const f = fixture({ last: 0 })
    yield* f.tick
    expect(f.state.get("state/global")).toEqual({ last: 0 })
    expect(f.listed()).toBe(0)
  }),
)

it.effect("book fixture: due tick with no conversations advances only the watermark", () =>
  Effect.gen(function* () {
    yield* TestClock.setTime(25 * HOUR)
    const f = fixture({ last: 0 })
    yield* f.tick
    expect(f.state.get("state/global")).toEqual({ last: 25 * HOUR })
    expect(f.listed()).toBe(1)
  }),
)
