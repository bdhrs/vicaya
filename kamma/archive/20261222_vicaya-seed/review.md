# Review: `/vicaya-seed` skill (issue #40)

GitHub issue: #40 (https://github.com/bdhrs/vicaya/issues/40)

Third review. It covers the whole uncommitted thread, with the focus on phases 5 and 6 and the later comparison. It replaces the second review, which covered phases 1-4.

## Thread
- **ID:** 20261222_vicaya-seed
- **Objective:** a skill that turns one old, unclear note into ready `/vicaya` prompts through a short discussion, without doing the research; with no note, it suggests the next queued prompt.

## Files Changed
- `skill/vicaya-seed/SKILL.md` — the new skill (232 lines)
- `skill/vicaya/SKILL.md` — one paragraph: `/vicaya` marks its own queue row `done`
- `tools/research_sources.py` — `--brief` output for the four search commands
- `tests/test_brief_output.py` — 13 tests for `--brief`
- `config/opencode/commands/vicaya-seed.md` — OpenCode command, note optional
- `.gitignore` — ignores `data/research-queue.md`
- `README.md`, `kamma/project.md`, `kamma/tech.md` — description and registration

## Findings
| # | Severity | Location | What | Why | Fix |
|---|----------|----------|------|-----|-----|
| 1 | minor | `tools/research_sources.py`, `_brief` (CodeRabbit) | `search-canon --lang english --brief` showed the Pāḷi when the Pāḷi also contained the word | The user asked for English; seen on real data with "buddha" | Fixed, with a test that failed before the fix |
| 2 | minor | a local working file of feedback notes in the thread folder | It held details that do not belong in the repo | The repo is public | Do not commit it. Deleted at finalize, on the user's decision |
| 3 | minor | `spec.md`, steps 3-5, "Same shape", decision 3 | Old text without a note that later sections replace it | A reader of the archive would get the wrong order and rules | Notes added |
| 4 | nit | `skill/vicaya-seed/SKILL.md:143` | The only example of a commentary code did not show that the middle number is dropped | `s0404m2_att` and `s0404a2_att` do not exist | Second example added: `s0404m2_mul` → `s0404a_att` |
| 5 | nit | `tools/research_sources.py`, `_brief` (CodeRabbit) | Two Sanskrit files with the same name in different folders would be shown as one source | It does not happen: 4,626 files, no repeated name | Not changed |
| 6 | minor, not from this thread | `README.md`, link commands | `ln -sf` on an existing folder link writes inside the old target; `-sfn` is safer | Matters when switching checkouts | Deferred, as in the second review |

No blocking or major findings. No dead code found.

## Fixes Applied
- Findings 1, 3 and 4. Finding 2 was closed at finalize.

## Test Evidence
After the fixes:
- `uv run pytest tests/test_brief_output.py -v` (this file) → 13 passed
- `test_just_sync.py`, `test_cli_uniform_flags.py`, `test_canon_paragraphs.py`, `test_canon_sweep.py` → 133 passed; `test_research_sources.py` → 313 passed
- `ruff check`, `ruff format --check`, `pyright` on the two Python files → clean

On the real sources (before the fixes, except where noted):
- Default and `--quiet` output against the committed version, 6 searches over the 4 commands, 12 comparisons → identical bytes
- `--brief` against JSON: same hits for one canon search (31) and one Sanskrit search (86); for one vault search 16 shown + 14 counted = 30. One canon search repeated after the fix → unchanged
- Every helper in the skill's table run once → works as described, including no match for AN 2.24 and the refused range
- Both `awk` commands, the vault path command, the preflight block (same as `/vicaya-pre`) and `git check-ignore data/research-queue.md` → correct
- Queue file and `data/scratch/` list → not changed by the review
- Search for personal paths, emails and names in the thread's files → none; finding 2 was the only matter of this kind
- `coderabbit review --agent --type uncommitted` (tracked files only) → findings 1 and 5

## Not Verified
- No agent trial was repeated. The trial and comparison results come from `plan.md`.
- The new paragraph in `/vicaya` was read, not tried in a real run.
- Small skill changes made after the last trials, and finding 4, were checked by command only.
- Known limit, recorded in `plan.md`: in the comparison, some leads of the old prompts for SN 48.42 and DN 9 were not found. Results depend on the words the agent picks.
- CodeRabbit did not review the untracked files. The full test suite was not run (`kamma/tech.md` forbids it by default).

## Verdict
PASSED
- Review date: 2026-12-24
- Reviewer: Claude Opus 5.6 (separate agent, not the implementer)
