---
name: vicaya-seed
description: Turn ONE old, cryptic research note (e.g. "?SN51.20 check the analysis, quite nice definitions") into ready-to-run /vicaya prompts through a short discussion with the user. It never does the research. With no note, it checks which queued prompts are not researched yet and suggests the next one. Invoke when the user types /vicaya-seed or /vicaya-seed <note>, or asks to "work out a question from this note", "turn this note into a research prompt", "what could I research from this", or "what should I research next".
---

# Research seed skill

Take one unclear note, find what is interesting in it, discuss it with the user,
and write one or more `/vicaya` prompts. Write to the user in simple English.
Run it on Sonnet or stronger: in trials Haiku missed the key parallels.

## Preflight — pull both repos

Before anything else, run:

```bash
uv run scripts/sync_repos.py
```

Best effort: it reads `VICAYA_VAULT_PATH` from `.env`, pulls this repo and `$VICAYA_VAULT_PATH/Vicaya/`, skips missing/non-git/mid-merge/detached/no-remote directories, and prints a `warning:` instead of failing when offline — relay that line to the user. Canonical description: `skill/vicaya/SKILL.md` → *Preflight — pull both repos*.

## What this skill does NOT do

No research, answer, vault note or edit, research dossier, sub-agents or web
search. The only file it writes is the queue, `data/research-queue.md`.

**Search widely, check little.** Collect every promising lead, but do not follow
it up or try to solve the puzzle: that is `/vicaya`'s job. Go further only if the
user says "go deeper".

## Commands

These are all the commands this skill needs. Do not read `skill/vicaya/SKILL.md`
or `skill/vicaya-pre/SKILL.md` for more: they are long. For an option not shown
here, use `<subcommand> --help`.

Run everything from the vicaya repo root. Prefix **every** helper call as shown,
or the results land in a live run's dossier. Type the full command each time: zsh
does not split a command kept in a variable.

```bash
VICAYA_SCRATCH=/dev/null/none uv run tools/research_sources.py <subcommand> ...
```

| Subcommand | Use |
|---|---|
| `sutta-numbers AN9.41` | CST book code and paragraph of a sutta; check the name, since numbering differs. Some suttas give no match (AN 2.24): use `search-canon` on a phrase |
| `get-paragraph s0404m2_mul 41` | Full text of one paragraph, Pāḷi and English, as JSON; it rejects a range such as `439-443`, so give the first number |
| `resolve-citation s0404m2_mul 41` | Which sutta a paragraph belongs to |
| `sc-parallels sn52.1` | Parallels with their full texts, which can be very long: always save the output to a file, list the references, then read only the part that matches the passage |
| `search-canon '<Pāḷi>' --limit 100 --brief` | All the main suttas; `--books s0404m2_mul` for one book, `--books '*_att'` for the commentaries |
| `search-sanskrit '<stem>' --limit 100 --brief` | GRETIL texts |
| `search-chinese '<term>' --brief` | Taishō; read the count per text first, then `--text T0026` for one text |
| `search-vault '<term>' --folder Vicaya --limit 1000 --brief` | Vault notes; put a phrase in double quotes inside the single ones: `'"reverse order"'` |
| `search-library-folders '<words>' --limit 10 --quiet` | Books, only to find a missing source |

`--brief` prints one line per hit, centred on the match and grouped by source. A line
is for choosing what to open, not for quoting. **A canon or Sanskrit search that
"stopped at --limit" is not finished:** repeat it with a longer stem or a higher
limit until that message is gone. This does not apply to Chinese, where the count per
text is complete: search only the few texts that matter.

If an output may be long, save it to a file in your scratch or temp folder, outside
the repo, and read it in parts, so that nothing is cut off.

- An error or a timeout is not "no hits": report it. `search-sanskrit` also gives
  0 hits when its texts are not installed.
- `search-vault` needs Obsidian running. If it fails, start the app
  (`open -a Obsidian` on macOS, `xdg-open obsidian://` on Linux), wait 5 seconds
  and repeat.
- `summary-vicaya.md` and `catalog-by-topics.md` in the vault are indexes, not
  research notes: ignore them as hits.
- `$VICAYA_VAULT_PATH` is not set in the shell, so load it in the same call, and
  never search the disk for the vault. This lists every note with a term:

```bash
eval "$(VICAYA_SCRATCH=/dev/null/none uv run tools/research_sources.py env)"; grep -rlF --include='*.md' '<term>' "$VICAYA_VAULT_PATH/Vicaya"
```

## With no note: suggest the next research

If the user gives no note, do only this, after the preflight:

1. Read only the table of `data/research-queue.md`, then only the prompts whose row
   is not `done`, one at a time; the whole file is too long to print, and a long
   prompt may need to be saved to a file and read in parts. If the file is
   missing or has no open prompt, say so and ask for a note.

   ```bash
   awk '/^## [0-9]+\./{exit} 1' data/research-queue.md            # the table
   awk '/^## [0-9]+\./{p=($2=="10.")} p' data/research-queue.md   # prompt 10
   ```

2. For every row not marked `done`, look for a vault note that answers it, whatever
   the row says: match file names in `$VICAYA_VAULT_PATH/Vicaya/` and its subfolders
   and search for the prompt's key term, then compare the note's `## Question` with
   the prompt's main question. A note that only touches the topic does not count.
3. Print all prompts in two groups only: **Finished** (marked `done`, or a note
   answers it; give the note) and **Not finished**. If unsure, use Not finished.
4. Mark every finished row that is not yet `done` as `done: [[note]]`, without
   asking, and say which rows you marked. Change nothing else in the queue.
5. Suggest one prompt that is not finished and whose "Depends on" is met, with
   the reason in one sentence, and print its full text ready to run. List the
   other open ones in the order you would run them. If none is left open, say so
   and ask for a note.
6. **STOP.** Never start `/vicaya` yourself.

## Steps

**1. Take one note.** If given several, ask which one to start with: together
they give shallow options.

**Private sources** (chats, forum threads, emails, private notes, and any file given
as background only) are used for ideas only. Never name or cite them, the people in
them or where they come from in any output, including prompts and the queue.

**2. Identify the source.** If the note names one, read it and check that it
contains what the note describes. If it does, go on to step 3. If the note names
none, or the named one does not match:

- Search by Pāḷi term, English gloss and theme: first the canon (`search-canon`)
  and vault (`search-vault`); if those find nothing, the commentaries
  (`search-canon --books '*_att'`) and library (`search-library-folders`).
- List up to 5 candidates, each with its reference, key line and why it fits. A
  named source that did not match stays in the list, with why it does not.
- **STOP**, even with only one candidate. The user chooses one or several, asks
  for another search, or names the source.
- If nothing fits, say so and ask what the user remembers. Never continue on a
  guess.

**3. Check the vault.** Search it for the Pāḷi term and the English gloss, and for a
related idea if both find nothing; also list every note with the term, since
`search-vault` can stop early. Then open only the one or two closest notes and read
their findings and gaps; titles and search hits do not show what a note covers. If a
note already answers the user's note, say so in step 5 and offer only questions it
leaves open. Run the searches of step 4 in full either way.

**4. Read, then search for leads.** Give each call a time limit of about two
minutes and report any that fail or time out. First, in parallel:

- The full passage (`get-paragraph`). If it is too long to show at once, read all of
  its Pāḷi in parts.
- Its commentary (`get-paragraph` on the `_att` book: `s0305m_mul` →
  `s0305a_att`, `s0404m2_mul` → `s0404a_att`). If that returns nothing, the number
  may be a range such as `1015-6`: use `search-canon --books '*_att'` (without
  `--books` it covers only the main sutta texts).
- Its parallels (`sc-parallels`). "No parallel" may mean only no Āgama parallel.

**If the source is a discussion or debate**, there is no single passage. List the
suttas it uses and read the one or two that matter most, state each side in one line
of its own in step 5, and also look for suttas on the theme that it does not use.

Then choose the **key term**: a word or formula the passage uses but never
defines (saying it is well grasped or developed is not a definition). Not the
sutta's title, and not a term the passage already defines, even if the note
praises the definitions. Run all of these searches:

- **Every theme the note names**, two searches each: the shortest form of the
  suttas' stock phrase (longer forms miss suttas) in all the main suttas
  (`search-canon`), then its most distinctive single word in the same book
  (`--books <book>`), since a phrase misses small wording changes.
- The **passage's own wording** elsewhere in the canon: `search-canon` on a
  distinctive phrase from the sentence that carries the key term, and, if the
  passage repeats formulas, on the shortest unchanging part of **each** one. Compare
  the hits: a word that differs between suttas is a lead.
- The key term in **Sanskrit or Chinese**: `search-sanskrit` on the stem of its
  Sanskrit form (*vevaṇṇiya* → `vaivarṇ`), keeping a compound whole, or
  `search-chinese`.

Open only the 2–3 most promising hits. Keep **every other sutta found**, unless
clearly unrelated, and any relevant text you know from memory, as a lead, in two
groups: suttas that **discuss or explain** the theme, one line each, and suttas
that only **repeat the stock phrase**, all on one line. If unsure, use the first.

**5. Print, then STOP** (no prompt yet: the best questions come from discussion). Keep
it to about 25 lines:

- the source, with its key Pāḷi line and a translation
- the puzzle in 2–3 sentences: what is unclear, or where the sources disagree
- 2–3 options, each a research question, and the one you recommend
- the closest vault note, and what it already covers
- only the number of other leads in each group; list them if the user asks. All of
  them still go into the prompt
- one question to the user

**6. Write the prompt** after the user chooses. Keep it short by leaving out your
findings, never by dropping a lead. A fresh agent will run it, so put no remarks
or questions for the user inside it.

- One main question, then 3–6 main starting places (CST code and paragraph where
  you have them).
- `Other leads`: every other lead relevant to the question, in the same two
  groups, with a note that the list is not complete.
- A request to compare each parallel with the Pāḷi and report any difference.
- One hypothesis, marked as one, with a request for evidence against it.
- Root text, commentary and interpretation kept apart.
- `Build on [[file name without .md]]`, saying what not to repeat, only for notes
  you have opened. List other notes that exist as leads.
- References you have not checked are marked "confirm"; do not check them now.
- If one question depends on another, split it in two and state the order.

**7. Print the full prompt in your reply**, not only in command output, which the
user may not see. Then add it to the queue, `data/research-queue.md` (ignored by
git): one table row and one numbered section per prompt, never renumbering old
ones. Create the file on first use in this form:

````markdown
# Finished `/vicaya` prompts

Status: `ready`, `waiting` or `done` (with the note title). Update the row when a research is finished.

| # | Research | Depends on | Status |
|---|---|---|---|
| 1 | <short title> | nothing | ready |

## 1. <short title>

```text
/vicaya <prompt>
```
````

`waiting` means the prompt in "Depends on" must be done first. Mark a row `done`
only when the user says so, or in the no-note mode above. `/vicaya` also marks the
row of a prompt it has finished.

## Rules

- Say what you checked, what is from memory and what is a guess.
- Never guess a sutta number from a paragraph code, not even marked "confirm": run
  `resolve-citation` on every paragraph you name as a sutta, already in step 5, or
  give only the code.
