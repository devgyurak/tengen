// Connects opencode (v2 plugin API) to scripts/agentic/hook.py, the hook Claude Code and Codex call directly.
// It only translates; every rule lives in the Python files.
import { spawn } from "node:child_process"
import { fileURLToPath } from "node:url"

const SCRIPT = fileURLToPath(new URL("../../scripts/agentic/hook.py", import.meta.url))

function hook(event, data) {
  return new Promise((resolve) => {
    const child = spawn("python3", [SCRIPT, "opencode", event], { stdio: ["pipe", "pipe", "pipe"] })
    let out = ""
    let err = ""
    child.stdout.on("data", (chunk) => (out += chunk))
    child.stderr.on("data", (chunk) => (err += chunk))
    child.stdin.on("error", () => {})
    child.on("error", (error) => resolve({ systemMessage: String(error) }))
    child.on("close", () => {
      try {
        resolve(out.trim() ? JSON.parse(out) : err.trim() ? { systemMessage: err.trim() } : {})
      } catch {
        resolve({ systemMessage: `hook.py ${event}: ${out}${err}` })
      }
    })
    child.stdin.end(JSON.stringify(data))
  })
}

function append(event, text) {
  if (!text) return
  const { content } = event.result
  if (Array.isArray(content)) event.result.content = [...content, { type: "text", text }]
  else event.result.content = content ? `${content}\n\n${text}` : text
}

export default {
  id: "tengen",
  async setup(ctx) {
    const cwd = ctx.location.directory
    // Per session: the start hook's result. It must run before the first change, because it records the baseline.
    const starts = new Map()
    const start = (sessionID) => {
      if (!starts.has(sessionID)) starts.set(sessionID, hook("start", { session_id: sessionID, cwd }))
      return starts.get(sessionID)
    }
    const announced = new Set()
    // Per session: an error of the guard, shown with the next tool result.
    const notices = new Map()
    // Sessions the gate has just sent back to work, like stop_hook_active in the other tools.
    const held = new Set()
    const input = (event) => ({ session_id: event.sessionID, cwd: event.input?.workdir ?? cwd, tool_name: event.tool, tool_input: event.input ?? {} })

    await ctx.tool.hook("execute.before", async (event) => {
      await start(event.sessionID)
      const result = await hook("guard", input(event))
      if (result.hookSpecificOutput?.permissionDecision === "deny") throw new Error(result.hookSpecificOutput.permissionDecisionReason)
      if (result.systemMessage) notices.set(event.sessionID, result.systemMessage)
    })

    await ctx.tool.hook("execute.after", async (event) => {
      // A failed call cannot carry text, so rules and notices wait for the next one that succeeds.
      if (event.status !== "completed" || !event.result) return
      if (!announced.has(event.sessionID)) {
        announced.add(event.sessionID)
        const started = await start(event.sessionID)
        append(event, started.hookSpecificOutput?.additionalContext ?? started.systemMessage)
      }
      append(event, notices.get(event.sessionID))
      notices.delete(event.sessionID)
      if (!["edit", "write", "patch", "shell"].includes(event.tool)) return
      const result = await hook("edit", input(event))
      append(event, result.hookSpecificOutput?.additionalContext ?? result.systemMessage)
    })

    // Runs just before the session goes idle. Text admitted here continues the same turn, like a Stop hook that blocks.
    await ctx.session.hook("experimental.idle", async (event) => {
      if (!starts.has(event.sessionID)) return // No tool ran, so nothing changed.
      // A running subagent wakes this session when it reports, and the hook runs again then.
      if (event.background?.some((work) => work.sessionID === event.sessionID && work.kind !== "shell")) return
      const session = await ctx.session.get({ sessionID: event.sessionID })
      if ((session?.data ?? session)?.parentID) return
      const active = held.delete(event.sessionID)
      const result = await hook("stop", { session_id: event.sessionID, cwd, stop_hook_active: active })
      const text = result.decision === "block" ? result.reason : active ? undefined : result.systemMessage
      if (!text) return
      held.add(event.sessionID)
      await ctx.session.synthetic({ sessionID: event.sessionID, text })
    })
  },
}
