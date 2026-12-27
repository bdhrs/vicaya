## Thread
- **ID:** 20261226_safe-report-publish
- **Objective:** `scripts/sync_run_report.py` publishes run reports to `origin/main`, and nothing else.

## Files Changed
- `scripts/sync_run_report.py` — publish only reports, only from `main`; retry failed pushes
- `scripts/sync_repos.py` — warn when the project repo is not on `main`
- `tests/test_sync_run_report.py` (new), `tests/test_sync_repos.py` — coverage
- `skill/vicaya/SKILL.md` — verbatim question kept out of public reports; what a failure means
- `AGENTS.md` — keep the main checkout on `main`

## Findings
| # | Severity | Location | What | Fix |
|---|----------|----------|------|-----|
| 1 | blocking | `SKILL.md` Phase 0 text | Two lines still sent the verbatim question to the public report | Fixed |
| 2 | major | `sync_run_report.py` status call | A new report paired with a staged deletion as a rename was dropped silently | Fixed: `--no-renames` |
| 3 | major | after the pull | Autostash conflict reported as success; the old script stopped here | Fixed: stop and name the files |
| 4 | major | retry rule | A commit moving code into `runs/` passed the check | Fixed: `--no-renames` |
| 5 | minor | pull | Autostash can unstage other staged work when `main` moved on; contents kept | Known limit, in `spec.md`; old behaviour |
| 6 | minor | branch check | Unfinished rebase reported as detached HEAD | Fixed |
| 7 | minor | tests | Several behaviours untested | Fixed: 7 tests added |
| 8 | minor | privacy | Old unsent reports could carry `question_original` | Fixed: skipped and named |
| 9 | minor | `/vicaya-improve` | Triage moves unpublished reports to an ignored folder, so they are never published | Deferred to audit Part 3 |
| 10 | minor | `SKILL.md` Step 1b | Another worktree cannot publish a report saved in this one | Fixed: wording |
| 11 | major (CodeRabbit) | push | Other unpushed commits go out with a new report | Not changed: the user approved this; subjects are printed |
| 12 | minor (CodeRabbit) | retry rule | Accepts any file in `runs/`, including `TODO.md` | Not changed: the user approved this rule |

## Fixes Applied
- Findings 1-4, 6-8 and 10. The five behaviour fixes were first seen as failing tests.

## Test Evidence
- `uv run pytest tests/test_sync_run_report.py tests/test_sync_repos.py -q` (scope: both sync test files, temporary local repos) → 22 passed
- `ruff format`, `ruff check`, `pyright` (scope: the four Python files) → clean
- Independent agent: probes in throwaway repos and single mutations, before the fixes
- CodeRabbit (scope: tracked files only, not the new test file, before the fixes) → 3 findings

## Not Verified
- The fixes made after the review were tested but not independently reviewed again.
- Real script against GitHub; full test suite (standing rule); a real linked worktree.
- Whether an agent follows the new `SKILL.md` wording.

## Verdict
PASSED
- Review date: 2026-12-26
- Reviewer: independent Sonnet agent plus CodeRabbit; fixes by the implementing Opus 5.6 session
