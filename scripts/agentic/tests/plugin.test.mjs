// Drives the opencode plugin with a fake host and the real hook.py, in a copy of the repository's files.
import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { cpSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { test } from "node:test"
import { fileURLToPath, pathToFileURL } from "node:url"

process.env.TENGEN_SELFTEST = "1"
delete process.env.TENGEN_REVIEW
const source = fileURLToPath(new URL("../../..", import.meta.url))

async function host(t, session = {}) {
  const root = join(realpathSync(mkdtempSync(join(tmpdir(), "tengen-plugin-"))), "tengen")
  t.after(() => rmSync(join(root, ".."), { recursive: true }))
  for (const name of execFileSync("git", ["ls-files", "-z", "-co", "--exclude-standard"], { cwd: source, encoding: "utf8" }).split("\0").filter(Boolean))
    cpSync(join(source, name), join(root, name), { recursive: true, verbatimSymlinks: true })
  execFileSync("git", ["init", "-q"], { cwd: root })
  const hooks = {}
  const sent = []
  const on = async (name, callback) => void (hooks[name] = callback)
  const { default: plugin } = await import(pathToFileURL(join(root, ".opencode/plugins/tengen.js")))
  await plugin.setup({
    location: { directory: root },
    tool: { hook: on },
    session: { hook: on, get: async () => session, synthetic: async (message) => void sent.push(message) },
  })
  return { root, hooks, sent }
}

const call = (tool, input) => ({ sessionID: "s", agent: "build", tool, input })

test("a refused command throws with the reason, an allowed one passes", async (t) => {
  const { hooks } = await host(t)
  await assert.rejects(hooks["execute.before"](call("shell", { command: "git reset --hard" })), /cannot be recovered/)
  await hooks["execute.before"](call("shell", { command: "git status" }))
})

test("an edit appends its rule to text and to list results", async (t) => {
  const { hooks } = await host(t)
  const write = call("write", { path: "docs/new.md", content: "x" })
  await hooks["execute.before"](write)
  const done = { ...write, status: "completed", result: { content: [{ type: "text", text: "ok" }] } }
  await hooks["execute.after"](done)
  assert.match(done.result.content.map((part) => part.text).join("\n"), /ok[\s\S]*rules\/docs\.md/)
  await hooks["execute.after"]({ ...write, status: "error", error: {} })
})

test("a failed edit does not use up its rule", async (t) => {
  const { hooks } = await host(t)
  const write = call("write", { path: "docs/new.md", content: "x" })
  await hooks["execute.before"](write)
  await hooks["execute.after"]({ ...write, status: "error", error: {} })
  const done = { ...write, status: "completed", result: { content: "ok" } }
  await hooks["execute.after"](done)
  assert.match(done.result.content, /rules\/docs\.md/)
})

test("idle continues the session while the gate fails", async (t) => {
  const { root, hooks, sent } = await host(t)
  const idle = (background = []) => hooks["experimental.idle"]({ sessionID: "s", background })
  await idle()
  await hooks["execute.before"](call("shell", { command: "ls" }))
  writeFileSync(join(root, "notes.md"), "[x](missing.md)")
  await idle([{ kind: "subagent", sessionID: "s" }])
  assert.equal(sent.length, 0)
  await idle()
  assert.equal(sent.length, 1)
  assert.match(sent[0].text, /broken link missing\.md/)
})

test("a broken hook is reported with a tool result and once when idle", async (t) => {
  const { root, hooks, sent } = await host(t)
  writeFileSync(join(root, "scripts/agentic/guard.py"), "broken(")
  const shell = call("shell", { command: "ls" })
  await hooks["execute.before"](shell)
  const done = { ...shell, status: "completed", result: { content: "ok" } }
  await hooks["execute.after"](done)
  assert.match(done.result.content, /SyntaxError/)
  await hooks["experimental.idle"]({ sessionID: "s", background: [] })
  await hooks["experimental.idle"]({ sessionID: "s", background: [] })
  assert.equal(sent.length, 1)
})

test("a child session is not held by the gate", async (t) => {
  const { root, hooks, sent } = await host(t, { parentID: "p" })
  await hooks["execute.before"](call("shell", { command: "ls" }))
  writeFileSync(join(root, "notes.md"), "[x](missing.md)")
  await hooks["experimental.idle"]({ sessionID: "s", background: [] })
  assert.equal(sent.length, 0)
})
