# Agent guidance — vicaya

Project-specific rules for any agent working in this repository. These
complement the global rules and the canonical `/vicaya` workflow in
`skill/vicaya/SKILL.md`.

## Working with tests

- **Finish the task first, then make the suite green.** When a test failure
  surfaces while you are mid-change, stay on the main issue and see it through
  to completion. Once the issue is done, turn to the failures and resolve every
  one before wrapping up — a change is not finished while the suite is red.
- Treat unrelated, pre-existing failures the same way: surface them, and fix
  them as part of closing out the work rather than leaving them for later.
- Always run the relevant tests after a change, and add regression coverage for
  any bug you fix or behaviour you add.
- **Locally, run only the tests for the files you changed.** GitHub runs the whole suite on every pull request and every push to `main`, except when only `runs/` changes (`.github/workflows/tests.yml`). "The suite is green" means that run; a red one is yours to fix. GitHub has no `.env` or databases, so the tests that need them are skipped there: run those locally when you touch their code.

## Branches

- **Keep the main checkout on `main`.** The skills run from this folder, and run
  reports are published only from `main`. Do branch work in a separate
  `git worktree`; git ignores `.env` and the `vault` link, so a new worktree
  needs both.

## Database edits

- **Never modify dpd.db or any SQLite database unless explicitly asked.**
  Answer questions about data, suggest edits, analyse entries — but do not
  execute INSERT, UPDATE, DELETE, or DDL without a direct instruction from
  the user.

## Static analysis

- **Fix every diagnostic in every file you touch.** When the linter or type
  checker flags an error or warning in a file you have edited — even if the
  issue predates your change — fix it before closing the task. Leave touched
  files cleaner than you found them.

## Verifying a Fix or Dependency
- Verify in the interpreter the code actually runs under. This project's venv sets `include-system-site-packages = false`, so a `python3 -c "import x"` success proves nothing about `.venv/bin/python3`.

## Research Sources and Absence Claims

- Before reporting a source as absent or a figure as found, check the search's scope: default filters (such as `search-canon`'s sutta-only default) hide whole collections. Widen to every relevant collection and confirm the scope in the output.
- Read every hit before dismissing it. A hit that looks off-topic (wrong pitaka, wrong genre) is still evidence for where the material lives.
- Never settle on a number, rule or citation from a secondary source alone. Verify it against the primary text in the canon before stating it.

## Measurement Discipline
- A candidate must never score itself, and figures from different sample slices or administrations do not belong in the same table — least of all selecting a committed threshold.
- When a zero (zero failures, zero stalls) justifies deleting a safeguard, state the confidence interval. 0/20 has a 95% upper bound of 16%.
- Before writing a mitigation, check the thing it depends on still exists after the change it is meant to survive.

## Research Dossiers
- Helper calls auto-log into whichever research run is active, found through a shared state file. While any /vicaya run is live, even one run by another agent, prefix side calls to `tools/research_sources.py` and any pytest run with `VICAYA_SCRATCH=/dev/null/none`, or they land in that run's dossier.

## Vault edits
- The vault (`<vault>/Vicaya`) is pulled automatically with `git pull --autostash`. Bulk note edits left uncommitted can come back with conflict markers when another committer changes the same note; commit vault edits (with the user's go-ahead) as soon as they are verified, and run any end-to-end check before applying, not after.

## Vicaya helpers — test through the skill

When adding or changing a `research_sources.py` helper, verify it the way the skill uses it: a throwaway `scratch-init` run, the `VICAYA_PHASE=<phase> … --quiet` call template, the auto-logged dossier entry, and (for discoverability) a Haiku dispatch with the skill's real gather prompt. The user never runs helpers outside the skill. Delete the throwaway dossier and its `.active-*.json` pointer afterwards.
