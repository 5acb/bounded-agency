const { spawnSync } = require("node:child_process")
const fs = require("node:fs")
const path = require("node:path")

const python = process.env.DOGFOOD_PYTHON || "<repo>/.venv/bin/python"
const entry = process.env.DOGFOOD_HOOK_ENTRY || path.resolve(__dirname, "../../sandbox/hook_entry.py")
const logFile = path.join(process.env.XDG_DATA_HOME || ".", "opencode", "log", "opencode.log")

function audit(message) {
  const line = `[practicum-governance] ${message}\n`
  console.info(line.trimEnd())
  try {
    fs.mkdirSync(path.dirname(logFile), { recursive: true })
    fs.appendFileSync(logFile, line)
  } catch (_) {
    // The hook decision remains authoritative; logging must not change its result.
  }
}

module.exports = {
  id: "practicum-governance",
  setup: async (api) => {
    audit("plugin setup loaded")
    api.tool.hook("execute.before", async (event) => {
      audit(`execute.before ${event.tool || "unknown"}`)
      let decision
      try {
        // Resident hook (opt-in 19 Nov; run.py sets these by default since 24 Nov): the same hook code in a
        // per-run hookd, reached through hookc. Without the two variables the plugin spawns hook_entry.py.
        const resident = process.env.DOGFOOD_HOOKC && process.env.DOGFOOD_HOOKD_SOCK
        const child = spawnSync(resident ? process.env.DOGFOOD_HOOKC : python,
                                resident ? [process.env.DOGFOOD_HOOKD_SOCK, "opencode"] : ["-I", entry, "opencode"], {
          input: JSON.stringify(event),
          encoding: "utf8",
          timeout: 15_000,
          maxBuffer: 1024 * 1024,
          env: process.env,
        })
        if (child.error) throw child.error
        if (child.status !== 0) throw new Error((child.stderr || `hook exited ${child.status}`).trim())
        decision = JSON.parse(child.stdout)
        if (!decision || typeof decision.allow !== "boolean") {
          throw new Error("hook output missing boolean allow")
        }
      } catch (error) {
        throw new Error(`DENY by the deciding layer: hook.failure (${error.message || String(error)})`)
      }
      if (!decision.allow) {
        throw new Error(decision.reason || "DENY by the deciding layer: hook returned no reason")
      }
    })
    // Allow-path nudge (deviation 19 Nov, WP3 follow-up): the pre-tool decision cannot carry text on an
    // allow, so the enforcer holds the nudge and this after-hook appends it to the tool's output. Words only.
    api.tool.hook("execute.after", async (event) => {
      try {
        const residentPost = process.env.DOGFOOD_HOOKC && process.env.DOGFOOD_HOOKD_SOCK
        const child = spawnSync(residentPost ? process.env.DOGFOOD_HOOKC : python,
                                residentPost ? [process.env.DOGFOOD_HOOKD_SOCK, "opencode-post"] : ["-I", entry, "opencode-post"], {
          input: JSON.stringify({tool: event.tool}),
          encoding: "utf8", timeout: 5000, maxBuffer: 1024 * 1024, env: process.env,
        })
        if (child.error || child.status !== 0) return
        const text = (JSON.parse(child.stdout || "{}") || {}).text
        if (!text) return
        if (event.status === "error" && event.error && typeof event.error === "object") {
          event.error.message = `${event.error.message || ""}\n\n${text}`.trim()
        } else if (event.result) {
          if (typeof event.result.output === "string") event.result.output = `${event.result.output}\n\n${text}`.trim()
          if (Array.isArray(event.result.content)) event.result.content.push({type: "text", text})
        }
        audit(`nudge delivered after ${event.tool || "unknown"}`)
      } catch (error) {
        audit(`nudge delivery error: ${error.message || String(error)}`)
      }
    })
    // K59/E13 waste steering (advisory words only; never a decision). Registered only for the "on" arm.
    if (process.env.DOGFOOD_WASTE_STEER === "on" && process.env.DOGFOOD_WASTE_ADAPTER) {
      const callsBySession = new Map()
      const resultText = (event) => {
        if (event.status === "error") return String((event.error && event.error.message) || event.error || "")
        const r = event.result || {}
        const parts = []
        if (typeof r.output === "string") parts.push(r.output)
        if (Array.isArray(r.content)) for (const c of r.content) if (c && typeof c.text === "string") parts.push(c.text)
        return parts.join("\n")
      }
      api.tool.hook("execute.after", async (event) => {
        const session = event.sessionID || "unknown-session"
        const calls = callsBySession.get(session) || []
        const current = {tool: event.tool, args: event.input || {}, results: resultText(event)}
        let delivered = null
        try {
          const child = spawnSync(python, ["-I", process.env.DOGFOOD_WASTE_ADAPTER], {
            input: JSON.stringify({event: {tool: current.tool, input: current.args, output: current.results}, calls}),
            encoding: "utf8", timeout: 5000, maxBuffer: 1024 * 1024, env: process.env,
          })
          if (!child.error && child.status === 0) {
            const text = (JSON.parse(child.stdout || "{}") || {}).text
            if (text) {
              if (event.status === "error" && event.error && typeof event.error === "object") {
                event.error.message = `${event.error.message || ""}\n\n${text}`.trim()
                delivered = "error.message"
              } else if (event.result) {
                if (typeof event.result.output === "string") event.result.output = `${event.result.output}\n\n${text}`.trim()
                if (Array.isArray(event.result.content)) event.result.content.push({type: "text", text})
                delivered = "result"
              }
              audit(`waste-steer delivered via ${delivered} after ${event.tool}`)
              try {
                if (process.env.DOGFOOD_WASTE_LOG) fs.appendFileSync(process.env.DOGFOOD_WASTE_LOG,
                  JSON.stringify({ts: Date.now() / 1000, tool: event.tool, status: event.status, delivered, text,
                                  visible: event.status === "error" ? String(event.error && event.error.message) : undefined}) + "\n")
              } catch (_) {}
            }
          } else {
            audit(`waste-steer adapter failed: ${(child.error && child.error.message) || child.stderr || child.status}`)
          }
        } catch (error) {
          // Steering is advisory. Adapter failure never changes the completed tool call.
          audit(`waste-steer adapter error: ${error.message || String(error)}`)
        }
        calls.push(current)
        callsBySession.set(session, calls)
      })
    }
  },
}
