"""Entry point for harness pre-tool hooks: `<python> -I /abs/path/toolkit/sandbox/hook_entry.py [harness]`.

Runs the hook from THIS checkout, never from the agent's working directory: with `-I` neither the cwd nor
PYTHONPATH is on sys.path, so an agent editing its own copy of the toolkit cannot replace its hook (DF-1
incident, 1 Nov 2026). Any failure, including an import error, prints a deny and exits 0, because Codex lets
a call through when its hook crashes.
"""
import json
import sys

DENY = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny"}}

try:
    import os
    if not os.environ.get("DOGFOOD_ENFORCER"):
        # Without it the hook would fall back to the allow-all stub: an unset variable must not mean "allow".
        raise RuntimeError("DOGFOOD_ENFORCER not set")
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))
    from toolkit.sandbox.hook import main
    code = main(sys.argv[1:])
except BaseException as exc:  # fail closed on anything, including SystemExit from a broken import
    if sys.argv[1:] and sys.argv[1] in ("codex-post", "opencode-post"):
        # The post-tool hook only carries advisory text after a decided call: on failure, no text, no block.
        sys.stdout.write("{}\n")
        sys.exit(0)
    import os
    try:  # log the local refusal centrally (or to the spool); a logging failure changes nothing
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))  # no pathlib (TR1)
        if root not in sys.path:
            sys.path.insert(0, root)
        from toolkit.sandbox.refusal_log import report
        report(f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}).",
               sys.argv[1] if sys.argv[1:] else "codex")
    except BaseException:
        pass
    if sys.argv[1:] and sys.argv[1] != "codex":
        # Adapter harnesses (opencode, agy) block on a non-zero exit; they do not parse the Codex deny.
        sys.stderr.write(f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}).\n")
        sys.exit(1)
    out = dict(DENY["hookSpecificOutput"])
    out["permissionDecisionReason"] = f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}). Retry later."
    sys.stdout.write(json.dumps({"hookSpecificOutput": out}) + "\n")
    code = 0
sys.exit(code)
