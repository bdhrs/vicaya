---
name: vicaya-improve
description: Process accumulated run retrospectives in runs/ into the prioritized improvement backlog (runs/TODO.md), apply channel tuning, archive processed runs, and present the top 5 issues for the user to pick one to work on. Invoke when the user types /vicaya-improve or asks to "process the runs", "triage run feedback", or "what should we improve next".
---

# Vicaya improvement loop

Turn run retrospectives into prioritized skill improvements. Every `/vicaya`
run writes a retrospective to `runs/<timestamp>.md`; this skill compiles them
into `runs/TODO.md`, archives them, and hands the user a ranked shortlist.

All paths are relative to the vicaya project root (the directory containing
`runs/` and `skill/`).

## Preflight — pull both repos

Before anything else, run:

```bash
uv run scripts/sync_repos.py
```

Best effort: it reads `VICAYA_VAULT_PATH` from `.env`, pulls this repo and `$VICAYA_VAULT_PATH/Vicaya/`, skips missing/non-git/mid-merge/detached/no-remote directories, and prints a `warning:` instead of failing when offline — relay that line to the user. Canonical description: `skill/vicaya/SKILL.md` → *Preflight — pull both repos*.

## Phase 1 — Inventory

List unprocessed runs: every `runs/*.md` except `TODO.md` and `DONE.md`. If there are none,
report "no unprocessed runs", show the current top 5 from `runs/TODO.md`
(Phase 6), and stop.

Read `runs/TODO.md` in full before extracting anything — you need the existing issue list to dedupe against. Finished issues are in `runs/DONE.md`. Do not read that file whole: `grep` it for the component or issue number of each finding, so a regression is still recognised.

## Phase 2 — Extract (batched, compaction-safe)

Create a working file `temp/run-triage-<YYYYMMDD>.md`. Process runs in
batches of ~15 files. For each batch, read the files and append to the
working file, then move to the next batch. Never hold extraction results
only in context.

From each run, extract:

- **Findings**: every Retrospective bullet with `Scope: global`. Record as
  `- <run-id> [TAG] <one-line summary of evidence + proposed fix>`.
  Skip `Scope: local` items and empty bullets ("Evidence: nothing").
  `[POSITIVE]` globals go under a separate `## Working well` heading —
  they are preserve-signals, not issues.
- **Suggestions**: every `Suggest:` line under `## Improvement suggestions`,
  merged with the finding it belongs to.
- **Channel tuning**: any promote/demote action, and the names of new
  probationary channels (to tally repeat sightings).

Runs with non-standard format (older or hand-named files): extract whatever
maps onto the categories above; don't force the template.

## Phase 3 — Merge into runs/TODO.md

**Staleness gate first.** The vicaya skill changes fast — features get
removed, renamed, or rewritten between runs, so old findings are often
about code that no longer exists. Before merging anything:

1. Run `git log --oneline --since=<date of oldest unprocessed run>` to see
   what changed while these runs accumulated.
2. For each finding, check the component it names against the current
   codebase (helper subcommands, SKILL.md sections, tools/). If the
   component was removed or rewritten after the run's date, **drop the
   finding** with a one-line note in the working file ("stale: Calibre
   removed in 888be14"). If a fix commit postdates the run, drop it too —
   unless a *newer* run re-reports it, which means the fix didn't take.
3. Apply the same check to existing Remaining items in TODO.md whose
   evidence is entirely older than a relevant refactor: mark them
   `(stale — verify)` or drop with a note rather than letting dead issues
   inflate the backlog.

Recency outranks raw frequency: one finding from yesterday's run beats the
same complaint in five runs that predate a rewrite of that area.

Then, for each surviving finding, in order:

1. **Matches a Done item** → check the run's date against when the fix
   landed. If the run postdates the fix, this is a **regression**: move the
   issue back to Remaining at High severity, tagged `REGRESSION`, with the
   run IDs as evidence. If it predates the fix, drop it.
2. **Matches a Remaining item** → append the run ID to its evidence and
   bump its count.
3. **New** → give it the next free issue number, then sort by evidence:
   **2+ runs reported it** → add it under the right severity section.
   **Exactly 1 run** → **it is not an issue yet**: park it (user rule,
   2026-08-14 — one run's report is a hypothesis, not a pattern, and this
   applies to every severity). Add it under `### Parked` in the
   single-sighting population, recording its would-be severity so a second
   sighting revives it in the right band. Its evidence line stays
   `(seen in 1 run: <id>)`.

Every Remaining issue must carry an evidence line:
`(seen in N runs: <id>, <id>, …)` — list at most 5 IDs, then `+K more`.
Frequency is the primary priority signal within a severity band.

Severity guide: High = wrong results reach the user or a phase cannot
complete; Medium = workaround exists but costs time/context every run;
Low = cosmetic, rare, or environment-specific.

Add `[POSITIVE]` patterns worth keeping to a short `## Working well —
preserve` section (create it if absent; merge duplicates).

Update the "Notes for the next session" section if the new evidence changes
the picture; otherwise leave it.

## Phase 4 — Apply channel tuning

In `data/youtube_channels.md`:
- Apply every explicit promote/demote action from the runs.
- For probationary channels seen in 3+ runs with consistently relevant
  results, propose promotion to the user later (note it in the Phase 6
  summary); don't auto-promote on sightings alone.

## Phase 5 — Archive

Only after `runs/TODO.md` is written and saved: `mv` every processed run file into `runs/processed/`. Use plain `mv`, not git commands. Do not move `TODO.md` or `DONE.md`. Git tracks `runs/processed/` and the repo is public, so in each moved file delete any line that holds the exact user question, whatever its field is called (`question_original:`, `original_question:`, `question:`), delete any email address, and replace each home-folder path with `~`. Delete the `temp/run-triage-*.md` working file.

## Phase 6 — Present top 5 and pick

Rank the Remaining issues by: severity band first, then run-count weighted
toward recent runs (post-refactor reports count full, older ones less), with
a tie-break bonus for quick wins (small, self-contained fixes). Issues
marked `(stale — verify)` rank below everything verified. Items under
`### Parked` and `### Content-specific guidance` are never ranked or
presented as pick candidates. A parked single-sighting item surfaces again
only when a *second, independent* run reports it — at which point pull it
back into the ranked list at its recorded severity, with both run IDs as
evidence. Present a table:

| # | Issue | Severity | Runs | Why now |

Below the table, report in one or two lines: runs processed, new issues,
regressions, channel-tuning actions applied.

Then ask the user to pick one (AskUserQuestion, top 4 as options with the
"Why now" as description; the 5th and the rest are reachable via Other).
Write every option description in plain English, not code-speak: describe
what went wrong and what the fix does as you would to a non-programmer —
no flag names, function names, file paths, or jargon in the descriptions
(the issue number in the label is enough for cross-reference). The user
has asked for this explicitly; a technical description forces them to ask
for a translation before they can pick.

**Before implementing — test the hypothesis, don't just apply it.** A run's
`Cause:`/`Fix:` text is one agent's in-the-moment guess, not a verified
diagnosis. Before writing the fix:

1. Trace the actual mechanism yourself — read the real code/SKILL.md section
   the finding names. Don't implement a proposed fix on the strength of the
   retrospective's prose alone.
2. Check whether a fix that landed *after* that run already covers it at a
   different layer. Don't assume "sounds similar" means "same mechanism" —
   confirm it, e.g. by reading the intervening commit, before either
   dropping the issue as stale or re-fixing something already fixed.
3. If the run attributes the cause to something outside this repo (harness
   behavior, platform quirk), confirm there is genuinely no lever in this
   codebase before settling for a doc-only mitigation — don't default to
   "just document it" without first checking whether the mechanism is
   actually ours to fix.

4. Read the existing tests of the function you plan to change, not only its code. A test named for a past failure records a decision. Issue 161 proposed borrowing a footnote from the line above a quote; a test already existed for the case where that paired a DN16 quote with an MN136 footnote. A proposal that reverses such a test goes to the user as a conflict, before the "yes/no" question states what the change will do.

Then work on the chosen issue in the normal way.

## Phase 6b — Test the fix with other models (after the unit tests pass)

Unit tests show the code works. They do not show that an agent following the skill text uses it correctly. Before the completion report, run the change past other models on a small task where the changed behaviour matters.

1. Build a fixture in the session scratchpad, never in the repo. Copy real data into it (real canon paragraphs, real tool output), not invented text. Run the real tool on it once and keep the output.
2. Write one prompt file per arm. Arm A holds the old skill text and old tool output. Arm B holds the new text and new output. If the old behaviour cannot be rebuilt, run only arm B and say so. Each prompt ends with a task whose answer is a file or a command, and says "return only the corrected text".
3. Run each prompt on three models, at least three runs each for the pi ones: `pi -p --mode json --provider deepseek --model deepseek-flash --thinking off --tools read -nc -ne -ns --no-session @prompt.txt "<one line>" < /dev/null`, the same with `--provider zai --model glm-5.3-flash`, and one Claude Haiku subagent through the Agent tool. Start from the scratchpad, not the repo. Give the models no shell tool: they return text and you run it. Wrap every pi call in `timeout`.
4. Tell every subagent: no git, no writes outside its one output file, never open a `.env`, run no shell command. Afterwards list the project folder for stray files.
5. Score by running the real tool on what each model returned. Report counts per model and arm with n. Three runs cannot show a small difference, so say "no difference detectable" when that is the case. Read every output that went wrong: a model that attaches the wrong footnote is a finding about the design, not noise.
6. Record the result in the Done row for the issue.

Skip this phase when the change is a pure refactor or cannot affect how an agent reads the skill or the tool output.

## Phase 7 — Close the loop (automatic, do not wait to be asked)

Finishing the fix INCLUDES the TODO bookkeeping. As soon as the fix is
implemented and its tests pass — before reporting completion to the user —
update `runs/TODO.md` in the same breath:

1. Move the issue from Remaining in `runs/TODO.md` to the top of the Done table in `runs/DONE.md`, with the commit
   subject (use the proposed subject if not yet committed).
2. If only part of the issue was fixed, move the fixed part to Done and
   leave the residue as a new numbered issue with the unfixed sub-points
   and their original run-ID evidence.
3. Re-read "Notes for the next session" and fix any line that still
   describes the issue as pending.

The completion report to the user must mention that TODO.md and DONE.md were updated.
Never end the session with a fixed issue still listed under Remaining.

The completion report must end with a ready-to-use commit block (do NOT
run any git commands — the user commits):

1. **Commit message** — one short GitHub-friendly subject line,
   conventional-commit style (`fix:`/`feat:`/`docs:` …, ≤72 chars,
   imperative mood). Use the same subject recorded in the Done table.
   **Never write a `#` followed by a number** in the subject or the
   description: GitHub turns `#158` into a link to issue 158 or pull request
   158. Leave the number out, or write `issue 158`. The same goes for the
   subject text recorded in the Done table.
2. **Commit description** — bullet points, as many as needed. Each bullet
   ≤72 characters so it never wraps, one clause only — no "and"-chains,
   semicolons, or parentheticals. Go down the page, not across it. Include
   before/after numbers only if measured.
3. **Changed files** — a plain list of every file created, modified, or
   moved this session (including `runs/TODO.md`, `runs/DONE.md` and archived runs).

## Style rules for TODO.md

- The `## Done` table lives in `runs/DONE.md`, newest row first.
- Keep the existing structure of `TODO.md`: `## Remaining — prioritized`
  with High/Medium/Low subsections, a `### Parked` subsection (two
  populations: single-sighting findings parked at birth per the Phase 3
  rule, and dormant items with real historical evidence), `## Working well — preserve`, `## Notes for the next session`.
- One issue = one bold-numbered paragraph, concrete fix suggestion included
  when the runs propose one.
- Never delete an issue without moving it to Done or noting why it was
  dropped (e.g. "predates fix", "duplicate of #N").

## Pruning the backlog — every severity, not just Low

A backlog only stays trustworthy if stale items get removed, not just
accumulated, and staleness isn't a Low-severity-only problem — a Medium item
can sit unpruned just as easily (e.g. a "standing direction" issue whose text
still names a concrete instance as pending when that instance closed weeks
ago). During Phase 3 (or whenever the user asks for a cleanup), sort *every*
Remaining item, High through Low, into one of three buckets:

- **Delete (move to Done as `dropped`)** — the item has *no remaining actual
  evidence*: a single sighting that traces back to one old run and never
  recurred across dozens of later runs, an item explicitly logged as
  "no demand" over a large sample, a friction that a later workflow change
  resolved in practice even though nobody wrote a fix for it, or a "standing
  direction" item whose every named concrete instance has already closed (so
  it currently points at nothing real, even if the general category could
  recur later — that's what Park is for). Check the archived run file before
  deleting (`grep` the term across `runs/processed/`) so the deletion is
  evidenced, not just a guess. If an item cites another issue number as its
  live evidence, check that cited issue's *current* status in `runs/DONE.md`
  before trusting the citation — it may have closed since the citing item's
  text was last touched.
- **Park (move to `### Parked — minor, revive only if it resurfaces`)** —
  two populations. First, single-sighting findings parked at creation by
  the Phase 3 rule (one run's report is a hypothesis, not a pattern) —
  revive on the second sighting at the recorded severity, nothing more
  needed. Second, dormant items with *real historical evidence* (multiple
  runs, or a clearly described recurring friction, or a standing design
  direction likely to spawn new concrete instances later) but nothing
  currently live: demand is dormant (often tied to a specific environment,
  e.g. macOS-only, that isn't being exercised right now), or every
  previously-named instance has closed.
  Keep a corrected one-line summary — don't carry forward a stale claim just
  because it's shorter to copy than to fix; drop it from Phase 6 ranking
  (Parked items are never presented as pick candidates) until a new run
  reports the same thing, at which point pull it back into the ranked list
  at its original severity with the new run ID as fresh evidence.
- **Keep ranked** — everything else: concrete, evidenced, and either
  actionable now or genuinely still-relevant guidance.

This is the same discipline as the hypothesis-testing rule in Phase 6 — a
backlog item is a claim too, and an unverified one shouldn't sit in the list
forever just because nobody looked closely enough to remove it.
