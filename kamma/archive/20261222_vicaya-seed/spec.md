# Spec: `/vicaya-seed` skill (issue #40)

GitHub issue: #40 (https://github.com/bdhrs/vicaya/issues/40)

Inputs: three draft files (a handoff, notes on working by hand, and seven finished prompts), untracked and deleted at finalize.

## Overview

Some old notes are too unclear for `/vicaya`, e.g. "?SN51.20 check the analysis, quite nice definitions". `/vicaya-pre` does not help, because it expects a clear question and reads only the vault. The new skill takes ONE such note, finds what is interesting in it, discusses it with the user, and writes one or more ready `/vicaya` prompts. It never does the research.

## What it should do

Steps 3-5 below are the first version. Later sections change them: the vault check comes first and no longer points to `/vicaya-pre`, and step 5 gives only the number of other leads.

1. Take one note. If given several, ask which one to start with. A file given as background only is never named or cited in any output.
2. Identify the source. If the note names one, read it and check that it contains what the note describes. If the note names none, or the named one does not match:
   - search for the matching source or sources by Pāḷi term, English gloss and theme: first the canon and vault, then commentaries and library if those find nothing
   - list up to 5 candidates, each with its reference, key line and why it fits; if the named source did not match, say why and keep it in the list
   - STOP and let the user choose one or several, ask for another search, or name the source, even if there is only one candidate
   - if nothing fits, say so and ask what the user remembers; never continue on a guess
3. Read the full passage, its commentary and its parallels, then always run these searches: every theme the note names, once by the shortest form of its stock phrase in all the main suttas and once by its most distinctive single word in the same book, both with a raised limit; the passage's own wording elsewhere; and the key term (used but never defined, not the title) in Sanskrit or Chinese. Look through all hits, open only the 2-3 most promising, and keep every other sutta found, unless clearly unrelated, as a lead, grouped into suttas that discuss the theme and suttas that only repeat the stock phrase. Use a time limit, and report any call that fails or times out.
   - **Search widely, check little.** Do not follow up leads or try to solve the puzzle. Go further only if the user says "go deeper".
4. Check the vault by following steps 0-2 of `skill/vicaya-pre/SKILL.md`, then read the findings and gaps of only the one or two closest notes. Skip that skill's depth assessment, verdict and report.
5. Print the source with its key Pāḷi line and translation, the puzzle in 2-3 sentences, 2-3 options, a recommendation, the other leads in one line each, and one question. Then STOP.
6. After the user chooses, write the prompt. No word limit: keep it short by leaving out findings, never by dropping a lead:
   - one main question, with 3-6 main starting places (CST code and paragraph where already known)
   - `Other leads`: every other relevant lead, in the same two groups
   - a request to compare each parallel with the Pāḷi and report differences
   - one hypothesis, marked as one, with a request for evidence against it
   - root text, commentary and interpretation kept apart
   - `Build on [[note]]`, saying what not to repeat, only for notes the agent has opened; other existing notes are listed as leads
   - unchecked references marked "confirm", not checked in advance
   - split in two, with the order stated, if one question depends on another
7. Print the full prompt in the reply itself, not only in command output, and add it to the queue with its status and dependencies.

## Same shape as the other small skills

- Frontmatter, then the standard "Preflight — pull both repos" block. All seven smaller skills carry this same block, so it is copied as they do.
- Then what the skill does NOT do, a short relationship section, the steps and the rules.
- (Replaced by "Short search output" below: the skill now carries its own commands.) As in `/vicaya-quick`, general details (paths, helper arguments, return shapes, failures) are not repeated. The skill names the sections of `skill/vicaya/SKILL.md` to read.
- The vault check is the one thing taken from `/vicaya-pre`.

## Lessons built in

- The lessons section of `work-on-notes.md` is still an empty placeholder. These come from its rules and from the handoff's lessons.
- Every helper call gets the prefix `VICAYA_SCRATCH=/dev/null/none`, including those borrowed from `/vicaya-pre`, which does not use it. Otherwise results land in a live run's dossier.
- `search-canon` covers only the main sutta texts by default, so commentary needs `--books '*_att'`.
- If `get-paragraph` finds nothing in a commentary, the number may be a range (`1015-6`), so use `search-canon`.
- "No parallel" in the vault may mean only no Āgama parallel. Sanskrit treatises can still be close.
- Say what was checked, what is from memory and what is a guess.
- Never put the helper command in a shell variable: zsh does not split it, and every call fails.

## Verified and assumed

- Verified: the helper commands exist; `just sync` links every folder in `skill/` automatically; `tests/test_just_sync.py` picks up new skills without edits.
- Verified: the handoff's file list misses `kamma/tech.md` and the four hand-made link lists in `README.md`.
- Assumed: one parallel round is enough for good options. The trial in phase 2 tests this.
- Trial result (2026-12-22): the first round missed AN 5.28 and the Śrāvakabhūmi, because it searched Sanskrit for the sutta title and had no search for parallel wording. Step 3 changed accordingly. Haiku still missed both sources; Sonnet found both. Known limit: run this skill on Sonnet or stronger. (Superseded in part by "Simplification" below.)

## Done when

- A fresh agent given the SN 51.20 note stops with options and writes no prompt until answered.
- Given a note with no source, or with a wrong one, it lists candidates and waits for a choice before going on.
- After an answer, it produces a prompt that meets step 6 and a correct queue entry.
- The user judges the shorter prompt good enough, on a new old note and on SN 52.1 compared with prompt 8.
- No research dossier or vault note is changed by the skill, apart from the normal `git pull`.

## Simplification (approved by the user, 2026-12-22)

Source: the user's feedback after the SN 52.1 session. The skill did research that `/vicaya` repeats: prompts 8 and 9 have 746 and 656 words, against 61-418 for prompts 1-7. Steps 3-7 above are already changed.

- Differs from the feedback: the wording search stays, because it was added after a trial missed AN 5.28; and "no parallel found" does not trigger a Sanskrit or Chinese search, because it is too common.
- **Check dropped on purpose:** the trial no longer requires finding AN 5.28 or the Śrāvakabhūmi. That check rewarded digging. The user's judgement of the prompt replaces it.
- Accepted risk: the short look can miss a find such as DA 18, which is left to `/vicaya`.
- Uncertain: the 250-word limit. Only one queued prompt (3, 239 words) has been run.
- Prompts already in the queue stay as they are.

## Middle ground (approved by the user, 2026-12-22)

The user's rule: reduce the skill wherever possible, but **never at the cost of valuable content**. This replaces the parts of "Simplification" that conflict with it; steps 3-6 above are already changed.

- Why: in the first trial of the short version, SN 52.1 missed SN 52.14. The agent searched the "external" theme but not the "reading mind" theme.
- Back in: a Sanskrit or Chinese search every time. New: one search per theme, and a list of one-line leads.
- Still cut: checking references in advance, following up every hit, and findings inside the prompt.
- The 250-word limit is removed.
- **The dropped check is restored:** SN 51.20 must lead to AN 5.28 and the Śrāvakabhūmi. For SN 52.1 it is SN 52.14 and DN 28.
- Fallback: if a known find is still missed after one round of fixes, restore the fuller reading of the first version and keep only the safe cuts.
- Three later fixes (approved 2026-12-22): search each theme also by a single word; keep every sutta found as a lead; "do not repeat" only for opened notes. Reason: SN 47.3 carries the main conclusion of the live research on prompt 8, but no trial prompt named it. Phrase searches miss it because it reads *bahiddhā vā citte*.
- Canon-wide theme search and two lead groups (approved 2026-12-22): with same-book searches, an SN 52.1 prompt missed DN 28, which earlier runs had only remembered. The default result limit also cuts hits off. This is tried before the fallback above, because the first version had no theme search and would not reliably find DN 28 either. If SN 52.1 still fails, stop adjusting and let the user choose.
- **Accepted by the user (2026-12-22)** although SN 52.1 passed only one of its two last runs. One wording change was added: use the shortest form of the stock phrase, because the failed run searched a longer form that DN 28 does not contain. Checked by running the search, not by a new agent trial. Known limit: which texts are found still depends on the words an agent picks.
- Limit: this shows that known finds are kept, not that nothing can be missed.

## No note given (requested by the user, 2026-12-22)

`/vicaya-seed` alone checks every queued prompt and suggests what to research next.

- For each row not marked `done`, it looks for a vault note whose question matches the prompt, because rows are not updated automatically.
- It prints all prompts in two groups only, Finished and Not finished (the user found a third group confusing), suggests one open prompt whose dependency is met, and prints that prompt in full.
- It marks finished rows `done` with a link to the note by itself, without asking (user's request), and says which. If unsure, the prompt stays not finished. It then stops, and never starts `/vicaya`.

## Short search output (approved by the user, 2026-12-22)

Source: the user's feedback after a second session. Changes the output the agent reads, not which searches it runs.

- **`--brief`** on `search-canon`, `search-sanskrit`, `search-chinese` and `search-vault`: plain text, one line per hit, centred on the match, grouped by book, text or note. It says when the limit was reached. No canon, Sanskrit or Chinese hit is dropped; for the vault it shows the first 3 lines per note and counts the rest.
- Why: measured on searches like those for AN 9.41, `--quiet` gives 108 KB where one line per hit gives about 30 KB. `--quiet` also shows the start of a paragraph, so the match itself was visible in only 2 of 23, 17 of 65 and 23 of 48 canon hits.
- **Commands in the skill:** `vicaya-seed` carries the few commands it needs, so it no longer sends the agent to `skill/vicaya/SKILL.md` or `skill/vicaya-pre/SKILL.md` (about 50 KB together).
- This replaces two earlier decisions: "no new Python code", and pointing to the other two skills for helper details and the vault check.
- Not done: a subagent (the saving left is too small for the risk of losing small details), a separate search script (the agent can already run searches in parallel), and any change to `--quiet` or `/vicaya`.
- After the first AN 9.41 trial missed both known leads, the skill also asks to search the passage's repeated formula, and to repeat any canon or Sanskrit search that stopped at its limit.
- Prompt length stays as decided in "Middle ground": no limit, no lead dropped.

## Feedback from sessions three to five (approved by the user, 2026-12-24)

- The vault check now comes before the searches, as step 3, and reading and searching is step 4. All searches still run in full, so that a closest note does not narrow them. If a note already answers the user's note, step 5 says so.
- A sutta is never named from a paragraph code without `resolve-citation`; "confirm" is not enough. Reason: MN 95 was given for a paragraph of MN 136.
- Step 5 is about 25 lines, with only the number of other leads. All leads still go into the prompt.
- Private sources are never named, nor the people in them.
- A debate can be the source. Notes added on `sutta-numbers`, ranges and long output.
- The passage's repeated formulas are searched one by one (the cause of the SN 40 miss).
- The no-note mode reads the table, then only the open prompts.
- `/vicaya` marks its own queue row `done`, if the queue exists. This replaces "no changes to `/vicaya`" and "status updates made by `/vicaya` itself" below.
- Not done, for lack of evidence: an "Added" date column, a search for newer notes, an ordering rule, an archive file. Not needed: adding "confirm" marks in no-note mode; the one listed reference still in an open prompt is marked.

## Not included

- New Python code other than `--brief`, changes to `/vicaya` (except the queue row) or `/vicaya-pre`, batch processing, and running the seven prompts.

## Decisions approved by the user (2026-12-22)

1. **Where finished prompts are saved.** `data/research-queue.md`, ignored by git. The handoff suggested a tracked file, but this repo is public and the skill is shared, so a tracked file would mix everyone's private queues. Cost: the queue does not sync between machines.
2. **Your seven finished prompts.** Copy them from the draft prompts file into the new queue. The whole draft folder is deleted when the thread is finalized, as you asked.
3. **Who marks a prompt done.** You, or the agent when you tell it. `/vicaya` is not changed. (Extended later: the no-note mode also marks finished rows, see "No note given", and since 2026-12-24 `/vicaya` marks its own row.)
4. **How much to read before the first reply.** The short reading in step 3 above, with no sub-agents, web or library search. The exception is finding a missing source (step 2). Deeper reading follows your choice.

Settled: the name comes from your request, and "is it worth the upkeep" by the repo owner's "Sure add it" on the issue.
