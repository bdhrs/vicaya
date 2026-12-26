## Thread
- **ID:** 20261227_vicaya-doctor
- **Objective:** a read-only health check of both repos and a `/vicaya-doctor` skill that fixes only what is approved.

## Files Changed
- `scripts/repo_health.py`: the check. `tests/test_repo_health.py`: its tests.
- `skill/vicaya-doctor/SKILL.md`, `config/opencode/commands/vicaya-doctor.md`: the skill and its stub.
- `justfile`: `just doctor`, and `prune` now also clears dead links written through another path to the repo. `tests/test_just_sync.py`: one test for it.
- `README.md`, `kamma/project.md`, `kamma/tech.md`: registration and docs.

## Findings
First review (2026-12-27) blocked on findings 1 to 4. State after the second review:

| # | Severity | Finding | State |
|---|---|---|---|
| 1 | major | Unreadable data printed `ok` | Fixed (all reproductions now warn) |
| 2 | major | Three `fix:` strings failed in fish | Fixed |
| 3 | major | Skill could trigger an unapproved autostash pull | Fixed ("Pulls" rule) |
| 4 | major | Tests missed 16 of 17 planted faults | Fixed (16 of the same 17 now caught) |
| 5 | minor | Revert and bisect read as fine | Fixed |
| 6 | minor | Pre-push hook check and installer | Fixed, except the overwrite: see 15 |
| 7 | minor | Moved repo, broken links not reported | Fixed; a removed skill left over from a moved repo is a Known limit |
| 8 | minor | Skill order, orphan deletion, detached HEAD | Fixed |
| 9 | minor | Pull fix did nothing off `main` | Fixed |
| 10 | nit | Wrong test count; untracked request draft | Fixed |
| 11 | nit | Fix lines hold local paths | Known limit (the skill warns against pasting them) |
| 12 | nit | `uv run` may update `.venv` or the lock | Known limit |

New in the second review. (R) = reproduced, (C) = from reading only. State after the last check:

| # | Severity | Finding | State |
|---|---|---|---|
| 13 | minor | (R) `just sync` removed a working relative link | Fixed: only absolute targets are touched; re-run keeps all relative links |
| 14 | minor | (R) A broken `*.md` symlink made three checks "not checked" | Fixed; a note link that points outside the notes folder still makes the PDF check "not checked" (Known limit) |
| 15 | minor | (C) The hook installer can overwrite a custom hook in the other repo | Fixed: the skill says so and needs a yes that covers it |
| 16 | minor | (R) No test for the `prune` same-repo condition or symlinks in the scratch count | Fixed: both faults now caught |
| 17 | nit | (C) No command to compare stashed files with `main` | Fixed (commands run in fish on a real stash with an untracked file); "find out why" still has only an exception type |
| 18 | nit | (C) `_ls_remote` does not pass `stdin=subprocess.DEVNULL` | Open, left as is |
| 19 | nit | (C) `prune` change not recorded in `plan.md` | Fixed |
| 20 | minor | (C) No test covers a note that is a symlink to an unreadable file (the code handles it) | Open |
| 21 | nit | (R) `stash show --stat` prints non-ASCII names as octal escapes, which cannot be pasted into the `<path>` commands | Open |

Checked and clean: working foreign links, other tools' dead links, differently named aliases, real folders and files survive `just sync`; an iCloud placeholder file, `.DS_Store` and CRLF settings caused no false "not checked"; the walk took under 0.01 s on 470 synthetic notes; fix strings with spaces, apostrophes, non-ASCII and `$;()` parse in fish. `SKILL.md` is 55 lines. No dead code found, and nothing outside the approved scope in the script.

Privacy: no home paths, private note titles or note text found in the files to be committed (pattern search; test fixtures are made up).

## Fixes Applied
- None by the reviewer. The implementer fixed findings 1 to 10 between the first two reviews, and 13 to 17 and 19 before the last check.

## Test Evidence
- `uv run pytest tests/test_repo_health.py tests/test_just_sync.py -q` (scope: these two files) → 71 passed; the health file 66, the sync file 5.
- `ruff check`, `ruff format --check`, `pyright` (scope: the script and the two test files) → clean, 0 errors.
- First review's 17 planted faults, three re-worded to fit the new code (scratch copy) → 16 caught; "symlinks counted in scratch" survived.
- 11 further faults on the new script code → 11 caught. 2 faults on `prune` → 1 caught, 1 survived.
- Last check: the two survivors (scratch symlinks, `prune` same-repo condition) and a new one (`prune` absolute-target guard) → all 3 caught. Reproductions of 13 and 14 and the skill's stash commands re-run.
- Reproductions re-run in throwaway repos, and `just sync` recipe run on a throwaway home.
- `uv run python -m scripts.repo_health` (scope: real repos, one run) → exit 1, expected warnings, about 2 s.
- Fresh-agent trial of the skill (run by the implementer side, not by this reviewer) → passed: all warnings reported, stopped to ask, both repos identical before and after.

## Not Verified
- The last check re-ran only the faults and reproductions named above, not the full set of planted faults.
- The skill's wording changed after that trial and was not trialled again.
- Opening iCloud notes that are not on disk, SSH remotes that hang or prompt, Linux, shallow clones.
- The privacy search did not compare against the vault's real note titles.
- Real-repo state was not compared before and after by this reviewer.
- R1: met. R2: execution and review done; finalize is still to come.
- CodeRabbit was not run in this round, by instruction.

## Verdict
PASSED
- Review date: 2026-12-27
- Reviewer: independent subagent, model: claude-sonnet-5-6
- Independence: full (separate context)
