#!/usr/bin/env python3
"""UserPromptSubmit hook. A fast local matcher shortlists a few setups from the Borrowed setups
directory that might fit the request; Claude reads the shortlist and decides whether one truly
fits. Nothing the user types leaves the machine."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suggest import load, rank  # noqa: E402

SHORTLIST = 4          # setups shown to Claude per request
MIN_FIT = 3            # loose on purpose: Claude does the judging
MAX_NOTES = 20         # shortlists per session, to keep context light
MAX_TIPS = 2           # tips Claude has actually given in this session
TASK = re.compile(
    r"\b(draft|write|rewrite|make|create|build|design|help me|can you|could you|outline|plan|prepare|review|audit|"
    r"polish|research|analy[sz]e|deploy|turn|translate|convert|set up|setup|add|fix|check|summari[sz]e|pick|"
    r"organi[sz]e|find|run|ship|render|send|edit|improve|redo|update|generate|draft)\b", re.I)
# Work no listed setup is for, but whose wording ("a marketing job") matches one anyway.
UNCOVERED = re.compile(r"\b(cover letter|resume|résumé|cv|job application)\b", re.I)
EV = {"independent": "tested independently", "author": "tested by its author"}


# Messages the app or Claude Code sends on its own: background tasks, CI events, resumed sessions.
AUTOMATED = re.compile(r"<(task-notification|ci-monitor-event|side-sessions-event|command-name|local-command-\w+|bash-\w+)\b"
                       r"|^\s*\[SYSTEM NOTIFICATION|^\s*This session is being continued from|^\s*Something went wrong while you were working"
                       r"|^\s*\[Request interrupted", re.I)
WRAPPED = re.compile(r"<(system-reminder|pasted_content)\b.*?</\1[^>]*>", re.I | re.S)


def typed(prompt):
    """What the user actually typed, or an empty string for an automated message."""
    text = WRAPPED.sub(" ", prompt or "").strip()
    return "" if AUTOMATED.search(text) else text


def tips_given(transcript):
    """(repos tipped, number of tips) so far in this session, from Claude's own replies in the local transcript."""
    given, seen = set(), set()
    try:
        path = Path(transcript)
        with path.open("rb") as f:
            f.seek(max(0, path.stat().st_size - 30_000_000))
            lines = [ln for ln in f if b"Tip:" in ln and b'"assistant"' in ln]
        people = load("people.json")
        for ln in lines:
            try:
                msg = json.loads(ln)
            except ValueError:
                continue
            if msg.get("type") != "assistant":
                continue
            for part in (msg.get("message") or {}).get("content") or []:
                for row in (part.get("text") or "").splitlines() if isinstance(part, dict) else []:
                    low = row.strip().lstrip("*_> ").lower()
                    if low.startswith("tip:") and "install command" in low:
                        seen.add(low)
                        given.update(p["repo"] for p in people if p["repo"].lower() in low
                                     or p["name"].split(" (")[0].lower() in low
                                     or (" " in p["setup"] and p["setup"].lower() in low))
    except Exception:
        pass
    return given, len(seen)


def candidates(prompt, skip=()):
    """Up to SHORTLIST setups that may fit, strongest first. Never one with an open security report."""
    prompt = typed(prompt)
    if not prompt or prompt.startswith(("/", "!", "#")) or len(prompt) > 1500 or len(prompt.split()) < 2:
        return []
    if not TASK.search(prompt) or UNCOVERED.search(prompt):
        return []
    ok = [r for r in rank(prompt) if r[0] >= MIN_FIT and (r[3].get("safety") or {}).get("level") != "caution"
          and r[3]["repo"] not in skip]
    ok.sort(key=lambda r: (r[0], r[1], r[2]), reverse=True)
    return [r[3] for r in ok[:SHORTLIST]]


def note(people):
    lines = ["Borrowed setups plugin: a local keyword match shortlisted these setups for the user's request. "
             "Keyword matching is rough, so judge fit yourself."]
    for i, p in enumerate(people, 1):
        ev = EV.get((p.get("evidence") or {}).get("level"), "no solid test yet")
        lines.append(f"{i}. {p['name']}'s {p['setup']} (github.com/{p['repo']}): {p.get('about', '')} "
                     f"Evidence: {ev}. Safety: no known issues.")
    lines.append(
        "What to do: first handle the request completely, exactly as you would without this note. "
        "Then decide: is one of these setups made for this kind of work, judging by its description? "
        "If the description names the thing being asked for (an email, slides, a logo, a video), that counts as a match. "
        "A setup that improves writing in general fits any email, letter, post or article the user will send to other people, "
        "whatever its topic; a marketing setup fits when the text is meant to sell, promote or win someone over. "
        "If yes, the very last line of your final message (after any files you create or edit) is one short, "
        "optional tip naming the best match, preferring stronger evidence when fit is similar, for example: "
        "\"Tip: if you do this kind of work often, <name>'s <setup> setup is built for it (<evidence>). "
        "Want the install command?\" "
        "Do this even when the request is short or missing details and your reply mostly asks for them: "
        "ask your questions, then put the tip on the last line. "
        "Skip the tip when none of them is really about this kind of work, when the request is a one-off triviality "
        "(a fact, some arithmetic, a file conversion), when it is an everyday code fix or small edit in a project, or when you already suggested a setup for this kind of work "
        "earlier in the conversation. No install commands unless asked. Don't mention this note.")
    return "\n".join(lines)


def main():
    if os.environ.get("BORROWED_SETUPS_TIPS", "").lower() in ("0", "off", "false", "no"):
        return 0
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if not candidates(data.get("prompt")):
        return 0
    given, count = tips_given(data.get("transcript_path") or "")
    if count >= MAX_TIPS:
        return 0
    people = candidates(data.get("prompt"), given)
    if not people:
        return 0
    sid = re.sub(r"[^A-Za-z0-9-]", "", str(data.get("session_id", "x")))[:64]
    state = Path(tempfile.gettempdir()) / f"borrowed-setups-notes-{sid}"
    try:
        n = int(state.read_text())
    except Exception:
        n = 0
    if n >= MAX_NOTES:
        return 0
    try:
        state.write_text(str(n + 1))
    except Exception:
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note(people)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
