---
name: vicaya-doctor
description: Check the health of the vicaya repo and the notes vault (branches, stashes, hooks, reports, PDFs, indexes, skill links), explain each warning in plain English, and fix only what the user approves. Invoke when the user types /vicaya-doctor or asks to "check vicaya's health", "run the doctor", or "what needs cleaning up".
---

# Vicaya doctor

## No pull first

Unlike other vicaya skills, do **not** run `scripts/sync_repos.py` at the start. That pull uses autostash and changes the very state you are about to inspect. Offer it later as a fix.

## 1. Run the check

From the vicaya repo:

```bash
uv run python -m scripts.repo_health
```

It does not change your files, notes or git state. Each line is `ok` or `warn`, and a warning ends with `fix: ...`. Exit code 1 means something warns; this is not a failure of the script. The output holds local paths: do not paste it into run reports or public files.

## 2. Explain

For each warning say, in plain English, what it means and what happens if it is left. Treat "not checked" as unknown, never as fine. Do not invent findings. Do not fetch to count missing commits.

- **Stashes:** for each, give the date, file names and size: `git -C <repo> stash show --include-untracked --stat 'stash@{n}'`. Check each stashed file on `main` with `git -C <repo> cat-file -e main:<path>`. A file existing there does not mean the contents match: compare the two hashes from `git -C <repo> rev-parse 'stash@{n}:<path>' main:<path>` (for an untracked file, `'stash@{n}^3:<path>'`). If it is missing or differs, warn that the stash may be the only copy.
- **Uncommitted vault files:** give only the count, and offer to look at them together.
- **Project files that may belong to another session:** propose leaving them.
- **Pre-push hook:** once installed, it also blocks the user's own plain `git push` in both repos, unless they run `git config --global vicaya.allowpush true`. Say this before asking for a yes. The installer writes the hook in BOTH repos and overwrites any hook already there: if either repo has another hook, show it first, and do not run the installer without a yes that covers replacing it.

## 3. Propose fixes, in this order

1. Anything "not checked": find out why.
2. Look at uncommitted and untracked files. They may belong to another session.
3. Unfinished operations, conflict markers, wrong branch. Switching carries uncommitted changes along. Before leaving a detached HEAD, run `git -C <repo> log --oneline HEAD --not --branches --remotes` and keep any commits it lists on a new branch.
4. Stashes, including autostashes.
5. Behind or ahead of the remote.
6. Missing pre-push hook.
7. PDFs (`/vicaya-pdf`), vault indexes, broken skill links, waiting reports (`/vicaya-improve`).

**Pulls:** the pull fix (`scripts/sync_repos.py`), `/vicaya-pdf` and `/vicaya-improve` all first pull BOTH repos with autostash. If either repo has uncommitted files or notes, settle those first, or tell the user and get a yes that covers the pull.

Old files in `data/scratch` and `temp` are information only. Do not offer to delete them unless asked.

Then stop and ask. Do only what the user approves.

## Rules

- A `fix:` command that only shows something (status, log, stash list, cat) is where you start, not the repair.
- Show the full diff of a stash only before proposing to drop it: `git -C <repo> stash show --include-untracked -p 'stash@{n}'`.
- Each stash drop and each file deletion needs its own separate yes. The one group yes allowed: for orphan PDFs, show the list from `uv run scripts/sync_note_pdfs.py` in chat and get a yes for that exact list.
- Drop the highest-numbered stash first, because the numbers of the older ones shift after a drop. Run `stash list` again after every drop.
- Do not commit or push unless the user asks.
- Note titles and private text stay out of run reports and any public file.
- After the approved fixes, run the check again and report what still warns.
