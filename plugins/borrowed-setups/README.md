# Borrowed setups for Claude Code

Ask Claude for a skill or setup for a task, and get two or three credible options from the Borrowed setups directory. Each comes with who made it and why they're worth listening to, whether there's evidence it actually helps, a safety check of the repo, the strongest criticism, and the install commands.

## Install

```
/plugin marketplace add evanedreo/borrowed-setups-plugin
/plugin install borrowed-setups@borrowed-setups
```

## Use

Just ask, for example:

- "Is there a skill for making pitch decks?"
- "What should I install for test-driven development?"
- "How do good designers set up Claude?"

It also helps while you work. When you ask Claude to do something a listed setup is built for, such as drafting an outreach email, making a blog post sound human, or designing a landing page, Claude does the task in full and then adds one optional line:

> Tip: if you write emails like this often, Corey Haines's Marketing Skills setup is built for it (tested by its author). Want the install command?

Tips appear only for a strong match with no open security report. You get at most one tip per setup and two per session, and none for quick questions or everyday coding. To turn tips off, set `BORROWED_SETUPS_TIPS=off` in your environment.

It never installs anything: you run the commands yourself, after reading the repo. Installing many skills at once crowds Claude's context and can make results worse, so add the one or two you actually use.

## Privacy

Matching runs on your computer. What you type is never sent anywhere. Once a day the plugin downloads the directory's public data file from https://evanedreo.github.io/borrowed-setups/ so new people and safety updates reach you without reinstalling. Offline, it uses the copy bundled with the plugin. Set `BORROWED_SETUPS_OFFLINE=1` to never download.

## How suggestions are ranked

1. Fit with the task.
2. Safety: setups with an open security report drop below the rest.
3. Evidence that the setup improves results: tested independently, then tested by its author, then no solid test.
4. GitHub stars, only as a tie-breaker.

## Updating the data

The plugin refreshes the directory from the live site daily, so data changes need no new release. The bundled fallback lives in `plugins/borrowed-setups/skills/find-a-setup/data/`. Refresh it now and then, and bump `version` in `plugin.json` when the code changes. Users get code updates with `claude plugin update borrowed-setups@borrowed-setups`.

Not affiliated with Anthropic or with anyone listed.
