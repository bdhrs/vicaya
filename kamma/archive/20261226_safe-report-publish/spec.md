# Spec: safe run-report publishing

Source: Part 1 of a local maintenance audit (2026-12-25, not kept in the repo). No GitHub issue.

## Overview

**Goal:** `scripts/sync_run_report.py` publishes run reports to `origin/main`, and nothing else.

**Checked in a throwaway repo on 26 December:**
- **New, not in the audit:** unrelated staged files are published with the report. An edited file, a new file and a deleted old report all reached `main`.
- On a feature branch, the report goes to that branch and the script still says "Successfully synced".
- After a failed push, the next run says "nothing to push" and exits 0. The commit stays unpublished.
- The error text prints `git git -C`.

**From reading the code:** only reports with today's UTC date are collected. The script has no tests.

**Assumptions**
- Reports are named `YYYYMMDD-HHMMSS.md`, directly in `runs/`.
- Everyone publishes from `main`. A feature branch must be refused, never pushed to `main`.

**Not included:** health check, report archive, docs check, installing hooks, stash cleanup.

## Decisions (approved by the user, 2026-12-26)

- **Privacy:** `question_original` is removed from the public report template. It stays in the private dossier (`scratch-init --question-original`). Old reports stay in git history.
- **Retry:** with no new report, push only if every waiting commit touches only `runs/`. Otherwise list the commits and stop with a non-zero exit.
- **With a new report**, other unpushed commits on `main` are still pushed, as before; their subjects are printed.

## How we'll know it's done

- All cases in `tests/test_sync_run_report.py` and `tests/test_sync_repos.py` pass; ruff and pyright are clean on the changed files.
- The cases for a feature branch, an earlier-day report, staged files and a failed push were seen failing on the old script.

## Added during review

- Stop, and name the files, when putting local edits back after the pull conflicts. The old script stopped at the commit; committing by path would have hidden this.
- Name an unfinished rebase instead of calling it a detached HEAD.
- Turn off git's rename detection, which hid new reports and code moved into `runs/`.
- Skip and name any report that still has a `question_original:` line, so old unsent reports do not break the privacy decision.
- Remove two other instructions in `SKILL.md` that put the verbatim question in the run report.

**Known limit:** when `main` has moved on, the pull can unstage other staged work. The files themselves keep their content. The old script did this too.

## Affected files

`scripts/sync_run_report.py`, `scripts/sync_repos.py`, `tests/test_sync_run_report.py` (new), `tests/test_sync_repos.py`, `skill/vicaya/SKILL.md` (Step 1 template, Step 1b), `AGENTS.md`
