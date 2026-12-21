#!/usr/bin/env python3
"""Suggest setups from the Borrowed setups directory for a task.

Usage: python3 suggest.py "pitch deck slides" [--limit 3]

Reads ../data/people.json and ../data/skills.json. No network access:
the task text never leaves this machine.
"""
import json
import os
import time
import urllib.request
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
LIVE = "https://evanedreo.github.io/borrowed-setups/data/"
CACHE = Path.home() / ".cache" / "borrowed-setups"
DAY = 24 * 3600


def _valid(rows, name):
    key = "repo" if name == "people.json" else "name"
    return isinstance(rows, list) and rows and all(isinstance(r, dict) and r.get(key) for r in rows)


def load(name):
    """Directory data: today's copy from the live site (fetched at most once a day,
    only the public JSON, never the user's task), else the last download, else the bundled copy."""
    cached = CACHE / name
    try:
        if cached.exists() and time.time() - cached.stat().st_mtime < DAY:
            rows = json.loads(cached.read_text())
            if _valid(rows, name):
                return rows
    except Exception:
        pass
    if os.environ.get("BORROWED_SETUPS_OFFLINE", "").lower() not in ("1", "on", "true", "yes"):
        try:
            req = urllib.request.Request(LIVE + name, headers={"User-Agent": "borrowed-setups-plugin"})
            with urllib.request.urlopen(req, timeout=2) as r:
                body = r.read(5_000_000)
            rows = json.loads(body)
            if _valid(rows, name):
                CACHE.mkdir(parents=True, exist_ok=True)
                tmp = cached.with_suffix(".tmp")
                tmp.write_bytes(body)
                tmp.replace(cached)
                return rows
        except Exception:
            pass
        try:
            cached.touch()  # don't retry on every prompt while offline
        except Exception:
            pass
    for f in (cached, DATA / name):
        try:
            rows = json.loads(f.read_text())
            if _valid(rows, name):
                return rows
        except Exception:
            pass
    return []


EVR = {"independent": 2, "author": 1, "none": 0}
EVL = {"independent": "Tested independently", "author": "Tested by the author", "none": "No solid test yet"}

# Everyday words people use for a task -> words the directory uses.
SYNONYMS = {
    "deck": ["slides", "presentation"], "pitch": ["slides", "presentation"], "ppt": ["slides"],
    "powerpoint": ["slides"], "keynote": ["slides"], "presentation": ["slides"],
    "email": ["copywriting", "marketing"], "cold": ["copywriting", "marketing"],
    "copy": ["copywriting", "marketing"], "landing": ["design", "frontend", "copywriting"],
    "seo": ["marketing"], "ads": ["marketing"], "growth": ["marketing"], "launch": ["marketing", "product"],
    "designer": ["design"], "writer": ["writing"], "marketer": ["marketing"], "researcher": ["research"],
    "scientist": ["science"], "pm": ["product"], "developer": ["coding"], "engineer": ["coding"],
    "ui": ["design", "frontend"], "ux": ["design"], "website": ["design", "frontend"],
    "css": ["design", "frontend"], "animation": ["design", "motion"], "figma": ["design"],
    "tdd": ["test", "testing", "tests"], "tests": ["testing", "test"], "unit": ["testing"],
    "bug": ["debug", "debugging"], "bugs": ["debug", "review"], "refactor": ["quality", "review"],
    "pr": ["review", "ship"], "audit": ["security"], "vulnerability": ["security"],
    "essay": ["writing", "humanizer"], "robotic": ["humanizer"], "sound": ["humanizer"], "generic": ["taste", "impeccable"], "bland": ["taste", "impeccable"], "slop": ["taste", "impeccable", "humanizer"], "blog": ["writing"], "prose": ["writing"], "ai-sounding": ["humanizer", "writing"],
    "prd": ["product"], "roadmap": ["product"], "spec": ["product", "plan"], "discovery": ["product"],
    "trends": ["research"], "trending": ["research"], "recent": ["research"], "month": ["research"], "news": ["research"], "reddit": ["research"],
    "video": ["media", "remotion"], "images": ["media"], "diagram": ["diagrams", "design"],
    "notes": ["obsidian", "productivity"], "obsidian": ["productivity"],
    "finetune": ["training", "hugging"], "fine-tune": ["training", "hugging"], "tune": ["training"], "model": ["ai", "training"],
    "ml": ["ai", "data"], "biology": ["science"], "chemistry": ["science"], "statistics": ["science", "data"],
    "mobile": ["expo", "react native"], "ios": ["expo"], "android": ["expo"],
    "deploy": ["cloudflare", "ship"], "workers": ["cloudflare"],
}
STOP = set("a an the and or for to of in on with my me i is are be it this that how do does good best some any "
           "setup setups skill skills claude find need want make use using help better like what who people "
           "write code coding small big new look less more page app project work thing things get "
           "so about say says turn doesnt dont ai sure just really very lot".split())


def words(text):
    return re.findall(r"[a-z0-9][a-z0-9+#.-]*", text.lower())


def expand(task):
    terms = [w for w in words(task) if w not in STOP]
    out = set(terms)
    for w in terms:
        forms = [w] + ([w[:-1]] if w.endswith("s") and len(w) > 3 else [])
        for f in forms:
            out.add(f)
            out.update(SYNONYMS.get(f, []))
    return out


def fit(terms, fields):
    """fields: list of (text, weight). Whole-word hits, each term counted once at its best weight."""
    score = 0.0
    bags = [(set(words(t)), " " + " ".join(words(t)) + " ", w) for t, w in fields]
    for term in terms:
        best = 0
        for bag, joined, w in bags:
            if term in bag or (" " in term and f" {term} " in joined):
                best = max(best, w)
        score += best
    return score


def stars_num(s):
    m = re.match(r"([\d.]+)\s*([km]?)", str(s or "0").lower())
    if not m:
        return 0
    return float(m.group(1)) * {"k": 1e3, "m": 1e6, "": 1}[m.group(2)]


def rank(task):
    """Return matches as (fit, evidence rank, stars, person), best first."""
    terms = expand(task)
    people = load("people.json")

    ranked = []
    for p in people:
        f = fit(terms, [
            (" ".join(p.get("tags", [])) + " " + p.get("field", ""), 3),
            (p.get("setup", ""), 3),
            (" ".join(p.get("skills", [])).replace("/", " ").replace("-", " "), 2),
            (p.get("about", ""), 2),
            (p.get("role", ""), 1),
        ])
        if f >= 3:
            lvl = (p.get("evidence") or {}).get("level", "none")
            ranked.append((f, EVR.get(lvl, 0), stars_num(p.get("stars")), p))
    # Drop weak matches: keep only setups at least half as relevant as the best one.
    if ranked:
        top = max(r[0] for r in ranked)
        ranked = [r for r in ranked if r[0] >= top / 2]
    # Fit first (grouped so a much better fit wins), then evidence, then popularity.
    ranked.sort(key=lambda r: (round(r[0] / 2), (r[3].get("safety") or {}).get("level") != "caution", r[1], r[2]), reverse=True)
    return ranked


def main():
    args = sys.argv[1:]
    limit = 3
    tip = "--tip" in args
    if tip:
        args.remove("--tip")
    if "--limit" in args:
        i = args.index("--limit")
        limit = max(1, min(5, int(args[i + 1])))
        del args[i:i + 2]
    task = " ".join(args).strip()
    if not task:
        print('Usage: suggest.py "what you want to do"')
        return 2
    skills = {k["name"]: k for k in load("skills.json")}
    terms = expand(task)
    ranked = rank(task)

    if tip:
        # One quiet line while doing a task: only a strong fit, never one with an open security report.
        ok = [r for r in ranked if r[0] >= 4 and (r[3].get("safety") or {}).get("level") != "caution"]
        best = max(ok, key=lambda r: (r[0], r[1], r[2])) if ok else None  # strongest fit wins for a tip
        if not best:
            print("NO TIP: no strong, safe match. Say nothing about setups.")
            return 0
        p = best[3]
        lvl = (p.get("evidence") or {}).get("level", "none")
        ev = {"independent": "tested independently", "author": "tested by its author"}.get(lvl, "no solid test yet")
        print(f"TIP: {p['name']}'s {p['setup']} (github.com/{p['repo']}) covers this; {ev}; safety: no known issues.")
        print("Add it as one short line after the finished task. Offer the install command only if the user asks.")
        return 0

    if not ranked:
        print(f"No good match in the directory for: {task}")
        print("Say so plainly. Suggest describing the task in other words, or browsing the directory.")
        return 0

    print(f"Task: {task}")
    print(f"Matched {len(ranked)} setup(s); showing {min(limit, len(ranked))}. Ranked by fit, then safety, then evidence, then stars.\n")
    for f, _, _, p in ranked[:limit]:
        ev = p.get("evidence") or {}
        print(f"## {p['name']} — {p['setup']}  ({p.get('stars', '?')} stars, github.com/{p['repo']})")
        print(f"Who: {p.get('role', '')}")
        creds = [c["text"] for c in p.get("credentials", [])][:2]
        if creds:
            print("Why credible: " + "; ".join(creds))
        print(f"What it is: {p.get('about', '')}")
        summ = ev.get("summary", "")
        label = EVL.get(ev.get("level", "none"))
        print(f"Evidence: {summ}" if summ.startswith(("No solid", "No published", "No test", "No controlled")) else f"Evidence: {label}. {summ}")
        for it in (ev.get("items") or [])[:1]:
            print(f"  Source: {it['url']}")
        sf = p.get("safety") or {}
        if sf.get("level"):
            lab = {"clear": "No known issues", "review": "No known issues (read before installing)", "caution": "UNSAFE (open security report)"}[sf["level"]]
            print(f"Safety: {lab}. {sf.get('summary', '')}")
            for r in [r for r in sf.get("reports", []) if r.get("status") == "open"][:1]:
                print(f"  Open report: {r['text']} ({r['url']})")
        against = [t for t in p.get("takes", []) if t.get("side") == "against"]
        if against:
            print(f"Critical take: {against[0]['text']} ({against[0].get('who', '')}, {against[0]['url']})")
        cmds = p.get("install") or []
        if isinstance(cmds, str):
            cmds = [cmds]
        if cmds:
            print("Install (the user runs these; check the README for which lines are alternatives):")
            for c in cmds[:4]:
                print(f"  {c}")
        print()

    # Standalone skills worth a mention.
    extra = []
    for k in skills.values():
        kf = fit(terms, [(k["name"].replace("-", " "), 3), (k.get("about", ""), 2)])
        if kf >= 4:
            extra.append((kf, k))
    shown = {p["repo"] for *_, p in ranked[:limit]}
    extra = [k for _, k in sorted(extra, key=lambda x: -x[0]) if k.get("repo") not in shown][:2]
    if extra:
        print("Also in the directory (single skills):")
        for k in extra:
            inst = k.get("install") or []
            inst = " then ".join(inst) if isinstance(inst, list) else inst
            print(f"  {k['name']} (github.com/{k['repo']}): {k.get('about', '')}  Install: {inst}")
        print()
    print("Reminder: skills are instructions Claude follows, and some run scripts. Read the repo before installing, "
          "and start with one setup rather than several.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
