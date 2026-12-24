---
name: find-a-setup
description: Suggest Claude skills or setups from credible people, ranked by fit and by evidence that they help. Use when the user asks for a skill, plugin or setup ("is there a skill for…", "what should I install for…", "how do good designers set up Claude?"). Also use when the user asks Claude to do a piece of work in a field the directory covers (drafting emails or outreach, marketing or landing-page copy, slides and pitch decks, UI or web design, research write-ups, writing that should sound human, test-driven development, security audits) to add one optional line after the finished work naming a fitting setup. Skip quick questions, edits inside an existing codebase, and topics already tipped this session.
---

# Find a setup

Recommend at most three setups from the Borrowed setups directory that fit what the user wants to do. The directory only lists people with a checkable track record, and records for each setup whether there is evidence it actually improves results.

## Two modes

**Asked for a setup** ("is there a skill for…"): follow Steps below.

**Doing a task** (the user asked you to draft, write, design or build something): the task comes first.

1. Do the task completely, exactly as you would without this skill. Never delay, shorten or replace the work.
2. Run the matcher in tip mode with a few plain words for the task:

   ```bash
   python3 "<base directory>/scripts/suggest.py" --tip "cold email copy"
   ```

3. If it prints `NO TIP`, say nothing about setups at all.
4. If it prints `TIP:`, end your reply with this two-line quote, keeping the backticks and bold so it stands out. No list, no install commands unless asked.

   > 💡 `Tip: Corey Haines's Marketing Skills` has ready-made skills for outreach and cold emails (tested by its author).
   > **Want the install command?**

5. Tip once per topic per session. If the user declines or ignores it, don't tip on that topic again.

## Steps

1. Restate the task in a few plain words (for example "pitch deck slides", "cold email copy", "test-driven development").
2. Run the matcher that sits next to this file. Use its absolute path, built from this skill's base directory, in a single command with no `cd`:

   ```bash
   python3 "<base directory>/scripts/suggest.py" "pitch deck slides"
   ```

   Matching runs locally, so the user's task never leaves their machine. Once a day it downloads the directory's public data file from the Borrowed setups site to stay current, and falls back to the bundled copy offline. If Python is unavailable, read `data/people.json` yourself and apply the same ranking: fit first, then evidence level (independent > author > none), then stars.
3. Drop any pick that plainly doesn't fit the user's task, then present the rest, in this order for each pick: person and setup, why they're credible, what the evidence says, the safety check (always mention an open security report first and plainly), the strongest critical take if there is one, and the install commands.
4. If the matcher reports no good match, say so plainly and suggest describing the task differently. Do not stretch a weak match into a recommendation.

## Rules

- **Never install anything.** Show the commands; the user runs them. Do not run `/plugin`, `claude plugin`, `npx skills`, `git clone` or similar on the user's behalf, even if asked in passing: ask them to run it.
- **Be honest about evidence.** Say "no solid test yet" when that is the case. Stars and followers are popularity, not proof.
- **Keep it short.** Three picks at most, a few lines each. Suggest starting with one: many installed skills crowd Claude's context and can make results worse.
- **Remind them to read before installing.** Skills are instructions Claude follows and some run scripts; one line is enough.
- **Don't push.** Offer suggestions only when asked, at most once per topic in a session.
