#!/usr/bin/env python3
"""End-to-end check: run each `task` request from cases.json through a real Claude Code session
with this plugin loaded (and any installed copy disabled), then check Claude's tip.

  expect non-empty -> the reply ends with a tip naming one of the expected setups
  expect empty     -> no tip
  any tip          -> uses the highlighted format

Costs real usage: roughly $0.12 per request on Opus 5.6 (about $10 for all of them). Usage:
  python3 tests/ai_eval.py [--model claude-opus-5-6] [--jobs 10] [--only TEXT]
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/borrowed-setups"
people = json.loads((PLUGIN / "skills/find-a-setup/data/people.json").read_text())


def named(tip):
    low = tip.lower()
    hits = []
    for p in people:
        keys = {p["name"].lower(), p["setup"].lower(), p["repo"].lower()}
        keys |= {p["name"].split(" (")[0].lower()}
        if any(k and k in low for k in keys):
            hits.append(p["handle"])
    return hits


def run(case, model, _):
    workdir = tempfile.mkdtemp()  # an empty project folder per request, so Claude can create files
    cmd = ["claude", "-p", "--model", model, "--plugin-dir", str(PLUGIN),
           "--settings", json.dumps({"enabledPlugins": {"borrowed-setups@borrowed-setups": False}}),
           "--strict-mcp-config", "--mcp-config", json.dumps({"mcpServers": {}}),  # no connectors in test sessions
           "--allowedTools", "Read,Write,Edit,Glob,Grep",
           "--disallowedTools", "Bash,WebSearch,WebFetch,Task,Skill",
           "--max-turns", "15", "--output-format", "json"]
    try:
        out = subprocess.run(cmd, input=case["q"], capture_output=True, text=True, timeout=300, cwd=workdir)
        res = json.loads(out.stdout)
    except Exception as e:  # noqa: BLE001
        return case, None, f"error: {e}", 0.0
    reply = res.get("result") or ""
    if res.get("subtype") != "success" or not reply.strip():
        return case, None, f"incomplete: {res.get('subtype')}", res.get("total_cost_usd") or 0.0
    tips = [ln for ln in reply.splitlines() if re.search(r"\btip\b", ln, re.I)]
    return case, tips[-1].strip() if tips else "", reply, res.get("total_cost_usd") or 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-opus-5-6")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    cases = [c for c in json.loads((ROOT / "tests/cases.json").read_text())
             if c["mode"] == "task" and a.only.lower() in c["q"].lower()]
    workdir = tempfile.mkdtemp()
    log = tempfile.NamedTemporaryFile("w", prefix="borrowed-setups-ai-eval-", suffix=".jsonl", delete=False)
    fails, cost = [], 0.0
    with ThreadPoolExecutor(a.jobs) as ex:
        for case, tip, reply, c in ex.map(lambda c: run(c, a.model, workdir), cases):
            cost += c
            log.write(json.dumps({"q": case["q"], "tip": tip, "reply": reply}) + "\n")
            if tip is None:
                ok, got = False, reply
            else:
                got = named(tip) if tip else []
                ok = (not tip) if not case["expect"] else any(h in case["expect"] for h in got)
                if any(h in case.get("never", []) for h in got):
                    ok = False
            if tip and not re.match(r"> 💡 `Tip: [^`]+`", tip):
                ok = False  # the highlighted format, so it is easy to see
            print(f"{'PASS' if ok else 'FAIL'}  {case['q']}\n      expected {case['expect'] or 'no tip'}; "
                  f"tip: {tip or '(none)'}", flush=True)
            if not ok:
                fails.append(case["q"])
    log.close()
    print(f"Replies saved to {log.name}")
    print(f"\n{len(cases) - len(fails)}/{len(cases)} passed with {a.model}. Cost about ${cost:.2f}.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
