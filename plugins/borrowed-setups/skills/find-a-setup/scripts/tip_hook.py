#!/usr/bin/env python3
"""UserPromptSubmit hook: when a request clearly matches a listed setup, ask Claude
to add one optional tip line after doing the task. Runs locally; nothing leaves the machine."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suggest import rank  # noqa: E402

MAX_TIPS = 2  # per session
TASK = re.compile(r"\b(draft|write|rewrite|make|create|build|design|help me|can you|could you|outline|plan|prepare|review|audit|polish)\b", re.I)


def main():
    if os.environ.get("BORROWED_SETUPS_TIPS", "").lower() in ("0", "off", "false", "no"):
        return 0
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    prompt = (data.get("prompt") or "").strip()
    if not prompt or prompt.startswith(("/", "!", "#")) or len(prompt) > 1500 or len(prompt.split()) < 5:
        return 0
    if not TASK.search(prompt):
        return 0

    state = Path(tempfile.gettempdir()) / f"borrowed-setups-tips-{re.sub(r'[^A-Za-z0-9-]', '', str(data.get('session_id', 'x')))[:64]}.json"
    try:
        seen = json.loads(state.read_text())
    except Exception:
        seen = []
    if len(seen) >= MAX_TIPS:
        return 0

    ok = [r for r in rank(prompt) if r[0] >= 4 and (r[3].get("safety") or {}).get("level") != "caution" and r[3]["repo"] not in seen]
    best = max(ok, key=lambda r: (r[0], r[1], r[2])) if ok else None  # strongest fit wins for a tip
    if not best:
        return 0
    p = best[3]
    ev = {"independent": "tested independently", "author": "tested by its author"}.get(
        (p.get("evidence") or {}).get("level"), "no solid test yet")
    seen.append(p["repo"])
    try:
        state.write_text(json.dumps(seen))
    except Exception:
        pass

    note = (f"Borrowed setups plugin: {p['name']}'s {p['setup']} (github.com/{p['repo']}; {ev}; no known security issues) "
            f"may fit this request. Do the user's request fully first, exactly as you otherwise would. "
            f"Then, only if it genuinely fits, end with one short, optional line, for example: "
            f"\"Tip: if you do this often, {p['name']}'s {p['setup']} setup is built for it ({ev}). Want the install command?\" "
            f"No install commands unless asked. If it doesn't fit, say nothing about it.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
