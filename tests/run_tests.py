#!/usr/bin/env python3
"""Checks the matcher and the tip hook against everyday requests in tests/cases.json.

  ask  : the user asks for a setup. One of `expect` must be in the top 3 (none at all if expect is empty).
  task : the user asks Claude to do something. One of `expect` must be on the shortlist handed to Claude.
         Requests that should get nothing are reported when they produce a shortlist; Claude judges
         those (see ai_eval.py), so they don't fail here.

Every listed person must be covered by at least one case, and a setup with an open
security report must never be tipped. Uses the bundled data unless --live is passed.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins/borrowed-setups/skills/find-a-setup/scripts"
sys.path.insert(0, str(SCRIPTS))
live = "--live" in sys.argv
if not live:
    os.environ["BORROWED_SETUPS_OFFLINE"] = "1"
import suggest  # noqa: E402
if not live:
    suggest.CACHE = Path(tempfile.mkdtemp())  # ignore any downloaded copy
from tip_hook import candidates, note, tips_given  # noqa: E402

people = suggest.load("people.json")
handle = {p["repo"]: p["handle"] for p in people}
caution = {p["handle"] for p in people if (p.get("safety") or {}).get("level") == "caution"}
cases = json.loads((ROOT / "tests/cases.json").read_text())
verbose = "-v" in sys.argv

fails = []
noisy = []
for c in cases:
    q, mode, expect, never = c["q"], c["mode"], c["expect"], c.get("never", [])
    if mode == "ask":
        got = [r[3]["handle"] for r in suggest.rank(q)][:3]
        ok = (not got) if not expect else any(h in got for h in expect)
    else:
        got = [p["handle"] for p in candidates(q)]
        if not expect:
            ok = True
            if got:
                noisy.append((q, got))
        else:
            ok = any(h in got for h in expect)
        if any(h in never or h in caution for h in got):
            ok = False
    if verbose or not ok:
        print(f"{'PASS' if ok else 'FAIL'} [{mode}] {q}\n     expected {expect or 'nothing'}, got {got or 'nothing'}")
    if not ok:
        fails.append(q)

# Automated messages must never trigger a shortlist, whatever they mention.
ask = "help me draft a cold email to a client"
hook_checks = {
    "a typed request triggers": bool(candidates(ask)),
    "a task notification does not": not candidates(f"<task-notification><summary>{ask}</summary></task-notification>"),
    "a system notification does not": not candidates(f"[SYSTEM NOTIFICATION - NOT USER INPUT] {ask}"),
    "a resumed-session summary does not": not candidates(f"This session is being continued from a previous conversation. {ask}"),
    "text after a system reminder still does": bool(candidates(f"<system-reminder>note</system-reminder> {ask}")),
}
log = Path(tempfile.mkdtemp()) / "t.jsonl"
tip = "Tip: if you do this often, Corey Haines's Marketing Skills setup is built for it. Want the install command?"
log.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Done.\n\n" + tip}]}}) + "\n"
               + json.dumps({"type": "user", "message": {"content": "Tip: try the Humanizer setup"}}) + "\n")
given, count = tips_given(str(log))
hook_checks["a tip Claude gave is remembered, and only Claude's"] = given == {"coreyhaines31/marketingskills"} and count == 1
styled = "> 💡 `Tip: Siqi Chen's Humanizer` makes drafts sound human (tested independently).\n> **Want the install command?**"
log.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Done.\n\n" + styled}]}}, ensure_ascii=False) + "\n")
hook_checks["a tip in the highlighted format is remembered"] = tips_given(str(log)) == ({"blader/humanizer"}, 1)
hook_checks["a tipped setup is not offered again"] = "coreyhaines31" not in [p["handle"] for p in candidates(ask, given)]
for p in people:
    cmds = p.get("install") or []
    if cmds and (cmds if isinstance(cmds, str) else cmds[0]) not in note([p]):
        hook_checks[f"install command for {p['handle']} is passed along"] = False
hook_checks.setdefault("checked install commands are passed along", "npx skills add blader/humanizer" in note([p for p in people if p["handle"] == "blader"]))
for name, ok in hook_checks.items():
    if verbose or not ok:
        print(("PASS" if ok else "FAIL"), "[hook]", name)
    if not ok:
        fails.append(name)

covered = {h for c in cases for h in c["expect"]}
missing = sorted({p["handle"] for p in people} - covered)
print(f"\n{len(cases) + len(hook_checks) - len(fails)}/{len(cases) + len(hook_checks)} passed. "
      f"{sum(1 for c in cases if c['mode'] == 'task')} task requests, {sum(1 for c in cases if c['mode'] == 'ask')} direct asks, "
      f"{sum(1 for c in cases if not c['expect'])} that should get nothing. Data: {'live site' if live else 'bundled'}, {len(people)} people.")
if noisy:
    print(f"{len(noisy)} request(s) that should get nothing produced a shortlist, for Claude to reject:")
    for q, got in noisy:
        print(f"   {q} -> {', '.join(got)}")
if missing:
    print("Not covered by any case:", ", ".join(missing))
sys.exit(1 if fails or missing else 0)
