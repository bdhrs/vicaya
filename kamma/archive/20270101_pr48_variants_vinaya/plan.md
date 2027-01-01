# Plan — PR 48: list variant readings and stop rejecting Vinaya references

GitHub item: PR #48, https://github.com/bdhrs/vicaya/pull/48

## Architecture Decisions

- This is a diagnosis thread. The deliverable is `spec.md` (facts, proposal, draft reply), not code.
- Base and head ran in scratch copies made with `git archive` and `patch`, so the shared checkout and its branches stayed untouched.
- The author makes the changes on their own branch, so the PR carries the final version.

## Model Strategy

| Phase | Tier | Suggested model | Reason |
|---|---|---|---|
| 1 Diagnosis | Pro | Opus | Judging the claims needs care |
| 2 Review | Pro | Opus | Independent check of the facts |
| 3 After the owner decides | Fast | Sonnet | Post, recheck, merge |

## Phase 1 — Diagnosis — *Pro*

- [x] Reproduce the three reported bugs on base and check them on head
  → verify: `dharma` search, `verify-citation "Vinaya 01 §459"` and `get-paragraph s0202m_mul 429` differ between base and head as the PR says
- [x] Run the variants code over every canon table
  → verify: counts of tables, notes, empty readings and leftover markup are in `spec.md`
- [x] Run the PR's tests on head, and again on base code
  → verify: head passes; the 4 new tests fail on base
- [x] Write the proposal and the draft reply
  → verify: both are in `spec.md`; each request in the reply maps to a numbered gap

## Phase 2 — Review — *Pro*

- [x] Independent review of `spec.md` against the PR and the code
  → verify: `review.md` exists with findings and a verdict

## Phase 3 — After the owner decides — *Fast*

- [x] Post a note on PR #48 (owner, 2027-01-01: merge, fix it yourself, post a brief note; this replaced the draft reply)
  → verify: `gh pr view 48 --comments` shows it
- [x] Make the G1, G2, G3, G4, G6 and G7 fixes on main after the merge, commit 306906c
  → verify: the Vinaya test passes, not skips, with both database variables unset; the two changed test files pass; if the author took the optional points, the first 8 references in G1 exit 2 and both SKILL.md places mention `variants`
- [x] Merge, merge commit 7a16147
  → verify: `gh pr view 48 --json state` says MERGED

## Leftovers

- `tools/research_sources.py` lines 196, 1016, 1456 and 2199: text-mode subprocess reads with strict decoding, the same pattern that crashed the Sanskrit search. Done, no change needed (2027-01-01): no badly encoded file in the vault (725 notes), the EBC vault (23,629) or the SuttaCentral data (41,708). The YouTube read (line 1016) was not tested; it has no local files.
- `runs/TODO.md:455`: the Vinaya entry for `verify-citation` Done: removed in 306906c.
