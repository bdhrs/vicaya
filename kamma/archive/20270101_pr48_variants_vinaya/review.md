## Thread
- **ID:** 20270101_pr48_variants_vinaya
- **Objective:** Diagnose PR #48, propose what to do with it, and draft a reply to the author. No code changes.

## Files Changed
- `kamma/threads/20270101_pr48_variants_vinaya/spec.md` — diagnosis, proposal, draft reply
- `kamma/threads/20270101_pr48_variants_vinaya/plan.md` — tasks and leftovers
- `kamma/threads/20270101_pr48_variants_vinaya/review.md` — this review

## Findings
| # | Severity | Location | What | Why | Fix |
|---|----------|----------|------|-----|-----|
| 1 | minor | `spec.md` G1 | `Mahāvagga` and `Cūḷavagga` also name sutta divisions | The PR's note can be false | Added as G6 |
| 2 | minor | `spec.md` G3 | `resolve-citation` cannot take a rule or page number | 35 could be passed as a paragraph number | Limit stated |
| 3 | minor | `spec.md` G4 | 17% is mostly extra-canonical tables | Overstated for the canon | Split added: about 5% in `_mul` |
| 4 | minor | `spec.md` | `SKILL.md:1433` left stale by the PR | Agents who quote will not learn of `variants` | Added as G7 |
| 5 | minor | `spec.md` proposal | Wider pattern over-asked | Run reports show only one rejected form | Made optional |
| 6 | nit | `spec.md` | 8,043 characters should be 8,069; 7 notes in headings not named | Wrong figure | Corrected |
| 7 | nit | `plan.md` phase 3 | No check for the wording requests | Could be forgotten | Added |
| 8 | nit | `tools/canon_paragraphs.py` (PR) | `check_quotes` builds variants it never uses | About 0.05 s over three tables | None needed |

No blocking or major finding, in the thread or in the PR.

## Fixes Applied
- Findings 1 to 7 are fixed in `spec.md` and `plan.md`. Findings 1, 3 and 6 were rerun before the edit.

- After the merge, the owner asked for the fixes: commit 306906c on main (`tools/research_sources.py`, `tests/test_research_sources.py`, `skill/vicaya/SKILL.md`, `runs/TODO.md`).

## Test Evidence
- GitHub run on 306906c → 907 passed, 74 skipped
- The two changed test files on head → 362 passed, 6 skipped
- The PR's tests on base code → 4 failed (the 4 new ones), 358 passed, 6 skipped
- Reviewer's probe, all 217 tables, base against head → Pāḷi, English, paragraph numbers and row ids identical
- GitHub run on the PR → 906 passed, 75 skipped
- Request lines: R1, R2 and R3 met

## Not Verified
- The cross-reference share in G4 comes from a pattern, not a hand count.
- The YouTube read with strict decoding (see Leftovers).
- CodeRabbit was not run: this thread changes no code, and the owner's rule is to ask first.
- The fixes in 306906c had tests and hooks, but no separate independent review.

## Verdict
PASSED
- Review date: 2027-01-01
- Reviewer: independent subagent; findings checked and applied by the thread's author
