# Health check and `/vicaya-doctor`

Thread: `20261227_vicaya-doctor`. No GitHub issue.

## Overview

Part 2 of the maintenance audit: one read-only command that finds what the audit found by hand, and a short skill that explains the findings and fixes only what the user approves.

## Request

- **R1:** "@kamma/drafts/20261225_maintenance-audit.md". The draft says each part can be its own thread. Part 1 is in pull request 42 (still open), so this thread takes Part 2.
- **R2** (approval, word for word): "ok pls execute with sonnet as subagent and use another sonnet subagent for review and finalize if all good - sonnet medium subagnet for all the rest"
- **R3** (2026-12-27, after the pull request was opened): "remove push hook check from PR"

## What it should do

- `just doctor` prints one line per check: `ok` or `warn`, the finding, and for a warning the command that fixes it. Exit 1 if anything warns, else 0.
- Git checks for the project repo and the notes repo: branch is `main`, ahead or behind the remote, dirty files, unfinished rebase or merge, stashes with the oldest date, autostash entries. The notes repo also gets a conflict-marker check.
- File checks: run reports waiting (warn at 10), PDFs, vault indexes, broken skill links into this repo, size and age of `data/scratch` and `temp` (report only).
- A check that cannot run warns "not checked". It never says `ok`.
- Counts only. No note titles.
- `/vicaya-doctor` runs the script, explains each warning, proposes fixes and does only what is approved.

## Assumptions & uncertainties

- Pull request 42 can merge before or after. It changes `scripts/sync_repos.py`, `AGENTS.md` and the main skill; this thread edits none of them.
- The list of skill folders is copied from the `sync` recipe in `justfile`; a test keeps the two equal.
- The draft named in R1 is a local, untracked file, so readers of the public repo cannot open it.

Known limits:

- Skill links: only the skills folders are checked, not the OpenCode stubs or Pi agent links. Aliases made by hand, and dead links of a removed skill left over from a moved repo, are not reported, because `just sync` does not clear them.
- Any warning printed by `git status` or `git grep`, even a harmless one, makes that check "not checked".
- The readability walk opens every note, which can download notes that iCloud has removed from the disk.
- A dead remote connection is tested with a slow local helper, not with a hanging SSH server. Linux and shallow clones are not tried.
- `uv run` may update `.venv` or the lock file before the script starts.
- A link to a note that points outside the notes folder, dangling or not, makes the PDF check "not checked": `sync_note_pdfs.py` cannot map it.

## Constraints

- The script does not change files, notes or git state: no fetch, no pull. There is no `--fix` option.
- `/vicaya-doctor` does not pull at the start, because the pull uses autostash and changes the state being inspected.
- Old scratch files are shown but do not warn, because there is no cleanup script yet.
- This repo is public: no private text in these files.

## How we'll know it's done

- Each check has a test with a bad case that warns and a clean case that does not.
- The real run leaves `git status` and `git stash list` unchanged in both repos.
- A fresh agent can follow the skill, report the warnings and change nothing.

## What's not included

- Parts 0, 1 and 3 to 7 of the audit.
- Any automatic fix or cleanup script.
- A pre-push hook check. It was built, then removed (R3), because the user does not want the hook. The plan and review still mention it.
