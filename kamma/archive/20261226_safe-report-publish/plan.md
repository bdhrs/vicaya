# Plan: safe run-report publishing

Source: Part 1 of a local maintenance audit (2026-12-25, not kept in the repo). No GitHub issue.
See `spec.md` for verified facts and decisions.

## Architecture Decisions

- Refuse on a feature branch instead of pushing `HEAD:main`: that would publish its unfinished commits.
- Commit with explicit paths, so staged work from other sessions is left alone.
- Keep the fix inside the existing script; the `.env` loader copies are not merged (out of scope).
- Never run the real script while testing: it pushes to GitHub.

## Phase 1: Failing tests
- [x] Write `tests/test_sync_run_report.py`, using the bare-remote helpers in `tests/test_sync_repos.py` as the model. Cases:
  1. on `main`, a new report reaches `origin/main`
  2. on another branch or detached HEAD: non-zero exit, clear message, report still on disk, remote unchanged
  3. a report from an earlier day is included
  4. staged edits, new files and deletions are not published, and are still in the working tree
  5. `runs/TODO.md` and `runs/processed/` are not published
  6. a commit left by a failed push goes out next time, with no new report
  7. the same retry stops if a waiting commit touches other files
  → verify: run this file and paste the output into `plan.md`; 2, 3, 4 and 6 must fail for the reasons above

## Phase 2: Fix the script
- [x] Check the branch before pulling. If it is not `main`, stop with: "Report saved but not published: this checkout is on <branch>. Switch to main and run this again."
  → verify: case 2 passes
- [x] Collect all new or modified reports with `git status --porcelain -z --untracked-files=all -- runs`. Print skipped files with odd names. Commit only those paths (`git commit -m … -- <paths>`).
  → verify: cases 1, 3, 4 and 5 pass
- [x] Push to `HEAD:refs/heads/main`, add the retry rule from `spec.md`, print the pushed subjects, and fix the error text.
  → verify: cases 6 and 7 pass, and a failed push no longer prints `git git`

## Phase 3: Warnings and instructions
- [x] In `scripts/sync_repos.py`, print a `warning:` when the project repo is not on `main`. The notes repo is unaffected. Add a test.
  → verify: `VICAYA_SCRATCH=/dev/null/none uv run pytest tests/test_sync_repos.py -q` passes
- [x] In `skill/vicaya/SKILL.md` Step 1b, say what a refusal means and that the report is safe on disk. Also remove the template line `question_original`.
  → verify: `git diff` shows only those changes, and `scratch-init --question-original` is untouched
- [x] In `AGENTS.md`, add: keep the main checkout on `main`; do branch work in a `git worktree`, which needs its own `.env` and `vault` link.
  → verify: `CLAUDE.md` is still a link to `AGENTS.md`

## Phase 4: Final check
- [x] Run both sync test files, then ruff and pyright on the changed Python files.
  → verify: all clean. Do not run the full suite, and do not run the real script: it would push to GitHub
- [x] Leave the changes uncommitted for `/kamma:3-review`.

## Results (2026-12-26)

On the old script: 7 failed, 2 passed.

```
test_refuses_when_not_on_main[feature]      DID NOT RAISE SystemExit
test_refuses_when_not_on_main[detached]     message missing (push failed after the commit)
test_includes_report_from_an_earlier_day    report not in origin/main
test_other_staged_work_is_not_published     [same main] old report deleted on main; [main moved] secret.py published
test_failed_push_is_retried_...             "git git" in the output (this check came first in that run; the missing retry was seen in the throwaway repo)
test_retry_stops_if_a_waiting_commit_...    DID NOT RAISE SystemExit
```

After the fix: 15 passed in both sync test files (9 new report tests, 6 in `test_sync_repos.py`). Ruff and pyright clean.

- Case 4 also runs with `main` moved on, which covers `--autostash` with staged files.
- Full suite not run (standing rule). Real script not run: it pushes to GitHub.
- The retry rule looks at every file in the waiting commits, so a waiting `runs/TODO.md` commit is also pushed.
- The `SKILL.md` wording was not tried with an agent.

After review: 22 tests pass (16 report tests, 6 in `test_sync_repos.py`). Changes made during review are listed in `spec.md` and `review.md`.
