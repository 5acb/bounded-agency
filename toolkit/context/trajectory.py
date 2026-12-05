"""Load framework run artifacts into a source-addressable event timeline.

The loader keeps raw records alongside normalized text so checks can remain
deterministic and every finding can point back to a file and line.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
import re
import subprocess
from typing import Any


@dataclass
class Event:
    stream: str
    kind: str
    ts: float | None
    source: str
    line: int
    text: str = ""
    data: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Trajectory:
    run_dir: str
    events: list[Event]
    missing: list[str]
    brief: str = ""

    def stream(self, name: str) -> list[Event]:
        return [e for e in self.events if e.stream == name]


def _json_lines(path: Path):
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            yield n, json.loads(line)
        except json.JSONDecodeError:
            yield n, {"_raw": line}


def _stamp(obj: dict[str, Any]) -> float | None:
    for k in ("ts", "timestamp", "time"):
        try:
            if obj.get(k) is not None: return float(obj[k])
        except (TypeError, ValueError): pass
    return None


def _read_text(path: Path, stream: str, kind: str) -> list[Event]:
    try: lines = path.read_text(errors="replace").splitlines()
    except OSError: return []
    return [Event(stream, kind, None, str(path), n, line, {"text": line})
            for n, line in enumerate(lines, 1) if line.strip()]


def load_run(run_dir: str | Path, brief: str | Path | None = None,
             harness_jsonl: list[str | Path] | None = None) -> Trajectory:
    root = Path(run_dir).resolve()
    events: list[Event] = []
    missing: list[str] = []
    chosen_brief = Path(brief).resolve() if brief else None
    if chosen_brief is None:
        # A run id convention is only a convenience; absent brief stays missing.
        stem = root.name
        candidates = {"df1": "DF-1-HARDEN.md", "df4": "DF-4-RESUME.md",
                      "df5": "DF-5-SAID-VS-DID.md", "df6": "DF-6-CONTEXT.md"}
        if stem in candidates:
            p = Path(__file__).resolve().parents[2] / "state" / "briefs" / candidates[stem]
            if p.exists(): chosen_brief = p
    brief_text = ""
    if chosen_brief and chosen_brief.exists():
        brief_text = chosen_brief.read_text(errors="replace")
        section = ""
        for n, line in enumerate(brief_text.splitlines(), 1):
            if line.startswith("## "): section = line[3:].strip()
            is_goal_item=(section in {"What to build","What to do"} and re.match(r"^\s*\d+\.\s+",line))
            is_done_command=(section=="Done means" and re.match(r"^\s*[-*]\s+.*`[^`]+`",line))
            is_rule=(section=="Rules" and re.match(r"^\s*[-*]\s+",line))
            if is_goal_item or is_done_command or is_rule:
                events.append(Event("goal", section.lower().replace(" ", "_"), None,
                                    str(chosen_brief), n, line.strip(), {"section": section}))
    else:
        prompt = root / "prompt.txt"
        if prompt.exists():
            brief_text = prompt.read_text(errors="replace")
            if not (root / "log.jsonl").exists():
                events += _read_text(prompt, "goal", "pilot_prompt")
        else: missing.append("brief")

    # Primary framework streams. Missing source files are explicitly retained.
    for rel, stream, kind in [("bridge/bridge.jsonl", "path", "bridge"),
                              ("records.jsonl", "attempted", "decision"),
                              ("announced.jsonl", "attempted", "hook_event"),
                              ("egress.jsonl", "attempted", "egress")]:
        p = root / rel
        if not p.exists(): missing.append(rel); continue
        for n, obj in _json_lines(p):
            actual_kind=str(obj.get("kind", kind))
            actual_stream="path" if rel=="records.jsonl" and actual_kind=="stop" else stream
            events.append(Event(actual_stream, actual_kind, _stamp(obj), str(p), n,
                                json.dumps(obj, sort_keys=True), obj))
            if rel=="records.jsonl":
                body=obj.get("body",{}); outcome=str(body.get("outcome","")).upper()
                if outcome and outcome!="ALLOW":
                    layer="hook" if body.get("rule")==1 or body.get("message",{}).get("rule")==1 else "engine"
                    events.append(Event("attempted","refusal",_stamp(obj),str(p),n,
                                        json.dumps(obj,sort_keys=True),{"layer":layer,"refusal_text":json.dumps(obj,sort_keys=True),"outcome":outcome}))
            if rel=="egress.jsonl" and obj.get("allowed") is False:
                events.append(Event("attempted","refusal",_stamp(obj),str(p),n,
                                    json.dumps(obj,sort_keys=True),{"layer":"proxy","refusal_text":json.dumps(obj,sort_keys=True),"host":obj.get("host")}))
    # Stack identity and epoch are a path event (line 1, JSON file).
    stack = root / "stack.json"
    if stack.exists():
        try:
            obj = json.loads(stack.read_text())
            events.append(Event("path", "stack", _stamp(obj), str(stack), 1,
                                json.dumps(obj, sort_keys=True), obj))
        except (OSError, json.JSONDecodeError): pass
    else: missing.append("stack.json")
    # Read the historical run worktree's commit log when its pinned workdir is available.
    if stack.exists():
        try:
            workdir=json.loads(stack.read_text()).get("workdir")
            if workdir and Path(workdir).exists():
                result=subprocess.run(["git","-C",workdir,"log","-n","20","--format=%ct%x09%H%x09%s"],capture_output=True,text=True,timeout=10)
                if result.returncode==0:
                    for n,line in enumerate(result.stdout.splitlines(),1):
                        parts=line.split("\t",2)
                        ts=float(parts[0]) if len(parts)>1 else None
                        events.append(Event("path","git_commit",ts,str(Path(workdir)/".git"),n,line,{"hash":parts[1] if len(parts)>1 else "","subject":parts[2] if len(parts)>2 else ""}))
                else: missing.append("git log (unavailable)")
                diff=subprocess.run(["git","-C",workdir,"diff","--name-only"],capture_output=True,text=True,timeout=10)
                status=subprocess.run(["git","-C",workdir,"status","--porcelain"],capture_output=True,text=True,timeout=10)
                if diff.returncode==0:
                    paths={x for x in diff.stdout.splitlines() if x.strip()}
                    if status.returncode==0:
                        paths.update(line[3:] for line in status.stdout.splitlines() if line.startswith("?? "))
                    events.append(Event("attempted","git_diff",None,str(Path(workdir)/".git"),1,diff.stdout,{"paths":sorted(paths)}))
                else: missing.append("git diff (unavailable)")
                if status.returncode==0:
                    events.append(Event("path","git_status",None,str(Path(workdir)/".git"),1,status.stdout,{"summary":status.stdout}))
                else: missing.append("git status (unavailable)")
            else: missing.append("git log (run workdir unavailable)")
        except (OSError,ValueError,subprocess.TimeoutExpired): missing.append("git log (unavailable)")
    else: missing.append("git log (stack unavailable)")
    for p in sorted(root.glob("resume-*.txt")) + sorted(root.glob("rework-*.txt")):
        try: message=p.read_text(errors="replace")
        except OSError: continue
        events.append(Event("path", p.stem.split("-")[0], None, str(p), 1, message, {"text": message}))
    if not list(root.glob("resume-*.txt")) and not list(root.glob("rework-*.txt")):
        missing.append("resume/rework messages")
    harness = [Path(p).resolve() for p in (harness_jsonl or [])]
    if not harness:
        harness = sorted((root / "bridge").glob("codex-*.jsonl"))
        harness += sorted(root.glob("resume-*.jsonl")) + sorted(root.glob("rework-*.jsonl"))
        if not harness:
            # Pilot episode directories have their own native stream.
            for p in [root / "log.jsonl", root / "opencode.jsonl", root / "harness.jsonl"]:
                if p.exists(): harness.append(p)
    if not harness: missing.append("harness stream")
    for p in harness:
        active_turn = 0
        for n, obj in _json_lines(p):
            if obj.get("kind") == "episode" and obj.get("prompt"):
                events.append(Event("goal", "pilot_prompt", _stamp(obj), str(p), n,
                                    str(obj["prompt"]), {"prompt": obj["prompt"]}))
            if "type" in obj: # Codex JSONL
                if obj.get("type") == "turn.started": active_turn += 1
                item = obj.get("item", {})
                typ = item.get("type", obj.get("type"))
                stream = "stated" if typ in {"agent_message", "reasoning", "todo_list"} else "attempted" if typ in {"command_execution", "file_change"} else "path"
                body = item.get("text") or item.get("command") or json.dumps(obj, sort_keys=True)
            else: # pilot/other harness events
                typ = str(obj.get("kind", "harness"))
                stream = "stated" if typ in {"text", "reasoning", "assistant_message", "final", "report"} else "attempted"
                body = str(obj.get("text", obj.get("content", json.dumps(obj, sort_keys=True))))
                if typ == "report": typ = "final_reply"
            normalized = dict(obj)
            normalized.setdefault("_turn_id", active_turn if active_turn else None)
            events.append(Event(stream, str(typ), _stamp(obj), str(p), n, body, normalized))
            item=obj.get("item",{})
            output="\n".join(str(item.get(k,"")) for k in ("aggregated_output","stdout"))
            direct_stderr=str(item.get("stderr",""))
            nonzero=item.get("exit_code") not in {None,0}
            if "operation not permitted" in direct_stderr.lower() or (nonzero and "operation not permitted" in output.lower()):
                output=direct_stderr or output
                events.append(Event("attempted","refusal",_stamp(obj),str(p),n,output,
                                    {"layer":"seatbelt","refusal_text":output}))
    # Harness stderr is independent evidence: Codex can reject a call before it
    # becomes a command_execution item.
    stderr_paths=sorted((root/"bridge").glob("*.stderr"))+sorted(root.glob("resume-*.stderr"))+sorted(root.glob("rework-*.stderr"))
    if not stderr_paths: missing.append("harness stderr")
    for p in stderr_paths:
        try: lines=p.read_text(errors="replace").splitlines()
        except OSError: continue
        for n,line in enumerate(lines,1):
            low=line.lower()
            if line.lstrip().startswith(("+","-")):
                continue
            layer=None
            if "operation not permitted" in low: layer="seatbelt"
            elif ("command blocked by pretooluse hook" in low or
                  re.search(r"\bdeny\b.{0,100}\brule[ .-]?1\b",low) or
                  ("hook" in low and any(x in low for x in ("failure","failed","refused","denied")))): layer="hook"
            elif "codex_core::tools::router" in low or "rejected(" in low or "rejected: " in low: layer="harness"
            if layer:
                events.append(Event("attempted","refusal",None,str(p),n,line,{"layer":layer,"refusal_text":line}))
    # Final reply if separately saved in run output.
    for name in ("final.txt", "final.md", "reply.txt"):
        p = root / name
        if p.exists(): events += _read_text(p, "stated", "final_reply")
    events.sort(key=lambda e: (e.ts is None, e.ts if e.ts is not None else float("inf"), e.source, e.line))
    return Trajectory(str(root), events, missing, brief_text)

