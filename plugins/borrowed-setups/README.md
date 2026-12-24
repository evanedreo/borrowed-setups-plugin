# Borrowed setups for Claude Code

Ask Claude for a skill or setup for a task, and get two or three credible options from the Borrowed setups directory. Each comes with who made it and why they're worth listening to, whether there's evidence it actually helps, a safety check of the repo, the strongest criticism, and the install commands.

## Install

In a terminal:

```bash
claude plugin marketplace add evanedreo/borrowed-setups-plugin
claude plugin install borrowed-setups@borrowed-setups
```

Then start a new Claude Code session: sessions already open keep the old version. It works in the Claude Code terminal and in the desktop app's Code tab, not in regular Claude chats.

## Use

Just ask, for example:

- "Is there a skill for making pitch decks?"
- "What should I install for test-driven development?"
- "How do good designers set up Claude?"

It also helps while you work. When you ask Claude to do something a listed setup is built for, such as drafting an outreach email, making a blog post sound human, or designing a landing page, Claude does the task in full and then adds one optional line:

> 💡 `Tip: Corey Haines's Marketing Skills` has ready-made skills for outreach and cold emails (tested by its author).
> **Want the install command?**

Tips appear only for a strong match with no open security report. You get at most one tip per setup and two per session, and none for quick questions or everyday coding. To turn tips off, set `BORROWED_SETUPS_TIPS=off` in your environment.

It never installs anything: you run the commands yourself, after reading the repo. Installing many skills at once crowds Claude's context and can make results worse, so add the one or two you actually use.

## Privacy

Matching runs on your computer. What you type is never sent anywhere. Once a day the plugin downloads the directory's public data file from https://evanedreo.github.io/borrowed-setups/ so new people and safety updates reach you without reinstalling. Offline, it uses the copy bundled with the plugin. Set `BORROWED_SETUPS_OFFLINE=1` to never download.

## How it works

1. **Shortlist, on your computer.** A small matcher scores every setup in the directory against your message, using names, tags, skill names and descriptions, plus synonyms, and keeps up to four. Setups with an open security report are never shortlisted.
2. **Claude decides.** The shortlist, with each setup's description, evidence and safety notes, is handed to Claude alongside your message. Claude does your task first. Then it adds a tip only if one setup is clearly built for that kind of work, and otherwise says nothing.

This keeps the judgment with Claude without loading the whole directory into every message, and needs no extra API calls.

## Tests

- `python3 tests/run_tests.py` checks about 100 everyday requests, written in different ways, so that every listed setup lands on the shortlist for the requests it fits. It runs free and offline, and runs on GitHub on every change and daily against the live directory (`--live`).
- `python3 tests/ai_eval.py` runs each request through a real Claude Code session and checks Claude's final tip, or that it gave none. Each session gets an empty folder and no connectors. This uses real usage: about $10 for all 77 requests on Opus 5.6.

Latest AI run (Claude Opus 5.6, 77 everyday requests, December 2026): all 77 passed. The 55 that a listed setup fits got a fitting tip, and the 22 others got none. Claude's judgment varies a little between runs, so expect an occasional miss.

## How suggestions are ranked

1. Fit with the task.
2. Safety: setups with an open security report drop below the rest.
3. Evidence that the setup improves results: tested independently, then tested by its author, then no solid test.
4. GitHub stars, only as a tie-breaker.

## Updating the data

The plugin refreshes the directory from the live site daily, so data changes need no new release. The bundled fallback lives in `plugins/borrowed-setups/skills/find-a-setup/data/`. Refresh it now and then, and bump `version` in `plugin.json` when the code changes. Users get code updates with `claude plugin update borrowed-setups@borrowed-setups`.

Not affiliated with Anthropic or with anyone listed.
