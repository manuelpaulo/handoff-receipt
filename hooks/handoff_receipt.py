#!/usr/bin/env python3
"""handoff-receipt: subagent reports that say what was actually done.

Salomon and Israel, "Who Said That? Identity and Intent in Coding-Agent
Handoffs" (arXiv:2612.13980), followed 12 Claude Code handoffs from delivery to
action. A lead took a smoke-test report as the answer to another question; a
command ran in an older session's workspace and the reply did not say where;
reports mixed predictions with executed tests. Their conclusion: judge a
handoff by linking the agent's account to the system records of what was
delivered, what was done, and which limits held.

This SubagentStop hook builds that record from the subagent's own transcript:
where it ran (directory, git branch), each command with its outcome (ok,
error, denied), files it changed, and denials. It saves the receipt in
.handoff-receipts/ and, once per subagent, asks the subagent to end its
report with it, so the lead reads the record next to the account. If the
report claims tests or commands ran and the record shows none did, the
receipt says so.

HANDOFF_RECEIPT_DISABLE=1 turns it off. Fails open on any error.
"""
import json
import os
import re
import sys

STATE_DIR = ".handoff-receipts"
MARK = "Receipt (from the session record)"
EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
CLAIM_RUN = re.compile(r"\b(tests? (pass|passed|passing|fail|failed)|all (tests )?pass|ran |i ran|executed|"
                       r"output (was|is)|printed|returns? \d|exit(ed)? (code|with)|verified|confirmed it works)\b", re.I)


def _content(msg):
    c = msg.get("content")
    return c if isinstance(c, list) else []


def read_record(path: str) -> dict:
    rec = {"cwd": None, "branch": None, "commands": [], "files": [], "denied": []}
    calls = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            rec["cwd"] = rec["cwd"] or d.get("cwd")
            rec["branch"] = rec["branch"] or d.get("gitBranch")
            for c in _content(d.get("message") or {}):
                if c.get("type") == "tool_use":
                    calls[c.get("id")] = c
                elif c.get("type") == "tool_result":
                    call = calls.get(c.get("tool_use_id"))
                    if not call:
                        continue
                    text = c.get("content")
                    if isinstance(text, list):
                        text = " ".join(str(x.get("text", "")) for x in text if isinstance(x, dict))
                    text = str(text or "")
                    low = text.lower()
                    denied = "has been denied" in low or ("permission" in low and "denied" in low)
                    approval = c.get("is_error") and "require" in low and "approval" in low
                    status = "denied" if denied else "not run (needed approval)" if approval else "error" if c.get("is_error") else "ok"
                    name, inp = call.get("name"), call.get("input") or {}
                    if denied or approval:
                        rec["denied"].append(name)
                    if name == "Bash":
                        rec["commands"].append({"command": str(inp.get("command", ""))[:160], "status": status})
                    elif name in EDIT_TOOLS and status == "ok":
                        p = inp.get("file_path") or inp.get("notebook_path")
                        if p and p not in rec["files"]:
                            rec["files"].append(p)
    return rec


def render(rec: dict, report: str) -> str:
    lines = ["**%s**" % MARK, "- Ran in: `%s`%s" % (rec["cwd"] or "unknown", " (branch `%s`)" % rec["branch"] if rec["branch"] else "")]
    ran = [c for c in rec["commands"] if c["status"] in ("ok", "error")]
    if rec["commands"]:
        lines.append("- Commands:")
        for c in rec["commands"][-12:]:
            lines.append("  - `%s` → %s" % (c["command"].replace("`", "'").replace("\n", " "), c["status"]))
    else:
        lines.append("- Commands: none")
    lines.append("- Files changed: " + (", ".join("`%s`" % p for p in rec["files"]) if rec["files"] else "none"))
    if rec["denied"]:
        lines.append("- Blocked by permissions: " + ", ".join(sorted(set(rec["denied"]))))
    if not ran and CLAIM_RUN.search(report or ""):
        lines.append("- ⚠ The report describes results of running something, but no command ran in this session: "
                     "those results are predictions, not executions.")
    return "\n".join(lines)


def handle(event: dict):
    if os.environ.get("HANDOFF_RECEIPT_DISABLE") == "1" or event.get("hook_event_name") != "SubagentStop":
        return None
    path = event.get("agent_transcript_path")
    if not path or not os.path.exists(path):
        return None
    report = str(event.get("last_assistant_message") or "")
    rec = read_record(path)
    receipt = render(rec, report)
    cwd = event.get("cwd") or os.getcwd()
    d = os.path.join(cwd, STATE_DIR)
    os.makedirs(d, exist_ok=True)
    gi = os.path.join(d, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as f:
            f.write("*\n")
    aid = "".join(ch for ch in str(event.get("agent_id") or "agent") if ch.isalnum())[:40]
    with open(os.path.join(d, aid + ".json"), "w") as f:
        json.dump({"agent_id": aid, "agent_type": event.get("agent_type"), "record": rec, "report": report[:4000]}, f, indent=1)
    if MARK in report or event.get("stop_hook_active"):
        return None
    return {"decision": "block",
            "reason": "handoff-receipt: end your final report with this receipt, copied exactly, so the agent "
                      "that receives it can tell what was executed from what was predicted. If your report says "
                      "something the receipt contradicts, correct the report.\n\n" + receipt}


def main() -> int:
    try:
        raw = sys.stdin.read()
        out = handle(json.loads(raw) if raw.strip() else {})
        if out:
            print(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
