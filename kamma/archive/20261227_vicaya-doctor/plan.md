# Plan: health check and `/vicaya-doctor`

Thread: `20261227_vicaya-doctor`. No GitHub issue.

## Architecture Decisions

- One script, `scripts/repo_health.py`, run as `uv run python -m scripts.repo_health`. It imports with `from scripts import ...` and reuses `sync_repos.py`, `sync_note_pdfs.audit` and `check_vault_indexes.check`.
- The script never fixes anything. Each warning names an existing command or skill.
- `git ls-remote` has its own 10 s limit. An unknown remote hash means "behind by an unknown number".
- The skill holds the approval rules; the script holds the checks.
- The `prune` rule in the `sync` recipe also matches a dead link written through another path to this repo, so `just sync` can clear every link the script reports. It only looks at absolute link targets.
- Work stays on `main`, uncommitted, until a commit is asked for. The full test suite is not run locally.

## Model Strategy

Both phases run on Sonnet, by the user's choice.

| Phase | Tier | Model |
|---|---|---|
| 1: the script | Fast | Sonnet |
| 2: the skill | Pro | Sonnet |

## Phase 1: the script (*Fast*, Sonnet)

- [x] Git checks for both repos in `scripts/repo_health.py`.
  → verify: in `tests/test_repo_health.py`, each check has a bad case that warns and a clean case that does not, using throwaway repos
  Evidence: tests pass; faults planted in the branch, remote, stash, hook and conflict checks each made a test fail.
- [x] File checks: reports, PDFs, indexes, skill links, scratch and temp.
  → verify: same rule; the scratch check only reports
  Evidence: tests pass; faults planted in the report limit, the "not checked" path and the link target each made a test fail.
- [x] `just doctor`.
  → verify: the real run finds the expected warnings, and `git status` and `git stash list` are the same before and after in both repos
  Evidence: expected warnings found, plus the notes repo behind its remote; status, stash list and HEAD unchanged in both repos.
- [x] Phase check.
  → verify: `uv run pytest tests/test_repo_health.py -q`, ruff and pyright on the new files
  Evidence: after the review fixes, 66 tests passed in this file; ruff clean; pyright 0 errors.

## Phase 2: the skill (*Pro*, Sonnet)

- [x] Write `skill/vicaya-doctor/SKILL.md`, under 60 lines.
  → verify: line count; it runs the script, explains warnings, proposes fixes in order, and needs a separate yes for each stash drop or file deletion
  Evidence: 55 lines after the review fixes.
- [x] Register it: OpenCode stub, README, `kamma/project.md`, `kamma/tech.md`, `just sync`.
  → verify: `uv run pytest tests/test_just_sync.py -q` passes and the links exist
  Evidence: after the review fixes, 5 tests passed in `tests/test_just_sync.py` (71 with the health-check tests); links exist for the installed agents.
- [x] Phase check.
  → verify: a fresh agent follows the skill, reports the warnings, and changes nothing
  Evidence: fresh Sonnet agent, 2026-12-27: reported all warnings, stopped to ask, both repos identical before and after; its wording gaps were fixed afterwards
