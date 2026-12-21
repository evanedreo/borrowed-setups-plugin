---
name: find-a-setup
description: Suggest Claude skills or setups from credible people for a task, ranked by fit and by evidence that they help. Use when the user asks for a skill, plugin or setup ("is there a skill for…", "what should I install for…", "how do good designers set up Claude?", "find me a setup for pitch decks"), or asks what experienced people use for a kind of work. Do not use for ordinary requests to just do a task.
---

# Find a setup

Recommend at most three setups from the Borrowed setups directory that fit what the user wants to do. The directory only lists people with a checkable track record, and records for each setup whether there is evidence it actually improves results.

## Steps

1. Restate the task in a few plain words (for example "pitch deck slides", "cold email copy", "test-driven development").
2. Run the matcher that sits next to this file. Use its absolute path, built from this skill's base directory, in a single command with no `cd`:

   ```bash
   python3 "<base directory>/scripts/suggest.py" "pitch deck slides"
   ```

   It reads `data/people.json` and `data/skills.json` locally. It makes no network calls, so the user's task never leaves their machine. If Python is unavailable, read `data/people.json` yourself and apply the same ranking: fit first, then evidence level (independent > author > none), then stars.
3. Drop any pick that plainly doesn't fit the user's task, then present the rest, in this order for each pick: person and setup, why they're credible, what the evidence says, the safety check (always mention an open security report first and plainly), the strongest critical take if there is one, and the install commands.
4. If the matcher reports no good match, say so plainly and suggest describing the task differently. Do not stretch a weak match into a recommendation.

## Rules

- **Never install anything.** Show the commands; the user runs them. Do not run `/plugin`, `claude plugin`, `npx skills`, `git clone` or similar on the user's behalf, even if asked in passing: ask them to run it.
- **Be honest about evidence.** Say "no solid test yet" when that is the case. Stars and followers are popularity, not proof.
- **Keep it short.** Three picks at most, a few lines each. Suggest starting with one: many installed skills crowd Claude's context and can make results worse.
- **Remind them to read before installing.** Skills are instructions Claude follows and some run scripts; one line is enough.
- **Don't push.** Offer suggestions only when asked, at most once per topic in a session.
