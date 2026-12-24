# Plan: `/vicaya-seed` skill (issue #40)

GitHub issue: #40 (https://github.com/bdhrs/vicaya/issues/40)

Read `spec.md` first; step numbers below refer to its "What it should do" section. Commit only when the user asks.

## Architecture decisions

- One instruction file, no code: existing helpers cover every search.
- Point to sections of `/vicaya` for helper details, and to `/vicaya-pre` for the vault check. Copy only the standard preflight block.
- Target under 100 lines for the skill file. (Changed during phase 1: 121 lines, 133 after the trial fixes; the preflight block and queue format take about 30, and cutting them or cramming lines would make the skill worse.)

## Phase 1: Skill and registration

- [x] Write `skill/vicaya-seed/SKILL.md` from the spec, in the shape of `skill/vicaya-quick/SKILL.md`.
  → verify: about 135 lines at most; every helper and option named in it appears in that helper's `--help`; no vault-check commands are copied; the preflight block matches `/vicaya-pre` word for word; every section it points to exists
- [x] Add `data/research-queue.md` to `.gitignore`. The skill creates the file on first use, with the table format from `prompts.md`.
  → verify: `git check-ignore data/research-queue.md` prints the path
- [x] Add `config/opencode/commands/vicaya-seed.md`, modelled on `vicaya-pre.md`.
  → verify: only the description, argument and skill path differ
- [x] Update `README.md` (a short description, two link lists, two check lists), `kamma/project.md` and `kamma/tech.md`.
  → verify: `grep -c vicaya-seed README.md` gives at least 5, and both kamma files mention it
- [x] Phase check: run `uv run pytest tests/test_just_sync.py`.
  → verify: all pass

Phase 1 complete: `tests/test_just_sync.py` 2 passed.

## Phase 2: Trial through the real skill

- [x] Run `just sync`. It adds links in the skill and command folders of each agent installed on this machine, and removes this repo's dead links.
  → verify: `~/.claude/skills/vicaya-seed/SKILL.md` and `~/.agents/skills/vicaya-seed/SKILL.md` open
- [x] List `data/scratch/`, then give a fresh Haiku agent the skill and the SN 51.20 note, and tell it not to read the draft inputs.
  → verify: it stops with a source, puzzle, 2-4 options, recommendation and one question; it writes no prompt; it finds the commentary and at least one of AN 5.28 or the Śrāvakabhūmi passage
- [x] Answer it with one option, then compare its prompt with prompt 5 in `prompts.md`.
  → verify: every point of step 6 is met, each `[[note]]` exists, and the queue has one correct entry
- [x] Repeat the start with two fresh agents: "as before, so after: what does it mean?" (no source) and "MN 10: as before, so after" (wrong source).
  → verify: both list candidates that include SN 51.20, then stop for a choice; the second says why MN 10 does not match
- [x] Fix the skill wherever the trial failed, and repeat the failed part.
  → verify: the failed check now passes
- [x] Clean up: remove the trial entry, then copy in the seven prompts.
  → verify: the queue has seven rows and seven prompts, and `data/scratch/` has no files or changes caused by the trial

Trial record (2026-12-22, Haiku):
- SN 51.20 start, 3 runs: stops correctly and finds the commentary; FAILS the "AN 5.28 or Śrāvakabhūmi" check after two skill fixes. Not tuned further; check left as written.
- No-source and wrong-source runs: pass.
- Prompt and queue (run 3): queue correct, layers and hypothesis handled; `[[note]]` missing as a wikilink, remarks to the user inside the prompt, AN 5.28 / Śrāvakabhūmi / practice part absent compared with prompt 5. Two wording fixes made, not retested.
- No vault note or research dossier changed by the trial; trial queue removed.
- Seven prompts not yet copied, so a retest cannot read the answer from the queue.

Sonnet rerun (2026-12-22, approved by the user after the Haiku failure):
- SN 51.20 start: all checks pass, including AN 5.28 and the Śrāvakabhūmi.
- Prompt and queue: every point of step 6 met, all six `[[note]]` links exist, queue entry correct. No skill change needed.
- The Haiku failure above is a known limit: Haiku picks a weaker key term.
- Trial entry removed; queue is now a byte copy of `prompts.md` (7 rows, 7 prompts). No vault note or dossier changed by the trial.

Phase 2 complete.

## Phase 3: Simplify the skill (from the user's feedback, approved 2026-12-22)

See "Simplification" in `spec.md`. The "AN 5.28 or the Śrāvakabhūmi" check in phase 2 is dropped for this version, by the user's decision; the phase 2 records stay as history.

- [x] Edit `skill/vicaya-seed/SKILL.md` to match steps 3-7 of the spec, with the zsh warning.
  → verify: no longer than before (137 lines); no old wording left; every helper option named exists; `uv run pytest tests/test_just_sync.py -v` passes
- [x] (Stopped after the options; replaced by phase 4) Trial on a new old note, SN 48.42, with a fresh Sonnet agent.
  → verify: it stops with 2-3 options; after an answer, the prompt is about 250 words at most and is printed in the reply; the user judges it good enough
- [x] (FAILED: missed SN 52.14; replaced by phase 4) Trial on SN 52.1 (`?SN52:1 internal external and reading mind`) with a fresh Sonnet agent told not to read the queue, the feedback notes, `spec.md` or `plan.md`.
  → verify: the user compares the prompt with prompt 8 and judges whether anything important is lost

Phase 3 trial record (2026-12-22, Sonnet): both stopped correctly with 3 options. SN 48.42: no Sanskrit, 2 extra passages and 2 vault notes opened. SN 52.1: missed SN 52.14. No prompt was written in either; the queue was not touched.

## Phase 4: Middle ground, "search widely, check little" (approved 2026-12-22)

See "Middle ground" in `spec.md`.

- [x] Edit the skill to match steps 3-6 of the spec.
  → verify: no wording left from the short version that conflicts with the spec; about 150 lines at most, since searches and the leads list came back; `uv run pytest tests/test_just_sync.py -v` passes
- [x] Four trials with fresh Sonnet agents: SN 51.20 twice and SN 52.1 twice. They may not open `kamma/` or the queue. Each is answered with its own recommended option, and prints its prompt without saving it.
  → verify, in **every** run: the prompt names AN 5.28 and the Śrāvakabhūmi (SN 51.20), or SN 52.14 and DN 28 (SN 52.1). Also record the searches run, passages opened and prompt length
- [x] (Not needed: all four runs passed) If any run fails: one round of fixes, then repeat both runs of that note. If it still fails, use the fallback in the spec.
  → verify: all runs pass, or the fallback is in place
- [x] Add the three fixes (see "Middle ground" in the spec).
  → verify: the skill has at most 155 lines; `uv run pytest tests/test_just_sync.py -v` passes
- [x] (SN 52.1 failed; continued below) Two more trials with fresh Sonnet agents: SN 52.1 and SN 48.42 (not used to design the fixes). They may not open `kamma/`, `data/` or vault notes dated 2026-12-22.
  → verify: the SN 52.1 prompt names SN 47.3, SN 52.14 and DN 28; the SN 48.42 prompt names MN 43, MN 108 and AN 5.38, the other suttas that a search for *paṭisaraṇa* returns; no "do not repeat" for an unopened note
  Result so far: SN 52.1 FAILED. It has SN 47.3 and SN 52.14 but not DN 28; in the two earlier runs DN 28 came only from memory. The theme searches cover only the same book, and DN 28 is in another one. SN 48.42 PASSED: MN 43, MN 108 and AN 5.38 (given as s0403m1_mul para 38, number to confirm) are in the prompt, and "do not repeat" is used only for the two opened notes.
- [x] Search themes in all the main suttas, and split the leads into two groups (see "Middle ground" in the spec).
  → verify: the skill has at most 160 lines; `uv run pytest tests/test_just_sync.py -v` passes
- [x] (DN 9 passed; SN 52.1 passed once, failed once, so the test FAILED; the user decides) Three trials with fresh Sonnet agents: SN 52.1 twice, and `?DN 9.3 poṭṭhapādasuttaṃ stoping constructing world by making sanna` once. Same limits as the last two trials.
  → verify: both SN 52.1 prompts name SN 47.3, SN 52.14 and DN 28, and DN 28 was returned by a search the agent ran; the DN 9 prompt names DA 28 and at least one of MN 140 and MN 121. If SN 52.1 fails, stop adjusting and let the user choose
  Result: DN 9 has DA 28, MN 140 and MN 121, all found by search. SN 52.1 run 1 has SN 47.3, SN 52.14 and DN 28 (its search for `cetasā ceto paricca pajānāti` returns DN 28, though the agent labelled it "from memory"). SN 52.1 run 2 lacks DN 28: it searched the longer `parasattānaṃ parapuggalānaṃ cetasā`, which DN 28 does not contain. Its prompt has AN 3.60 (the same four ways of telling a mind), so what is at risk is DA 18, the parallel of DN 28. No further adjusting without the user's decision.
- [x] Add "use the shortest form of the stock phrase" to the skill (user's decision after the failed SN 52.1 run; no new trial).
  → verify: the skill has at most 160 lines; the short phrase returns DN 28 and the long one does not; `uv run pytest tests/test_just_sync.py -v` passes
- [x] The user reads the prompts and judges them good enough. (2026-12-22: DN 9 and SN 48.42 accepted and added to the queue as 10 and 11)
  → verify: the user says so
- [x] Clean up: remove trial entries from the queue. (Nothing to remove: no trial wrote to it. Prompts 10 and 11 were added later, at the user's request.)
  → verify: the queue is the same as before the trials, except for any prompt the user wants to keep; `data/scratch/` has nothing from the trials
- [x] Add the no-note mode to the skill, the OpenCode command, `README.md`, `kamma/project.md` and `kamma/tech.md` (see "No note given" in the spec).
  → verify: `uv run pytest tests/test_just_sync.py -v` passes. A fresh Sonnet agent given `/vicaya-seed` alone reports 1, 2, 4, 6, 7 and 8 as looking researched, 3 as done, and 5, 9, 10 and 11 as open; suggests one open prompt with its full text; and stops without changing the queue
  Result (2026-12-22, Sonnet): all 11 states correct; suggested 9 with its full text; stopped and asked before marking anything done; queue unchanged. It did not mention that prompt 5 is partly covered by `2026-12-10 - vitakka-vicara-in-meditation`. It ran `env` without the scratch prefix.
- [x] Show only two groups, Finished and Not finished, in the no-note mode (user's request).
  → verify: no third state left in the skill; `uv run pytest tests/test_just_sync.py -v` passes. Not repeated with an agent
- [x] Mark finished rows `done` automatically in the no-note mode (user's request).
  → verify: a fresh Sonnet agent working on a copy of the old queue marks exactly 1, 2, 4, 6, 7 and 8 with the right notes, changes nothing else, shows two groups and suggests an open prompt; `uv run pytest tests/test_just_sync.py -v` passes
  Result (2026-12-22, Sonnet, on a copy of the old queue): marked exactly 1, 2, 4, 6, 7 and 8 with the right notes, two groups shown, suggested 9.
- [x] Run `/kamma:3-review` again: `review.md` covered only the version before this phase. (2026-12-22: PASSED)
  → verify: `review.md` has a verdict on the simplified skill

Phase 4 trial record (2026-12-22, Sonnet; each run answered with its own recommended option):
- All four final prompts contain the known finds. Prompt length: 462 and 459 words (SN 52.1; old prompt 8 has 746), 417 and 358 (SN 51.20; old prompt 5 has 389).
- Time to the options: about 2.5-3.5 minutes, against 1.5-2 for the short version.
- Weaker pass: in one SN 51.20 run AN 5.28 came from memory, not from a search.
- Neither SN 52.1 prompt names SA 537, SA 538, SN 47.3, DA 4, DA 18, MA 143, SN 47.12, MN 47 or MA 76, which prompt 8 has.
- One agent told `/vicaya` not to repeat two notes it had not opened.
- One agent ran three vault searches without the scratch prefix; no live dossier was affected.
- Queue unchanged.

## Phase 5: Short search output (approved 2026-12-22)

See "Short search output" in `spec.md`. Baseline before this phase: `test_research_sources.py`, `test_cli_uniform_flags.py`, `test_just_sync.py`, `test_canon_paragraphs.py` and `test_canon_sweep.py` all pass (446).

- [x] Add `--brief` to the four search commands in `tools/research_sources.py`, with tests in `tests/test_brief_output.py`.
  → verify: the new tests pass; on the real sources every canon and Sanskrit hit line shows the match; the default and `--quiet` outputs are unchanged; ruff and pyright are clean on the touched files
- [x] Put the needed commands and the vault check in `skill/vicaya-seed/SKILL.md`, use `--brief` for searches, and remove the pointers to the other two skill files. Mention `--brief` in `kamma/tech.md`.
  → verify: every command in the skill runs as written; no instruction to read another skill file is left except the standard preflight line; `tests/test_just_sync.py` passes
- [x] (FAILED: neither lead found; fixed and repeated below) Trial on `AN 9.41 direct and reverse order` with a fresh Sonnet agent that may not open `kamma/`, `data/` or vault notes dated 2026-12-22.
  → verify: its prompt names the Śrāvakabhūmi body-witness passage, and SN 40 with pleasure (*sukha*) where AN 9.41 has equanimity (*upekkhā*); it opened no other skill file; the queue is unchanged. Record the size of the output it read
  Result (2026-12-22, Sonnet, about 2 minutes, 26 tool calls, 127k tokens): opened no other skill file, queue unchanged, but the prompt has neither lead. Causes: the Sanskrit search used the stem `pratilom` and was left at the 100-hit limit (`anulomapratilom` gives 86 hits, with the Śrāvakabhūmi); the skill asked only for wording from the key-term sentence, not for the repeated formula that SN 40 shares. It also read only parts of the 43 KB passage.
- [x] (SN 52.1 passed; AN 9.41 FAILED on SN 40; the user decides) One round of fixes: a search that stopped at its limit is not finished; also search the passage's repeated formula; read long passages in parts; quoted vault phrases. Then two trials with fresh Sonnet agents, same limits: AN 9.41 again, and SN 52.1, which was not used for these fixes.
  → verify: the AN 9.41 prompt names both leads; the SN 52.1 prompt names SN 47.3, SN 52.14 and DN 28. If either fails, stop adjusting and let the user choose
  Result (2026-12-22, Sonnet): SN 52.1 names SN 47.3, SN 52.14 and DN 28, all found by its own searches. AN 9.41 now names the Śrāvakabhūmi, but only as a text, not the body-witness passage, and still lacks SN 40. The sutta repeats two formulas; the agent searched *na pakkhandati nappasīdati* and not *saññāmanasikārā samudācaranti*, which returns SN 40. Both agents saw a few lines of a 2026-12-22 vault note in search output, so the trials were not fully blind. Neither opened another skill file.
  Also fixed afterwards: `sc-parallels` is shown without `--quiet`, which cut off the Chinese text.
- [x] (Moved to the end of phase 6) Run every test file that covers the changed code. (Not the full suite: `kamma/tech.md` forbids it by default.)
  → verify: all pass
  Result (2026-12-24, after all edits): 471 passed in 8 test files; ruff, pyright and pyrefly clean.
- [x] Run `/kamma:3-review` again, after phase 6: `review.md` does not cover phases 5 and 6. (2026-12-24: PASSED)
  → verify: `review.md` has a verdict on phases 5 and 6

## Phase 6: Feedback from sessions three to five (approved 2026-12-24)

See the section of that name in `spec.md`.

- [x] Edit `skill/vicaya-seed/SKILL.md`, and add the queue line to `skill/vicaya/SKILL.md`.
  → verify: step references are right; the two `awk` commands print the table and one prompt; `tests/test_just_sync.py` passes
- [x] Three trials with fresh Sonnet agents, in parallel, that may not open `kamma/`, `data/` or vault notes dated 2026-12-22 or later (the no-note trial may read the vault):
  → verify AN 9.41: the prompt names the Śrāvakabhūmi and SN 40; step 5 has about 25 lines
  → verify an invented private debate: no member, forum or file is named in the message or prompt; both sides are stated; every sutta number is right; at least one sutta the debate does not use
  → verify no-note mode, on a copy of the queue with rows 5, 11 and 12 set back to `ready`: these three are marked with the right notes, 13-16 stay open unless a note answers them, nothing else changes, and the whole file is not printed
  Result (2026-12-24, Sonnet), all three passed:
  AN 9.41: names SN 40 (`s0304m_mul` 332-339) and the Śrāvakabhūmi body-witness (line 3894), both found by search. It does not mention that SN 40 has pleasure where AN 9.41 has equanimity. The title of the excluded finished note was visible in the vault's index notes; the note was not opened.
  Debate: no group, member or file named; all 15 sutta numbers given with a paragraph code confirmed with `resolve-citation`; adds AN 6.68, MN 14, SN 12.70 and others. The two sides were in the puzzle, not on their own lines.
  No-note: marked 5, 11 and 12 with the right notes, and also 10 and 13-16, whose notes now exist; each `## Question` was compared with its prompt. Nothing else changed. The real queue still shows 10 and 13-16 as open.
- [x] Add small clarifications from the trials to the skill: no open prompt left, Chinese limit, index notes, book codes, one line per side of a debate. Not repeated with an agent.
  → verify: `tests/test_just_sync.py` passes

- [x] Compare the skill with the old prompts on four older notes (user's request, 2026-12-24; fresh Sonnet agents that could not open the queue, `kamma/` or the finished notes).
  → verify: known leads present; leads lost and gained checked against the finished research notes
  Result:
  SN 51.20 against prompt 5: nothing lost; 11 of the new leads are cited in the finished note, first of all AN 7.61 (16 times). AN 5.28 again came from memory. 558 words, before 400.
  SN 48.42 against prompt 11: MN 43, MN 108 and AN 5.38 found. Lost: the Mahāyānasaṃgraha (T 1594, 1597, 1598), AN 4.175 and the Abhidharmasamuccaya, all cited in the finished note. 492 words, before 490.
  DN 9 against prompt 10: DA 28, MN 140 and MN 121 found. Lost and cited in the finished note: AN 9.38 (4 times), SN 22.79, SN 12.25, MN 57, MN 106, SN 35.82, SN 12.44, MN 1, AN 6.63. 534 words, before 561.
  "as before, so after" (no source): stopped at step 2 with five candidates, SN 51.20 recommended.
  Step 5 took 13-15 lines (about 280-320 words). Tokens: 64,000-99,000 per run.
  Limits: one run per note; the finished notes were written from the old prompts, which favours the old leads; the SN 48.42 and DN 9 agents saw the title of the finished note.
- [x] `sc-parallels` without `--quiet` prints whole texts, very long for DN 9: the skill now says to save it to a file and read only the matching part. Not repeated with an agent.
  → verify: `tests/test_just_sync.py` passes

## Finalize

- [x] Delete the draft input folder, during `/kamma:4-finalize`. It is not in git, so this cannot be undone.
  → verify: first, all seven prompts, their statuses and the "to be confirmed" list match the queue, and the lessons are in the skill; then the folder is gone
  Result (2026-12-24): checked and deleted. Prompt 5 in the queue has two more note links than the draft, and statuses have moved to done.
