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

It only speaks up when you ask about skills or setups. It never installs anything: you run the commands yourself, after reading the repo.

## Privacy

Matching runs on your computer against a copy of the directory bundled with the plugin. Your task description is not sent anywhere.

## How suggestions are ranked

1. Fit with the task.
2. Safety: setups with an open security report drop below the rest.
3. Evidence that the setup improves results: tested independently, then tested by its author, then no solid test.
4. GitHub stars, only as a tie-breaker.

## Updating the data

The directory lives in `plugins/borrowed-setups/skills/find-a-setup/data/`, copied from the site's `data/people.json` and `data/skills.json`. Copy them again and bump `version` in `plugin.json` when the directory changes.

Not affiliated with Anthropic or with anyone listed.
