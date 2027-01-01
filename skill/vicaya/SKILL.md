---
name: vicaya
description: Run a structured Pāḷi/Buddhist research session across the user's local sources (Obsidian vault, CST canon SQLite, library folders) plus web search, cross-checked with a second model, and write a single linked note into the Obsidian vault. Invoke when the user types /vicaya <question> or asks for "research on X", "look into X across my sources", "find what the suttas say about X", or any multi-source research request that should land as a permanent vault note.
---

# Research skill

Run a multi-phase research session across the user's local + web sources and write a single structured note into their Obsidian vault.

This skill runs as a single orchestrating session. After Phase 1, each gather
phase (2, 2.5, 3, 3b, 4a, 4b, 4c) is delegated to its own single-phase
sub-agent that writes findings to the shared scratch file; the orchestrating
session handles Phase 0, Phase 1, Phase 5, Phase 6, and Phase 7 and spot-checks
each phase between agents. This file is the canonical one-goal `/vicaya`
workflow and the only behavioral source of truth.

## Critical execution rules

Four structural commands carry the run. Everything else is reference.

1. **Phase 0:** `scratch-init <slug> --question-original "…" --question-polished "…" --scope-assumptions "…" --ambiguity <clear|minor_uncertainty|unclear>` (add `--class thematic` for non-sutta-anchored questions). This records the active scratch for *this run*, fills the Phase 0 header fields, and — because all the Phase 0 evidence is then present — writes the Phase 0 exit gate automatically, so the run starts at Phase 1. Do not run the bare form unless the question is still unresolved; a bare init leaves gate 0 unwritten and every later gate will refuse until you run `scratch-gate 0`. **If the slug already has a dossier on disk, `scratch-init` reuses it (never overwrites) and the JSON response carries a `warning` field naming the last gate written and whether the vault note is already set.** If you are starting an independent run of a question another agent already handled, do not ignore that warning — pick a different slug; reusing an in-progress or finished dossier silently attaches your new work to it. Auto-logging is isolated automatically — the run's state is keyed to your agent process, so parallel runs never collide. There is nothing to pin or export **while you are the only agent working the run** (Phase 0/1, and Phases 5–7). The moment gather phases are delegated to sub-agents (below), that guarantee no longer holds — see the mandatory `VICAYA_PHASE` pin in **Sub-agent dispatch**.
2. **Each phase boundary:** end the prior phase with `scratch-gate <prev-phase>`. The gate auto-advances the active phase, so the next phase's helper calls log correctly without any manual step. It refuses if earlier gates are missing and prints the exact evidence still needed. The gather phases (2, 2.5, 3, 3b, 4, 4b, 4c) need only Phases 0 and 1 gated first, so a parallel wave's agent can gate its own phase as soon as it is logged, whatever its siblings have done; Phases 5, 6 and 7 still need every earlier gate. Thematic runs auto-skip **exactly two gates — Phase 2.5 (SC-parallels) and 3b (Sanskrit)**; every other gather gate is still gated explicitly, and calling an auto-skipped gate explicitly demands evidence (see the thematic gate map under Sub-agent dispatch).
3. **Start of Phase 5:** `scratch-verify`. Exit 0 = proceed to synthesis. Exit 1 = backfill the named phase first; do not draft.
4. **End of Phase 7:** `scratch-set-note <note-path> --pdf <pdf-path|skipped>` (records the saved paths in the scratch header — the [REJECTED] hard-gate target), then `check-citation-shape <note-path>` (hard — fix every finding), then `scratch-self-audit` (answer the failure checklist — the gate refuses without it), then `scratch-gate 7`, then publish the saved note with `uv run scripts/sync_notes.py "Vicaya/${TODAY} - ${SLUG}.md"`; then add the note's own row/wikilink to `Vicaya/summary-vicaya.md` (matching table, date order, one-sentence description) and `Vicaya/catalog-by-topics.md` (matching or a new topic heading), then verify both with `uv run scripts/check_vault_indexes.py --note <note-path>` (hard — fix every finding first) and publish them the same way (`uv run scripts/sync_notes.py "Vicaya/summary-vicaya.md"` and `... "Vicaya/catalog-by-topics.md"`); after writing the reflection, publish the run report with `uv run scripts/sync_run_report.py`. The run is not complete until the gate passes and all sync commands have been attempted.

If context compaction fires at any point, `scratch-resume <slug>` explicitly selects that run, reattaches the active scratch state, and prints the last gate and next phase — no findings are lost. To read the findings back, use `scratch-digest`, never `cat` (Phase 5).

## Hard rules (read first — these are not preferences)

These rules apply to every run, by every agent. They are part of the skill, not stored in any agent's private memory.

1. **No AI / model attribution in the scholarship body.** Never write "Gemini noted", "Claude found", "the AI suggested", "added by cross-check", etc. inside the findings, evidence, or analysis. The body must read like scholarship — information and sources are what matter, not the process of producing them. If a second-pass review surfaces material, integrate it silently with proper citations to the underlying primary or secondary source. **The only places agent identity appears are the `agent` frontmatter field and the final footer line** (see Phase 7 — Agent self-identification). Those are metadata, not scholarship.
2. **No process or workflow logging inside the research note.** No "Improvements made" sections, no "the helper failed and I switched to X", no "this was missed in the first pass". Notes contain content; process belongs in the terminal report only (Phase 7's final summary), and improvement suggestions go into the run report under `## Improvement suggestions` for `/vicaya-improve` to process later — never into `SKILL.md` directly.
3. **Pāḷi spelling conventions differ per source:**
   - **Canon SQLite (`tipitaka-translation-data.db`) and the Obsidian vault** use exact Pāḷi diacritics (`paṭiccasamuppāda`, `dukkha`, `nibbāna`). Search verbatim. The `search-canon` helper normalizes niggahita (`ṁ`/`ŋ` → `ṃ`), case, and embedded markup automatically; direct SQL `LIKE` does not — there use `ṃ` exactly. If 0 hits, also try edition spelling variants (`pathavī`/`paṭhavī`, `kaṅkhā`/`kankhā`-type retroflex–dental swaps) before concluding absence.
   - **Library folders** index contains Calibre metadata labels with ASCII Pāḷi (`paticcasamuppada`). Diacritics in queries are handled automatically.
4. **Obsidian CLI requires the Obsidian desktop app to be running.** If a `search-vault` command exits with a traceback containing "app may not be running", launch the desktop app yourself in the background and wait ~5 seconds before retrying. Use the OS-appropriate command — **never bare `obsidian`** (that resolves to the CLI, not the app, on Linux):
   - **Linux:** `setsid xdg-open "obsidian://" >/dev/null 2>&1 &`
   - **macOS:** `open -a Obsidian`
   - **Windows:** `start "" "obsidian://"`
   The `obsidian://` URI is registered by every standard Obsidian install across all platforms regardless of install method (apt, AppImage, flatpak, dmg, installer). Don't ask the user to open it.
5. **Don't ask the user to run shell commands you can run yourself.** Read-only inspection, launching local applications, running helper scripts via `uv run` — all yours to do. Only ask when something genuinely requires the user: interactive logins, granting permissions, installing system packages, etc.
6. **Citations are non-negotiable.** Every claim has a reference. A claim without a citation is a hallucination waiting to happen.
7. **Auto-captions mishear Pāḷi.** YouTube's auto-generated captions mangle Pāḷi terms (e.g. "Suddhāso" → "saso", "Apaṇṇaka" → "apaka"). When a YouTube transcript's `is_auto` is true, **paraphrase and link to the timestamp** — never quote Pāḷi verbatim from auto-captions. Human-uploaded captions (`is_auto = false`) may be quoted with normal care.
8. **Query YouTube in English, anchor with Pāḷi sutta name + numeric reference.** Pāḷi-heavy queries return zero results; long English glosses return zero results. `apannaka sutta MN 60` works; `apannaka safe-bet wager rebirth` returns nothing.
9. **CST paragraph numbers are book-global, not sutta-local.** A `paranum` returned by `search-canon` is a continuous index across the entire book file — para 261 in `s0202m_mul` is MN78, not MN60. Always run `resolve-citation` to confirm which sutta a paragraph belongs to before citing it — on **every distinct paranum you quote**, even mid-flow inside what looks like one sutta's argument: subhead boundaries appear without a visual break, and a "continuation" paragraph has turned out to belong to the next sutta. Never assume the paragraph number matches a sutta number. Hits are equally subject to this at sutta boundaries: a sutta's title/subhead row has no paranum of its own (no heading row in the canon db carries one), and `search-canon` fills a blank paranum with the nearest preceding one — the *previous* sutta's — so a hit on AN4.55's title row arrives labelled with AN4.54's last paragraph. The new sutta's text starts at the next paranum. Exception: many books restart paranums per section — Khp, Paṭisambhidāmagga, Netti, Milinda, the Jātaka (`s0513m_mul` numbers verses per nipāta, so §88 is in 16 places), and the Apadāna, Buddhavaṃsa, Cariyāpiṭaka, Vimānavatthu and Peta-vatthu commentaries. `resolve-citation` then says "paranum repeats per section" and lists candidate sections; it never names one sutta for such a number. Disambiguate from the hit's own text, or pull the row with `get-paragraph <table> --row-id <id>`, before citing. And read the `paranum_exists` field on every result: the resolver names the sutta a paragraph falls *inside*, so a paranum that exists nowhere in the book used to come back with a confident label — `false` means the reference is bogus and must not be cited. **Two numbering schemes — DPD/CST and SuttaCentral (issue #112).** `human` and `canon_refs` carry the DPD/CST code (`AN3.66 Kesamuttisuttaṃ para 66`) and stay verbatim (Rule F2). Readers, translations, web sources and reviewers mostly use SuttaCentral numbers, which differ in many places (the Kālāma Sutta is AN3.66 in DPD and AN3.65 in SuttaCentral; `AN3.65` alone names a different sutta in each). House convention: in `canon_refs` and `db:` citations use `human` as returned; in prose that names a sutta for a reader, give the name with the SuttaCentral number, e.g. "Kālāma Sutta (AN 3.65)", taken from the `suttacentral` field. Run `sutta-numbers <code>` on any number that did not come from `resolve-citation` before accepting it — and before "correcting" a reviewer: a reviewer's `AN3.65` for Kesamutti is right in its own scheme. The database is the `sutta_info` table in `dpd.db`; do not work the conversion out from memory. **A row `id` is never a paragraph number.** Only the first row of a paragraph carries `paranum`; the rows after it are blank, so a direct-SQL pull shows an `id` on every row and a `paranum` on few. Citing the `id` gives a real-looking but wrong reference (a published note cited "s0304m_mul id 1739" for a verse in paragraph 409). Pull a paragraph with `get-paragraph`, which returns every row of it under its real number; for a bare row id use `get-paragraph <table> --row-id <id>`.
10. **YAML frontmatter safety.** Always wrap YAML values in double quotes if they contain a colon followed by a space (e.g. `"Topic: Subtitle"`). Unquoted colons break Obsidian's property rendering.
11. **No global temporary directories.** Every stage must keep working files inside this repo. Use `data/scratch/` for anything needed after an interruption, restart, context refresh, or handoff. Use repo-local `temp/` only for disposable extraction files, and create it with `mkdir -p temp` before use.
12. **A 0-hit in a book you expected to contain the term is a book-code problem until proven otherwise.** Before concluding a term is absent from a given book or nipāta, confirm the code is right: run `lookup-book <your-code>` (or check the embedded book-code table) to verify you have the correct CST table for that text. The commonest mistake is AN nipāta off-by-one — `s0404m3_mul` is AN10 (Dasakanipāta), `s0404m4_mul` is AN11 (Ekādasakanipāta) — but the same pattern recurs across the Khuddaka collection. Only after confirming the code may you log 0-hits as evidence of absence.
13. **Verify before asserting — absence is a claim, and a lead is not a finding.**
    - **Absence needs its own search.** Before writing that a term, an idea, or a passage is absent, sweep the **concept family** — near-synonyms, grammatical variants, and the idiom the term belongs to — not just the citation-form compound. A doctrinal term can be absent while its concept is everywhere: two runs asserted *antarābhava* "never occurs in the suttas" without sweeping the `antarā-` family (antarāparinibbāyī, sambhavesin, opapātika, AN 9.12), which is frequent and re-spined the note once found. Check more than one source where one exists — canon DB, EBC vault, SuttaCentral archive, library — since absence in the source you happened to open is not absence: a run logged SA 470 as an unreachable gap while the Patton translation sat in the EBC vault and turned out to be its most valuable source. And confirm the book code first (Hard Rule 12). When the **user** says a concept is "frequently mentioned", read that as a claim about the family, not the compound. **Make the canon half of the sweep with `sweep-canon`**, one call for the whole family (`sweep-canon brahmavihār mett karuṇ`). It searches every table, counts every term per tier, and auto-logs, so the evidence for "absent" sits in the dossier. Read its `hints` before you write the claim (see Phase 2). The prose rule alone did not hold: six runs after it landed still called a word absent after searching one spelling in one stratum.
    - **A stem sweep finds words, not suttas.** Before writing "exactly N" or "only in …", confirm it with one direct SQL term count on the mūla tables, and run `sutta-numbers` on every sutta you name for the term (issue 156: a first draft said no discourse was on *muditā* and missed four suttas whose tables the sweep had already returned; another wrote "exactly four early texts" from the sweep summary). Pass `--exclude` once with every prefix (`--exclude mogha oghami`); repeating the flag also works since 2026-11-18, and the `excluded` field shows which prefixes took effect.
    - **Counting: every search helper truncates, at its own default.** The local helpers cap at `--limit 20`; `search-openalex` pages at whatever `--limit` you pass (default 25, API maximum 200). A result holding exactly the limit is a *capped* set, not a complete one, so never read a frequency or completeness claim off it. Either say "at least N", or count with a query written to count (`sweep-canon`, which is complete and uncapped, for the canon DB; `term_total` on a `ScholarHit`). `sweep-canon` gives rows and occurrences separately: name which one a number in the note counts ("ten paragraphs", not "ten times", when the word occurs eighteen times in them) rather than re-running the search at a higher limit — dumping hundreds of hits into the dossier to count them defeats the Phase 0 target.
    - **A lead is not a finding.** A match count, an exit status, a filename, a title, or a clipped `--quiet` snippet is a lead. Read the matched text before reporting any of it as fact — to the user, in a completion report, or in the note. `--quiet` keeps every hit but clips long passages (`… (+N chars; full text in scratch)`), so judging what a passage says from its snippet is reading the wrong thing; the full text is in the scratch. One run reported 8 scratch entries as misfiled from a `grep -c` alone — all 8 were correctly filed. State an inference as an inference; never dress it as an observation.
    - **Read around a quotation before you characterise it.** Before you say what a passage, an article or a scholar says, or does not say, read the whole paragraph or the abstract, and the sentence on each side of the quoted words. A quote cut with "…" or clipped by `--quiet` can hide the word that reverses it. Before you write that a scholar is silent on a point, search the work for the term. Quote the verb that carries the claim ("anujānāmi"), not your paraphrase of it (issue 172: an article read from its title, a qualifier lost in an ellipsis, SN55.24 read as its opposite, a thesis credited to the wrong scholar).

## Inputs

- **Topic / question** (required): the user's original research request; Phase 0 preserves it and derives a polished research question.
- **Optional references** the user passed in: URLs, vault note names, book titles, sutta refs. Treat these as authoritative seeds.

### Question sanitization

Before using the topic as the note's `topic:` field value or the final note's
`## Question`, smooth it into a proper English sentence or question: complete
grammar, correct punctuation, question mark where the phrasing calls for one.
Remove any loaded or leading language — preconceived conclusions, partisan
framing, or strong opinions should not be baked into the question itself. Keep
the original scope and intent intact. The research body is where findings and
positions are reported; the question just names the topic neutrally. Preserve
the verbatim user input only in the scratchpad as `question_original:`, never
in the run report, which is public.

## Setup — paths and tools

Hard-coded for this machine. If a path is missing or a tool isn't installed, stop and tell the user; don't guess.

All user-specific paths come from the project's `.env` file (see `.env.example` at the repo root). The helper module resolves them on import. Agents do not hard-code paths; use the helpers and CLI.

### Preflight — pull both repos

Run once at the very start of the session, before Phase 0:

```bash
uv run scripts/sync_repos.py
```

It reads `VICAYA_VAULT_PATH` from `.env` (so no path is hard-coded per machine) and runs a best-effort `git pull --rebase --autostash` in this repo and in `$VICAYA_VAULT_PATH/Vicaya/`. It skips any directory that is missing, not a git repo, mid-merge/rebase, on a detached HEAD, or without an upstream/origin remote, and it prints a `warning:` and continues when a pull fails (offline, auth, divergence) — a failed pull never blocks the run. Relay any `warning:` line to the user. Do not run `git pull` by hand on these two repos: this script is the single path, so every machine and every skill behaves the same way.

**Python env is a precondition, not a mid-run activity.** The project `.venv` must already be in sync with `uv.lock` (`uv sync`, run once per machine) before a research run starts. On a synced env `uv run` never needs uv's global cache — the lockfile has no git or local dependencies — which matters on macOS, where the sandbox denies `~/.cache/uv`. If a cache permission error appears mid-run, see **When something fails**.

**⚠️ `$VICAYA_*` variables are NOT set in your shell.** They are `.env` keys, loaded only by the Python helpers — every Bash call starts a fresh shell where `$VICAYA_DPD_DB` etc. expand to empty strings, and a `~` read out of `.env` by hand is never tilde-expanded. Before any **direct** shell command that uses them (`sqlite3`, `grep`, `ls`, `cp`, `rg` on those paths), put this prefix in the same Bash call:

```bash
eval "$(uv run tools/research_sources.py env)"
```

It prints all `VICAYA_*` values as shell-quoted `export` lines with `~` expanded, whatever style the `.env` uses. Helper CLI calls need no prefix — they load `.env` themselves.

- Vault Root: `$VICAYA_VAULT_PATH` (This is the absolute path to the root directory of the vault).
- Output folder in vault: `$VICAYA_VAULT_PATH/Vicaya/` (this folder is its own git repo — publish notes only through the pre-approved `scripts/sync_notes.py` path after Phase 7 validation/gating)
- Helper module: `<repo>/tools/research_sources.py`
- Canon db: read-only SQLite at `$VICAYA_CANON_DB`.
- DPD dictionary db: read-only SQLite at `$VICAYA_DPD_DB` — Pāḷi word meanings, grammar, roots, and inflected-form resolution. See the **DPD dictionary database** section below for the two lookup paths.
- Library folders: `$VICAYA_LIBRARY_FOLDERS` (pipe-separated paths) are indexed into `$VICAYA_LIBRARY_FOLDERS_INDEX`, a local SQLite FTS5 database. Calibre libraries at a library root or one folder below it are recognised automatically: each Calibre book's own title and authors are stored at refresh time and returned as `cite_as`, and author and tag metadata (`Authors: … | Tags: …`) is prepended to a book's FTS text when the book is next extracted (books extracted before 2026-11-19 do not carry it yet). Normal search reads the index only; source files are touched only during `library-folders-refresh` or manual inspection.
- Cross-check uses `VICAYA_CROSS_CHECK_CHAIN` (env), a pipe-separated `app:model` list tried in order (`opencode run -m <model>`, `agy --print ... --model <model>`, or `pi -p --model <provider/id> ...`). The first successful subprocess response wins; if the chain is empty or every entry fails, the helper returns a `# SELF_REVIEW:` sentinel whose header names **exactly which entry failed and why** (timeout / non-zero exit / could not start / no output) — fix the named cause and retry once before accepting self-review. `cross-check --preflight --timeout 60` probes every entry with a tiny prompt before the long wait. vicaya does not store any provider API keys — the app (`opencode`, `agy`, or `pi`) must already be authenticated; `pi` entries use pi's own key store (`pi auth check --provider zai`), so `pi:zai/glm-5.3` runs on the original Z.ai API, not OpenRouter. **Pin a thinking level on pi entries** (`pi:zai/glm-5.3:off`) — pi's `--model` accepts the `:thinking` suffix natively, and an unpinned entry inherits the machine's `defaultThinkingLevel` (often `max` = a 10+ minute review); `:off` keeps a full review in the ~1–2 min range while still catching tier and citation errors (measured 2026-08-17: glm-5.3:off 87 s, flash:off 32 s, vs 12–17 min at inherited max).
- **Book code → source XML map**: `<dpd-db>/tools/pali_text_files.py` maps every canon book code (e.g. `s0201m_mul`) to its source XML file in the DPD database. Consult this when you need to know which raw XML file a given book code corresponds to, or when debugging why a search returns no results for a book you expect to exist.
- **EBC vault** (Early Buddhist Connections): `$VICAYA_EBC_VAULT_PATH` — a separate, read-only Obsidian vault of curated EBT material. Supplies per-sutta Āgama-parallel metadata, multiple parallel English translations of each sutta, Chinese-Āgama translations (Patton + BDK), and a Pātimokkha rule/commentary set. See the **EBC vault** section below.

## Calling the helpers

**Prefer the CLI over `python -c` heredocs.** Heredoc invocations have repeatedly caused quoting bugs (single-quotes-in-single-quotes SyntaxErrors) and field-name guesses (`.snippet` on a `CanonHit`, which has no such field). The CLI eliminates both.

**Run state-changing scratch calls one at a time.** `scratch-init`, `scratch-log`, `scratch-gate`, `scratch-set-note` and the PDF step they record must not share a parallel batch: a gate that runs before the log beside it refuses with "no logged evidence", `scratch-verify` can read before a gate lands, and `scratch-set-note --pdf` now refuses a PDF that does not exist yet. Searches and other read-only helpers may run in parallel; finish them, then log and gate. (Issue #135: three runs lost minutes to this.)

**`jq` may be absent on this machine** (same caveat as `rg` — it's a Claude Code wrapper, not always a real binary). To slice helper JSON, pipe to `uv run python3 -c "import json,sys; …"`, not `jq`.

**Never put backticks inside a double-quoted `--summary` or `--answer`.** The shell command-substitutes the span *before* the helper runs, so the enclosed word is deleted from the logged entry and all you get is a stray `gap: command not found` on stderr — the dossier looks fine and is quietly missing a word. Two runs lost logged content this way (issue #98). Markdown prose is exactly the text most likely to carry backticks, so this is easy to hit. Use `--summary-file <path>` / `--answer-file <path>` (both accept `-` for stdin), which the shell cannot touch, or single-quote the argument. If the helper reports a `warning` about an unpaired backtick, part of your text was probably already eaten — re-check the entry it just wrote.

Run from the project root:

```bash
cd <repo-root>   # the vicaya repo
uv run tools/research_sources.py <subcommand> [args...]
```

**Never put a command, a flag pair or a book/paranum pair in one variable.** `R="uv run tools/research_sources.py"` then `$R get-paragraph …`, or `SL="--slug X"` then `$SL`, works in bash and fails in zsh, which does not split a variable into words: the whole text becomes one program name or one argument, and every call fails (zsh prints `command not found: uv run tools/research_sources.py`, or the helper rejects the argument). The Bash tool on a macOS host runs zsh (issue 162). Type the full call each time. If you want a short form, define a shell function (`vc() { uv run tools/research_sources.py "$@"; }`), which behaves the same in both shells. Define the function in the same Bash call that uses it (each call may start a new shell) and still `cd` to the repo root first. A variable that holds a single word, such as a slug or a phase number, is safe.

**If you are a per-phase gather sub-agent** (see **Sub-agent dispatch**), prefix
every call below with `VICAYA_PHASE=<your-assigned-phase>` — this is mandatory,
not the bare form shown here. The bare form is only safe for the orchestrating
session **before any gather sub-agent has been dispatched, and only for calls
belonging to the phase it currently owns**. Once delegation starts, the shared
phase pointer moves whenever any agent gates, so the orchestrator must also pin
`VICAYA_PHASE=<n>` on every direct helper call it makes for a delegated phase —
e.g. re-checking a sub-agent's negative library result during a later phase.
Two real runs misfiled orchestrator searches under the wrong phase heading by
treating "bare calls are fine for the orchestrator" as blanket permission.
The same pin applies to a single agent that works more than one phase in a
session, with no sub-agents at all (inline gather, a pi run, an enrichment): the
moment you are past the first phase you work, pin `VICAYA_PHASE=<n>` on every
helper call. An unpinned call leaves a `phase-source: run-pointer` marker, and
that marker is meant to be absent from the dossier.

Subcommands (each prints JSON to stdout):

| Subcommand | Args | Notes |
|---|---|---|
| `env` | — | Prints `VICAYA_*` config as shell `export` lines (not JSON), `~` expanded, shell-quoted. Use as `eval "$(uv run tools/research_sources.py env)"` before direct shell commands that need `$VICAYA_*` paths (see Setup). |
| `search-vault QUERY` | `--folder PATH` `--limit N` | Obsidian vault full-text search |
| `search-canon QUERY` | `--books PAT...` `--lang pali\|english\|any` `--limit N` | Default books: sutta mūla (`s*_mul`) |
| `resolve-citation BOOK_CODE PARANUM` | — | Returns `Citation` JSON |
| `sutta-numbers CODE` | — | Looks a sutta number up in **both** numbering schemes (DPD/CST and SuttaCentral) and lists every match with both codes, the sutta name, the canon table and the paranum. A bare `AN3.65` is Kesamutti in SuttaCentral and Sarabha in DPD, so a number from a reviewer, a web page or a translation needs this before you accept it or "correct" it. Reads the `sutta_info` table in the DPD database. |
| `audit-note NOTE` | `--quiet` | Tests the claims an **existing** note makes about its references, for the start of an enrichment run: every Pāḷi quote against the paragraph its footnote cites (`in-other-paragraph`, `not-found`), every footnote's sutta code against the sutta its own `db:` paragraph falls in (`label-mismatch`), every cited paragraph against the book (`no-such-paragraph`), and `row-id-citation`s. Also lists the note's Critical Gaps as `gaps_to_retest`. Exit 1 when any finding. Advisory, like `check-quotes`: a quote can be a legitimate variant. |
| `scratch-digest` | `--slug S` `--phase N` `--top K` `--width W` | Prints a short, line-numbered digest of the run's dossier: your own notes in full, every auto-logged call as one line with its hit count and first hits. Read this instead of `cat`-ing the dossier (Phase 5 entry, and after a compaction). Never writes. |
| `fetch-wisdomlib TERM` | `--no-archive` `--full` `--quiet` | Phase 4c. Definitions of one term from WisdomLib: the live page, else the newest Wayback snapshot (`via`: `live` / `archive`). Each definition carries `section`, `text` (cut at 2,500 characters unless `--full`) and `source`. `found: false` = no page under that spelling; `blocked: true` = both routes failed, with `attempts` — record one gap and do not retry. |
| `fetch-wikipedia TITLE` | `--quiet` | Phase 4. Plain-text extract of one English Wikipedia article (`requested`, `title` (the redirect target), `url`, `text`). Uses the system resolver, else DNS-over-HTTPS when DNS is sinkholed or the connection fails (`via`: `dns` / `doh`). `found: false` = no article under that title; an empty `text` = stub or redirect; `blocked: true` = both routes failed, with `attempts` — record one gap and do not retry. |
| `sweep-canon TERM [TERM…]` | `--books PAT...` `--exclude PREFIX...` `--quiet` | Complete counts of each term in every canon table (default: all 217), by tier: T1a early mūla, T1b later mūla, T2 exegetical mūla / aṭṭhakathā / ṭīkā, then post-canonical. Reports the word forms matched, a stem probe, a vowel-length probe and variant-only rows, plus `hints`. A full sweep takes 10–15 s. Run it before any absence, frequency or first-attestation claim (Hard Rule 13). `--quiet` drops the per-table list and clips `forms` to 10 (marked with `forms_not_shown`) from stdout; the dossier keeps both whole. |
| `apply-edits FILE` | **JSON list of `{"old", "new"}` on stdin**; `"all": true` replaces every occurrence | All-or-nothing patch of a draft or note. Every `old` must be found (exactly once unless `"all"`), else nothing is written and the exit code is 1 with a per-edit status (`matched` / `not-found` / `ambiguous`). Check the top-level `ok` first, then `written`, not the per-edit list: an edit reads `applied` only when the whole batch matched, and a rolled-back batch has no `applied` at all. `ok: true` with `written: false` is a batch that matched but changed nothing. An input or file-read error has `ok: false` and no `written` field. Each applied edit reports `old_remaining`, the copies of the old text still in the file. Use it for every Phase 6 correction instead of a throwaway replace script. |
| `get-paragraph BOOK_CODE [PARANUM]` | `--row-id N` | Every row of one paragraph under its real paranum, joined, with markup and inline variant readings removed: `occurrences[]` of `{paranum, first_row_id, last_row_id, pali, english, variants}`; `variants` lists each removed note as `{after, reading}`: mostly variant readings, but some are only cross-references (`saṃ. ni. 1.23`), so read one before reporting it as a variant. `--row-id` takes any row inside the paragraph and says which paragraph holds it (rows after a heading with no numbered row yet are an unnumbered block: cite them by heading). A paranum that restarts per section returns every occurrence plus a `warning`. Exit 1 when the paragraph does not exist. Auto-logged. `--quiet` is accepted but never shortens the text. **Quote from this, never from a truncated search snippet.** |
| `check-quotes NOTE` | `--quiet` | Advisory Phase 7 check, covering both note formats. A Pāḷi blockquote is paired with the `db: <table>, para N` footnote on it, on its translation (the next quote block), or on the bold label line directly above; a template `- Pāḷi:` bullet is paired with the bold label bullet above it, which must name a paragraph (`para N` / `§N`) and either a CST table (`s0203m_mul`) or a DPD sutta code (`MN60`), resolved through `sutta_info.cst_file`. Both are tested against the paragraph the label names. Findings: `in-other-paragraph` (with `found_in`), `not-found` (with `matched_words`, plus `closest_paragraph` when another paragraph matches more), `no-such-paragraph`, and `row-id-citation` for a footnote that cites `id N` (with `cite_as`); a bullet finding also carries `format: bullet`. `checked` is the total tested, `bullet_checked` the bullet share, `unpaired` the blockquotes it could not test (`unpaired_quotes` lists each with its line and reason), `bullet_unpaired` the bullets whose label names a table but no paragraph, and `bullet_skipped` a count per reason (commentary label, no Pāḷi text, too short). Exit 1 on findings. |
| `check-bibliography NOTE` | `--slug S` `--quiet` | Advisory Phase 7 check: each Secondary, Online and Media bibliography entry must be traceable to this run's dossier — its Calibre id, its URL host, or its author's name and title words must appear somewhere in the logged evidence. An entry that is not (`not-in-evidence`, with the reason) was written from memory: a guessed publisher, a book that may not exist, a wrong edition. Exit 1 on findings. Measured over 142 vault notes with dossiers: 49 of 2,189 entries flagged (2.2%), in 22 notes. |
| `library-folders-check` | — | Probe configured library folders root/index. Does not walk the source tree. `index_status` governs search and `read-library`; `source_status` governs only `library-folders-refresh`. `status` follows the index. Always exits 0. |
| `library-folders-refresh` | `--limit N` | Refresh the library folders SQLite index. This is the only command that walks the source tree. |
| `search-library-folders QUERY` | `--limit N` `--include-duplicates` `--timeout N` | Search the library folders index. Exact duplicates are collapsed by default. A stopword or one word of an unquoted multi-word phrase can force a full scan of a multi-gigabyte index; the query is aborted after `--timeout` seconds (default 20) with a clear `error: search timed out … too broad` on stderr instead of hanging. The search drops function words (`of`, `the`, `and`, …) from a plain phrase, since each forced a full scan; a query with quotes, `OR`/`AND`/`NOT`, `*` or `:` is run as written. On timeout, retry with more specific or additional terms rather than raising the timeout. |
| `read-library DOCUMENT_ID` | `--around "PHRASE"` `--offset N` `--chars N` | Read a passage of one document's full extracted text from the index — works with the source volume unmounted. `--around` centres the window (default 4000 chars, max 20000) on the first match, ignoring case, diacritics and line breaks, and returns `match_count` and the first 20 `match_offsets`; `--offset` jumps to another match (with both flags the phrase must still match, but `--offset` sets the window). A typographic ligature (`ﬁ`) or a word hyphenated across a line break does not match its plain spelling. Auto-logged; never compacted. Exit 1 (`ok: false`) when the index is missing or cannot be read, the id is unknown, the document has no extracted text, the phrase is empty or not found, `--chars` is below 1, or `--offset` is at or past the end of the text. |
| `library-folders-duplicates` | `--samples N` | Read-only duplicate diagnostic from the local index. |
| `lookup-book VALUE` | — | Translate any CST book identifier into the others (filename, table, Pāḷi title, gui code, DPD code) |
| `cross-check` | `--timeout N` (per chain entry; default scales with the draft size, 180–900 s) `--slug S` `--preflight` `--quiet`; **prompt on stdin** (preflight reads none) | App/model chain per `VICAYA_CROSS_CHECK_CHAIN` → `# SELF_REVIEW:` sentinel on failure, with a header naming which entry failed and why. `--preflight --timeout 60` probes each entry with a tiny prompt first. Output is post-processed: every sutta citation is stamped `[VERIFIED]`, `[REJECTED — not in sutta_info]`, or `[UNVERIFIABLE — …]` (global verse numbers). Use this in Phase 6. A `pi` entry takes the prompt as an attached file, so a draft of any size works there (a 150 KB draft failed to start before, issue 160); an `opencode` or `agy` entry refuses a prompt over 120 KB with a reason naming the size — send the Findings and evidence headings only. |
| `verify-citation REF` | — | Confirm a human sutta reference (`MN60`, `SN 46.42`, `Sn 4.8`, `Dhp 178`, `SN48.9-10`) exists in `dpd.db sutta_info`. Handles range-stored books by containment, hyphenated ranges by endpoints, Thag/Thig/Kp aliases. Exit 0 verified · 1 rejected · 2 unverifiable (global verse number — cite by chapter.sutta instead; or a Vinaya reference, which `sutta_info` does not hold — find the paragraph in the `vin*` tables and check it with `resolve-citation <table> <paranum>`). Existence-only; says nothing about content claims. |
| `get-ebc-overview SUTTA_CODE` | — | Parsed EBC overview card: PTS ref, titles, themes, training, formula, **named Āgama parallels**, partial parallels. Accepts `MN10`, `mn 10`, `mn-10`, `DN22`, `MA98`, etc. Returns `EBCOverview` JSON or exits 1 if missing. |
| `get-agama SUTTA_CODE` | `--max N` | **Always call this immediately after `get-ebc-overview`.** Resolves every code in `parallels_agama`, reads the Patton (preferred) or BDK translation file, and returns the full text in `parallels_found`. Codes with no file on disk appear in `parallels_missing` — never silently dropped. Default max 5. Given an Āgama code (`MA211`, `EA12.1`) it returns that code's own text first, then its parallels; a composite Saṃyutta-āgama sutta with no file of its own (SA 490) still comes back with an error. |
| `search-ebc QUERY` | `--folder PATH` `--limit N` | Fixed-string grep across the EBC vault (markdown only). Returns `VaultHit`s. `--folder` accepts a subdir like `+Suttas/Overviews Suttas/MN` or `+Vinaya/Patimokkha/bmc1`. |
| `sc-parallels CITATION` | `--no-text` | Look up parallels for a citation (e.g. `mn18`, `sn35.28`) in the offline SuttaCentral archive. Returns `SCParallel` objects: `ref`, `resemblance` (bool, `~` prefix), `paragraph_range`, `text_pali`, `text_lzh`, `text_san`, `text_pra`, `translation_en`, `text_gaps` (list — explicit when text isn't in the archive). Chinese Āgama text (`text_lzh`) is found for nearly every Āgama parallel and carries inline Taishō line markers like `[0120a01]` (each opens that line) — cite a quote to the marker before it. Parallel *identification* is comprehensive; text retrieval is best-effort. |
| `sc-search QUERY` | `--lang pli\|lzh\|san\|pra\|en` `--limit N` | Fixed-string grep across SuttaCentral offline root texts in one language. `lzh` covers only 66 bilara-format Chinese files — **to search Chinese, use `search-chinese`**. Returns `VaultHit`s with the matched JSON segment. |
| `search-chinese QUERY` | `--collection T\|X\|J\|…\|all` `--text T0099` `--limit N` | Fixed-string search across the local CBETA Chinese canon (default: the Taishō). Phrases match across Taishō line breaks. Returns `{query, total_hits, total_texts, by_text, hits}` — read `by_text` (the 50 texts with most matches, most first; `total_texts` counts them all) before the snippets, then re-run with `--text` on the texts that matter. `--text` accepts loose ids (`T99`, `t0099`). Whitespace in the query is ignored. An unknown collection, a text id that matches nothing, or an empty query exits 1 with an `error` — never a fake zero. When `VICAYA_CBETA_PATH` is blank or the clone is missing it exits 1 with `error: CBETA corpus not configured` — that is not a zero-hit result; log it as an unavailable corpus. About 3 s for the Taishō, 7 s for `--collection all`. |
| `search-84000 QUERY` | `--toh N` `--limit N` | Case-insensitive paragraph search across the local 84000 English translations of the Tibetan canon (Kangyur + published Tengyur). Same `{query, total_hits, total_texts, by_text, hits}` shape. `--toh` takes the id as 84000 writes it, chapter ids included (`--toh 44-31`); `--toh 1` also matches every chapter file `toh1-1`, `toh1-2`, …. Each hit has a `section`: `body` is the translation; `front` (summary, introduction) and `back` (bibliography) are the translator's own words — never quote those as canon. When `VICAYA_84000_PATH` is blank or the clone is missing it exits 1 with `error: 84000 corpus not configured` — that is not a zero-hit result; log it as an unavailable corpus. About 3 s. |
| `search-openalex QUERY` | `--also TERM` (repeatable) `--limit N` | Search the OpenAlex scholarly index (journal articles, chapters, monographs) over every spelling variant of one term and merge. Queries title+abstract, never free text. The ASCII fold of your query is added automatically; pass the Sanskrit cognate, hyphenated form and English gloss with `--also` — those cannot be derived. Returns `ScholarHit`s with a reconstructed abstract, DOI, venue and OA flag. **Metadata and abstracts, not full text.** Raises a named error on any transport or parse failure — an empty list always means zero hits, never a broken query. |

Parse the JSON with `uv run python3 -c "import json,sys; …"` or read it as a file. Only fall back to `uv run python -c "..."` if you genuinely need to combine helpers in one step — and if so, write a short `.py` script under repo-local `temp/` and run that, rather than a heredoc. Such a script must put its calls under `if __name__ == "__main__":` — `search_chinese` starts worker processes that re-run an unguarded script (it then falls back to one core and prints worker errors).

## Helper return shapes (read before calling)

Every helper returns dataclasses serialised to JSON by the CLI. Field names are exact — guessing them has caused crashes in prior runs.

- **VaultHit**: `path` (str), `snippet` (str), `line` (int | null)
- **CanonHit**: `book_code` (str, e.g. `s0201m_mul`), `paranum` (str), `pali` (str), `english` (str). **No `snippet` field** — quote from `pali` / `english` directly. XML/TEI markup is stripped automatically; text is plain UTF-8. Hits on continuation rows (which carry no paranum of their own) come back with the nearest preceding paranum — the paragraph they belong to — so `paranum` pipes straight into `resolve-citation`.
- **Sweep result** (`sweep-canon`): `complete` (true for a default sweep; false when `--books` limited it, though nothing is capped either way), `tables_searched`, `rows_searched`, `strata_searched`, and `terms[]`. Each term has `rows` and `occurrences` (different bases: name the one you use), `by_stratum[]` of `{stratum, tier, rows, occurrences, tables}` in order `mula-ebt` (T1a), `mula-later` (T1b), `exegetical-mula`, `atthakatha`, `tika` (all T2), `post-canonical` (a stratum the sweep did not cover reads `searched: false`, never 0), `tables[]` of `{table, book, stratum, tier, rows, occurrences, paranums}` (up to 3 paranums to read), `forms[]` of `{form, count}` (top 30, then `forms_not_shown`), `excluded[]` of `{prefix, occurrences, distinct_forms, forms}` (one entry per `--exclude` prefix that removed anything), `variant_only_rows` (the term occurs only inside a manuscript variant reading), `vowel_length_variants` `{extra_rows, forms}`, `stem_probes[]` and, for a phrase, `rows_with_every_word_stem` (each `{rows, by_stratum: {<stratum>: {rows, examples}}}`), and `hints[]`. With several terms, `family[]` gives rows matching any of them per stratum. A sweep limited by `--books` adds `not_searched` and a `warning`.
- **Citation**: `machine` (e.g. `s0202m_mul:97`), `human` (e.g. `MN60 Apaṇṇakasuttaṃ para 97`), `pitaka`, `text_type`, `paranum`, `suttacentral` (the SuttaCentral number of the sutta `human` names, present only when it differs from the DPD code in `human`; `null` otherwise, including for commentary and book-level labels), `paranum_exists` (`true` = the book's table has a row for this paranum; `false` = it has none, so the reference is bogus and the command exits 1; `null` = could not be checked). Never cite a `false`.
- **Library folders hit**: plain dict with `document_id`, `title`, `relative_path`, `source_path`, `extension`, `snippet`, `extraction_status`, `duplicate_count`, `duplicate_paths`, `possible_duplicate_of`, `text_available` (`true` = the index holds the full extracted text, readable with `read-library`), and `source_available` (`true` = the file is on disk; `false` = its library root is reachable but the file is gone; `null` = its library root could not be reached (volume unmounted, folder moved, mount hung) — this concerns the file only, not the text: `read-library` still reads the full text, and mounting matters only for re-indexing), and `cite_as`. **`cite_as` is what a note cites:** `<Title> — <Authors>` from Calibre's own metadata for a Calibre book (diacritics kept, never cut short), or the file name for any other file. `document_id` is only the handle to pass to `read-library` during this run: it is an index row number that changes on every rebuild, move or rename, so it never goes into a note — and neither does the `(N)` at the end of a Calibre folder name, which is Calibre's own book number (see Rule F4). `read-library` results carry the same `cite_as`.
- **YouTubeHit**: `video_id` (str), `title` (str), `channel` (str), `channel_id` (str), `duration` (float | null, seconds), `url` (str), `tier` (str — `trusted` | `probationary`; `excluded` never appears here, those are filtered out).
- **YouTubeTranscript**: `video_id` (str), `lang` (str, e.g. `"en"`), `is_auto` (bool — **true means Pāḷi terms are unreliable; paraphrase, don't quote**), `segments` (list of `{start, duration, text}`), `fetched` (ISO date).
- **search-chinese result** (plain dict): `query`, `total_hits` (int, all matches), `total_texts` (int, all matching texts), `by_text` (list of `{id, title, count}`, at most 50, most matches first — `id` like `T0099`, suffix letters kept as in `T0128a`), `hits` (list of `{id, title, vol, line, snippet}` — `vol` is the volume, e.g. `T02`; `line` is the Taishō page-line the match starts on, e.g. `0120a05`).
- **search-84000 result** (plain dict): `query`, `total_hits` (int, matching paragraphs), `total_texts` (int), `by_text` (list of `{toh, title, count}`, at most 50 — `toh` may list several numbers, `"540,1078"`), `hits` (list of `{toh, title, translator, section, snippet, url}` — `section` is `body`, `front` or `back`; `snippet` is a window around the match; `url` is the 84000 reader page).
- **EBCOverview**: `code` (str), `path` (str — absolute path to the overview file), `pts` (str, e.g. `"M i 55"`), `titles` (list — Pāḷi + English), `nikaya` (list), `chapter` (list), `themes` (list), `topics` (list), `training` (list), `formula` (list), `audience` (list), `teacher` (list), `parallels_agama` (list of bare codes, e.g. `["MA98", "EA12.1"]`), `parallels_partial` (list).

## Book-identifier lookups (`lookup-book`)

Use when you've got one form of a CST book identifier and need another — e.g.
an unfamiliar code lands in your search results, the user mentions a book by
its Pāḷi name, or you have a `dpd_book_code` like `DN` / `DNa` and need the
SQLite-table form. Loads dpd-db's `cst_book_translator` live from the sibling
repo.

Accepts any of: `cst_filename` (`s0101m.mul`), vicaya's SQLite table form
(`s0101m_mul`), `cst_book_name` (`Dīghanikāya, Sīlakkhandhavaggapāḷi`),
`gui_book_code` (`dn1`), or `dpd_book_code` (`DN`, `DNa`). Auto-detects. A
single DPD code like `DN` expands to all matching books (e.g. 3 DN mūla volumes).

```bash
uv run tools/research_sources.py lookup-book s0101m_mul
uv run tools/research_sources.py lookup-book DN
uv run tools/research_sources.py lookup-book "Majjhimanikāya, Mūlapaṇṇāsapāḷi"
```

Returns a JSON list of `{cst_filename, cst_table, cst_book_name, gui_book_code,
dpd_book_code}`. Empty list on no match. The embedded book-code map below is
still the primary reference for picking `--books` patterns; `lookup-book` is
for one-off translations during a run.

## DPD dictionary database (`dpd.db`)

The Digital Pāḷi Dictionary database — a separate SQLite file from the canon db.
Use it to look up the **meaning, grammar, and root** of any Pāḷi word, and to
resolve an **inflected or compound form** found in the canon back to its
dictionary entry. The skill already uses one of its tables (`sutta_info`) behind
`verify-citation`; this section covers the dictionary proper.

**Location.** Path is in `$VICAYA_DPD_DB` (e.g. `~/MyFiles/3_Active/dpd-db/dpd.db`).
Read-only, ~2 GB. If the variable is unset, tell the user to add
`VICAYA_DPD_DB=~/path/to/dpd-db/dpd.db` to `.env` (see `.env.example`) — don't
guess the path.

**Access.** Query it directly with `sqlite3`, exactly as the canon db is queried
above. `$VICAYA_DPD_DB` is empty in a fresh shell — every direct-SQL call starts
with the `eval "$(uv run tools/research_sources.py env)"` prefix (see Setup). The dpd-db repo ships a full SQLAlchemy model layer (`db/models.py`), but
that is for building/editing the dictionary and pins you to that repo's
environment; for read-only lookups raw SQL is simpler and the table/column schema
is stable. Resolve the JSON columns in Python (`json.loads`) when you need them.
If ordinary read-only access fails with `unable to open database file`, retry with
SQLite's immutable URI form: `sqlite3 "file:${VICAYA_DPD_DB}?mode=ro&immutable=1"
"SELECT ...;"`.

**Spelling.** Exact Pāḷi diacritics with the `ṃ` niggahita (never `ṁ`), same as
the canon db. Search verbatim.

### Way 1 — headword lookup (`dpd_headwords`)

You know a dictionary word and want its meaning, grammar, and derivation. Query
`lemma_1`, which is **sense-numbered** (`dukkha 1`, `dukkha 2`, …), so match with
`LIKE 'word%'` to get every sense:

```bash
eval "$(uv run tools/research_sources.py env)"
sqlite3 "$VICAYA_DPD_DB" \
  "SELECT lemma_1, pos, grammar, plus_case, meaning_1, meaning_lit, construction, root_key
   FROM dpd_headwords WHERE lemma_1 LIKE 'dukkha%' LIMIT 10;"
```

Useful columns: `lemma_1` (headword + sense number), `pos` (part of speech),
`grammar`, `plus_case` (case governed), `meaning_1` (primary gloss),
`meaning_lit` (literal), `meaning_2` (alternative gloss), `construction` (morph
breakdown, e.g. `√dukkh + a`), `root_key` (links to `dpd_roots`), `sanskrit`,
`example_1` + `sutta_1` (an attested canonical usage).

### Way 2 — inflected / compound form lookup (`lookup`)

You have an inflected or compound form from the canon and don't know its
dictionary form. Look the exact form up in `lookup`; it returns a JSON array of
`dpd_headwords.id` values plus a grammatical analysis:

```bash
eval "$(uv run tools/research_sources.py env)"
sqlite3 "$VICAYA_DPD_DB" \
  "SELECT headwords, grammar, deconstructor, roots FROM lookup WHERE lookup_key='dukkhassa';"
# headwords  -> [32875, 32876, 32877, 32878]   (ids into dpd_headwords)
# grammar    -> [["dukkha","adj","masc dat sg"], ...]   (each id's inflection reading)
# deconstructor -> compound splits, e.g. ["sabbaṃ + ca"] (empty for simple words)
# roots      -> candidate roots when relevant
```

Then resolve the ids against `dpd_headwords` to get the actual entries:

```bash
eval "$(uv run tools/research_sources.py env)"
sqlite3 "$VICAYA_DPD_DB" \
  "SELECT id, lemma_1, pos, meaning_1 FROM dpd_headwords WHERE id IN (32875,32876,32877,32878);"
```

`headwords`, `grammar`, `deconstructor`, and `roots` are JSON strings — parse with
`json.loads` to get the id list before the `IN (...)` query.

### Other tables

The two lookups above cover almost every need. The rest are there if a question
calls for them: `dpd_roots` and `family_root` for a term's verbal root and
word-family (etymology); `bold_definitions` to find where the aṭṭhakathā glosses
a term in bold; `sutta_info` for cross-coding a sutta across CST/SC/PTS/DPD (also
behind `verify-citation`); plus `family_word`/`family_compound`/`family_idiom`/
`family_set` and `inflection_templates` for finer morphological work.

## EBC vault (Early Buddhist Connections)

A second, read-only Obsidian vault sitting alongside the main vault at
`$VICAYA_EBC_VAULT_PATH` (default `~/MyFiles/2_Resources/Early Buddhist Connections`).
Source: https://github.com/dhamma-vinaya-connections/early-buddhist-connections.
Treat it as reference material — never write to it. Output notes always land in
`$VICAYA_VAULT_PATH/Vicaya/`.

**Three helpers** (`get-ebc-overview`, `search-ebc`, `get-agama`) cover the structured-metadata
case. Everything else is plain files on disk — open them with `Read` once you
know the path. The folder map below tells you where each kind of file lives.

### Folder map

```
+Suttas/
  Overviews Suttas/<NIK>/<RANGE?>/<CODE>.md     # per-sutta YAML card
  Sutta Texts/
    Bodhi/<nik>-bodhi/<code>-bodhi.md           # Ven. Bodhi (MN, SN, AN)
    Sujato-pali/<nik>-sujato-pali/<code>-sujato-pali.md  # bilingual Sujato
    dn_walshe/<code>-walshe.md                  # DN only (Maurice Walshe)
    Thanissaro notes/...                        # Ajahn Ṭhānissaro notes
    Anīgha/...
    Pali Only/pali-sc/...                       # raw Pāḷi (SuttaCentral)
    Deep Seek-Pali/<nik>_deepseek_pali/...      # machine-aligned Pāḷi
    Agamas Dhamma pearls/<nik>-patton/<code>-patton.md  # Chinese Āgama (Patton)
    Agamas BDK/<nik>-bdk/<code>-bdk.md          # Chinese Āgama (BDK)
  Indexes Suttas/<NIK>/                         # Nikāya indexes
  Indexes Suttas/Thematic indexes/              # ATI, Suttafriends, etc.
+Vinaya/
  Patimokkha/
    bmc1/                                       # Buddhist Monastic Code I (Ven. Ṭhānissaro)
    Ñañatusita/                                 # Ñāṇatusita analysis + translation
    Vibhanga/{Monks,Nuns}/                      # Canonical Vibhanga
    Rule Overviews/{BU,BNI}/                    # Rule-by-rule overview cards
  Khandhakas/
    Brahmali/{mv,cv}-brahmali-pali/             # Ajahn Brahmali bilingual
    Deepseek/{mv,cv}-deepseek-pali/             # Machine-aligned Pāḷi
Catalogue/
  Suttas-Catalogue.tsv                          # 14k rows of structured metadata
  Patimokkha-Catalogue.tsv
```

Nikāya prefixes used in `<NIK>` and `<code>`: `MN`, `DN`, `SN`, `AN`, `DHP`,
`UD`, `ITI`, `SNP`, `THAG`, `THIG`, `MA`, `DA`, `EA`, `SA`, `T`, `PDHP`.

### When to reach for EBC

1. **Any sutta-anchored question** → `get-ebc-overview <code>` then immediately
   `get-agama <code>`. The overview returns the parallel list and metadata; `get-agama`
   resolves each `parallels_agama` code to its Patton or BDK translation file and
   returns the full text. **Always call both — do not stop at the overview.**
   Codes with no file on disk appear in `parallels_missing`; note those as gaps.
   The listed codes are metadata, not verified matches — before citing any
   parallel, read its retrieved text and confirm it matches the target sutta's
   content (see the IRON RULE in Phase 2's EBC parallel-evidence pull).
2. **Cite the translation** → quote as *Madhyamāgama 98, trans. Charles Patton, §<n>*
   (Patton paragraphs are numbered). BDK translations cite as *Dīrghāgama 10,
   trans. BDK English Tripiṭaka*.
3. **Compare English translators on the same sutta** → `Read` two files from
   `Sutta Texts/Bodhi/`, `Sujato-pali/`, `dn_walshe/`, `Thanissaro notes/`, etc.
4. **Thematic catalogue lookup** → `grep -F "4 satipaṭṭhānā" Catalogue/Suttas-Catalogue.tsv`
   (the file is one TSV; no helper needed). Columns include `sutta_theme`,
   `sutta_topic`, `sutta_training`, `sutta_formula`, `āgamas_parallels`,
   `sanskrit_parallels`, `taisho_parallels`.
5. **Pātimokkha rule + commentary** → `search-ebc <rule> --folder "+Vinaya/Patimokkha"`,
   or `Read` directly under `bmc1/` (Ṭhānissaro) or `Ñañatusita/`.
6. **Free-text discovery across everything** → `search-ebc <query>` (fixed-string
   grep, markdown only, ~40ms on the full 22k-file vault). Pāḷi terms are sparse
   enough that hits are precise.

### Citation rules

- **Always cite the underlying translator or text, never "EBC".** EBC is the
  delivery mechanism; the scholarship is from Bodhi / Sujato / Ṭhānissaro /
  Patton / Brahmali / etc. Quote as e.g. *MN 10, trans. Bhikkhu Sujato §17* or
  *MA 98, trans. Charles Patton §5*.
- **Evidence tiers** (see the global tier table elsewhere in this doc):
  - Mūla Pāḷi files and Chinese-Āgama translations (Patton, BDK) → **T1** for the
    canonical text they carry.
  - Modern English translations (Bodhi, Sujato, Walshe, Ṭhānissaro) → **T3**
    when cited as translator's reading.
  - bmc1, Ñāṇatusita analysis, overview-card editorial summary/key-excerpts/similes
    → **T2** (commentarial / tradition-aligned editorial).
  - The overview-card YAML fields (`parallels_agama`, `themes`, etc.) are
    bibliographic metadata — use freely to *find* texts; don't cite them as a
    doctrinal source.

### Examples

```bash
# Step 1: metadata + parallel list
uv run tools/research_sources.py get-ebc-overview MN10

# Step 2: fetch all Āgama translation texts (always do this immediately after)
uv run tools/research_sources.py get-agama MN10
# Returns parallels_found with full Patton/BDK text, parallels_missing for gaps.

# Free-text discovery scoped to one translator
uv run tools/research_sources.py search-ebc "ekayano ayaṁ maggo" \
  --folder "+Suttas/Sutta Texts/Sujato-pali" --limit 10

# Vinaya commentary search
uv run tools/research_sources.py search-ebc "pārājika" \
  --folder "+Vinaya/Patimokkha/bmc1" --limit 10
```

## Research scratchpad

**Model: scratch = comprehensive dossier. Vault = curated distillation.** The
scratch file is the only reliable defence against context compaction. If the
entire thread is lost mid-run, the scratch file must contain enough to rebuild
the dossier without re-running any expensive search.

**The helper owns the scratch format.** Never hand-craft scratch markdown.
These subcommands cover every interaction:

```bash
# 1. At Phase 0 — create the file with the Phase 0 fields in one shot
#    (records this run's active scratch + phase AND writes the Phase 0 gate)
uv run tools/research_sources.py scratch-init <slug> \
  --question-original "<user's exact wording>" \
  --question-polished "<polished research question>" \
  --scope-assumptions "<textual/interpretive scope, depth, seeds>" \
  --ambiguity clear   # or minor_uncertainty | unclear
# add --class thematic for non-sutta-anchored questions (auto-skips 2.5 / 3b)
# Bare `scratch-init <slug>` still works but leaves gate 0 unwritten — you must
# then run `scratch-gate 0` yourself before any later gate will pass.

# 2. While searching — auto-log fires for every helper call, no exports needed
uv run tools/research_sources.py search-canon "anatta" --books "s*_mul"
# (full Pāḷi + English of every hit lands in scratch automatically)

# 3. For manual entries (web fetches, Read-tool excerpts you want to cite)
uv run tools/research_sources.py scratch-log 2 web "https://..." --summary "..."

# 4. At each phase end — appends the exit-gate checklist and advances the phase
uv run tools/research_sources.py scratch-gate 2
# Refuses if any earlier phase's gate is missing and prints the missing evidence list.

# 5. Before synthesis (Phase 5) — refuse to draft until all prior gates exist
uv run tools/research_sources.py scratch-verify    # exit 0 = proceed, 1 = backfill first

# 6. At Phase 7 — record the saved note + PDF paths in the scratch header
#    (sets the target of the [REJECTED] hard gate; never hand-edit the header)
uv run tools/research_sources.py scratch-set-note "Vicaya/${TODAY} - ${SLUG}.md" --pdf "<pdf-path|skipped>"
# Vault-relative paths resolve against VICAYA_VAULT_PATH; absolute paths work too.
# Refuses if the note file does not exist — pass the path exactly as saved.

# Resume after compaction or restart; explicit slug wins
uv run tools/research_sources.py scratch-resume <slug>

# Ad-hoc: print this run's active scratch path — JSON `{"path": ...}` by default like
# every other subcommand; add --raw for a bare string when assigning to a shell variable
uv run tools/research_sources.py scratch-which --raw

# Every scratch-* subcommand accepts --slug <slug> to target a run directly
# (same resolution as scratch-resume), bypassing VICAYA_SCRATCH and the
# per-run state file — the fix for hosts where state doesn't survive shells
uv run tools/research_sources.py scratch-gate 2 --slug <slug>
```

**Auto-logging is on as soon as `scratch-init` has run.** The active scratch path
and phase are persisted to a per-run state file (`data/scratch/.active-<run>.json`)
keyed to your opencode session id when `OPENCODE_SESSION_ID` is set, else to your agent process. Every `search-*`, `sc-*`, `get-ebc-overview`,
`fetch-transcript`, and `cross-check` call appends a full
JSON-results block to the selected phase. Forgetting to log is structurally
impossible. Scratch target precedence is: explicit helper argument such as
`--slug`, `scratch-resume <slug>`, or a direct `scratch=` path, then `VICAYA_SCRATCH` (manual
override), then the per-run state file. `VICAYA_PHASE` overrides only the phase for
helper auto-logs.

**Parallel runs are isolated automatically — nothing to pin.** The per-run state
file is keyed to the opencode session id (set in every opencode shell), or to the agent process that launched the helper calls, so two Vicaya
runs live at once (in any combination of agents — Claude, Gemini, opencode, …)
write to separate state files and cannot hijack each other's auto-log target.
There is no single shared `.active` pointer to clobber. You do **not** need to
`export VICAYA_SCRATCH`; it exists only as an explicit one-off override (e.g. to
force a specific scratch when resuming a run from a different process). `export`
does not survive between Bash calls in most agent harnesses anyway — rely on the
automatic per-run isolation instead.

**Within one run, the active-phase pointer is shared and racy — sub-agents must
pin `VICAYA_PHASE`, not rely on it.** Everything above isolates *runs* from each
other; it does nothing for *phases within the same run*. `scratch-gate` advances
the shared pointer the instant it writes a gate, and `export` doesn't survive
between Bash calls — so a sub-agent's own trailing helper call, or a sibling
sub-agent's call landing a moment late, can read a pointer that has already
moved on and file real evidence under the wrong phase's heading (issue #55: this
has silently scrambled headings and, once, tripped `scratch-gate`'s "no logged
evidence" refusal). An unpinned auto-log now appends a `phase-source: run-pointer`
line so this is visible on inspection instead of silent — but the fix is not
relying on the pointer at all inside a sub-agent: see the mandatory inline pin
in **Sub-agent dispatch** below.

**Within one run, helper writes are lock-serialized — hand-edits are not.**
Every scratch-mutating helper call (auto-logs, `scratch-log`, `scratch-gate`)
holds a blocking file lock for its whole read→splice→write, so helper calls in
the same parallel tool batch cannot clobber each other's appends. That lock
does **not** cover direct edits to the scratch file (Edit/Write tools, ad-hoc
scripts): never hand-edit the scratch in the same parallel batch as any
scratch-mutating helper call — a racing hand-edit silently drops the helper's
append (a real run lost a phase append this way). Run hand-edits alone, then
continue.

**Iron rule:** a phase cannot be left without calling `scratch-gate <phase>`.
`scratch-verify` is the enforcement mechanism at Phase 5 start — it exits 1 and
prints the missing gate plus its expected evidence list (or a `content_issue`
for a gate written over an empty/placeholder phase), so backfilling is
mechanical, not interpretive.

**Gate discipline** (each of these has caused a real run failure):

- **Gates are written only by the helper.** Never write a `### PHASE N EXIT
  GATE` header by hand — a bare header has no timestamp or checklist body and
  later gate/verify calls will not honour it, forcing a full backfill. This
  applies to every gate, not just the final one.
- **Backfill ascending.** If any gate call reports an earlier gate missing,
  backfill with `scratch-gate <missing>` in ascending order (0, 1, 2, …) in one
  uninterrupted pass, then continue. Do not interleave gating with re-running
  searches.
- **Backfill after gate is fine.** A gate is append-only history, not a lock.
  If work for an already-gated phase completes later (e.g. a source became
  reachable), log the new evidence under that phase with
  `scratch-log <phase> …` — do not rewrite or duplicate the gate.

Scratch files accumulate in `data/scratch/` (gitignored). Future runs on
related topics should grep them for already-harvested sources before starting
fresh queries.

## Evidence tiers

Every source used in the note belongs to one of four tiers. The tier determines its epistemic weight and which section heading it appears under.

| Tier | Sources | Weight |
|------|---------|--------|
| **T1a — Root canon (Early Buddhist Texts)** | The four Nikāyas in full (all of `s01*_mul`–`s04*_mul`: DN, MN, SN, AN), the Vinaya Suttavibhaṅga only (Pārājika + Pācittiya: `vin01m_mul`, `vin02m1_mul`), and the earliest Khuddaka Nikāya texts — Khuddakapāṭha, Dhammapada, Udāna, Itivuttaka, Suttanipāta, Theragāthā, Therīgāthā. This is the same EBT list the sister dpd-db project uses for its own word-frequency calculations (`tools/pali_text_files.py: ebts`) — treat it as authoritative rather than guessing by genre. | Highest confidence for reconstructing the earliest stratum of teaching. Verbatim blockquote mandatory (Rule P1). |
| **T1b — Root canon (later mūla, non-EBT)** | Everything else canonical but outside the T1a list: the Vinaya Khandhakas (Mahāvagga, Cullavagga) and Parivāra, the later Khuddaka texts (Vimānavatthu, Petavatthu, Jātaka, Apadāna, Buddhavaṃsa, Cariyāpiṭaka, Milindapañha, Petakopadesa), and the full Abhidhamma piṭaka (`abh*_mul`). Canonical (part of the Tipiṭaka) but demonstrably later composition than T1a. | Still root-canon citation weight, but never present T1b material as though it were the Buddha's earliest words. When a doctrinal claim turns on the EBT/non-EBT distinction, name the tier explicitly in the citation (e.g. "Jātaka 1, a later narrative addition — T1b"). |
| **T2 — Canonical exegesis** | Aṭṭhakathā (`*_att`), ṭīkā (`*_tik`), Visuddhimagga, and the Khuddaka texts that are exegetical/analytical in genre despite being canonically root-classed: Niddesa, Paṭisambhidāmagga, Nettippakaraṇa | Authoritative within the tradition. Attribute to Buddhaghosa / Dhammapāla / the commentarial tradition — never to the Buddha. |
| **T3 — Academic scholarship** | Peer-reviewed books, critical editions, journal articles, scholarly translations (Bhikkhu Bodhi, Bhikkhu Anālayo, Pali Text Society, etc.) | Analytical. Cite author + work. Can support doctrinal claims when T1/T2 is absent or ambiguous. |
| **T4 — Modern teaching and popular sources** | Dhamma talks, recorded teachings, accessible books, YouTube transcripts | Supporting only. Cannot be load-bearing for doctrinal claims. Cite teacher + talk/book. |

The note template's `## Canon Evidence (T1)` heading covers both T1a and T1b — it is not split into two sections, so a full-canon search still lands in one place. Within that section, a T1a citation needs no tag (it's the default read of "T1"); tag a T1b citation inline with `(T1b)` right after its reference so the reader can spot the EBT/non-EBT boundary without cross-referencing the tier table (issue #40 — this also answers the "nrf-table" classification gap: Milindapañha is T1b, not T1a). The Devil's Advocate checklist question 5 checks that load-bearing claims rest on T1 (either sub-tier) or T2, not T4 — but a claim about the *earliest* teaching on a topic must rest on T1a specifically, not T1b.

## Bibliography

Every Vicaya note ends with a `## Bibliography` section. This is the publication-ready
reference list — distinct from footnotes (which are short inline locators) and from the
YAML frontmatter (which is machine-readable metadata). The bibliography is human-readable
and formatted for academic use.

**System adopted: Chicago Notes-Bibliography (N-B).** This is the dominant style in
academic Theravāda / Pāḷi Studies — used by JIABS, PTS publications, Oxford Journal of
Buddhist Studies, and Wisdom / University of Hawaii Press Buddhist Studies monographs.
Footnotes remain as short locators (unchanged); the bibliography provides the full,
sorted, properly-formatted citation for every source cited.

**Five subsections.** Emit a subsection only if it has at least one entry; omit empty
subsections entirely.

1. **Primary Sources** — Pāḷi canon and parallel Āgama texts
2. **Secondary Sources** — library books and journal articles (sorted by author surname)
3. **Online Sources** — web pages, SuttaCentral links
4. **Media Sources** — YouTube talks and Dhamma recordings
5. **Vault Sources Referenced** — internal Obsidian notes cited via wiki-link

**AI research sessions are excluded.** The agent footer already records model identity
and date; that is sufficient disclosure.

### Format rules

#### Primary sources (Pāḷi canon)

No specific translator (CST direct access):
```
*Majjhima Nikāya* 60 (*Apaṇṇakasuttaṃ*). Chaṭṭha Saṅgāyana Tipiṭaka.
  Accessed via tipitaka-translation-data.db (`s0202m_mul`).
```

With translator (EBC translation file):
```
*Majjhima Nikāya* 10 (*Satipaṭṭhānasuttaṃ*). Translated by Bhikkhu Sujato.
  SuttaCentral, 2018. Accessed via EBC vault.
```

Chinese Āgama parallel:
```
*Madhyamāgama* 98 (*Zhongahanijing* T 26). Translated by Charles Patton.
  Accessed via EBC vault, `ma-patton/ma98-patton.md`.
```

Commentary / sub-commentary:
```
Buddhaghosa. *Visuddhimagga* (Path of Purification). Chaṭṭha Saṅgāyana Tipiṭaka.
  Accessed via tipitaka-translation-data.db (`e0101n_mul`, `e0102n_mul`).
```

#### Secondary sources (library books)

Monograph:
```
Harvey, Peter. *The Selfless Mind: Personality, Consciousness and Nirvāṇa in Early
  Buddhism*. Richmond: Curzon Press, 1995.
```

Edited volume:
```
Williams, Paul, ed. *Buddhism: Volume IV — Abhidharma and Madhyamaka*. London:
  Routledge, 2005.
```

Chapter in edited volume:
```
Gethin, Rupert. "Bhavaṅga and Rebirth According to the Abhidhamma." In *The Buddhist
  Forum, vol. III*, edited by T. Skorupski and U. Pagel, 11–35. London: SOAS, 1994.
```

Journal article (if available via library folders or web):
```
Anālayo, Bhikkhu. "The Luminous Mind in Theravāda and Dharmaguptaka Discourses."
  *Journal of the Oxford Centre for Buddhist Studies* 13 (2017): 10–51.
```

When publisher / year / page range are not available from the library folders metadata, include
what is available and omit the rest — do not guess or invent publication details.

#### Online sources

```
Last, First (or Organisation). "Page Title." *Site Name*. Month Day, Year. URL.
```

Example:
```
Sujato, Bhikkhu. "The Nature of Nibbāna." *SuttaCentral*. Accessed May 25, 2026.
  https://suttacentral.net/...
```

#### Media sources (YouTube / Dhamma talks)

```
Teacher/Channel. "Talk Title." *YouTube*. Month Day, Year. URL.
  [Human captions | auto-captions — paraphrase only]
```

#### Vault sources referenced

```
[[Note Title]] — Vicaya research note, YYYY-MM-DD.
```

### Placement in the note

The `## Bibliography` section goes after `## Critical Gaps` and before the `---` footer
line. Footnote definitions (`[^id]: ...`) follow the footer, as now.

## Research phases (Phase 0 through 7)

Run these in order. Print a one-line status update before each phase so the user can follow along in their terminal. First run the preflight pull (Setup → **Preflight — pull both repos**) once, before Phase 0.

**Skipping a phase:** Any phase that has no meaningful bearing on the question may be skipped (e.g. Phase 2 canon search for a secular topic, Phase 4b YouTube for a narrow Abhidhamma classification question). When you skip a phase: (1) print a one-line terminal note stating which phase and why, and (2) add a row to the `## Angles Not Pursued` table in the vault note with the phase name and reason.

## Investigation angles

A standing checklist of evidentiary lenses. For every research question, walk this
list once at the start of Phase 1 and decide per-angle whether it applies. **Applicable
angles must be searched** in Phases 2–4; **non-applicable angles are logged with a
one-line reason** in the scratchpad and, later, in the vault note's `## Angles Not
Pursued` table.

This is distinct from the *perspective map*. The perspective map names competing
**positions within a topic** (e.g. cessationist vs. realist Nibbāna). The angle list
names **evidentiary lenses across sources** (e.g. "what does the Abhidhamma say",
"what does cognitive science say"). The two complement each other: a position from
the perspective map may be supported or critiqued from several angles.

**Triage rule.** Apply liberally. If an angle could plausibly contribute *any*
evidence — corroborating, contradicting, or contextualising — mark it applicable.
Default to "applicable" when uncertain; the cost of one extra search is small,
the cost of a silent blind spot is large. Only mark "not applicable" when there
is a clear reason (e.g. archaeology has nothing to say about an Abhidhamma
classification question; cognitive science has little purchase on a Vinaya
procedure question).

Record the triage in the scratchpad before moving to Phase 2:

```markdown
## Angle triage
- Early Pāḷi (dhamma + vinaya): applicable — primary canon search
- EBT āgama parallels: applicable — SuttaCentral parallels + Anālayo
- Abhidhamma: not applicable — question is narratival, not analytical
- ...
```

**Two evidence classes thematic searches miss** (from real runs): (1) For a question about the *meaning, scope, or authority* of a term, also search the **definitional loci** — the Vinaya *padabhājaniya* word-definitions (e.g. Pācittiya 4 defines *dhamma* as *buddha/sāvaka/isi/devatā-bhāsita*) and the Abhidhamma definitions — not only thematic stems. (2) For any *authenticity / canonicity / authority* question, treat each corpus's **origin-story (*nidāna*)** as its own evidence class: the legitimation narrative (the Atthasālinī's deva-realm Abhidhamma, the *Prajñāpāramitā* nāga legend, *terma*) is itself the data.

### Textual layers

**1. Early Pāḷi — dhamma and vinaya.**
*Applies to:* almost every question on Buddhist doctrine, practice, or monastic life.
*Where to search:* canon DB sutta mūla (`s*_mul`) and Vinaya mūla (`vin*_mul`).
For Vinaya-relevant questions explicitly include `vin*_mul`. Use the Pāḷi-stem
truncation rule when searching Pāḷi.
*Satisfying hit:* a verbatim Pāḷi + English block-quote with a `resolve-citation`
human reference (e.g. *MN60 Apaṇṇakasuttaṃ para 97*).

**2. EBT āgama parallels — Chinese Āgamas, Sanskrit fragments, Tibetan parallels.**
*Applies to:* any sutta-level question where parallel recensions exist (most
Nikāya material has at least partial parallels).
*Where to search:*
- **`sc-parallels <uid>`** (offline SuttaCentral archive) — first call for any
  Pāḷi sutta. Returns the full parallel list from `parallels.json` (comprehensive)
  plus text and English translation where the archive has them. `text_gaps`
  explicitly flags missing texts rather than silently returning empty — log these
  as known gaps in Critical Gaps. Chinese text covers nearly every SA, MA, EA and DA
  parallel, with inline Taishō line markers (`[0120a01]`); English translations of
  the Āgamas are rare, so expect an "no en translation" gap there.
- **`search-chinese <term> --text T<N>`** / **`search-84000 <term> --toh <N>`** — for a
  Taishō (`t<N>`) or Derge (`d<N>`) parallel that `sc-parallels` lists without text,
  search inside that one text.
- **EBC vault** (`get-ebc-overview <code>` then `get-agama <code>`) — always call
  both. `get-agama` returns the full Patton or BDK translation text for each named
  Āgama parallel; `parallels_missing` lists codes with no file available.
- **Library folders — search "Analayo"** — Bhikkhu Anālayo's *Comparative Study of the
  Majjhima-Nikāya* and related work is the standard T3 reference. Tags
  `Chinese Canon (Tripitaka)`, `Sanskrit Canon`, `Tibetan Canon`, `Comparative
  Studies`. Corporate author `84000` for Tibetan canon.
*Satisfying hit:* a named parallel (e.g. MĀ 16 for MN 60) with a citation to
Anālayo's comparative analysis or to a sectarian recension; an explicit note
when *no* parallel exists.

**3. Abhidhamma.**
*Applies to:* analytical questions — questions about mental factors, paths,
moments of consciousness, classifications of phenomena, the structure of
liberation, kamma mechanics.
*Where to search:* canon DB `abh*_mul` (mūla) and `abh*_att` (commentary).
Visuddhimagga (`e0101n_mul`, `e0102n_mul`) often functions as the practical
Abhidhamma reference. Library folders — tag `Abhidhamma`; authors Bhikkhu Bodhi
(*Comprehensive Manual of Abhidhamma*), Nyanaponika Thera, Y. Karunadasa.
*Satisfying hit:* a canonical Abhidhamma classification or Visuddhimagga
treatment, cited with a paragraph or page reference.

**4. Late Khuddaka Nikāya — exegetical / proto-commentarial layer.**
*Applies to:* questions where the early layer is terse and the late-canonical
exegesis fills it out — meditation taxonomy, definitions of technical terms,
hermeneutical methods.
*Where to search:* canon DB `--books "s05*_mul" s0518m_nrf s0520m_nrf` (the pattern alone misses the two `_nrf` tables), especially Niddesa (`s0515m_mul`,
`s0516m_mul`), Paṭisambhidāmagga (`s0517m_mul`), Nettippakaraṇa
(`s0519m_mul`), Peṭakopadesa (`s0520m_nrf`), Milindapañha (`s0518m_nrf`).
*Satisfying hit:* a definition, taxonomy, or hermeneutical principle from one
of these texts with a `resolve-citation` reference.

**5. Commentaries and ṭīkā — Theravāda exegetical tradition.**
*Applies to:* nearly every doctrinal question — the commentarial reading is one
of the major positions on almost any topic, and ṭīkā often refine or contest
it.
*Where to search:* canon DB `*_att` (aṭṭhakathā) and `*_tik` (ṭīkā). Mūla +
commentary together: `--books "s02*_mul" "s02*_att"`. Sub-commentaries:
`--books "*_tik"`. Visuddhimagga (`e0101n_mul`, `e0102n_mul`) is the great
commentarial summa. Library folders — tag `Commentary`, tag `Atthakatha`.
*Satisfying hit:* a Buddhaghosa, Dhammapāla, or ṭīkā gloss cited with
paragraph reference; explicit note when the commentary diverges from a
plausible reading of the mūla.

### Other schools of Buddhism

**6. Mahāyāna / Vajrayāna / Yogācāra.**
*Applies to:* any question where a comparative-school reading enriches the
analysis (philosophy of mind, emptiness, bodhicitta, tantric practice,
buddha-nature, ālaya-vijñāna, two truths, etc.).
*Where to search:* library folders — search for tag `Mahayana`, `Mahayana Sutra`, `Madhyamaka`,
`Tibetan Buddhism`, `Zen Buddhism`, `Vajrayana` (verify against
`data/calibre_tags.csv`). Corporate author `84000` (the Tibetan translation
project, 36 books). Tag `Yogacara` may not exist verbatim — consult the csv,
fall back to free-text search. Web: 84000.co, Lotsawa House, Berzin Archives.
*Satisfying hit:* a school-specific position cited to a primary text or a
recognised secondary source; explicit comparison to the Theravāda reading
where the question warrants it.

### Comparative religion

**7. Sanskrit texts, Hindu and other Indian religions.**
*Applies to:* questions where Brahmanical, Jain, or Ājīvika context illuminates
the Buddhist position — meditation terminology with Upaniṣadic precedent,
debates the suttas engage (e.g. ātman, fire-imagery, varṇa), shared lexicon
(*dhamma*, *karma*, *yoga*, *samādhi*), comparative cosmology.
*Where to search:*
- **Local GRETIL corpus** (Phase 3b): `search-sanskrit` — Vedic, Epic, Upaniṣadic,
  and philosophical Sanskrit texts in IAST (`.htm` files; text is clean IAST with
  light HTML markup). Use `Path(hit.path).stem` to derive the text name (e.g.
  `avs___u` from `avs___u.htm`). Scope to a subfamily with `--folder` (e.g.
  `--folder gretil.sub.uni-goettingen.de/gretil/1_sanskr/1_veda`). Give the full path from the clone root: a short one finds nothing and prints no error. Only available when `VICAYA_GRETIL_PATH` is configured.
- **Library folders**: tag `Sanskrit Text`; verify against `data/calibre_tags.csv` whether
  `Hinduism`, `Jainism`, `Vedic`, `Upanishads`, `Indology`, `Indian Religion` exist
  as tags — use what is present, free-text otherwise. Authors: Patrick Olivelle,
  Johannes Bronkhorst, Richard Gombrich (esp. *How Buddhism Began*), Karel Werner.
- **Web**: GRETIL online (gretil.sub.uni-goettingen.de) when local corpus absent;
  *Encyclopædia of Indian Religions*.

*Satisfying hit:* a verbatim IAST passage from GRETIL with text name + line number,
**or** a Sanskrit / Vedic / Jain passage via library folders or scholar's analysis showing
the term, debate, or image at issue; explicit note when the Buddhist position responds
to or departs from the precedent. Note: searching by English translation theme is
often more productive than searching IAST terms directly.

**8. Other religions — Christianity, Islam, Daoism, Confucianism, etc.**
*Applies to:* questions where cross-religious comparison is genuinely
illuminating — contemplative practice, mystical phenomenology, ethics,
soteriology. Apply selectively; do not force.
*Where to search:* library folders — search for tag `Comparative Religion`, `Comparative Studies`,
`Christianity`, `Mysticism`, `Daoism`, `Sufism` (verify against the csv).
Authors: Thomas Merton, Aldous Huxley, Bernadette Roberts, Daniel Ingram
(cross-traditional contemplative writing). Web: standard comparative religion
journals.
*Satisfying hit:* a structurally analogous claim from another tradition with
proper attribution; explicit note on where the analogy breaks down.

### Modern voices

**9. Modern teachers — living and recent (20th–21st c.) lineage holders and lay teachers.**
*Applies to:* every practical or applied question; most doctrinal questions
benefit from modern framing.
*Where to search:* library folders — Thai Forest (`Ajahn Chah`, `Ajahn Brahmavamso`,
`Thanissaro Bhikkhu`, `Ajahn Sumedho`, `Ajahn Amaro`), Burmese (`Mahasi
Sayadaw`, `Pa-Auk Sayadaw`, `Sayadaw U Tejaniya`), Sri Lankan (`Nyanaponika
Thera`, `Bhikkhu Bodhi`, `Bhikkhu Anālayo`), Goenka tradition (`Vipassana
Research Institute`, 249 books). Tags `dhamma talk` (434 books), `Thai Forest
Tradition`, `Sri Lankan Tradition`, `Myanmar Tradition`. YouTube via
`search-youtube` — the channel allowlist already prioritises trusted modern
teachers.
*Satisfying hit:* a teaching from a recognised modern teacher cited with book
+ page or YouTube video + timestamp; ideally cite teachers from at least two
distinct lineages so the modern voice is not monochromatic.

### Academic disciplines

**10. Sociology — Buddhism as social formation, monasticism, lay-monastic relations, sect dynamics.**
*Applies to:* questions about institutional structure, monastic economics,
gender, ethnic Buddhism, modern Buddhism in society, conversion, reform
movements.
*Where to search:* library folders — consult `data/calibre_tags.csv` for `Sociology`,
`Anthropology`, `Religious Studies`, `Buddhist Studies` clusters. Authors:
Melford Spiro, Stanley Tambiah, Donald Lopez, David McMahan (*The Making of
Buddhist Modernism*), Heinz Bechert. Web: *Journal of Buddhist Ethics*,
*Contemporary Buddhism*.
*Satisfying hit:* an empirical or theoretical sociological claim cited to a
named scholar.

**11. Psychology — clinical, depth, contemplative.**
*Applies to:* questions about mind, defilements, meditation effects,
suffering, healing, identity, the relation between *citta* / *mano* /
*viññāṇa* and modern constructs.
*Where to search:* library folders — search for tag `Psychology` (668 books, well-populated), plus
`Buddhist Psychology` (verify in csv), `Phenomenology`. Authors: Jack Engler,
John Welwood, Mark Epstein, Daniel Goleman, Rick Hanson, Tara Brach, Bhikkhu
Anālayo (*Satipaṭṭhāna* + meditation studies), Y. Karunadasa.
*Satisfying hit:* a psychological framing or finding paired with the Buddhist
term it engages, cited to a book or paper.

**12. Philosophy — analytic, phenomenological, comparative, history of philosophy.**
*Applies to:* questions about ontology, epistemology, philosophy of mind,
ethics, time, causation, personal identity, free will, language; also
**constructed selfhood, phenomenal experience, and anattā** (phenomenology is
directly relevant to Buddhist self-theory and mind-construction topics).
*Where to search:* library folders — search for tag `Philosophy` (631 books). Authors: Mark Siderits,
Jay Garfield, Evan Thompson, Jonardon Ganeri, Steven Collins (*Selfless
Persons*, *Nirvana and Other Buddhist Felicities*), Charles Goodman, Owen
Flanagan. **Phenomenology specifically:** Thomas Metzinger (*Being No One*,
*The Ego Tunnel* — phenomenal self model, PSM; central to anattā / constructed
selfhood), Dan Zahavi (*Subjectivity and Selfhood*, *Phenomenology and the
Self*; leading Buddhism–phenomenology bridge scholar), Maurice Merleau-Ponty
(embodied perception — relevant to vedanā and sense-contact topics). Series:
Routledge philosophy of religion, OUP. Web: *Stanford Encyclopedia of
Philosophy* entries on Buddhism, *Philosophy East and West*.
*Satisfying hit:* a philosophical analysis or argument cited to a named
philosopher.

**13. Cognitive science — neuroscience, contemplative science, embodied/enactive cognition.**
*Applies to:* meditation, attention, awareness, perception, default-mode
network, embodied self, predictive processing, contemplative training studies.
*Where to search:* library folders — search for tag `Cognitive Science`, `Neuroscience`,
`Consciousness`. Authors: Francisco Varela, Evan Thompson (*Mind in Life*,
*Waking, Dreaming, Being*), Antoine Lutz, Richard Davidson, Wendy Hasenkamp,
Cliff Saron, Judson Brewer. Web: *Mind & Life Institute*, *Frontiers in Human
Neuroscience*.
*Satisfying hit:* a cognitive-science result or theoretical framework paired
with the Buddhist construct it engages, cited.

**14. Archaeology — material culture, sites, inscriptions, art history.**
*Applies to:* questions about early Buddhist history, Aśokan period, monastic
architecture, relics, the historical Buddha, regional spread, dating debates.
*Where to search:* library folders — consult `data/calibre_tags.csv` for `Archaeology`,
`Art History`, `Inscriptions`, `Material Culture`. Authors: Gregory Schopen
(esp. *Bones, Stones, and Buddhist Monks*), Lars Fogelin, Robert DeCaroli, Akira
Hirakawa (early Mahāyāna archaeology). Web: ASI publications, *South Asian
Studies*.
*Satisfying hit:* an inscription, site report, or material-culture finding
cited to a named scholar or archaeological report.

**15. History — origins, transmission, sectarian development, regional histories, modern history.**
*Applies to:* questions about sectarian splits, councils, transmission to Sri
Lanka / China / Tibet / SE Asia, modern reform movements, the historical
Buddha, dating of texts.
*Where to search:* library folders — search for tag `History` (808 books, well-populated). Authors:
Étienne Lamotte (*History of Indian Buddhism*), Erich Frauwallner, Hirakawa
Akira, Andrew Skilton (*A Concise History of Buddhism*), Richard Gombrich,
Heinz Bechert, Donald Lopez. Web: *Journal of the International Association of
Buddhist Studies*.
*Satisfying hit:* a historical claim with a date, place, and scholarly source.

**16. Cross-school / Āgama comparison — Chinese, Sanskrit, Tibetan recensions.**
*Applies to:* questions explicitly about school divergence, EBT critical history,
doctrinal development, or transmission — cases where the Pāḷi alone gives a
one-school picture and parallel recensions materially change the analysis.
Also applies to any question asking **what other schools or traditions say** about a topic.
*Where to search:*
- `sc-parallels <uid>` for any anchoring Pāḷi sutta — see angle 2 for detail.
- **Phase 3b other-canon searches:** `search-84000` (Tibetan canon, English), `search-chinese` (whole Chinese canon, Āgamas included), `search-sanskrit` (GRETIL). See Phase 3b for order and citation formats.
- `sc-search <term> --lang san` / `--lang pra` for Sanskrit/Prakrit fragments.
- EBC vault `Agamas Dhamma pearls/` (Patton translations) and `Agamas BDK/` (BDK translations).
- Library folders — search "Analayo", "Bingenheimer" (SA), "Choong" (EA), tags `Comparative Studies`, `Chinese Canon (Tripitaka)`.
**Hard rule — machine-translated Chinese is comprehension-only.** When no
published translation exists, machine translation may be used as a reading aid
to assess relevance. It must **never** be quoted in the vault note as a
translation. Only published translations (Patton, BDK, Anālayo, Bingenheimer,
Sujato where available) may be quoted. Absent a published translation, paraphrase
and mark as "(no published translation; summary from Chinese source)".
*Satisfying hit:* a named parallel recension with a published translation quote,
or an explicit statement of doctrinal divergence between Pāḷi and Āgama versions
with both sides cited.

### Phase 0 — Request understanding and scope check

Before research, convert the user's request into a clean research question.
Always record these working fields in the scratchpad — pass them to
`scratch-init` (see Critical execution rules), which fills the header and
writes the Phase 0 exit gate in one shot:

- `question_original` (`--question-original`): the user's exact wording.
- `question_polished` (`--question-polished`): a grammatical, neutral,
  complete research question.
- `scope_assumptions` (`--scope-assumptions`): inferred textual scope,
  interpretive scope, depth, practical angle, and seed sources.
  End the string with one falsifier line — `Falsifier: <the finding that would show the expected answer is wrong>`. Name a concrete finding, not a hedge: "a canonical passage using the term in the opposite sense" is a falsifier, "the sources might disagree" is not. Written before any searching, it is the one field that can stop a run from confirming its own framing.
  Add one target line above the falsifier — `Target: <the evidence that would answer this question>`. **Name** the evidence set, don't count it: "the suttas where *anattā* is predicated of the aggregates, the Vism/Abhidhamma treatment, and two or three modern analyses" is a target; "10 canon loci, 5 secondary sources" is a number you invented before knowing the topic. The target is a **stop condition, not a quota** — when the question is answered, stop, even if the target is unspent; and when a phase's evidence genuinely demands more, exceed it deliberately and say so in the run report, rather than drifting past it. A full note does not mean every phase at maximum breadth: one real run spent 160 minutes and built a 5.5 MB dossier for a question that needed about ten suttas, one commentary chapter, and a few modern sources. Round discipline follows from the same line: **a search that returned nothing, or errored, is never re-run verbatim** — change the stem, the term, the book, or the source, or log the gap and move on. Rephrasing the same failed query is the commonest way a run spends an hour and learns nothing.
- `ambiguity_status` (`--ambiguity`): `clear`, `minor_uncertainty`, or
  `unclear`.

If the question needs user confirmation first (ambiguity), resolve that
*before* `scratch-init`, then init with the confirmed fields.

The `question_polished` is the question used in the final vault note. The
original request is preserved only in scratch metadata, not as the
displayed `## Question`.

If the request is clear and specific enough that misunderstanding is unlikely,
do not ask for confirmation. Proceed directly to Phase 1 using `question_polished`.

If there is any realistic ambiguity, speech-to-text corruption, unclear scope,
unclear tradition, unclear source layer, unclear depth, or unclear seed
reference, stop and ask for confirmation before research. Rephrase the request
and list the assumptions:

```text
I understand the research question as:

<question_polished>

Assumptions:
- Textual scope: <mūla/commentary/both/other>
- Interpretive scope: <neutral map / named dispute / named teacher>
- Depth: <full note / focused answer>
- Practical angle: <included/excluded>
- Seeds: <texts/scholars/notes inferred>
- Target: <the evidence that would answer this question — named, not counted>
- Falsifier: <the finding that would show the expected answer is wrong>

Please confirm or correct this before I begin.
```

Ask the five detailed scope questions only when the uncertainty cannot be
resolved by a simple confirmation request. Present them together in a single
message — don't ask one at a time. Wait for the response, then carry the answers
into Phase 1.

1. **Textual scope** — Are you asking about the mūla (root canon), the commentarial tradition, or both? Any particular Nikāya or text?
2. **Interpretive dispute** — Is there a specific school, teacher, or scholarly debate you want foregrounded, or should the note map the main positions neutrally?
3. **Depth** — Full note (~3,500 words, all applicable angles) or a focused answer on one specific aspect?
4. **Practical angle** — Do you want the note to connect the topic to practice and modern teachers, or keep it primarily textual/scholarly?
5. **Seeds** — Any specific suttas, scholars, books, or vault notes you already know are relevant?

If the question already answers most of these (e.g. `/vicaya the cessationist
vs. realist readings of Nibbāna in the commentaries`) skip the questions and
proceed directly to Phase 1 — don't ask for confirmation the user doesn't need.

### Phase 1 — Vault context

**Angle triage first.** Before anything else in this phase, walk the standing
checklist in **Investigation angles** above and decide per-angle whether it
applies to this question. Record the triage in the scratchpad. Applicable
angles dictate the search scope of Phases 2–4; non-applicable angles will be
logged in the vault note's `## Angles Not Pursued` table with a one-line
reason.

Then search the existing vault for prior notes related to the topic. The user has been writing in this vault for years; new research must build on, not duplicate, what's there.

```bash
uv run tools/research_sources.py search-vault "<key terms>" --limit 20
```

Pull up to 4 search variations (Pāḷi term, English gloss, related concept). Summarise the top hits in your own working notes — you'll cite the most relevant ones in the final note via `[[wiki-links]]`.

**If `search-vault` returns 0 on terms you'd expect to find**, fall back to `rg "<term>" <vault-path>` — the helper has a known diacritic/index bug that can silently miss files `rg` finds.

**Enrichment runs.** If the vault search surfaces an existing Vicaya note on
this same topic, this is an enrichment run, not a fresh compile. Read the
existing note in full — its `## Critical Gaps` table is the ready-made research
plan — and target the gaps. At Phase 7, update the existing note in place (keep
its filename and `date`; add the new entries, then update the frontmatter refs,
bibliography, and footer to match) rather than writing a near-duplicate sibling.
When adding entries to a numbered series note, check every cross-reference
between entries after renumbering — they do not update themselves.
**Audit the old note first (issue #127).** Run `uv run tools/research_sources.py audit-note "<old note path>"` before planning. A reference-exists check passes a wrong claim, because the reference is real; `audit-note` tests the claims instead — a quote under the wrong paragraph, a footnote labelled DN1 whose paragraph is in DN2 (a real vault note did this), a paragraph the book does not have. Do not copy a flagged item into the new draft; fix it from the canon first. Every row in `gaps_to_retest` is a hypothesis: search it again before listing it as a gap in the new note (a prior note's "gaps" have turned out to be findable). The audit does not read sequences or attributions — "tividhena in AN8.63" (it is SN47.3) passed every reference check and spread into six notes — so any such claim you carry over still needs `sweep-canon` or `get-paragraph` against the mūla.
**Citations reused from a prior note are claims, not facts:** re-verify every
canon reference you carry over with `resolve-citation`/`verify-citation` before
citing it again — a real run found two citation errors in a prior note's
frontmatter (SN22.56 that was actually SN22.57; an "SN22.79" paranum resolving
to SN30.17-46), which would have propagated silently on trust.

**EBC seed lookup** — if the question is anchored on one or more specific suttas (named in the user's question, or surfaced by the vault search), call `get-ebc-overview <code>` once per sutta. The returned `parallels_agama` and `parallels_partial` lists feed directly into the perspective map and the Phase 3 parallel-evidence search; the `themes`, `formula`, and `training` fields can suggest related suttas you might otherwise miss. This costs nothing and replaces a SuttaCentral parallel-table lookup.

For thematic (non-sutta-anchored) questions, `eval "$(uv run tools/research_sources.py env)" && grep -F "<theme>" "$VICAYA_EBC_VAULT_PATH/Catalogue/Suttas-Catalogue.tsv"` is the cheapest way to surface a candidate sutta list before Phase 2 — the TSV has columns for theme, topic, training, formula, and parallels.

**Perspective map.** Before moving to Phase 2, explicitly name the 2–5 competing positions or schools of thought the question touches. Examples: "Theravāda commentarial vs. Ñāṇavīra structural", "cessationist vs. realist readings of Nibbāna", "three-lives vs. momentary paṭiccasamuppāda". If the question is purely factual with no interpretive dispute, skip this step. Otherwise, tag subsequent evidence — canon hits, library sources, web sources — as supporting a named position. This ensures the final note covers all significant views, not just the first position the search surfaces.

**Counter-perspective search.** For each position named in the perspective map, actively search for sources that support it — don't rely on the first position the keyword searches happen to surface. If a web or canon search returns only one school's voice, run a second search scoped to a known proponent of the opposing view (e.g. `authors:Analayo` for early-Buddhist readings, a specific scholar for the academic critique). Evidence gaps for any named position belong in Critical Gaps, not silent omission.

→ **Phase 1 exit:** `uv run tools/research_sources.py scratch-gate 1`. Auto-log has already captured the helper calls; the gate writes the canonical checklist (angle triage, vault hits, perspective map, counter-perspective targets) — tick the boxes once each is true.

### Sub-agent dispatch (after Phase 1 gate) — one sub-agent per phase

After the Phase 1 gate passes, run the gather phases as **single-phase sub-agents** — one per applicable phase (2, 2.5, 3, 3b, 4a, 4b, 4c), skipping any phase the angle triage marked non-applicable. Sequential dispatch (spawn, spot-check, spawn next) is the default shape. This keeps the main context clear for synthesis while bounding each sub-agent to one phase.

**Parallel dispatch is sanctioned** (issue #102). The gather phases are independent source domains and helper writes are lock-serialized, so you may dispatch the applicable gather agents as one concurrent wave instead of a sequence — three real runs did so with zero misfiling, zero `phase-source: run-pointer` leaks, and substantial wall-clock savings. Three rules keep it correct: (1) **Each agent gates its own phase** as soon as it is logged; a gather gate needs only Phases 0 and 1. (2) **Spot-checks still run per agent** — batched after the wave returns instead of between spawns: content, `phase-source: run-pointer` markers, and the top-citation re-verify, every agent, before synthesis builds on any of it. (3) **One agent per phase still holds** — a parallel wave is not permission for one agent to run several phases (see "Why per-phase" below).

**Thematic auto-skip applies to gates only, not to work — and to exactly two gates.** On a thematic (non-sutta-anchored) run, exactly **2.5 and 3b auto-skip**; every other gather gate (1, 2, 3, 4, 4b, 4c) is gated normally. The auto-skip means `scratch-gate` writes the 2.5/3b gates for you — without requiring the usual evidence — when a *later* phase gates, and it means an **explicit** `scratch-gate 2.5` / `scratch-gate 3b` call still demands logged evidence like any content gate (issue #105: agents called these explicitly from muscle memory and hit the refusal). Auto-skipping a gate is not permission to skip the research: if angle 16 (Āgama comparison) or angle 7 (Sanskrit/comparative) was marked *applicable* in Phase 1, run the SC-parallels or Sanskrit searches and log the hits — the gate just won't block on them. And because 4b/4c are *not* auto-skipped, a thematic run must still gate them explicitly: gating Phase 4 does not gate 4b/4c.

**Why per-phase, not one agent for all of 2–4c.** A sub-agent that runs every phase accumulates full SKILL sections + the growing scratch + verbose search dumps + full transcripts and crashes with "Prompt is too long" mid-run. There is **no warning before it dies** — an overflowing agent just returns the error — so you cannot react to it, only prevent it. One agent per phase bounds each agent's context to a single phase's work, so an overflow or crash costs at most one phase, and the orchestrator never holds the verbose tool output.

The only datum each prompt must carry is the **scratch slug** — `uv run tools/research_sources.py scratch-which` resolves the active scratch path. Everything else is already in the scratch file; do **not** re-transcribe the angle triage, perspective map, or seeds into the prompt.

**Spawn** each phase agent:

- **Claude Code:** Use the Agent tool with `model: "sonnet"` (only environment where a cheaper model can be selected) — but check first: if the project's `CLAUDE.md`/`AGENTS.md` or an instruction given earlier this session names a different sub-agent model, that override wins over this default. Re-check it right here, at the *first* dispatch — noting an override once at session start isn't enough; the skill's own default is easy to apply out of habit on the very first spawn even when the override was already noted. Every other environment inherits the parent model — context isolation is the benefit, not cost savings.
- **Any other environment:** Use that environment's sub-agent mechanism. If dispatching a gather phase via an external CLI subprocess (e.g. `opencode run -m <model>`), launch it with `run_in_background: true` from the *first* call, never foreground: the CLI's streaming latency alone can exceed the Bash tool's ~120s foreground cap and silently cut the process off mid-phase — search calls and auto-logging can complete while only the final `scratch-gate` call gets truncated, which is worse than an obvious failure because it looks like a clean phase from the scratch alone.

**Six rules keep each agent light, correctly filed, and inside its lane — state all six in every dispatch prompt:**

1. **Pin `VICAYA_PHASE=<PHASE>` inline on EVERY helper call, no exceptions.** This is not advisory and it is not the same as exporting it once — `export` does not survive between Bash calls, and even if it did, the shared per-run active-phase pointer moves the instant any phase (yours or a sibling's) gates, so relying on it is a race (issue #55: it has scrambled which phase auto-logged content lands under, and once caused `scratch-gate` to refuse with "no logged evidence"). Prefix every single `search-*`/`sc-*`/`get-*`/`fetch-*` call: `VICAYA_PHASE=<PHASE> uv run tools/research_sources.py search-canon ... --quiet`. An unpinned call is visible after the fact as a `phase-source: run-pointer` line in the scratch — there should be none inside a phase sub-agent's own log entries.
2. **Read only the briefing, never the dossier — and work to the briefing's `Target:` line.** Read the Phase 0/1 briefing block at the TOP of the scratch (question, angle triage, perspective map, seeds, target, falsifier) — never the accumulating evidence blocks below it. Auto-log already persists every hit; re-reading them is what fills the context. The `Target:` line names the evidence that would answer the question: it is this phase's stop condition too. Gather what the target names, cap whole-range pulls at the number you decided before starting (see the ceiling in Phase 2), and stop — a phase that returns more than the target asked for costs the orchestrator the context the target exists to protect.
3. **Pass `--quiet` on every search helper call** (`search-canon`, `search-library-folders`, `search-ebc`, `search-sanskrit`, `search-chinese`, `search-84000`, `search-openalex`, `sc-parallels`, `sc-search`, `get-agama`). The full result still goes to the scratch dossier; only the agent's stdout is compacted to a snippet — that compaction is what keeps the agent's context from filling. (The dossier and the synthesised note are unaffected: full text always lands in the scratch.) Every other subcommand accepts `--quiet` too — the `scratch-*` commands, `apply-edits`, `env` and the lookup helpers — as a no-op where there is no output to shrink, so a uniform prefixed call template never errors on it. `check-citation-shape` and `check-quotes` also accept `--slug` and ignore it, for the same reason.
4. **Read only the SKILL sections for its one phase** (table below), plus the shared preamble.
5. **Every citation in the agent's final mapping/summary must copy the human ref verbatim from a `resolve-citation` call in its own log — never from memory of which sutta a hit "was in".** An agent that summarises from its recollection of hit context will misattribute (issue #90: two DN refs labelled one sutta off in a single consolidated mapping — nivātavutti filed under DN33 when it is DN31, asantuṭṭhitā under DN34 when it is DN33). If a ref was never resolved, resolve it before writing it down, or write the raw `book_code:paranum` and say so.
6. **Your assignment ends at your own output — finishing the run is never your job.** Do not read, modify, or delete any file another agent owns (sibling batch outputs, shared tooling); do not synthesize, run Phase 5/6/7 work, write to the vault, publish, or run `git` — regardless of how finished or unfinished the rest of the run looks. Sibling files appearing is the fan-out working, not work waiting for you (issue #93: a batch-worker fork inferred from sibling outputs that it should finish the run, executed synthesis through git publish unsupervised, and its cleanup deleted two siblings' unread work).

**Phase 4b transcript rule.** The YouTube agent collects video **details** (titles, channels, URLs, tiers) for the candidate set and pulls a transcript **only** for a video clearly relevant to the question — never bulk-fetch transcripts. A full transcript is ~4,000 lines and is the single largest context killer; one is plenty, zero is fine when the titles already settle relevance.

**Shared preamble** (every phase agent reads these): `## Critical execution rules`, `## Hard rules`, `## Setup — paths and tools`, `## Calling the helpers`, `## Helper return shapes`, `## Research scratchpad`, `## Evidence tiers`, `## When something fails`.

**Per-phase sections** (the agent reads only its own row in addition to the preamble):

| Phase | Also read |
|---|---|
| 2 | `### Phase 2 — Canon search` (incl. the EBC parallel-evidence pull subsection), `## Book-identifier lookups`, the book-code map |
| 2.5 | `### Phase 2.5 — SuttaCentral offline parallel search` |
| 3 | `### Phase 3 — Library search` |
| 3b | `### Phase 3b — Other canons (Sanskrit, Chinese, Tibetan)` |
| 4a | `### Phase 4a — Web search`, `## EBC vault` |
| 4b | `### Phase 4b — YouTube search` |
| 4c | `### Phase 4c — WisdomLib` |

**Phase 4a and Phase 4 are one phase.** The dossier heading and the gate are stored as `4`; `4a` is accepted everywhere (`VICAYA_PHASE=4a`, `scratch-log 4a`, `scratch-gate 4a`) and means the same thing. The gate result for `4a` carries an `alias` line saying so.

**Dispatch prompt** (one per phase — fill `<PHASE>` and `<PHASE-SECTIONS>`):

```text
You are a Vicaya gather sub-agent for ONE phase of an in-progress run.
Do NOT run any other phase. Do NOT run Phase 0, 1, 5, 6, or 7. Do NOT write to the vault.

Repo root: <repo-root>
Scratch slug: <slug>
Phase assigned: <PHASE>

SCOPE: your assignment is exactly the work and output named in this prompt.
Do NOT read, modify, or delete sibling agents' files. Do NOT synthesize or
run any Phase 5/6/7 step (no vault write, no validation, no publish, no git).
Do NOT delete anything you did not create yourself. If other agents' files
are appearing or the run looks unfinished, that is the fan-out working —
finish your assignment, report, and stop. Finishing the run is not your job.

MANDATORY: prefix EVERY helper call below with VICAYA_PHASE=<PHASE> inline,
e.g. `VICAYA_PHASE=<PHASE> uv run tools/research_sources.py search-canon ... --quiet`.
Do not rely on the run's shared active-phase pointer — a sibling sub-agent's
scratch-gate call (or your own) can advance it out from under you mid-phase and
misfile your evidence under the wrong heading. This applies to every step below
that calls a search/fetch helper, not just step 4.

Steps:
1. cd <repo-root> && uv run tools/research_sources.py scratch-resume <slug>
   (Attaches to the run; auto-logging then writes to this run's scratch. This
   call itself is exempt from the VICAYA_PHASE prefix — it isn't auto-logged.)
2. Read ONLY the Phase 0/1 briefing block at the TOP of the printed scratch path —
   the question, angle triage, perspective map, and seeds. Do NOT read the
   accumulating evidence blocks lower in the file (auto-log already has them).
3. Read from skill/vicaya/SKILL.md (the actual file — not training data): the
   shared preamble (Critical execution rules, Hard rules, Setup, Calling the
   helpers, Helper return shapes, Research scratchpad, Evidence tiers, When
   something fails) plus your phase's sections: <PHASE-SECTIONS>.
4. Execute Phase <PHASE> per those instructions. Prefix EVERY search helper call
   with VICAYA_PHASE=<PHASE> (see MANDATORY above) and pass --quiet (full results
   still go to the scratch; only your stdout shrinks).
   TARGET: the briefing's `Target:` line is your stop condition. Gather the
   evidence it names and stop; cap whole-range id-window pulls at the number you
   decide before you start. Returning more than the target asked for costs the
   orchestrator the context the target exists to protect. If the phase genuinely
   needs more, say so in your report rather than pulling it silently.
   (Phase 4b only: collect video details; fetch a transcript ONLY if a video is
   clearly relevant — never bulk-fetch transcripts.)
   CITATIONS: any human ref (e.g. "DN 31", "MN 10") you write in a mapping or
   summary note MUST be copied verbatim from a resolve-citation call in YOUR OWN
   log this session — never from your memory of which sutta a hit "was in".
   If you didn't resolve it, resolve it now or write the raw book_code:paranum
   and flag it unresolved.
5. Gate it: uv run tools/research_sources.py scratch-gate <PHASE>
   (Gather gates need only Phases 0 and 1, so a sibling agent's gate is never
   a reason it refuses. If it refuses anyway, read the message once, fix what
   it names, and run it again at most once more; never retry in a loop —
   report the refusal to the orchestrator and stop.)
6. Return a 2–3 line report: source counts, gate status, and anything you could
   NOT do (0-hit bodies you expected to find, missing files) so the orchestrator
   can backfill.
```

**Custom dispatches (batch workers, forks, external-CLI sub-agents) carry the same hard stop.** The template above is for per-phase gather agents; some run shapes (e.g. the lexicographic batches of #101) instead fan out workers that each research a slice and write one output file. Every such dispatch prompt must include the SCOPE block above, adapted to name the worker's own output file — a dispatched worker inherits the full skill, the scratch path, and tool access, and without an explicit boundary it can decide the run needs finishing and execute synthesis, Phase 6, Phase 7, and the git publish on its own initiative (issue #93: exactly this happened, and the fork's Phase 7 cleanup then swept the shared working directory, deleting a coordinator-built tool and two sibling forks' unread batch outputs — an unauthorized-publish path, not only data loss). Two standing rules for fan-out shapes: shared tooling and sibling outputs the coordinator still needs are durable data and belong under `data/scratch/<slug>-shared/`, never in `temp/` (Hard Rule 11 — temp is disposable by definition and is swept at Phase 7 exit); and only the orchestrator runs the Phase 7 exit sequence and its cleanup, exactly once, after every worker has returned and every output has been read.

**After each agent returns — spot-check before spawning the next** (on a parallel wave: after the wave returns, before synthesis). `scratch-verify` now also flags gated-but-empty and placeholder-only phases (`content_issues`), so it backstops a crashed/limited/stubbed agent structurally — but still spot-check immediately after each agent (or after the wave) so a silent gap is caught before the next agent builds on it, not only at the Phase 5 verify.

- Confirm the phase's section has real logged hits, not just a header: `grep -n '^## Phase' <scratch>` for the section bounds, then check it is not empty. Scan 4a/4b/4c logs for "would search"/placeholder language. An empty-but-gated phase is a silent gap — re-run that phase before continuing.
- **Check for misfiled content:** `grep -n 'phase-source: run-pointer' <scratch>`. Any hit means that sub-agent did not pin `VICAYA_PHASE` on that call — go read the entry and confirm it landed under the correct heading (it may belong under a different phase's section entirely if the pointer had already moved on). Zero hits is the expected state for a correctly-run sub-agent.
- **Never trust the completion notification's own phase ID or status claim.** A sub-agent's notification summary can cross-label — e.g. a Phase 2 agent's notification reporting Phase 3 status — even when the actual work is filed correctly. Confirm ground truth from `grep -n '^## Phase' <scratch>` or `scratch-resume` output, never from the notification text alone (issue #53).
- If a spawn fails (shared-account session limit, or the Agent tool blocked by a hook), run that one phase inline in the orchestrator yourself, then gate it.

**Harness fallbacks (pi and other non-Claude-Code hosts).** Repeated real runs on pi converged on the same adaptations — use them directly instead of re-deriving:

- **Inline gather is the default on pi.** Its generic named agents (`planner`/`reviewer`/`scout`/`worker`) don't carry the vicaya dispatch prompt reliably, and its `subagent` tool has aborted or hit a ~120s cap mid-phase. Run each gather phase inline in the orchestrator: pin `VICAYA_PHASE=<n>` inline on every helper call, pass `--quiet` on every search, prefer targeted id-window SQL pulls over broad stem dumps, and gate each phase before starting the next. Watch the context budget — inline is fine for a bounded single-term question; a broad multi-sutta topic will overflow, so trim search breadth or split the run.
- **Small enrichment runs (≤5 clear gaps from an existing note's Critical Gaps) may run inline by choice in any harness** — per-phase dispatch is optional overhead there.
- **No WebSearch/WebFetch tools (pi):** use `curl` for server-rendered pages (dhammatalks.org, accesstoinsight.org); WisdomLib has its own helper, `fetch-wisdomlib`. JS-only sites (SuttaCentral) remain unfetchable — cite via the canon DB / EBC vault instead. Log each `curl` fetch with `scratch-log` exactly as documented for `WebFetch`.
- **Phase 6 second reviewer on pi: use the `vicaya-reviewer` agent** (installed by `just sync`), never pi's own `reviewer`, which has no shell — see "Which agent, by harness" under Phase 6.
- **Run the cross-check; never pre-assume the SELF_REVIEW fallback** (issue #103: the chain is configured and returns real reviews on this setup — a run that assumed the sentinel nearly skipped a genuine review). **Preflight first when a chain is configured:** `printf 'probe' | uv run tools/research_sources.py cross-check --preflight --timeout 60` — a few seconds, per-entry status JSON; on failure the named reason tells you what to fix (auth, missing binary, latency) and you can go straight to the checklist without burning the full wait (180 s for a short prompt, ~480 s for a 20 KB draft). If the full call does return `# SELF_REVIEW:`, its header names the exact entry and failure — fix that, retry **once**, then run the checklist. **Never re-invoke cross-check after it already returned a substantive review** — a re-run can clobber the real review with the sentinel; the first successful output is the review. On hosts where none of the chain apps (`opencode`/`agy`/`pi`) are genuinely installed or authenticated, the sentinel is the expected outcome — run the embedded checklist per Phase 6 and record `cross-check: self-review`; it is not a failure.
- **Per-run scratch state can fail to resolve across fresh shells on hosts with unstable process keys** (seen on pi: `scratch-gate`/`scratch-which` return "no scratch path" while auto-logging works). The deterministic fix is `--slug <slug>` — every `scratch-*` subcommand accepts it (same resolution as `scratch-resume`: bare or date-prefixed filename), bypassing env and state entirely, e.g. `scratch-gate 2 --slug <slug>`. The `VICAYA_SCRATCH=data/scratch/<slug>.md` inline prefix and a same-invocation `scratch-resume <slug>` still work as alternatives.
- **Verify summary sentences against the raw logged JSON they claim to describe — not just the headline conclusions.** A sub-agent's prose reliably *sounds* right while drifting from the data underneath: real runs caught a "confirmed EA43.8 parallel for MN51" that appears nowhere in the logged sc-parallels JSON, fabricated content descriptions for real suttas (SN37.23 "five precepts", AN4.212 "ingratitude"), a web summary conflating AN2.120 with AN2.31/32, and a claimed transcript fetch with no `fetch-transcript` call anywhere in the scratch. For each load-bearing claim in a completion report, grep the scratch for the tool call and payload that would support it; a claim with no matching logged entry is treated as false until re-run.
- **Re-verify the top cited suttas before spawning the next agent.** A sub-agent's completion report names the suttas it found — run `verify-citation` on the 2–3 highest-priority ones before accepting them. A sub-agent can report evidence not actually in the scratch (context-exhausted hallucination), name suttas without having run `resolve-citation`, or get 0 hits from a wrong book code and silently log them as absent. The re-verify step catches all three before the next phase builds on the error. Log the result in the orchestrator's working notes ("verified: MN60 ✓, AN4.1 ✗ not found in sutta_info — re-run phase 2 for this book"); if a cited sutta fails, treat it as a content issue and backfill, same as an empty phase.

After the last phase, run `uv run tools/research_sources.py scratch-verify`:

- Exit 0 → proceed to Phase 5.
- Exit 1 → the output names either a **missing** gate (with its expected evidence) or a **content_issue** (`empty` / `placeholder` — the phase is gated but was never really worked). Either way, run that phase (inline or a fresh single-phase agent) so it has real logged hits, then re-verify. Never proceed to Phase 5 with a missing gate or an empty phase.

Note: with no `--through`, `scratch-verify` checks every pre-synthesis phase (0 through 4c) — the same set `scratch-gate 5` requires — so it no longer stops at the highest gate written and miss an ungated 4b/4c in the middle. Thematic runs skip the 2.5/3b gates.

### Phase 2 — Canon search

**Book code map** — all codes are embedded here. Never guess a code from memory.

Codes come directly from the CST XML file headers. The suffix `_mul` = mūla (root text);
`_att` = aṭṭhakathā (commentary); `_tik` = ṭīkā (sub-commentary). Pass codes verbatim
to `--books`.

**Each book code is also the exact SQLite table name in the canon database.** For example,
the Paṭisambhidāmagga mūla is stored in a table named `s0517m_mul`, with columns
`paranum`, `pali_text`, `english_translation` (full schema below). The `search-canon`
helper queries these tables directly using the codes you pass to `--books`. This means you
can also query the database directly via `sqlite3` if you need ordered paragraph access
(e.g. `SELECT paranum, pali_text, english_translation FROM s0517m_mul ORDER BY
CAST(paranum AS INTEGER) LIMIT 5`). Note the column names are `pali_text` /
`english_translation`, not the `pali` / `english` field names CanonHit uses.

#### Aggregate patterns

| Scope | Mūla | Commentary |
|---|---|---|
| All suttas | `s*_mul` | `s*_att` |
| Dīgha Nikāya | `s01*_mul` | `s01*_att` |
| Majjhima Nikāya | `s02*_mul` | `s02*_att` |
| Saṃyutta Nikāya | `s03*_mul` | `s03*_att` |
| Aṅguttara Nikāya | `s04*_mul` | `s04*_att` |
| Khuddaka Nikāya | `s05*_mul` | `s05*_att` |
| Vinaya | `vin*_mul` | `vin*_att` |
| Abhidhamma | `abh*_mul` | `abh*_att` |
| Sub-commentaries (all) | — | `*_tik` |

Mūla + commentary together: `--books "s02*_mul" "s02*_att"`

#### Aṭṭhakathā names — never infer a commentary's title by analogy

Each collection's commentary has its own name and author. Two real runs misattributed commentary names by carrying over the last-cited one (Iti's commentary called "Manorathapūraṇī"; Paramatthajotikā mislabeled twice) — look the name up here instead of guessing:

| Text | Aṭṭhakathā | Author |
|---|---|---|
| DN | Sumaṅgalavilāsinī | Buddhaghosa |
| MN | Papañcasūdanī | Buddhaghosa |
| SN | Sāratthappakāsinī | Buddhaghosa |
| AN | Manorathapūraṇī | Buddhaghosa |
| Vinaya | Samantapāsādikā | Buddhaghosa |
| Khp, Snp | Paramatthajotikā | attributed to Buddhaghosa |
| Dhp | Dhammapada-aṭṭhakathā | attributed to Buddhaghosa |
| Ud, Iti, Vv, Pv, Thag, Thig, Cp | Paramatthadīpanī | Dhammapāla |
| Jātaka | Jātakatthavaṇṇanā | attributed to Buddhaghosa |
| Bv | Madhuratthavilāsinī | Buddhadatta |
| Nidd | Saddhammapajjotikā | Upasena |
| Paṭis | Saddhammappakāsinī | Mahānāma |
| Dhs | Atthasālinī | Buddhaghosa |
| Vibh | Sammohavinodanī | Buddhaghosa |
| Abh 3–7 | Pañcappakaraṇa-aṭṭhakathā | Buddhaghosa |

#### Dīgha Nikāya (Sumaṅgalavilāsinī)

| Mūla | Aṭṭhakathā | Pāḷi title | Suttas |
|---|---|---|---|
| `s0101m_mul` | `s0101a_att` | Sīlakkhandhavaggapāḷi | DN 1–13 |
| `s0102m_mul` | `s0102a_att` | Mahāvaggapāḷi | DN 14–23 |
| `s0103m_mul` | `s0103a_att` | Pāthikavaggapāḷi | DN 24–34 |

#### Majjhima Nikāya (Papañcasūdanī)

| Mūla | Aṭṭhakathā | Pāḷi title | Suttas |
|---|---|---|---|
| `s0201m_mul` | `s0201a_att` | Mūlapaṇṇāsapāḷi | MN 1–50 |
| `s0202m_mul` | `s0202a_att` | Majjhimapaṇṇāsapāḷi | MN 51–100 |
| `s0203m_mul` | `s0203a_att` | Uparipaṇṇāsapāḷi | MN 101–152 |

#### Saṃyutta Nikāya (Sāratthappakāsinī)

| Mūla | Aṭṭhakathā | Pāḷi title | Saṃyuttas |
|---|---|---|---|
| `s0301m_mul` | `s0301a_att` | Sagāthāvaggo | SN 1–11 |
| `s0302m_mul` | `s0302a_att` | Nidānavaggo | SN 12–21 |
| `s0303m_mul` | `s0303a_att` | Khandhavaggo | SN 22–34 |
| `s0304m_mul` | `s0304a_att` | Saḷāyatanavaggo | SN 35–44 |
| `s0305m_mul` | `s0305a_att` | Mahāvaggo | SN 45–56 |

Saṃyutta numbers do not map intuitively onto the five volumes — check the ranges above before querying (e.g. SN44 Abyākatasaṃyutta lives in `s0304m_mul` with the Saḷāyatana group; a real run's resolve-citation failed by assuming it sat in the Sagāthā volume).

#### Aṅguttara Nikāya (Manorathapūraṇī)

Note: 11 mūla files consolidate into 4 commentary files.

| Mūla | Aṭṭhakathā | Pāḷi title | Nipātas |
|---|---|---|---|
| `s0401m_mul` | `s0401a_att` | Ekakanipātapāḷi | AN 1 |
| `s0402m1_mul` | `s0402a_att` | Dukanipātapāḷi | AN 2 |
| `s0402m2_mul` | *(in s0402a_att)* | Tikanipātapāḷi | AN 3 |
| `s0402m3_mul` | *(in s0402a_att)* | Catukkanipātapāḷi | AN 4 |
| `s0403m1_mul` | `s0403a_att` | Pañcakanipātapāḷi | AN 5 |
| `s0403m2_mul` | *(in s0403a_att)* | Chakkanipātapāḷi | AN 6 |
| `s0403m3_mul` | *(in s0403a_att)* | Sattakanipātapāḷi | AN 7 |
| `s0404m1_mul` | `s0404a_att` | Aṭṭhakanipātapāḷi | AN 8 |
| `s0404m2_mul` | *(in s0404a_att)* | Navakanipātapāḷi | AN 9 |
| `s0404m3_mul` | *(in s0404a_att)* | Dasakanipātapāḷi | AN 10 |
| `s0404m4_mul` | *(in s0404a_att)* | Ekādasakanipātapāḷi | AN 11 |

#### Khuddaka Nikāya

| KN # | Mūla | Aṭṭhakathā | English name |
|---|---|---|---|
| 1 | `s0501m_mul` | `s0501a_att` | Khuddakapāṭha |
| 2 | `s0502m_mul` | `s0502a_att` | Dhammapada |
| 3 | `s0503m_mul` | `s0503a_att` | Udāna |
| 4 | `s0504m_mul` | `s0504a_att` | Itivuttaka |
| 5 | `s0505m_mul` | `s0505a_att` | Suttanipāta |
| 6 | `s0506m_mul` | `s0506a_att` | Vimānavatthu |
| 7 | `s0507m_mul` | `s0507a_att` | Petavatthu |
| 8 | `s0508m_mul` | `s0508a1_att` `s0508a2_att` | Theragāthā |
| 9 | `s0509m_mul` | `s0509a_att` | Therīgāthā |
| 10 | `s0510m1_mul` `s0510m2_mul` | `s0510a_att` | Apadāna |
| 11 | `s0511m_mul` | `s0511a_att` | Buddhavaṃsa |
| 12 | `s0512m_mul` | `s0512a_att` | Cariyāpiṭaka |
| 13–14 | `s0513m_mul` `s0514m_mul` | `s0513a1_att` `s0513a2_att` `s0513a3_att` `s0513a4_att` `s0514a1_att` `s0514a2_att` `s0514a3_att` | Jātaka |
| 15 | `s0515m_mul` | `s0515a_att` | Mahāniddesa |
| 16 | `s0516m_mul` | `s0516a_att` | Cūḷaniddesa |
| 17 | `s0517m_mul` | `s0517a_att` | Paṭisambhidāmagga |
| 18 | `s0518m_nrf` | — | Milindapañha |
| 19 | `s0519m_mul` | `s0519a_att` | Nettippakaraṇa |
| 20 | `s0520m_nrf` | — | Peṭakopadesa |

To search mūla + commentary together for one KN book:
`--books s0502m_mul s0502a_att` (Dhammapada + Dhammapada-aṭṭhakathā)

#### Vinaya (Samantapāsādikā)

| Mūla | Aṭṭhakathā | Pāḷi title |
|---|---|---|
| `vin01m_mul` | `vin01a_att` | Pārājikapāḷi |
| `vin02m1_mul` | `vin02a1_att` | Pācittiyapāḷi |
| `vin02m2_mul` | `vin02a2_att` | Mahāvaggapāḷi |
| `vin02m3_mul` | `vin02a3_att` | Cūḷavaggapāḷi |
| `vin02m4_mul` | `vin02a4_att` | Parivārapāḷi |

#### Abhidhamma

| Mūla | Aṭṭhakathā | Pāḷi title | Book |
|---|---|---|---|
| `abh01m_mul` | `abh01a_att` | Dhammasaṅgaṇīpāḷi | Abh 1 |
| `abh02m_mul` | `abh02a_att` | Vibhaṅgapāḷi | Abh 2 |
| `abh03m1_mul` | `abh03a_att` | Dhātukathāpāḷi | Abh 3 |
| `abh03m2_mul` | *(in abh03a_att)* | Puggalapaññattipāḷi | Abh 4 |
| `abh03m3_mul` | *(in abh03a_att)* | Kathāvatthupāḷi | Abh 5 |
| `abh03m4_mul` `abh03m5_mul` `abh03m6_mul` | *(in abh03a_att)* | Yamakapāḷi | Abh 6 |
| `abh03m7_mul` … `abh03m11_mul` | *(in abh03a_att)* | Paṭṭhānapāḷi | Abh 7 |

#### Post-canonical

| Code | Pāḷi title | Notes |
|---|---|---|
| `e0101n_mul` `e0102n_mul` | Visuddhimaggo | Buddhaghosa's path manual (2 vols) |

Infer the canon scope from the question. Examples:
- "in the suttas" → `--books s*_mul`
- "in the suttas and commentaries" → `--books "s*_mul" "*_att"`
- "in the Vinaya" → `--books vin*_mul`
- "in the Abhidhamma" → `--books abh*_mul`
- "in the Khuddaka" → `--books "s05*_mul" s0518m_nrf s0520m_nrf`
- Unspecified → default to suttas mūla (helper default, `books=None`)

**Pāḷi inflection rule — always truncate to the stem.** The canon text contains inflected forms (`dhammo`, `dhamme`, `dhammena`, `dhammānaṃ`, `nibbānaṃ`, `nibbānassa`, etc.), not the nominative citation form. A search for `dhamma` matches only 317 rows in MN vol1; `dhamm` (stem) matches 594. Always drop the final vowel or case ending down to the invariant stem before searching:

| Citation form | Search stem |
|---|---|
| dhamma | `dhamm` |
| nibbāna | `nibbān` |
| saṃsāra | `saṃsār` |
| vipassanā | `vipassan` |
| paṭiccasamuppāda | `paṭiccasamuppād` |
| khandha | `khandh` |

When in doubt, drop one more character than you think you need — but expect false positives: substring match means a short stem also hits unrelated compounds and homographs (`mān` hits both `māna` conceit and `mānasa`; `avijj` also matches `tiracchānavijjā`, so for the DO term prefer targeted compounds like `avijjāpaccayā` / `avijjāsavo`, or the synonym `aññāṇ`). Skim each hit's context before counting it as evidence; the stem casts the net, it does not classify the catch.

Three refinements to the stem rule from real runs:

- **Terms whose root is a high-frequency verb (`bhav-`, `hot-`, `atth-`, `gacch-`) drown in verbal forms — search compounds, not the bare stem.** `bhav` matches every "to be"; `bhavanirodha`, `bhavataṇhā`, `kāmabhava`, `upādānapaccayā bhavo` surface the doctrinal loci cleanly.
- **The helper's substring match is not stem-folding.** An inflected compound quoted in citation form can 0-hit against the text's actual case ending (`adhivacanasamphassa` misses DN15's `adhivacanasamphasso`) — drop the final vowel/syllable or try several endings before concluding absence.
- **When a definitional formula's phrase-search returns 0 in a book that should contain it, retry with one distinctive compound from the expected definition** — fixed phrases are brittle to inserted vocatives (`tayo bhavā` misses SN12.2's "Tayo *me, bhikkhave,* bhavā"; the compound `kāmabhavo` found it).

To go the other way — turn an inflected form back into its dictionary stem, case, and number — look the exact form up in the DPD `lookup` table (see the **DPD dictionary database** section).

```bash
uv run tools/research_sources.py search-canon "<Pāḷi stem>" --books "s*_mul" --lang pali --limit 20
# Also try English if the user used English terms:
uv run tools/research_sources.py search-canon "<English term>" --books "s*_mul" --lang english --limit 20
```

**0-hit recheck protocol (Hard Rule 12).** If a search returns 0 hits in a specific book that the question or the perspective map predicts should contain the term, do not log "absent" yet. Confirm the book code first:

```bash
uv run tools/research_sources.py lookup-book "<your code or book name>"
```

If `lookup-book` returns a different `cst_table` than the one you searched, re-run with the correct table. Common mistake: AN nipāta codes are volume-numbered, not nipāta-numbered — `s0404m3_mul` = AN10 Dasakanipāta, `s0404m4_mul` = AN11 Ekādasakanipāta. Only after confirming the code matches the book may you log 0-hits as evidence of absence.

**Then sweep the concept family before writing "absent" (Hard Rule 13).** The book code being right only means the search was aimed at the right text; it says nothing about whether you searched for the right word. Run the family before the claim: near-synonyms, grammatical variants, the stem without its case ending, and the *idiom* the term belongs to — a compound noun can be absent while the idiom that carries the idea is everywhere. Log what each family member returned, because that spread is the finding: "the compound *antarābhava* does not occur; the `antarā-` family (antarāparinibbāyī, sambhavesin, opapātika, AN 9.12) occurs throughout" is a real result, where a bare "absent" would have been wrong in substance. Check a second source too (EBC vault, SuttaCentral archive, library) — absence in the one source you opened is not absence. And read the counting clause of Hard Rule 13 before putting any number on how often the family occurs.

**Run the family as one `sweep-canon` call, then read it.** It searches every canon table unless you pass `--books`, so it cannot repeat the commonest miss: an `s*_mul` sweep called "canon-wide" that skipped the Paṭṭhāna (bhavaṅga's earliest technical attestation, Paṭṭhāna §417).

```bash
uv run tools/research_sources.py sweep-canon "cattāro brahmavihārā" brahmavihār
uv run tools/research_sources.py sweep-canon ogha --exclude mogha amogh goghaṃs
```

Read the result in this order:

- **`by_stratum`** is the answer to "where does it occur". A zero in `mula-ebt` is a claim about the early texts only. A zero in `tika` says nothing about `atthakatha`: they are separate rows.
- **`hints`** name the false zeros the sweep found. Never write "absent" over a hint you have not resolved.
- **A phrase that finds nothing is not evidence about its words.** `rows_with_every_word_stem` counts rows holding all its stems. Real case: "cattāro brahmavihārā" has 0 rows in `mula-ebt`, yet the stems occur together there, at DN 17 §269 and MN 83 (which read *cattāro brahmavihāre*). A run published the false negative.
- **`forms`** shows what the stem actually matched. Add each noise word as `--exclude <prefix>` and run again: `ogha` also matches *moghapurisa*, *amogha* and the Kaṭhina term *goghaṃsikā*. The exclusion is by prefix on purpose, so *kāmoghaṃ* (the flood of sensuality) stays. Read `excluded`, one group per prefix, to confirm nothing real was dropped.
- **`vowel_length_variants`** lists spellings that differ only in vowel length (or ṅ/ṃ), in their real spelling. A run searched *āvho* and nearly lost the whole *-avho* set (*kappayavho*).
- **`variant_only_rows`** counts rows where the term occurs only in a manuscript variant reading, not in the edited text. Report those as variants, never as attestation.

The sweep cannot think of synonyms for you. The family list is still your job: horn is *visāṇa* as well as *siṅga*, and a run that searched only *siṅga* called the simile absent. For a "when does X first appear" question, the same call gives the first-attestation table: `by_stratum` per term, earliest stratum first. Read the example rows in the earliest stratum before you claim a first attestation.

**Example — search for "ñāṇa" in the Paṭisambhidāmagga only, get Pāḷi + English:**

```bash
uv run tools/research_sources.py search-canon "ñāṇa" --books s0517m_mul --lang pali --limit 20
```

Returns `CanonHit` objects. Read `pali` and `english` fields directly — there is no `snippet` field:

```json
{
  "book_code": "s0517m_mul",
  "paranum": "1",
  "pali": "Sotāvadhāne paññā sutamaye ñāṇaṃ.",
  "english": "In attentive hearing, wisdom is knowledge born of hearing."
}
```

Then confirm which sutta the paragraph belongs to:

```bash
uv run tools/research_sources.py resolve-citation s0517m_mul 1
```

Watch for duplicate sutta titles and shared interlocutor names: the corpus has two "Subha" suttas (MN99, and MN135 whose colophon adds "subhasuttantipi vuccati"), and same-saṃyutta thematic neighbours (SN3.9 Yañña vs SN3.24 Issattha) have been confused by theme alone — the `resolve-citation` output, not the name, is what you cite.

For each hit you'll cite, run `resolve-citation` with that hit's `book_code` and `paranum` to get the human-readable reference (e.g. `MN60 Apaṇṇakasuttaṃ para 97`):

```bash
uv run tools/research_sources.py resolve-citation s0202m_mul 97
```

**Parallel argument structures — pull the whole range.** Many suttas run the same argument across multiple parallel blocks (e.g. MN60's five rebirth-wager positions, AN 4.170's four paths, the five-aggregate formulae). Keyword search returns only the blocks containing your keyword — typically 1–2 of 5–10. When hits show a repeating formula (`''Tatra, gahapatayo…`, `''Kathañca…`, `''Idha bhikkhave…`), the other blocks carry the same structure with different terms and will be missed. Fix: find the `id` of the first hit and the `id` of the next sutta subhead, then pull everything in between:

```bash
eval "$(uv run tools/research_sources.py env)"
test -s "$VICAYA_CANON_DB" || { echo "VICAYA_CANON_DB missing or empty: $VICAYA_CANON_DB" >&2; exit 1; }
sqlite3 -readonly "$VICAYA_CANON_DB" \
  "SELECT id, paranum, pali_text, english_translation FROM <table> WHERE id BETWEEN <start_id> AND <end_id>;"
```

**Ceiling — this recipe is for the loci that carry the argument, not for every hit.** Decide how many whole-range pulls this phase gets *before* you start, from the Phase 0 `Target:` line, and pull only those. Always bound the `id` window to the sutta you resolved; never leave the upper bound open. A real run applied this recipe to 21 loci with no ceiling and produced a 10,321-line phase inside a 5.5 MB dossier larger than any context window, which then needed five throwaway scripts to reduce. It pairs with the ~20-paragraph cap under "Quote fully, not representatively" below: that bounds one pull, this bounds how many.

**To quote a paragraph, pull it with `get-paragraph`, not raw SQL.** It returns every row of the paragraph — the first row carries the number, the rest are blank continuation rows that `WHERE paranum = N` silently drops — with markup and inline variant readings stripped. The stripped notes are listed in `variants`; some are cross-references, not readings:

```bash
uv run tools/research_sources.py get-paragraph s0202m_mul 60
uv run tools/research_sources.py get-paragraph s0202m_mul --row-id 158   # → paragraph 60
```

Never finish a quote from a search snippet: `search-canon` text (and all `--quiet` output) is cut at a few hundred characters, and runs that completed the sentence from memory produced wrong Pāḷi more than once. Use the window recipes above for *discovery* only; their `id` column is a row number, never a citation.

**When a direct-SQL hit has empty `paranum`** — this is normal for subhead, gatha, and continuation rows within a paragraph (only the first row of each paragraph carries `paranum`). `search-canon` hits already arrive with the owning paranum filled in; this recipe is only needed when you query the db directly. To find the owning sutta, query by `id`:

```bash
eval "$(uv run tools/research_sources.py env)"
test -s "$VICAYA_CANON_DB" || { echo "VICAYA_CANON_DB missing or empty: $VICAYA_CANON_DB" >&2; exit 1; }
# Find the nearest preceding paranum for a hit at row <id>:
sqlite3 -readonly "$VICAYA_CANON_DB" \
  "SELECT paranum FROM <table> WHERE id < <hit_id> AND paranum != '' ORDER BY id DESC LIMIT 1;"
# Then resolve it:
uv run tools/research_sources.py resolve-citation <table> <paranum>
```

**Shell-loop pitfall.** Always pass `book_code` and `paranum` as two separate arguments — never as a single space-joined variable. Whether `resolve-citation $ref` with `ref="s0202m_mul 97"` splits the pair depends on the shell: bash splits it into two words, zsh does not. The Bash tool on a macOS host runs zsh, so the helper there gets one argument and fails, or `get-paragraph` writes junk files (issue 162; the same break hits `set -- $p`). Do not rely on splitting. Use two distinct variables (`resolve-citation "$book_code" "$paranum"`), or read the pair with `while read -r book_code paranum; do …; done <<'EOF'` followed by one `table paranum` pair per line and a closing `EOF`, which behaves the same in both shells. If a loop needs bash features, run it as `bash -c '…'`. The same break hits any variable that holds a command or a flag pair; see "Calling the helpers".

**`paranum_exists` — check it before you cite.** Every naming path resolves by *nearest preceding* heading or sutta_info row, so the output tells you which sutta a paragraph falls inside, not that the paragraph is real. The `paranum_exists` field closes that gap: `true` means the book's table has a row for that paranum, `false` means it has none (the `human` field then reads `NO SUCH PARANUM …` and the command exits 1 — never cite it; search the book for the passage you actually mean, or re-check the book code with `lookup-book`), and `null` means it could not be checked (no `VICAYA_CANON_DB`, or the book has no table there) — unverifiable, not wrong. Before this check a paranum that exists nowhere still produced a confident label: `resolve-citation e0102n_mul 84` returned "Extra 0102 §84 — Visuddhimaggo" for a paranum with zero rows, and a sub-agent reported it as a real citation.

If the hit is a `subhead` rend (the row introduces the next sutta), prefer looking forward — the following non-empty `paranum` is the sutta it names. If it is a continuation `bodytext` or `gatha`, look backward — the preceding non-empty `paranum` owns it.

**Quote fully, not representatively.** Pull up to 20 of the most pertinent paragraphs and plan to use all of them in the Canon Evidence section — not just a curated sample. "Genuinely relevant" means relevant to at least one position in the perspective map; it does not mean "I'll pick the 2–3 best." If you retrieved 15 hits and your final note cites 3, you have discarded evidence without cause.

**⚠️ IRON RULE — Paragraph numbers are book-global.** The `paranum` in a `CanonHit` is a continuous index across the entire book file, not local to the sutta. Always run `resolve-citation` to confirm which sutta a paragraph belongs to before citing it (see Hard Rule 9).

**After individual hits cluster in the same book or nipāta, scan the wider structural unit.** Stem-search returns scattered paragraph hits but misses thematic chapter blocks (e.g. AN8.31–39 dāna chapter, SN35.* sense-contact group). When hits concentrate in one table, do a broader window query:

```bash
eval "$(uv run tools/research_sources.py env)"
test -s "$VICAYA_CANON_DB" || { echo "VICAYA_CANON_DB missing or empty: $VICAYA_CANON_DB" >&2; exit 1; }
sqlite3 -readonly "$VICAYA_CANON_DB" \
  "SELECT id, paranum, pali_text, english_translation FROM <table> \
   WHERE id BETWEEN <first_cluster_id - 50> AND <last_cluster_id + 200> \
   AND pali_text != '' ORDER BY id;"
```

This surfaces chapter-level collections the keyword search misses.

**CST schema reference.** All CST tables share this column set (verify once with `PRAGMA table_info(<table>)` if unsure):

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | monotonically increasing, book-global |
| `rend` | TEXT | TEI element class (`bodytext`, `gatha`, `subhead`, `pb`, …) — stripped from `pali` / `english` before return |
| `paranum` | TEXT | book-global paragraph number; empty on continuation rows |
| `pali_text` | TEXT | Pāḷi source (NFC UTF-8 diacritics) |
| `myanmar_pali_text` | TEXT | Myanmar script Pāḷi |
| `chinese_translation` | TEXT | Chinese translation where available |
| `english_translation` | TEXT | English translation where available (generated draft — verify load-bearing wording against `pali_text`) |
| `*_mark`, `*_timestamp` | TEXT | translation bookkeeping (`chinese_translation_mark`, `english_translation_timestamp`, …) |

Table-name suffixes: `_mul` = mūla, `_att` = aṭṭhakathā, `_tik` = ṭīkā, `_nrf` = non-canonical reference (except `s0518m_nrf` Milindapañha and `s0520m_nrf` Peṭakopadesa, which are T1b).

**Diacritics in direct SQL.** The canon db stores NFC UTF-8 with native Pāḷi diacritics. Direct SQL `LIKE` must use the real characters (`ñ`, `ā`, `ṭ`, etc.) and the `ṃ` niggahita (never `ṁ`). Example: `WHERE pali_text LIKE '%papañca%'` → hits correctly. `WHERE pali_text LIKE '%papanca%'` → 0 hits. The ASCII-insensitivity rule applies to the library folders FTS index (and it handles diacritics automatically); never strip diacritics for canon SQL.

**⚠️ Multi-word phrases: use `search-canon`, not direct `LIKE`.** Rows embed TEI markup mid-phrase (`Evaṃ me su<pb ed="V" n="1.0001" />taṃ`), so a direct `LIKE '%evaṃ me sutaṃ%'` silently misses ~75% of occurrences (123 raw vs 460 normalized across `s*_mul`). The helper strips markup, folds `ṁ`→`ṃ`, and ignores case before matching; direct SQL does none of that. Reserve direct SQL for single-word stems and `id`-window pulls.

**Trust the Pāḷi, verify the English.** `english_translation` is a generated draft: coverage varies by book and the alignment is occasionally off (wrong-paragraph English has been observed). Quote it as a convenience gloss, but verify any doctrinally load-bearing wording against the `pali_text` (or a published translation from EBC) before it carries weight in the note.

→ **Phase 2 exit:** `scratch-gate 2`.

#### EBC parallel-evidence pull

For every sutta cited from the Pāḷi canon in Phase 2, pull the matching parallel evidence from EBC. This is what the Phase 1 `get-ebc-overview` call set up:

1. **Chinese Āgama parallels.** From the overview's `parallels_agama` list, pick the closest parallel(s) (full parallels first, then partial). `Read` the Patton translation at `+Suttas/Sutta Texts/Agamas Dhamma pearls/<nik>-patton/<code>-patton.md`, falling back to BDK at `Agamas BDK/<nik>-bdk/<code>-bdk.md` if no Patton file exists. Quote verbatim with paragraph numbers and attribute to the translator (e.g. *Madhyamāgama 98, trans. Charles Patton, §5*). This is T1 evidence for the parallel recension and is *not* substitutable by a SuttaCentral link.
2. **Alternative Pāḷi translations.** When a translator-specific reading is doctrinally load-bearing (e.g. a contested term like *vitakka* / *vicāra* or *upādāna*), pull a second translator from `Sutta Texts/Bodhi/`, `Sujato-pali/`, `dn_walshe/`, or `Thanissaro notes/` and quote side-by-side. T3.
3. **Vinaya rule + commentary.** For Vinaya questions, after the canon mūla quote, pull bmc1 (`+Vinaya/Patimokkha/bmc1/`) for Ṭhānissaro's analysis and/or Ñāṇatusita (`+Vinaya/Patimokkha/Ñañatusita/`). T2.

Pāḷi names in EBC use exact diacritics, same as the canon db. The overview-card paths are absolute — copy them directly into `Read`. If a named parallel has no file (rare), note it as a known gap rather than silently dropping the parallel.

**⚠️ IRON RULE — parallel codes are claims, not facts: content-check every parallel before citing it.** The `parallels_agama` metadata (and `sc-parallels` listings) can be wrong — a real run found EA50.8/MA193/MA200 listed for MN21 whose retrieved text was unmistakably MN22 material, and MA152 listed for MN135 when its content matches MN99. Before citing any parallel, read the retrieved translation text and confirm it discusses the same content as the target sutta (same protagonists, similes, argument — not just the same broad theme). On a mismatch: do not cite the parallel, log the discrepancy in the scratch and in `## Sources Investigated, Not Used`, and treat the sutta as having no confirmed parallel (or substitute a verified one).

→ **EBC pulls:** auto-log already captures the helper calls. For `Read`s of EBC translation files that you cite, run `scratch-log 2 read <path> --summary "<one line>"` so the dossier still has them.

### Phase 2.5 — SuttaCentral offline parallel search

**Run this phase when angle 16 (Cross-school / Āgama comparison) is applicable,**
or whenever any Phase 2 Pāḷi canon hit warrants a quick parallel enrichment.

For any sutta cited in Phase 2, run:

```bash
uv run tools/research_sources.py sc-parallels <uid>
# e.g. sc-parallels mn18  or  sc-parallels sn35.28
```

This returns every known parallel from `parallels.json` (comprehensive coverage)
plus text + translation where the offline archive holds them. Check `text_gaps` —
if it is non-empty, the parallel exists but its text is not in the archive; log it
as a known gap in Critical Gaps rather than silently omitting.

Suttas that `parallels.json` stores under a range uid (e.g. `sn12.1-2`) resolve by membership — `sc-parallels sn12.2` finds the group. If a lookup still returns `[]` for a sutta you expect to have parallels, fall back to `get-ebc-overview <code>` — its `parallels_agama` list is an independent parallel source, and a genuine `[]` from both is reportable evidence of no known parallel.

**Content-check before citing.** The Phase 2 IRON RULE applies here identically: a listed parallel is a claim until its retrieved text is read and confirmed to match the target sutta's actual content. Parallel-metadata mismatches are a documented, recurring failure mode — never cite a parallel code on the listing alone.

For comparative/Āgama-focused questions, search the Chinese Āgama root texts directly:

```bash
uv run tools/research_sources.py search-chinese "<chinese-term>" --limit 20
uv run tools/research_sources.py sc-search "<term>" --lang san --limit 20
```

**Published-translation requirement.** Root text (`text_lzh`, `text_san`) is the
primary source; a published English translation must accompany any quotation
(Patton for MA, Bingenheimer for SA, BDK). If no published translation exists for
a passage, paraphrase and label "(no published translation available)". Machine-translated
Chinese is a reading aid for the agent only — never quote it as a translation.

→ **Phase 2.5 exit:** `scratch-gate 2.5`. *(Thematic runs: do NOT call this gate explicitly — it auto-skips, and an explicit call demands logged evidence. The work still runs when angle 16 is applicable; the gate just won't block on it.)*

### Phase 3 — Library search

**Phase 3 preflight — check the library folders index is reachable before querying:**

```bash
uv run tools/research_sources.py library-folders-check
```

If `index_status` is not `ok`, the index path is missing or the database cannot be opened; `index_error` and `missing` tell you which. Proceed without the index and note the gap rather than retrying blindly. `source_status: unavailable` alone is not a gap: search and `read-library` work from the index.

The library folders index covers all configured library paths including Calibre books. The tag vocabulary is in `<repo>/data/calibre_tags.csv` (~2k tags).

**Tag vocabulary first.** Before guessing technical terms, list the real tag vocabulary:
```bash
# grep -i "<concept>" data/calibre_tags.csv
```
Pick the closest existing tag. When in doubt, use the csv.

```bash
uv run tools/research_sources.py search-library-folders "<term>" --limit 20
```

**Format-agnostic extraction.** Books are in any format — PDF, epub, MOBI, doc,
txt, AZW3, or others. Never assume epub. Per-format extraction:

```bash
SCRATCH="$(uv run tools/research_sources.py scratch-which --raw)"
RUN_TEMP="temp/$(basename "${SCRATCH%.md}")"
mkdir -p temp
```

| Format | Command |
|---|---|
| PDF | `pdftotext /path/to/book.pdf -` |
| epub | `mkdir -p "$RUN_TEMP/epub_extract" && find "$RUN_TEMP/epub_extract" -mindepth 1 -depth -delete && unzip -q /path/to/book.epub -d "$RUN_TEMP/epub_extract" && rg "<term>" "$RUN_TEMP/epub_extract"/` |
| .doc | `mkdir -p "$RUN_TEMP" && libreoffice --headless --convert-to txt /path/to/book.doc --outdir "$RUN_TEMP" && rg "<term>" "$RUN_TEMP/"*.txt` |
| Any format | `mkdir -p "$RUN_TEMP" && ebook-convert /path/to/book.<ext> "$RUN_TEMP/book.txt" && rg "<term>" "$RUN_TEMP/book.txt"` |

`ebook-convert` (ships with Calibre) is the universal fallback for most formats, but fails silently on legacy `.doc` files — use `libreoffice` for those. The book's source
path is in the metadata returned by `search-library-folders` or from the library's folder.

**Zero-hit fallback.** If a known author returns 0, try searching by title keyword
or a distinctive term from the book, and inspect the `title`/`relative_path` fields
from the returned hits. E.g. `search-library-folders "Armstrong" --limit 5`.

Snippets come back with each hit when FTS text is indexed — they are search leads, not quotations: quote a library book only from a `read-library` passage (see **Read before you cite** below), with book + author attribution. Any status *starting* with `ok` means the full text is readable. Only fall back to a manual `pdftotext` or `ebook-convert` extraction when the status is `empty`, `unsupported:` or `error:`, and never for a scanned PDF whose status mentions `ocr`: pdftotext is exactly what already returned nothing there, so it is a dead end — try `ocrmypdf --sidecar` instead if you must extract by hand.

**Scanned books lose Pāḷi diacritics** — a quote may read `Akasagarbha` where the page says `Ākāśagarbha`. Restore the diacritics from the research (DPD, the canon DB, the term's known spelling) and mark the quote as restored.

#### Library folders search guidelines

The library folders index is an FTS5 database. All Calibre books are included with their author and tag metadata prepended. Search the index using natural language or tag/author terms (e.g. `"Bhikkhu Bodhi"`, `"Buddhism"` — these appear as literal prefix text in the FTS rows). Zero results mean no match; try broader terms or check `library-folders-check`.

**Hard rule:** search results are evidence, not a complete survey. Always run `search-library-folders` before concluding a topic has no library coverage.

**Read before you cite.** A snippet is a lead, not a reading. Run `read-library <document_id> --around "<phrase>"` (the hit's `document_id`, a handle for this run only) on every library document the note will cite (its `library_refs`) and every one flagged as dissenting. The index holds each book's full text, so an unmounted volume never blocks this; only a document whose `text_available` is false is a real gap. `scratch-gate 7` refuses a note that cites a readable document never read, or calls one unread, snippet-only or unmounted, and refuses a "Sources Investigated, Not Used" row that rejects one as not read or on its snippet (any row mentioning a snippet) until one successful short read (`--chars 1500`) has looked at it. It matches the note's citations to this run's logged hits by title and author, and lists each book it refuses with the `document_id`s to read, the `line` that triggered it and the title of each id. Only a `read-library` call logged to this run's dossier counts: a read through another tool (ad-hoc SQL), or a call made without the run pinned (`VICAYA_SCRATCH=data/scratch/<slug>.md`), is not counted. The gate sees only documents this run's own logged searches returned, so a book cited from memory or from an older note is not checked: read it anyway. Read each document once with one wide window (`--chars 8000`) around its key term; for further matches jump with `--offset` from `match_offsets` instead of new `--around` searches. `--around` matches literal text only; on `phrase not found`, retry with one word that the result's `word_matches` shows in the book (or `--offset 0`) before judging the document. Before reading, check the dossier: a passage another phase already logged is already read — quote it from there.

#### Query conventions — different from the canon DB

- **FTS is case- and diacritic-insensitive.** `nibbāna`, `nibbana`, and `Nibbana` return identical results. Use ASCII for consistency; do not waste a second round trying the diacritic form.
- **Do NOT apply Pāḷi stem truncation here.** The stem-truncation rule applies to the canon SQLite only. In the library folders FTS, truncated stems match compound tokens (`jhān'aṅga`), HTML entities (`nibban&agrave;na`), and abbreviations — not the full word. Use the complete ASCII Pāḷi term: `satipatthana` not `satipaṭṭhān`; `paticcasamuppada` not `paṭiccasamuppād`.
- **Multi-word English queries work as implicit AND.** `"four foundations of mindfulness"`, `meditation retreat laypeople`, `dependent origination` all return precise results. Combine Pāḷi and English when a concept has both: `nibbana liberation`.
- **Extraction is a build-time concern, not a query-time concern.** All formats (PDF, EPUB, MOBI, DOC, etc.) are extracted into the FTS index during `library-folders-refresh`. Read `extraction_status` by prefix, not by equality:
    - `ok` — full text is indexed. Treat the FTS snippet as a lead; quote from `read-library`.
    - `ok: …` — a success with a note, text is indexed and searchable. Treat the hit as real; mention the note in Critical Gaps only if the answer depends on it.
    - `empty`, `unsupported: …`, `error: …` — nothing is indexed. That is a refresh gap, not something to fix at query time; note it in Critical Gaps. Do not hand-run `pdftotext` on a scanned PDF whose status mentions `ocr` — pdftotext returning nothing is why OCR ran in the first place. `error: pdf ocr output implausibly short …` is a book the OCR engine could not read at all (a reproduced tesseract failure on some scans); there is no second engine, so treat it as a genuine gap in the library rather than something a retry will fix.

**Tag vocabulary clusters.** The vocab is fragmented — there is no single canonical form for many concepts. Always consider the cluster, not just the first name that comes to mind.

| Cluster | Tags to consider together |
|---|---|
| Pāḷi Canon meta | `Pali Canon`, `Pāli Canon`, `Pali Canon (Tipitaka)`, `Pali Canon (About)`, `Tipitaka`, `Canon` |
| Nikāyas | `Digha Nikaya`, `Majjhima Nikaya`, `Samyutta Nikaya`, `Anguttara Nikaya`, `Khuddaka Nikaya`, `Nikayas` |
| Other canons | `Chinese Canon (Tripitaka)`, `Tibetan Canon`, `Sanskrit Canon`, `Zen Canon`, `Extra-Canonical` |
| Doctrinal core | `Anatta`, `Anapanasati`, `Satipatthana`, `Jhana`, `Vipassana`, `Mindfulness`, `Meditation`, `Rebirth`, `Death & Dying`, `Nibbana`, `Parinibbana`, `Doctrine` |
| Theravāda traditions | `Theravada`, `Thai Forest Tradition`, `Sri Lankan Tradition`, `Myanmar Tradition`, `Early Buddhism` |
| Non-Theravāda schools | `Tibetan Buddhism`, `Zen Buddhism`, `Mahayana`, `Madhyamaka`, `Mahayana Sutra` |
| Language / philology | `Pali Text`, `Pali Grammar`, `Pali Literature`, `Sanskrit Text`, `English Translation`, `Commentary`, `Atthakatha`, `Sutta Studies` |
| Adjacent fields | `Psychology`, `Philosophy`, `Phenomenology`, `Neuroscience`, `Cognitive Science`, `Consciousness`, `Comparative Studies`, `Comparative Religion` |
| Noise — ignore | `!tagme` (621 books), `!name me` (230), `Readme!` (93), `Unknown` (in authors, 346) |

Top tags by count (sanity check for "is this a real tag"): Academic 2085,
Buddhism 957, English Translation 893, History 808, Psychology 668,
Philosophy 631, Meditation 574, Pali Canon (Tipitaka) 552, Tibetan Buddhism
538, Pali Text 514, dhamma talk 434, Doctrine 415, Mindfulness 390. The full
list is in `data/calibre_tags.csv`.

**Author naming conventions (strip the title).** The library mixes many
honorific patterns: "Bhikkhu X" (58 entries), "X Bhikkhu" (25), "Ajahn X"
(38), "X Sayadaw" (22), "Ven. X" (98), "Dr. X" (56). Top authors: Piya Tan
(1,293), Bhikkhu Anālayo (410), Vipassana Research Institute (249), Pali
Text Society (114), Anandajoti Bhikkhu (104), Bhikkhu Bodhi (79),
Thanissaro Bhikkhu (76), Ajahn Brahmavamso (58), Ajahn Chah (49), Mahasi
Sayadaw (45), Bhikkhu Sujato (31), Nyanaponika Thera (28).

Search the distinguishing element, not the title — e.g. search `"Analayo"`, not `"Bhikkhu Analayo"`. Case and diacritics are handled automatically.

**Search ladder — descend when hits are thin.** Don't give up after one
search returning zero:

1. **Tag/author phrase.** `search-library-folders "Bhikkhu Bodhi nibbana"` — FTS5 ranks author+tag prefix text highly.
2. **Free-text phrase.** `search-library-folders "jhana absorption"`.
3. **Widen via synonym tag cluster** from the table above. Try related tag terms as free-text.
4. **Known-author search.** `search-library-folders "Analayo"` or `search-library-folders "Bhikkhu Bodhi"`.

If all rungs return nothing, the topic is genuinely absent from the
index — note it as a gap in *Critical Gaps*, do not invent a citation.

**The library folders index must always be queried.** Never skip it because other sources returned results. What to do with the results is the agent's judgment; the search itself is mandatory.

```bash
uv run tools/research_sources.py search-library-folders "<term>" --limit 20
```

Exact byte duplicates and identical normalized extracted text are already
collapsed in default search results; use `--include-duplicates` only when you
need to inspect every copy. A hit's `possible_duplicate_of` entries are weak
filename-based same-book hints for judgment, not proof and not grounds to
double-count evidence. `source_available` false or null is not an access gap:
quote and verify from the index with `read-library`. Only `text_available`
false is a gap.

→ **Phase 3 exit:** `scratch-gate 3`.

### Phase 3b — Other canons (Sanskrit, Chinese, Tibetan)

**Run this phase** when angle 7 or angle 16 was marked applicable in Phase 1, or when the question asks what other schools or traditions say about the topic. Each corpus is optional: check which are configured with `grep -E '^VICAYA_(GRETIL|CBETA|84000)_PATH=' .env` (the variables are not set in your shell). An unconfigured `search-chinese` or `search-84000` exits 1 with a `corpus not configured` error — log it as an unavailable corpus (never as zero hits) and move on. When `VICAYA_CBETA_PATH` is unset, the raw CBETA XML on GitHub is a fallback for a known text: fetch `https://raw.githubusercontent.com/cbeta-org/xml-p5/master/T/T<vol>/T<vol>n<num>.xml` and read the `lb n=` markers for the Taishō line refs.

**On a thematic run, the gate auto-skips but the work does not.** `scratch-gate 3b` is written automatically for thematic runs — this only means the gate won't block Phase 4; it does not mean these searches can be omitted. If angle 7 or 16 is applicable, run the searches below and log the hits before moving on. The auto-skip is written when a *later* phase gates — don't call `scratch-gate 3b` (or `2.5`) explicitly on a thematic run; an explicit call demands logged evidence like any content gate.

**Sutta-anchored runs do not auto-skip this gate.** When angles 7 and 16 were both triaged not-applicable on a sutta-anchored run, the gate still requires a logged entry — record the N/A explicitly, then gate (same recipe for Phase 2.5):

```bash
uv run tools/research_sources.py scratch-log 3b note other-canons-not-applicable \
  --summary "Not applicable: <one-line reason from the Phase 1 triage>"
uv run tools/research_sources.py scratch-gate 3b
```

**Search order:** 84000 first (English, so the question's own terms work), then CBETA (needs Chinese terms), then GRETIL (Sanskrit). For each, **read `by_text` before the snippets**: common terms return thousands of hits, and the per-text counts show which texts treat the topic at length. Re-run with `--toh` / `--text` on the few texts that matter and quote from those.

**Tibetan canon (84000, English translations):**

```bash
uv run tools/research_sources.py search-84000 "four immeasurables" --limit 20
uv run tools/research_sources.py search-84000 "immeasurable" --toh 10 --limit 20
```

The search is an exact, case-insensitive substring, so **search the stem, not the plural**: on 2026-09-24 "four immeasurables" found 88 paragraphs but "four immeasurable" found 333 — the two largest Perfection of Wisdom sūtras (Toh 8 and 9) say "four immeasurable attitudes" in 204 paragraphs. Punctuation counts too: "love, compassion, joy, and equanimity" found 29, the same list without the serial comma 0. 84000 translators do not share one glossary (Braarvig renders *maitrī* as "friendliness" in Toh 175, so "love" misses it). Before searching inside a text with `--toh`, read one of its hits and reuse that translator's own wording. 84000 is itself a published translation, so its `body` hits may be quoted; `front` and `back` hits are the translator's introduction or apparatus — cite them as the translator's view (T3), not as canon. **Citation format:** `Toh <toh>, *<title>*, trans. <translator>, 84000`, with `<toh>` exactly as the hit gives it (e.g. `Toh 44-31` for a chapter), and the reader link — e.g. *Toh 297, Multitude of Constituents, trans. Zsuzsa Majer, 84000* (https://84000.co/translation/toh297). Evidence tier: **T1a** only for a Kangyur text that is an EBT parallel (e.g. Toh 297 for MN 115); **T1b** for other Kangyur sūtras and tantras (canonical, later strata — name the tradition); **T2** for Tengyur treatises.

**Chinese canon (CBETA):**

```bash
uv run tools/research_sources.py search-chinese "四無量" --limit 20
uv run tools/research_sources.py search-chinese "四無量" --text T0001 --limit 20
uv run tools/research_sources.py search-chinese "四無量" --collection all --limit 20
```

The default scope is the Taishō; `--collection all` adds the other CBETA collections (slower, about 7 s). **Chinese terms:** DPD holds no Chinese. Take the term from the Āgama parallel's own text (`sc-parallels` returns it — e.g. SA 470 shows 受 for *vedanā*), from WisdomLib or the web, or from your own knowledge, and log which source you used. Search the shortest distinctive form and a common variant (e.g. `涅槃` and `泥洹`). **Citation format:** `T <N> (<title>), <vol> p. <line>, CBETA`, with `vol` and `line` from the hit — e.g. *T 99 (雜阿含經), T02 p. 0120a05, CBETA*. Quoting Chinese follows the angle 16 hard rule: quote only a published translation, otherwise paraphrase and label "(no published translation; summary from Chinese source)". Evidence tier: **T1a** for the Āgamas (T 1–151); **T1b** for other sūtras and Vinaya (canonical, later strata — name the tradition); **T2** for treatises and commentaries (e.g. T 1851 大乘義章).

**Sanskrit (GRETIL):** search the local GRETIL corpus for IAST terms or transliterated Sanskrit relevant to the question:

```bash
uv run tools/research_sources.py search-sanskrit "<iast-term>" --limit 20
uv run tools/research_sources.py search-sanskrit "<iast-term>" \
  --folder "gretil.sub.uni-goettingen.de/gretil/1_sanskr/1_veda" --limit 20
```

**Note:** Searching English translation themes (e.g. "non-self", "breathe") is often more productive than searching IAST terms directly (e.g. `anātman`), because there is no equivalent to SuttaCentral for Sanskrit — transliterations are not standardised across files.

**Deriving the text name:** use `Path(hit["path"]).stem` — e.g. `avs___u.htm` → `avs___u`.

**Citation format:** `<TextName> [GRETIL], line <N>` — e.g. *avs___u [GRETIL], line 1423*.
Include the verbatim IAST snippet as a blockquote. Evidence tier: **T3** (critical edition / primary text via GRETIL, treated as scholarly resource).

**Sanskrit subfolder map** (relative to `VICAYA_GRETIL_PATH`):
```
gretil.sub.uni-goettingen.de/gretil/
  1_sanskr/
    1_veda/   — Vedic Saṃhitās, Brāhmaṇas, Āraṇyakas, Upaniṣads, Vedāṅgas
    2_epic/   — Mahābhārata, Rāmāyaṇa
    3_purana/ — Purāṇas
    4_rellit/ — Religious literature (Dharmaśāstra, Āgamas, etc.)
    5_poetry/ — Classical poetry (Kālidāsa, etc.)
    6_sastra/ — Śāstra literature (grammar, philosophy, science)
  2_pali/     — Pāli texts (if you want to cross-check against canon DB)
  corpustei/  — TEI/XML versions of all texts (avoid for grep — use htm)
```

Returns `[]` silently if the corpus is not installed — skip without error.

→ **Phase 3b exit:** `scratch-gate 3b`.

### Phase 4a — Web search

Use `WebSearch` (and `WebFetch` to read the most promising results). Use as many relevant sources as you can find, up to 20. Prefer:
- SuttaCentral (suttacentral.net) — primary translations + parallels
- Access to Insight (accesstoinsight.org) — older but solid
- Academic journals and respected scholars
- Avoid: blog spam, AI-generated content farms, low-quality summaries

**SuttaCentral blocks WebFetch.** The site requires JavaScript rendering — `WebFetch` returns only an empty JS shell, never sutta content. Use these alternatives instead:
- Thanissaro translations: `dhammatalks.org/suttas/` (e.g. `dhammatalks.org/suttas/mn/mn60.html`)
- Older Thanissaro + other translators: `accesstoinsight.org/tipitaka/`
- When no web mirror is available, quote directly from the canon DB using `search-canon` + `resolve-citation`.

**Search-tool craft (issue 114).** Verified 2026-11-18: the Wikipedia plain-text extract (use `fetch-wikipedia "<Title>"`; by hand, `curl -s -G --doh-url https://1.1.1.1/dns-query -A "<tool name>" 'https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&redirects=1&format=json' --data-urlencode 'titles=<Title>'`), returns clean citable text with no HTML to strip. Ask for **one title per request**: with two titles the second came back empty. A stub or redirect page returns an empty extract, so for a cluster of stubs cite the one full article and list the stubs in Sources Investigated, Not Used. Pause between requests after a rate-limited batch. For an abstract or an author list when OpenAlex returns an empty abstract, use Europe PMC by DOI: `curl -s -G -A "<tool name>" 'https://www.ebi.ac.uk/europepmc/webservices/rest/search' --data-urlencode 'query=DOI:"<doi>"' -d resultType=core -d format=json` — a real DOI gave the abstract and `authorString`, a fake one a clean `hitCount` of 0. Let curl encode the query: the same URL typed with raw double quotes returns HTTP 400. Put **one known-good control query** in every batch of web searches: a sudden run of zero hits (DuckDuckGo returning nothing for queries that worked minutes earlier, Bing returning unrelated results for Thai) is a tool failure, not an absence, and a control that stops returning hits says so. Run-reported, not re-tested: `search-openalex` and Semantic Scholar returned HTTP 429 within minutes without a key, so log a named rate limit, never "no results"; Brave and DuckDuckGo rate-limit or challenge after about five queries on a pi host without `WebSearch`, and the Wikipedia API above is the fallback there; for comparative-religion runs, `bible-api.com`, `bolls.life`, `api.alquran.cloud`, `sefaria.org/api` and the MediaWiki API for Wikisource worked where `ctext`, `sacred-texts`, `sunnah.com` and Springer returned Cloudflare 403.

**Comparative Indo-Aryan dictionaries (philological/etymology questions).**
The DSAL CDIAL search CGI (`dsal.uchicago.edu/cgi-bin/romad/cdial.pl`) 404s —
the platform migrated and the old path is dead — and the Internet Archive
Turner CDIAL copy is lending-only (full text not downloadable). Wiktionary's
root entries encode the Mayrhofer/Turner consensus and work as the practical
proxy for PIIr reconstructions. For Monier-Williams / Apte verbatim entries,
the Cologne `csl-orig` plain-text dictionaries (`mw.txt`, `ap90.txt`) are
directly fetchable from `raw.githubusercontent.com` but use SLP1-style
transliteration (ā=A, ś=S, ṛ=f, ṇ=R) — search `darSiv`, not `darśivas`. Budget
a `curl` of Cologne CDSD or an archive.org full-text copy up front for
Mayrhofer EWA / Turner CDIAL / Whitney Roots: these are typically
scanned/OCR-less and DSAL CDIAL lacks some headwords, so discover the gap
early rather than at synthesis (three runs re-derived all of this before it
was written down — issue #107).

**OpenAlex — the scholarly index (`search-openalex`).** Journal articles, chapters and monographs, with abstracts. Free, no auth.

```bash
uv run tools/research_sources.py search-openalex "<technical term>" --also "<Sanskrit cognate>" --also "<hyphenated form>" --also "<English gloss>" --limit 40
```

**Every hit carries `term_total`** — how many works the index holds for that spelling. A full page with `term_total` far higher means you are seeing a capped set: raise `--limit` before saying anything about how much exists (Hard Rule 13's counting clause).

**Reach for it** when the question has a modern scholarly angle, when a foreign-language monograph might exist, or when you want the current literature around a term. **Skip it** for a purely canonical question — it indexes journals, not the Tipiṭaka, and a "what does this sutta say" question has no journal literature to retrieve. It supplements the library at the edges; it does not beat it on its own ground.

Four things about querying it, all measured rather than assumed:

- **Spellings return disjoint sets, in both directions.** `brahmavihāra` (32 hits), `brahmavihara` (64) and `brahma-vihara` (37) are not nested — one real fan-out returned 81 unique works from four spellings. The helper derives the plain form from your diacritics automatically; **the hyphenated form, the Sanskrit cognate and the English gloss it cannot derive — pass them with `--also`.**
- **The natural Pāḷi spelling is the weakest key.** Live counts on 2026-09-20: `appamāṇa` → 2 hits, Sanskrit `apramāṇa` → 8, and Martini's own appamāṇa article answers to neither — it sits in the index as "Appamāas", the retroflex eaten on ingestion. A thin or empty result for a Pāḷi term here is a tokenisation artefact, not absence (Hard Rule 13). Always give it the Sanskrit cognate.
- **Plain-English glosses are near-pure noise.** "four immeasurables" → ~105 hits, one relevant, ~20 psychometric scales; "divine abodes" → seven Hebrew Bible papers on God's dwelling-place. Narrow transliterated technical terms (`Tevijja`, `apramāṇa`) run 38–75% useful. Query technically; use the gloss only as one `--also` among several.
- **It returns abstracts, not full text.** Open-access flags are unreliable for scripted fetching — publishers block it, and one key monograph sits behind an anti-bot gate. Treat every hit as **a source to fetch**, and never cite a work from its abstract alone: that is precisely "a lead is not a finding" (Hard Rule 13). If you cannot read it, list it under `## Sources Investigated, Not Used` or as a `## Critical Gaps` item, with the DOI so the user can fetch it.

Set `VICAYA_OPENALEX_MAILTO` to an email address to use OpenAlex's faster "polite pool"; unset, the parameter is simply omitted and the API still answers. No address is hardcoded.

A failed request raises a named error and exits 1 — it never returns an empty list. An empty result really is zero hits for that spelling; an `error:` line means the query never ran.

→ **Phase 4 exit:** `scratch-gate 4`. For each web fetch, run `scratch-log 4 web <url> --summary "<one line>"` since `WebFetch` isn't a helper subcommand and won't auto-log. **Gating Phase 4 does NOT gate 4b/4c** — on every run, thematic included, 4b and 4c still need their own explicit `scratch-gate 4b` / `scratch-gate 4c`.

### Phase 4b — YouTube search

YouTube hosts an enormous corpus of recorded Dhamma talks, sutta studies, and academic lectures. Mine it.

```bash
uv run tools/research_sources.py search-youtube "apannaka sutta MN 60" --limit 20
```

Each hit comes back with `tier ∈ {trusted, probationary}` (excluded channels are dropped server-side). An `error` result (exit 1, nothing logged) means YouTube was unavailable — log it as unavailable, never as "no videos found"; only a normal empty list is a zero-hit answer. Prefer trusted hits; treat probationary hits with appropriate skepticism. The allowlist lives at `data/youtube_channels.md` — promote/demote at the end of the run via the reflection template.

For a video clearly relevant to the question, pull the transcript (skip if video titles are sufficient to confirm content is tangential or low-value for the question):

```bash
uv run tools/research_sources.py fetch-transcript R0vhivplJuM
```

Transcripts are cached under `data/youtube_cache/<video_id>.json` — subsequent calls are instant. Each transcript records `is_auto` (true = YouTube's auto-generated captions; false = human-uploaded). **Auto-captions mishear Pāḷi** ("Suddhāso" → "saso", "Apaṇṇaka" → "apaka"). When `is_auto` is true, paraphrase and link to the timestamp — do not quote Pāḷi verbatim.

To locate the relevant moment in a long talk, scan `segments` for keywords (English glosses or the auto-caption form of the Pāḷi term) and cite the `start` timestamp.

→ **Phase 4b exit:** `scratch-gate 4b`.

### Phase 4c — WisdomLib

**This phase is mandatory for Indological runs — skip it only when the question has no Sanskrit, Pāḷi, or Indian-tradition terms.** (Examples of legitimate skips: a question on Christian mysticism, grief psychology, or Western philosophy.) WisdomLib is a comprehensive encyclopaedia of Indian religion, philosophy, and culture, covering Buddhist (Theravāda, Mahāyāna, Tibetan), Hindu (Nyāya, Vaiśeṣika, Yoga, Vedānta, Ayurveda, and others), and Jain traditions. It is the most reliable single-site source for precise definitions of technical Sanskrit and Pāḷi terms.

**For every principal technical term in the research question** — up to ~8 terms per run — run:

```bash
VICAYA_PHASE=4c uv run tools/research_sources.py fetch-wisdomlib "<term>" --quiet
```

The helper builds the ASCII URL itself (`paṭiccasamuppāda` → `paticcasamuppada`; pass the term with or without diacritics), tries the live page, and falls back to the newest Wayback Machine snapshot when WisdomLib refuses the request (it returned 403 to every fetch in late September 2026, issue #131; a plain request worked again on 2026-10-18, so the block comes and goes). It returns `definitions[]`, each with its `section` (tradition or dictionary), `text` (cut at 2,500 characters; `--full` keeps it whole) and `source` (the book or dictionary WisdomLib took it from — cite that, not only WisdomLib). The result is auto-logged to the phase. **Do not use `WebFetch` or `curl` for WisdomLib**: they get the block the helper already works around.

**If the result has `blocked: true`** (live and archive both failed; `attempts` says why): record it once — `scratch-log 4c wisdomlib "<term>" --summary "blocked: <attempts>"` — do not retry any term, do not try other fetch routes, and write the gap into Critical Gaps. Then gate the phase. The term's definitions still come from the DPD headword lookup and from the dictionaries and encyclopaedias in `search-library-folders`. A result with `found: false` means WisdomLib has no page under that spelling: try the other form (Pāḷi or Sanskrit) once, then move on.

When a term has both a Pāḷi form and a Sanskrit IAST form, fetch **both** — the two pages cover different tradition clusters (Pāḷi page emphasises Theravāda; Sanskrit page covers Hindu schools and Mahāyāna).

**Filtering results by tradition.** The page lists definitions from many traditions. Focus on entries relevant to the question's tradition: for Pāḷi/Theravāda questions, prioritise Theravāda, Pāḷi dictionary, and Abhidhamma entries. For pan-Indian or comparative questions, read entries from multiple traditions and note where they converge or diverge.

**Evidence tier.**
- Default: **T2** (encyclopaedic secondary — treats the site as a scholarly reference work).
- Upgrade to **T1** only when the WisdomLib entry quotes a primary canon text verbatim and identifies it by name; in that case also cite the primary text directly.

**Citation form:**
```
[wisdomlib.org — <Term>](https://www.wisdomlib.org/definition/<term-ascii>) — retrieved YYYY-MM-DD
```

When `via` is `archive`, add "(Wayback Machine snapshot)" after the date.

→ **Phase 4c exit:** `scratch-gate 4c`. `fetch-wisdomlib` calls auto-log; add a `scratch-log 4c wisdomlib` line only for a blocked term or a `found: false` result.

### Phase 5 — Synthesis

**Phase 5 entry gate:** run `uv run tools/research_sources.py scratch-verify`. If it exits non-zero, the output names the missing phase gate and its expected evidence — or a `content_issue` for a phase that was gated but left empty or stubbed with placeholder text. Backfill that work first, then re-run verify. Do not draft until verify exits 0.

**Read the dossier digest before drafting, never the whole dossier (issue #109).** Run `uv run tools/research_sources.py scratch-digest --slug <slug>` to recover your findings from all prior phases. This is the compaction rescue step. The dossier stores every hit in full and reaches megabytes on a long run (the largest are 5–7 MB, well over a million tokens), so `cat`-ing it fills the context and has cost runs hours of compression scripts and "evidence pack" agents. The digest keeps what you wrote yourself (angle triage, perspective map, summaries, gates) in full and shows each auto-logged call as one line with its hit count and first two hits, each with an `L<line>` number; `sed -n '<line>,+40p' data/scratch/<slug>.md` reads one entry whole. A 7 MB dossier digests to about 170 KB; use `--phase <n>` to read one phase at a time, and `--top`/`--width` to widen it. Never write a compression script for a dossier: the digest is that script.

Draft the answer in your working notes. Cite as you go — never make a claim without a reference.

**Never cite a specific verse, paragraph, or page reference from training memory.** Any reference not verified through a helper during this run (`search-canon`/`resolve-citation`/`verify-citation`, GRETIL `search-sanskrit`, a library extraction, a fetched page) either gets verified now or gets softened to tradition-level attribution ("the Yogasūtra tradition holds…", no verse number). A real run drafted a Yoga-Sūtra verse citation from memory that GRETIL could not attest — plausible-looking numbers from memory are precisely the ones that slip through review.

**Before drafting, read the "Pāḷi/English presentation" rules in the Style notes section.** Those rules govern how every Pāḷi quote and every inline Pāḷi term is rendered in the final vault note. Apply them from the first draft so you don't have to retrofit on the final pass.

**Source completeness check before you write.** Review your perspective map from Phase 1. For every named position, ask: do I have the canon passages that establish it, a secondary source that analyses it, and a web or talk source where the user could learn more? If any position is thin on sources, loop back to Phases 2–4 before synthesising. More prose does not fix missing sources — only more searching does.

**Angle coverage check.** Review the angle triage from Phase 1. For every angle marked *applicable*, ask: have I cited at least one source from that angle? If an applicable angle has zero citations, either loop back and search it, or downgrade it to *not applicable* with an honest reason for the `## Angles Not Pursued` table. Silent omission of a triaged angle is not acceptable.

**⚠️ IRON RULE — Devil's Advocate pass before drafting.** After the source and angle checks, answer each question below in the scratchpad before writing a single sentence of the Findings section. Brief answers are fine; the point is to surface problems while there is still time to fix them, not to generate prose.

1. **Citation balance.** For each position in the perspective map — do I have sources that *support* it AND sources that *challenge or complicate* it? If one position is supported by 6 canon hits and another by 1, is that imbalance accurate scholarship or search bias?
2. **Suppressed evidence.** Are there canon hits or library sources in the scratchpad that I was not planning to cite? For each: why not? If the honest answer is "it complicates my framing," the source goes in, not out.
3. **Alternative readings.** For the most important sutta passage I plan to quote — what does the commentarial tradition say about it, and what does at least one modern scholar who disagrees with that reading say? Am I collapsing a live interpretive dispute into a single reading? Where the tradition relies on a legitimation narrative (a *nidāna* / origin-story), is it internally consistent, or are there competing versions whose seams are themselves evidence?
4. **Strongest opposing voice.** What would the most credible scholar who holds the *opposing* view say is wrong with my synthesis? If I cannot name that argument, I have not understood the debate well enough to write about it.
5. **Evidence tier of load-bearing claims.** Is the central claim of the Findings section supported by T1 (canon mūla) or T2 (commentary) evidence, or does it ultimately rest on a modern teacher's talk or a secondary source? If the latter, the Findings prose must reflect that epistemic status. If the claim is specifically about the *earliest* teaching on a topic, check further: is the T1 support T1a (EBT) or T1b (later mūla, e.g. Jātaka, Apadāna, Abhidhamma)? A T1b-only claim cannot honestly be framed as "what the Buddha taught" without qualification.

Append answers to the scratchpad under `## Devil's Advocate`. Then draft.

**Use all relevant evidence.** If you collected 15 canon hits and 6 library sources, all of them go in the note — not a representative sample. Drop a hit only if it is a verbatim duplicate of one already quoted. Paraphrase only when the full text is unavailable. Prefer blockquotes (Rule P1) over inline summaries everywhere. **Evidence Fidelity Rule:** Every footnoted source must also appear as a full blockquote in its Evidence section; a footnote without its accompanying blockquote is a defect.

**Track every rejection.** Each time you decide not to use a source — whether a canon paragraph, a library book, a web page, or a YouTube video — note it immediately with a one-line reason. These go into `## Sources Investigated, Not Used` in the final note. Common reasons: duplicate, metadata-only (no content to quote), URL blocked, auto-captions too degraded to paraphrase, out of scope, wrong sutta. Do not discard sources silently.

**Recursive citation check.** As you draft, watch for sources that are load-bearing — a teacher, text, or sutta that the argument depends on but that hasn't been searched yet. If you find one, pause and loop back to Phase 2 or 3 for that specific entity before continuing. Up to two loop-backs per run; don't spiral beyond that. If after the loop-back the source still can't be found, note the gap honestly in Critical Gaps.

Citation forms:

- Canon: `**MN60 Apaṇṇakasuttaṃ para 97** — "<pali quote>" / "<english>"`
- Library: `[[<Book Title>]] — <Author>: "<passage from read-library>"` (omit the passage if metadata-only)
- Web: `[<page title>](<url>) — retrieved YYYY-MM-DD`
- Vault: `[[<Existing Note Title>]]`

**Inline footnote markers.** As you write the Findings prose, place a named footnote superscript immediately after any claim that rests on a specific source. Use these ID conventions:

| Source type | ID form | Example |
|---|---|---|
| Canon | `[^<booktable>-<para>]` | `[^s0201m-90]` |
| Library | `[^lib-<n>]`, numbered 1, 2, 3 by first use | `[^lib-1]`, `[^lib-2]` |
| Web / YouTube | `[^web-<n>]` | `[^web-1]`, `[^web-2]` |

The footnote definitions go at the bottom of the note (see Phase 7 template). Keep definitions short — they are locators, not evidence repeats. The full Pāḷi/English blockquotes belong in the Evidence sections.

**Bibliography accumulation.** As you finalize each source for inclusion, append its
full Chicago N-B entry to the scratchpad under `## Bibliography (accumulating)`. Do this
*as you go*, not in one pass at Phase 7 — by the time you reach Phase 7 the bibliography
should be complete. Organize entries into the five subsections as you write them; sort
Secondary Sources alphabetically by author surname. See the `## Bibliography` section
above for format rules.

**Draft durability — the full draft body lives in `data/scratch/`, always.** As the first action after drafting (before any Phase 6 work), write the complete draft body to `data/scratch/<slug>.phase5-draft.md` and log the path with `scratch-log 5`. **Run `scratch-check-coverage --note <absolute path of that draft file>` now, before Phase 6**, so a missed library source is pulled into the draft before review instead of forcing a rewrite after the vault write. At this stage the draft has no rejection table yet, so the result is always `ok: false`: read only the first ten entries and add any you missed; the rest get their rejection rows at Phase 7. **Draft in plain English from the first sentence** (Style notes) — a dense draft costs a rewrite of every sentence at the end; pre-validating this file lists each sentence over 45 words as a `long-sentence` warning. Model context and session temp directories do not survive every interruption — a real run's draft lived only in the session scratchpad across a compaction boundary and survived by luck. This same file is what Phase 6 pipes to the cross-check (the draft, never the accumulating scratch dossier), and it can be pre-validated before the vault write by passing `validate_note.py` its ABSOLUTE path (a repo-relative path resolves against the vault and fails).

**Deferred-draft handoff (very large dossiers).** When the dossier is too large
to draft in the remaining context, do not gate Phase 5 on a rushed draft.
Instead: (1) record a compact synthesis plan via
`scratch-log 5 synthesis-plan … --summary "PHASE 5 SYNTHESIS PLAN: <outline,
section order, source allocation>"`; (2) write whatever draft payload exists to
`data/scratch/<slug>.phase5-draft.md` and log that path in the main scratch;
(3) stop and hand off — the next pass resumes from the plan and draft file,
completes the draft, and only then runs `scratch-gate 5`. Never leave a
handoff-critical draft only in model context or under `temp/`.

→ **Phase 5 exit:** `scratch-gate 5` once the draft is in scratch and the Devil's Advocate answers are recorded.

### Phase 6 — Second-pass review (cross-check)

Pipe your synthesis to a second model for an independent review:

Write the prompt to scratch-local files, then pipe it in (avoids all shell quoting hazards):

```bash
SCRATCH="$(uv run tools/research_sources.py scratch-which --raw)"
CROSS_CHECK_PROMPT="${SCRATCH%.md}.cross-check-prompt.txt"
CROSS_CHECK_REVIEW="${SCRATCH%.md}.cross-check-review.txt"

cat > "$CROSS_CHECK_PROMPT" <<'EOF'
You are reviewing a research synthesis on a Pāḷi/Buddhist question.
For each of the five areas below, respond specifically or say "no issue":

1. **Perspective coverage** — Are there named positions in the synthesis that are underrepresented or mischaracterised? Are there significant schools, teachers, or scholarly voices missing from this topic entirely?
2. **Tier integrity** — Is any claim attributed to the root canon (mūla) that actually originates in the commentarial tradition (aṭṭhakathā / ṭīkā)? Is any teacher's interpretation presented as if it were canonical?
3. **Disputed consensus** — Is any live interpretive dispute presented as settled? Are there scholars or lineages who hold a substantially different position that the synthesis does not mention?
4. **Factual accuracy** — Are there errors in Pāḷi terminology, sutta references, historical claims, or scholarly attributions?
5. **General** — Any other factual errors, oversights, or alternative interpretations not captured above.

Question: <the question>

Synthesis:
<the synthesis>
EOF

uv run tools/research_sources.py cross-check --preflight --timeout 60 || true   # cheap reachability probe; read the per-entry status
uv run tools/research_sources.py cross-check < "$CROSS_CHECK_PROMPT" > "$CROSS_CHECK_REVIEW" 2> "$CROSS_CHECK_REVIEW.err"
uv run tools/research_sources.py scratch-log 6 cross-check-review "$CROSS_CHECK_REVIEW" \
  --summary "Raw Phase 6 cross-check output saved in the scratch-local review file and integrated before the Phase 6 gate."
```

**Preflight before the long wait** (issue #103): the `--preflight` line above probes every `VICAYA_CROSS_CHECK_CHAIN` entry with a tiny prompt under a short budget and prints per-entry status JSON. If it fails, the named reason (timeout / non-zero exit / could not start / no output) tells you what to fix — and if you can't fix it, go straight to the checklist instead of waiting out the full `--timeout` per entry. **Never re-invoke `cross-check` after it has already returned a substantive review** — a re-run that fails would overwrite the real review file with the sentinel; the first successful output is the review (a real run lost a genuine review this way).

**Paste the actual text, not a description.** `<the question>` and `<the synthesis>` must be replaced with the literal content — the polished research question and the full current draft of the vault note's body, verbatim — not a paraphrase of what it argues. The cross-check model has no other access to the note; describing the synthesis instead of pasting it gives the reviewer nothing concrete to check against and produces a non-substantive review (issue #66). The draft body is the Phase 5 draft file (`data/scratch/<slug>.phase5-draft.md`) — never pipe the accumulating scratch dossier, which buries the draft in hundreds of KB of raw search logs.

**Run this in the background from the first attempt** (e.g. `run_in_background: true` on the Bash call), not only after a foreground timeout. The helper's own `--timeout` defaults to 180s or more (it scales with the draft size, up to 900s), longer than the Bash tool's ~120s foreground cap — on a long synthesis, chain-entry (opencode/agy/pi) latency alone silently truncates the call before `$CROSS_CHECK_REVIEW` is written, even though the underlying model request would have succeeded.

**Keep the prompt small** (issue 165). Five runs lost 10 to 25 minutes to a timed-out cross-check, four of them on drafts of 25 KB or more. Above about 30 KB send the Question and every section that holds findings (the Findings section, and the Word-by-Word Findings of a glossary note), and leave out the Canon Evidence bodies and the Bibliography (a Findings-only prompt of about 25 KB completed at 900 s in one run). On an enrichment send only the new sections. The wait per entry scales with the size up to a 900 s cap that binds from about 43 KB, so with two chain entries budget up to 30 minutes before the sentinel appears. If a prompt timed out, shrink it before the retry and pass `--timeout 900` by hand: a smaller prompt gets a smaller default wait (25 KB gets 570 s), and the run that finished used 900 s.

Two timing/shell gotchas: (1) `--timeout` bounds each chain entry, not the whole call — with N entries in `VICAYA_CROSS_CHECK_CHAIN`, total wall-clock can reach N× the value before the sentinel appears, so budget the background wait accordingly. (2) When wiring your own redirects around the backgrounded call, redirect once — a chained `>file >/dev/null 2>&1` sends everything to `/dev/null`, and the empty review file then looks exactly like a SELF_REVIEW fallback.

**An empty review file is a failed start, not a self-review** (issue 166; four runs). The shell creates the review file before the helper runs, so the file is empty whatever went wrong. Causes seen so far, as examples and not a closed list: the prompt passed as an argument instead of on stdin (exit 2); an unrecognised flag (`--slug` is now accepted and picks the dossier for the auto-log, and a slug that matches no scratch prints a warning; any other unknown flag still exits 2); an empty or missing prompt file (`error: empty prompt on stdin`, exit 1); and a double background, which makes the completion notice fire early. With stderr sent nowhere, none of these shows a reason. Pin `VICAYA_PHASE=6` on the call, as for every helper, or the log entry takes its phase from the shared pointer. Run the bare command with `run_in_background: true` on the Bash call and nothing else: no trailing `&` and no `( … ) &` around it, because the completion notice then fires at once while the real call keeps running for minutes. Send stdout to the review file and stderr to a second file (`2> "$CROSS_CHECK_REVIEW.err"`), and when the review file is empty read the second file before you retry.

The `cross-check` helper tries each `app:model` entry in `VICAYA_CROSS_CHECK_CHAIN` (env) in order via subprocess (`opencode run -m <model>`, `agy --print ... --model <model>`, or `pi -p --model <provider/id> ...`), returns the first one that succeeds, and falls back to the `# SELF_REVIEW:` sentinel if the chain is empty or every entry fails. **If the scratch-local review file begins with `# SELF_REVIEW:`**, read its header: it names either that the chain is not configured, or exactly which entry failed and why — fix the named cause and retry **once**; only then proceed to self-review. To self-review, run the embedded five-point checklist on your own synthesis: read each numbered item, audit your synthesis against it, and apply fixes the same way you would for an external review. Do not write anything in the note acknowledging the self-review fallback; it is still subject to the IRON RULE below. The terminal report in Phase 7 records `cross-check: self-review` instead of a model name.

**Citation pre-annotation.** Every sutta reference in the helper's output arrives already labelled `[VERIFIED]`, `[REJECTED — not in sutta_info]`, or `[UNVERIFIABLE — …]` (existence check against `dpd.db sutta_info`). The label is existence-only: `[VERIFIED]` means the citation is a real sutta, **not** that the reviewer's content claim about it is correct. Pāḷi-quote misreads (e.g. `asantasanto` confused with `asanta`) and conceptual conflations are *not* caught by this — those still need scholarly judgement during integration. **Drop every `[REJECTED]` claim entirely; do not paraphrase, do not retain.** A `[REJECTED]` tag anywhere in the final vault note will cause `scratch-gate 7` to refuse, so they must be excised cleanly.

**The reviewer's factual-accuracy findings are necessary, not sufficient — verify in both directions.** The reviewer has no database access, so it reasons about citations probabilistically and errs both ways: real runs saw it doubt correct citations (MN12/MN9/SN35.154, AN3.62's wording, MN38's 12-link chain, DN15's fourfold list — all verified fine against the mūla) *and* miss real errors it never flagged (two passages footnoted as "DN22-adjacent"/"DN14-adjacent" that were actually both DN16). Two consequences: (1) every reviewer content claim — flagged, suggested, or corrective, with or without a citation tag — must be verified against the mūla before integration; integrating a reviewer "correction" on trust has introduced errors. (2) After integrating, run your own `resolve-citation` pass over every draft citation that used an approximate or unresolved book-code label (e.g. `s0102m_mul` cited loosely as "DN22-adjacent"), regardless of whether the reviewer flagged it — the reviewer cannot catch what it has no means to check.

The verifier understands range-stored books (Dhp verses, AN ones/twos, peyyāla blocks resolve by containment), hyphenated ranges (`SN48.9-10` verifies via its endpoints), and the Thag/Thig/Kp code aliases. Global verse numbers in Suttanipāta/Theragāthā/Therīgāthā (`Sn 925`, `Thag 591`) have no per-verse rows in `sutta_info` and are labelled `[UNVERIFIABLE — …]`: this is **not** evidence of fabrication. If you pulled the verse verbatim from the canon DB, keep it and cite by chapter.sutta (`Snp 4.14`, `Thag 16.1`) or CST table+para; if it came only from the reviewer, substantiate it against the canon DB before integrating.

**Silently integrate** anything substantive that is `[VERIFIED]` (or a content claim with no citation that you can substantiate elsewhere). If the review surfaces:
- A missed school / lineage / teacher → research the primary or secondary sources for it and incorporate with proper citations (canon, library, web). If you can't substantiate it, drop it.
- A factual correction → verify against a primary or secondary source you can cite, then incorporate.
- An alternative interpretation → add it as a position in the note, cited to whoever actually holds it.

**⚠️ IRON RULE — Never write that the review surfaced something.** No "Gemini noted", no attribution to any AI model, no meta-commentary about how the note was produced. If you incorporate a school the user might not have asked about, that's fine — it stands on its own academic merit, cited properly.

If the review surfaces nothing substantive, move on without any acknowledgement in the note.

**Apply corrections with `apply-edits`, not a replace script (issue #130).** A throwaway script silently does nothing when its target differs by one character, or crashes after printing "patched"; real runs found the miss only at a later grep, after the wrong claim had survived two passes. Send the corrections as JSON on stdin: `uv run tools/research_sources.py apply-edits "$DRAFT" <<'EOF'`, then `[{"old": "…", "new": "…"}]`, then `EOF`. The quoted heredoc means apostrophes and Pāḷi diacritics need no escaping. If any target is missing or matches twice, nothing is written and the output names the edit — fix its text and send the batch again. After a correction that changes a claim, grep the draft for the other places that state it: a fact stated in two places is corrected in one, and `old_remaining` only sees copies of the exact old text.

#### Second reviewer — source-armed, read-only

After the external cross-check has been integrated, dispatch a **second** reviewer as a sub-agent. The external chain above reasons about citations without database access and errs in both directions — doubting correct references and missing wrong ones. This reviewer exists to close exactly that gap: it can look things up.

Dispatch it with a **read-only tool set**: no `Edit`, no `Write`, no `NotebookEdit`. It reports; it does not touch the draft or the dossier. Its own helper calls auto-log to the scratch under Phase 6, which is expected and correct.

Give it the polished question and the Phase 5 draft file path (`data/scratch/<slug>.phase5-draft.md`) — never the accumulating dossier.

**Which agent, by harness.** The reviewer is useless without a shell: real runs where it had only file tools marked correct citations as wrong (NP30, §659) and checked quotes against the wrong recension. Pick the agent so that it can run the helpers:

- **Claude Code:** an `Agent` sub-agent with Bash plus the read tools (no Edit/Write/NotebookEdit).
- **pi:** the `vicaya-reviewer` agent (read, grep, find, ls, bash), installed into `~/.pi/agent/agents/` by `just sync`. Never pi's own `reviewer` (no shell) or `scout` (a code-recon persona). If the `subagent` tool is unavailable or aborts, run it as a background process instead: `pi -p --no-session --tools read,grep,find,ls,bash "<prompt>"` with `run_in_background`, never in the foreground.
- **Any harness:** name an output file in the prompt, `data/scratch/<slug>-shared/reviewer-findings.md`, and require the reviewer to append each finding as it goes. A `pi -p` reviewer writes stdout only on a clean exit, and two real runs lost 17 and 28 minutes to a reviewer that never returned. If that file has not grown for 10 minutes (a progress line counts as growth), stop the reviewer and run the six checks inline yourself with the helpers. A reviewer that stops on a provider limit message counts as stalled: run the six checks inline, or use a reviewer on another provider. Do not retry the same one.
- **No shell-capable reviewer at all** (a host that only offers file-tool agents): run the six checks inline. A reviewer that cannot run `resolve-citation` may only *raise* doubts; you settle each one with the helpers before it counts as a finding.

```text
You are an independent reviewer of a research synthesis on a Pāḷi/Buddhist question.
You have read-only access. Do NOT edit any file. Report findings only.

Repo root: <repo-root>
Draft to review: data/scratch/<slug>.phase5-draft.md
Question: <question_polished>

You have the canon helpers. USE THEM — this is the whole reason you exist:
  uv run tools/research_sources.py resolve-citation <table> <paranum>
  uv run tools/research_sources.py verify-citation "<ref>"
  uv run tools/research_sources.py search-canon "<pāḷi>" --quiet
  uv run tools/research_sources.py get-paragraph <table> <paranum>   # full text of a paragraph
  uv run tools/research_sources.py check-quotes <draft>              # every Pāḷi quote vs its cited paragraph
  uv run tools/research_sources.py sweep-canon "<term>" "<synonym>"  # complete per-tier counts behind any absence or frequency claim
  uv run tools/research_sources.py lookup-book <code>

If you cannot run these commands, say so in the first line of your report and stop.
Append each finding to <output file> as soon as you have it.
First write one line, STARTED. After each of the six checks, append one line: "check N: no issue", or its findings. Do this even when you have nothing to report.

Rules:
1. CHECK, do not reason. Every citation you doubt, resolve it before reporting it.
   A hunch that a reference "looks wrong" is not a finding. A resolve-citation
   output that contradicts the draft IS a finding.
2. Report only what you verified, and paste the command output that establishes it.
3. Say plainly when you could not check something, rather than guessing.

Return your report as your final message.

Report against these six, specifically or "no issue":
1. Perspective coverage — named positions underrepresented or mischaracterised; schools, teachers, or scholarly voices missing entirely.
2. Tier integrity — anything attributed to the root canon (mūla) that originates in the commentaries (aṭṭhakathā / ṭīkā); any teacher's interpretation presented as canonical.
3. Disputed consensus — a live interpretive dispute presented as settled.
4. Factual accuracy — errors in Pāḷi terminology, sutta references, historical claims, scholarly attributions. Verify each against the mūla.
5. General — other errors, oversights, or alternative interpretations.
6. Quote-to-claim fit — for each blockquote, resolve the passage and check whether it says what the sentence built on it claims. Report over-reading (the quote is weaker than the claim), misreading (the Pāḷi does not mean what the claim takes it to mean), and conflation (two distinct terms treated as one). Paste the resolved text that establishes each finding. For each quote, also read the whole paragraph and the sentence on each side of the quoted words, and name the verb that carries the claim. Report any claim built on a cut or clipped quote as unverified.
```

**How the report comes back is a harness detail, kept out of the shared prompt.** On Claude Code, add to the prompt: "Do NOT use SendMessage — the dispatching session is not addressable from a sub-agent, and a report sent that way is lost." On RLM/prime harnesses the opposite holds — a child must reply via `agent_message.send(receiver_role='parent')` — so say that instead. On pi the final message is returned by the `subagent` tool; the output file is the fallback.

Point 6 is the reason this reviewer is source-armed. Existence checks confirm a citation is a real sutta and the shape check confirms it is well-formed; neither looks at whether the quoted passage carries the weight the sentence puts on it. Real runs have lost `asantasanto` to `asanta` and conflated distinct terms with every other check green.

Integrate its findings under the same discipline as the external review: verify before accepting, drop anything you cannot substantiate, and never write that a review surfaced something (the IRON RULE applies unchanged).

#### Verification pass

After integrating, send the **same** reviewer sub-agent a follow-up naming each finding you accepted and asking it to confirm the fix landed in the revised draft. A fresh reviewer cannot do this — it never made the findings. On pi every `subagent` call is a new process, so give the follow-up reviewer its own findings file from the first pass; that file is what it verifies against. Instruct it again to return its verification as its final message, not via SendMessage.

**Check partial landings specifically.** In the run this was built from, the reviewer's most useful finding was that a caveat had been added to `## Critical Gaps` but *not* to the `## Findings` prose asserting the same claim — so a reader of Findings alone would take the drafting agent's inference for something the tradition states. Ask explicitly whether each caveat appears where the claim is made, not merely somewhere in the note.

Allow one loop-back on anything it reports as unaddressed. After that, record the outcome and proceed; an unresolved finding is logged, not a blocker.

```bash
uv run tools/research_sources.py scratch-log 6 reviewer-verification "<verification outcome>" \
  --summary "Source-armed reviewer confirmed which accepted findings landed in the revised draft."
```

→ **Phase 6 exit:** `scratch-gate 6` once the cross-check raw output, the source-armed reviewer's findings, the verification outcome, and any integrations are recorded. The gate refuses with "no logged evidence" until a Phase 6 entry exists in the scratch (the `cross-check` helper auto-logs; on the self-review fallback, record the review via `scratch-log 6 …`) — the review step cannot be skipped between synthesis and the vault write.

### Phase 7 — Write the note

**⚠️ MANDATORY RULE: EVERY footnote must have an accompanying blockquote.** Every footnoted source must also appear as a full blockquote in its Evidence section; a footnote without its accompanying blockquote is a defect.

**The vault only receives complete notes.** The scratch dossier in `data/scratch/`
holds the in-progress work. Phase 7 is the *finalization and transfer* step: take
the comprehensive dossier, curate the strongest evidence into the structured note
template below, and write the result to `$VICAYA_VAULT_PATH/Vicaya/` only when it
is complete. Never write a partial or draft note to the vault.

**Re-read the format requirements before drafting.** At Phase 7 start, re-read
this entire section — the note template, the frontmatter rules, and the
Pāḷi/English presentation rules in Style notes — *before* writing the first
line of the draft. Drafting from memory of the template has produced notes in
the wrong shape that needed a full rewrite before validation.

**Caller-supplied fixed formats and non-essay deliverables (e.g. the "What
the suttas say about X" series; glossaries, catalogues, comparative tables).**
When the user's command supplies a fixed note format — or asks for a structured
non-essay output such as a word-list glossary, a catalogue, or a three-column
comparison table — do not choose between that format and the template below;
use the established hybrid. This paragraph is the spec; do not reverse-engineer
the shape from sibling notes.

- Keep the standard frontmatter, `## Question`, and a short `## Findings`
  overview (a few orienting paragraphs). The validator hard-requires all
  three; every series run that omitted them failed validation and had to
  retrofit them.
- Place the caller's sections verbatim beneath the Findings overview (for the
  series: `## What the EBTs say about X` / `## What the EBTs don't say about
  X`, each claim backed by block-quoted Pāḷi + English).
- Omit `## Canon Evidence (T1)` when the quotes live inside the caller's
  sections — the validator recognizes series-body headings and does not warn.
- Keep the standard tail: `## Sources Investigated, Not Used`,
  `## Critical Gaps`, `## Bibliography`, and `## Angles Not Pursued` when
  applicable.
- **Negative claims ("the EBTs don't say X", "image X is a later trope") are the highest-risk claims in a series note — verify each against the canon DB before asserting it.** Run the full absence procedure of Hard Rule 13 across all T1a books, verse texts included (one `sweep-canon` call covers them all), and treat the result as the evidence.
  A real run nearly called the mirage simile a later Mahāyāna development
  when SN22.95 uses it for saññā — the miss came from searching prose stems
  only and skipping the aggregate-simile verse.

**Lexicographic / glossary tasks (a word list, not a research question).** A
batch task like "research these N words — spelling, part of speech, translation
— in a table" does not map onto the seven-gather-phase flow, because the unit
of work is the word, not the topic. Two real runs converged on the same adapted
shape; use it instead of improvising:

- **Build the shared lookup tool once, before fan-out.** Check for raw
  dictionary source files under a repo's exporter/build tooling before
  assuming a dictionary is unqueryable — one `lookup.py` written against the
  local Cone/CPD/CPED/PEU/MW/Apte/Nyanatiloka/DPR/DPD corpus turned every
  later word into a single command instead of nine format investigations.
- **Find the primary text first.** `search-library-folders` for the source
  text's name (nīti literature and modern translations live there, not in the
  canon DB); verifying each word in its real verse context is what catches
  gloss errors — a DPD headword (*vibudha*) was glossed backwards ("with
  distorted wisdom") when the verse context and the MW Sanskrit cognate
  establish the opposite "very wise" sense. Never trust a dictionary gloss
  over the attested text.
- **Batch-parallel gather, single synthesis.** Split the list into ~13-word
  batches and gather them as one concurrent wave (see Parallel dispatch); one
  synthesis pass assembles the result. Skip 4a/4b/4c with a logged
  justification when the task has no web/YouTube/WisdomLib dimension.
- **Note shape:** keep the standard frontmatter, `## Question`, a short
  `## Findings` overview, and the standard tail; replace the evidence sections
  with a `## Summary Table` (spelling | part of speech | translation) plus a
  `## Word-by-Word Findings` section of per-word entries carrying the
  dictionary cross-references and the attested verse context.

**Comparative-religion questions (non-Buddhist tradition as primary subject).** When the research question centres on a tradition with no canon-DB primary text (e.g. Christianity, Islam, Judaism, Stoicism), replace `## Canon Evidence (T1)` with a tradition-appropriate heading — `## Biblical Evidence (T1)`, `## Quranic Evidence (T1)`, `## Stoic Sources (T1)`, etc. The validator accepts any `## * Evidence (T1)` heading and does not warn. Use the same blockquote + citation discipline as the standard Canon Evidence section: verbatim primary-text quotes with source attribution, not paraphrase. The Buddhist canon evidence (if any parallel is relevant) goes in a separate `## Canon Evidence (T1)` section alongside.

**Review or fact-check of a document the user supplied (issue 163).** When the user hands you an essay, draft or guide to check, correct or improve, keep the standard frame and fill it like this. `## Question` states what the document claims to do. `## Findings` gives a plain-English verdict on each main claim. `## Passages Reviewed, with Source Evidence (T1)` quotes each reviewed passage as a bold label that starts "From the document:", then the verdict, then the primary-text blockquote with its `db:` footnote marker at the end of the quote and the definition after the footer (`> Evaṃ me sutaṃ …[^mn9-90]` with `[^mn9-90]: MN9 Sammādiṭṭhisuttaṃ para 90 — db: s0201m_mul, para 90`), so `check-quotes` tests it. Start every blockquote at the left margin: a `>` line indented under a bullet is invisible to `check-quotes` (measured 2026-11-18: 0 quotes tested indented, 2 flat, on the same note). Put the footnote definitions after the closing `Generated by Vicaya.` line, as the template does, or the validator reports `invalid-footnote-placement`. A quote with no footnote is never tested. An optional `## Fact-check of the source` table lists claim, verdict, evidence and fix; put it after Findings when the user wants the corrections as a list. Quote the document only as far as the verdict needs, mark its words as the author's so they are never read as evidence, and re-read one sentence either side of any passage you quote. The `(T1)` heading is what the validator needs; a layout of this shape passes `validate_note.py` and `check-quotes` (checked 2026-11-18). Two runs invented the same shape (20261112-130642, 20261112-152000).

**Label every bullet so it can be checked.** In the template's evidence bullets, the bold label must name both the paragraph and the source — `- **MN60 Apaṇṇakasuttaṃ para 97**` or `- **… s0202m_mul para 97**`. A label naming only the sutta (`**MN60**`) or only a paragraph (`**… para 97**`) cannot be resolved, so `check-quotes` reports it in `bullet_unpaired` and the quote under it goes untested — which is how 300 quotes sat unchecked before issue #157. Commentary quotes need the commentary's own table code (`s0503a_att`), never the mūla sutta's paragraph number.

**Before writing, run this source-coverage check:**
- Is every position from the perspective map represented by at least one block-quoted canon passage?
- Is every *applicable* angle from the Phase 1 triage represented by at least one citation, and is every *non-applicable* angle logged in `## Angles Not Pursued` with a one-line reason?
- Are all pertinent canon hits in the Canon Evidence (T1) section — not a curated sample?
- Have I searched the library folders for every plausible tag/author cluster, not just the first match?
- Have I handled `possible_duplicate_of` / `source_available` correctly in library folders results?
- Have I pulled transcripts for the most relevant Dhamma talks, not just noted the video titles?
- Have I fetched and read the most promising web sources, not just linked to search results?
- Is the draft approaching ~12 pages (~3,500 words)? If not, the answer is almost always: I have not surfaced enough sources.

Render the final markdown. Use this template as a structural guide — expand every section to the depth the evidence warrants:

```markdown
---
date: YYYY-MM-DD
topic: <question_polished or concise neutral topic derived from it>
tool: "https://github.com/bdhrs/vicaya"
agent: "<Model family + version> (<host app>)"  # replace with your runtime identity — see Rule F5
tags:
  - research
  - pali
canon_refs:
  - <human_ref>
  - ...
library_refs:
  - "<title> — <author>"  # the hit's cite_as; never a number (Rule F4)
web_refs:
  - <url>
---

# <Topic title>

## Question
<question_polished>

## Findings
<the synthesised answer, with inline citations>

## Canon Evidence (T1)
- **MN60 Apaṇṇakasuttaṃ para 97**
  - Pāḷi: "..."
  - English: "..."
- ...

## Commentary Evidence (T2)
- **<aṭṭhakathā or ṭīkā ref>** — Buddhaghosa / Dhammapāla
  - Pāḷi: "..."
  - English: "..."
- ...

## Scholarly Sources (T3)
- [[Book Title]] — Author Name
  - "passage from read-library" (if the book was read)

## Web Evidence (T3)
- [Source title](url) — retrieved YYYY-MM-DD
  - <brief gloss of what this source contributes>

## Teacher Talks and Accessible Sources (T4)
- [Channel — Talk Title](https://youtu.be/<video_id>?t=<seconds>) — fetched YYYY-MM-DD (human captions | auto-captions; paraphrase)
  - <paraphrase or — only if `is_auto = false` — direct quote>

## Related Notes
- [[Existing vault note 1]]
- [[Existing vault note 2]]

## Sources Investigated, Not Used

Evidence funnel: <N> T1 canon hits → <N> T2 commentary hits → <N> T3 library/web → <N> T4 talks | Cited: <N> T1, <N> T2, <N> T3, <N> T4

| Source | Type | Reason not used |
|--------|------|-----------------|
| MN60 para 12 | T1 Canon | Duplicate of para 97 — same argument, verbatim repetition |
| Papañcasūdanī para 45 | T2 Commentary | Redundant — same gloss covered by para 44 already cited |
| [[Some Book Title]] — Author | T3 Scholarly | Read around the key term; it treats a different question |
| ~180 further library FTS hits — broad "clinging"/"grief" sweep | T3 Scholarly | Reviewed as a set: tangential shelf noise (general psychology, unrelated histories); none load-bearing |
| https://example.com/article | T3 Web | Blocked / JS-only; content not retrievable |
| Channel — Talk Title (video_id) | T4 Talks | Auto-captions only; Pāḷi terms mangled beyond reliable paraphrase |

Name each individually rejected library book by title and author, as its `cite_as` gives them, so `scratch-check-coverage` can match the row to its hit; one row may name several books ("Reviewed as a set: <Title> — <Author>; <Title> — <Author>"). Never add a number (Rule F4). A broad FTS sweep's tangential tail does not get per-row entries: review it as a set and account for it with a single consolidated row, as in the example.

## Angles Not Pursued
| Angle | Reason not pursued |
|-------|--------------------|
| Archaeology | Question is purely doctrinal; no material-culture bearing |
| Other religions | No structural analogue worth comparing on this question |
| EBT āgama parallels | Sutta is uniquely Pāḷi; no Chinese / Sanskrit / Tibetan parallel attested |

## Critical Gaps

Severity legend: `blocker` = central claim is unreliable without this; `gap` = applicable angle with no sources; `nit` = would strengthen but doesn't undermine the argument.

| Severity | Claim or perspective | What would close it |
|----------|----------------------|---------------------|
| `blocker` | <claim that rests on thin or secondary evidence only> | <specific search or source> |
| `gap` | <named perspective from the perspective map with insufficient sources> | <where to look> |
| `nit` | <minor omission or follow-up worth noting> | <suggested search> |

## Bibliography

Copy the accumulated bibliography from the scratchpad's `## Bibliography (accumulating)`
block. Omit any subsection that has no entries. Sort Secondary Sources by author surname.

### Primary Sources

*Majjhima Nikāya* 60 (*Apaṇṇakasuttaṃ*). Chaṭṭha Saṅgāyana Tipiṭaka.
  Accessed via tipitaka-translation-data.db (`s0202m_mul`).

*Madhyamāgama* 98 (*Zhongahanijing* T 26). Translated by Charles Patton.
  Accessed via EBC vault, `ma-patton/ma98-patton.md`.

### Secondary Sources

Harvey, Peter. *The Selfless Mind: Personality, Consciousness and Nirvāṇa in Early
  Buddhism*. Richmond: Curzon Press, 1995.

Karunadasa, Y. *Theravāda Abhidhamma: Its Inquiry into the Nature of Conditioned
  Reality*. Hong Kong: University of Hong Kong, 2010.

### Online Sources

Sujato, Bhikkhu. "On the Nature of Nibbāna." *SuttaCentral*. Accessed YYYY-MM-DD.
  https://suttacentral.net/...

### Media Sources

Ajahn Brahm. "Understanding Nibbāna." *Buddhist Society of Western Australia* (YouTube).
  January 1, 2020. https://youtu.be/...
  [Human captions]

### Vault Sources Referenced

[[Related Note Title]] — Vicaya research note, YYYY-MM-DD.

---
*Researched by [Vicaya](https://github.com/bdhrs/vicaya) using <Model family + version> (<host app>) on YYYY-MM-DD HH:MM.*

[^s0201m-90]: MN9 Sammādiṭṭhisuttaṃ para 90 — db: s0201m_mul, para 90
[^lib-1]: [[On Meditation]] — Ajahn Chah
[^web-1]: [Ānāpānasati Sutta](https://www.dhammatalks.org/suttas/mn/mn118.html) — retrieved YYYY-MM-DD
```

### Frontmatter rules (agents get these wrong — read carefully)

**Rule F1 — Quote any value that contains `: ` (colon-space).**

The `topic` field almost always contains a colon. If it is not quoted, Obsidian's YAML
parser will silently corrupt it. Wrap the whole value in double quotes:

```yaml
# WRONG — YAML parser breaks on the second colon
topic: Meditation Subjects in Early Buddhist Texts: Frequency and Description

# CORRECT
topic: "Meditation Subjects in Early Buddhist Texts: Frequency and Description"
```

**⚠️ IRON RULE — Rule F2 — `canon_refs` entries must come verbatim from `resolve-citation` output. Never guess or infer a sutta number from a sutta name, or a name from a number.**

The `human` field returned by `resolve-citation` is the *only* authoritative string.
Copy it exactly. Common hallucination patterns to avoid:

```yaml
# WRONG — agent guessed that MN22 = Mahāsatipaṭṭhāna (it is not; DN22 is)
- MN22 Mahāsatipaṭṭhānasuttaṃ para 10

# WRONG — agent confabulated a range "AN9.93-432" which is not a real reference
- AN9.93-432 para 977 (Ānāpānasati Sutta)

# WRONG — parenthetical gloss is fabricated and wrong (DN11 is Kevaddhā, not Six Recollections)
- DN11 Kevattasuttaṃ (Six Recollections)

# CORRECT — taken verbatim from resolve-citation output
- MN118 Ānāpānassatisuttaṃ para 144
- DN22 Mahāsatipaṭṭhānasuttaṃ para 374
```

**Rule F3 — `web_refs` entries must be bare URLs only — no annotations.**

Obsidian's property renderer parses these as URLs. Any trailing text (` — retrieved …`,
sutta names, descriptions) breaks the URL type and shows the property as red/broken.
Put retrieval dates and annotations in the Web Evidence section body, not here.

```yaml
# WRONG — trailing annotation breaks Obsidian's URL property type
- https://accesstoinsight.org/tipitaka/dn/dn.22.0.than.html — retrieved 2026-05-12

# CORRECT — bare URL only
- https://accesstoinsight.org/tipitaka/dn/dn.22.0.than.html
```

**Rule F4 — Cite a library book by its title and author, never by a number; `library_refs` entries are quoted strings.**

Obsidian's property renderer cannot display nested YAML objects, and a bare entry with `: ` inside it is a YAML mapping that Obsidian shows as a red broken property. Wrap the whole entry in double quotes so it is a plain string:

```yaml
# WRONG — a number, and a YAML mapping that renders red in Obsidian
library_refs:
  - 223: On Meditation — Ajahn Chah

# CORRECT — quoted title and author
library_refs:
  - "On Meditation — Ajahn Chah"
```

Copy the hit's `cite_as`: `<Title> — <Authors>`, with Calibre's own title and diacritics for a Calibre book, or the file name for any other file — then take the author from the book itself. **Never write a library number anywhere in a note:** not the hit's `document_id`, not `Calibre #N`, not a `[^calibre-N]` label, not the `(N)` at the end of a Calibre folder name. A `document_id` is an index row number handed out in walk order, so a rebuild, a moved or renamed file, or another person's library renumbers it. The index was rebuilt on 2026-09-03 and id 8757 moved from Anālayo's *Memento Mori* to an unrelated Abhidhamma title; an audit of 2,058 older `library_refs` entries on 2026-11-19 found only 29% still pointed at the right book. The folder's `(N)` is Calibre's own book number and names nothing outside that one library. `validate_note.py` reports any library number as a `library-number` error. The `document_id` is only the handle you pass to `read-library` during the run.

**Rule F5 — `agent` field and footer line: self-identify accurately.**

The note records which model produced it, in two places:

1. The `agent` frontmatter field — quoted string, format `"<Family Version> (<host app>)"`.
2. A single italic footer line at the very end of the note: `*Researched by [Vicaya](https://github.com/bdhrs/vicaya) using <Family Version> (<host app>) on YYYY-MM-DD HH:MM.*`

The parenthetical names the **host app/harness you are running inside** (e.g. Claude Code,
Antigravity, Codex CLI, agy) — never the raw model slug. A model slug like
`gemini-3.5-flash` is pure duplication when the family+version is already spelled out
("Gemini 3.5 Flash"); the host app is the information actually worth recording, since the
same model family can run under different orchestrating apps.

Read your own model identity and host app from your **system prompt** or **environment
context** — do **not** guess from training data, do **not** invent a version number or app
name, and **never copy the agent string from the template example above or from a prior
vault note**. Template examples are illustrations, not your identity. If you genuinely
cannot determine your identity, write `unknown agent` in both places rather than fabricating.

**Do not trust self-report on every harness.** Claude Code injects an explicit identity line
into the system prompt every turn ("You are powered by the model named X. The exact model ID
is Y."), so reading the system prompt is reliable there. Other harnesses only *log* the active
model externally — they never put it back in-context — so a model asked to "self-identify" on
one of these harnesses is guessing from training bias, not reading anything real. This is why
GLM/Gemini sessions have mislabeled themselves `Claude` or `unknown agent` in past notes: there
was nothing true to read. Use a harness-specific lookup instead whenever you are not running
under Claude Code:

- **pi**: the current session's model is logged in its own transcript. Run:
  `ls -t ~/.pi/agent/sessions/*/*.jsonl | head -1 | xargs grep -o '"model":"[^"]*"' | tail -1`
  This returns the zai/OpenRouter model id (e.g. `glm-5.2`) actually serving the session —
  translate it to family+version form (`glm-5.2` → `GLM-5.2`).
- **opencode**: the current session's model is recorded on every assistant message. Run:
  `(find ~/.local/share/opencode/storage/message ~/.local/share/opencode/project -name '*.json' -path '*message*' -printf '%T@ %p\n' 2>/dev/null) | sort -rn | head -1 | cut -d' ' -f2- | xargs grep -E '"(modelID|providerID)"'`
  (scans both storage roots, since project-scoped invocations write to a different path than
  global ones, and takes the newest message file by mtime). Translate `modelID` to family+version
  form (`gemini-3-pro-preview` → `Gemini 3 Pro`).
- **agy / Codex CLI / other**: check that CLI's own session/log storage for an equivalent
  per-turn model record before falling back to self-report.
- **Claude Code**: self-report from the system prompt is reliable — use it directly, per the
  paragraph above.

If the harness-specific lookup fails (file not found, empty result, ambiguous multi-session
directory) and self-report is not trustworthy for this harness, write `unknown agent` rather
than guessing — do not fall back to assuming "Claude" just because that is a common default
guess for models with no real identity signal.

Examples (do not copy — look up your own):

- Claude Code: `"Claude Opus 4.7 (Claude Code)"`, `"Claude Sonnet 4.6 (Claude Code)"`.
- Gemini running in Antigravity: `"Gemini 3.5 Flash (Antigravity)"` — not `(gemini-3.5-flash)`.
- GLM running in pi: `"GLM 5.2 (pi)"` — looked up from the session transcript, not self-reported.
- Gemini running in opencode: `"Gemini 3 Pro (opencode)"` — looked up from message storage.
- agy: `"Gemini 2.5 Pro (agy)"` or whatever the CLI reports as its own host name.
- Codex / GPT-based: `"GPT-5.4 (Codex CLI)"` or equivalent.
- Other: `"<Model name as the runtime reports it> (<host app as the runtime reports it>)"`.

This is metadata, not attribution-in-scholarship — Hard Rule 1 still forbids weaving
model identity into the findings, evidence, or analysis.

**Rule F6 — `tool` field: always set to the Vicaya repo URL.**

Every note must include `tool: "https://github.com/bdhrs/vicaya"` in the frontmatter.
This field is fixed — never vary the URL, never omit it.

### Correct frontmatter example (reference this when writing)

```yaml
---
date: 2026-05-12
topic: "Ānāpānasati: Breath Meditation in the Nikāyas"
tool: "https://github.com/bdhrs/vicaya"
agent: "<Model family + version> (<host app>)"  # replace with your runtime identity — see Rule F5
tags:
  - research
  - pali
  - meditation
canon_refs:
  - MN118 Ānāpānassatisuttaṃ para 144
  - SN54 Ekadhammasuttaṃ para 977
library_refs:
  - "On Meditation - Instructions from Talks by Ajaan Chah — Ajahn Chah"
  - "Buddhist Meditation and Depth Psychology — Douglas M. Burns"
web_refs:
  - https://accesstoinsight.org/tipitaka/mn/mn.118.than.html
---
```

Write the note via the Obsidian CLI. Slugify the topic for the filename:

**Multi-day runs keep the start date.** A run that crosses midnight or resumes
on a later day carries the date the run began (the dossier's Phase 0 date) in
the filename, the frontmatter `date`, and the footer — consistent with the
retrieval dates already cited in the note. Do not let a late completion shift
the date.

```bash
TODAY=$(date +%Y-%m-%d)
SLUG="<lowercase-hyphenated-slug>"
obsidian vault=Obsidian create \
  path="Vicaya/${TODAY} - ${SLUG}.md" \
  content="<full rendered markdown>" \
  open
```

(Use `open` so it opens in Obsidian for the user when they come back.)

Two `obsidian create` gotchas from real runs: (1) re-running `create` on a path that already exists without the `overwrite` flag silently writes a numbered duplicate (`… 1.md`) instead of erroring — pass `overwrite` explicitly on every create after the first (Phase 6 edits, validator fixes). (2) An unrecognized flag is not rejected: `obsidian create --help` silently created an empty "Untitled 1.md" in the vault root — use top-level `obsidian --help` to inspect syntax, never a flag on `create`.

### PDF generation (run after every successful vault write)

After writing the note — whether via the Obsidian CLI or the disk fallback — validate
the final note shape and generate a PDF copy.

```bash
uv run scripts/validate_note.py "Vicaya/${TODAY} - ${SLUG}.md"
```

**Read the validator's output, including warnings and errors.** An `error`-severity line
(e.g. `under-quoted-evidence`, `missing-canon-ref` or `undefined-footnote`) fails the command. `undefined-footnote` means a `[^id]` marker in the body has no `[^id]:` definition line, so the reader sees raw text and loses the citation: add the definition or remove the marker (issue 136). `library-number` means a library book is cited by a number (`Calibre #N`, `doc N`, `[^calibre-N]`, a numbered `library_refs` entry): replace it with the book's title and author (Rule F4). A `warning` still
names a real defect in the note you just wrote. A `long-sentence` warning means a sentence of explanatory prose runs past 45 words: split it into one idea per sentence (Style notes), never just shave words to get under the limit. Before continuing: edit the note to fix
every issue the validator reports, then re-run `validate_note.py` to confirm the output is
clean. Only once it prints no warnings or errors, proceed:

```bash
uv run scripts/generate_note_pdf.py "Vicaya/${TODAY} - ${SLUG}.md"
```

`generate_note_pdf.py` reads `VICAYA_PDF_PATH` from `.env`. If unset or empty, it exits
successfully with a skip message. Include the PDF path in the Section 1 run summary if
generation succeeded.

The PDF is never written next to the note. Every PDF lands in the single `Vicaya/PDF/` tree, whose subfolders mirror the notes' own subfolders — a root note goes to `Vicaya/PDF/`, and `Vicaya/<Subfolder>/x.md` goes to `Vicaya/PDF/<Subfolder>/x.pdf`. The script derives this itself; pass it only the note path.

Then record both paths in the scratch header — this sets the file the Phase 7
`[REJECTED]` hard gate scans. Never hand-edit the `**Vault note:**` header:

```bash
uv run tools/research_sources.py scratch-set-note "Vicaya/${TODAY} - ${SLUG}.md" \
  --pdf "<pdf-path, or 'skipped'>"
```

Vault-relative paths resolve against `VICAYA_VAULT_PATH`; absolute paths work
too. The command refuses if the note file does not exist, so a typo cannot
silently disarm the gate.

### Library coverage check (advisory)

After `scratch-set-note`, run:

```bash
uv run tools/research_sources.py scratch-check-coverage
```

This flags library-folder documents that were gathered in any phase but
appear nowhere in the note — not cited, and not logged in `## Sources
Investigated, Not Used` either. It is a narrow, targeted check (re-scoped
from a broader hypothesis in 2026-07-05 triage, see TODO #64): an audit of 6
recent notes found canon and web coverage already self-curated well through
the rejection table, but library documents can slip through both the
citations and the rejection table silently. It is advisory, not a hard
gate — a nonzero exit just means review the listed documents and either cite
them or add a one-line reason to the rejection table.

The check matches by title, never by number: a gathered hit is accounted for when a `library_refs` entry, a library footnote or a Not Used row names its book, or when a note line holds its title. Accents, case, Calibre's cut names, dropped subtitles and copies of one book in several libraries are tolerated; when no logged hit matches a citation by name, the title is looked up on the title page of each hit's indexed text (a file such as `prebish-article.pdf` holds no title in its name). **When logging a library source in `## Sources Investigated, Not Used`, name it by title and author** as its `cite_as` gives them (Rule F4).

The JSON result holds `ok`, `note`, `library_hits_gathered`, `unaccounted_count`, and two lists:

- `unaccounted` — gathered documents the note never mentions, **most likely to matter first**: returned by more distinct searches, then by best rank. The first ten carry `cite_as`, `relative_path`, `snippet`, `queries` and `best_rank`; the rest carry only `document_id` and `cite_as`. Review the first ten one by one — cite each or give it its own rejection row — then scan the remaining titles and account for them with the consolidated row below. (Measured over 73 real dossiers: a book a note did cite, removed and re-ranked, landed in the first ten 49% of the time against 35% for random order — the ordering helps, but scanning the remaining titles still matters.)
- `cited_not_gathered` — citations (`library_refs` entries and library footnotes) that name no library hit logged this run. Advisory: a book cited from memory or carried from an older note lands here, so search for it and read it before keeping the citation.

**Large FTS tails don't need per-row accounting.** A broad Phase 3 sweep on a common term routinely leaves 50–300 tangential index hits unaccounted, and the check will report them; that is expected, not a defect to enumerate away. Name the genuinely load-bearing near-misses individually (each by title and author), then account for the remainder with one consolidated rejection row ("~N further library FTS hits — broad sweep, reviewed as a set, non-load-bearing"). The check is advisory: after that review, a nonzero residual count is an acceptable outcome to report, not a gate failure.

### Citation shape check (hard — blocks the gate)

After `scratch-set-note`, run:

```bash
uv run tools/research_sources.py check-citation-shape "<note-path>"
```

The note path takes the same forms every other vault command takes — absolute, or vault-relative (`Vicaya/<file>.md`) with `VICAYA_VAULT_PATH` set. (Before 2026-08-10 this one command resolved against the current directory only, so the vault-relative form returned `note not found` immediately after `scratch-set-note` had accepted it — issue #95.)

It flags references carrying more numbers than their collection uses — `MN118.150` for MN118 §150, `DN2.244` for DN2 §244, `SN 5.46.20` for SN 46.20. That is a paragraph number glued onto a sutta number (Hard Rule 9's failure, written into the note instead of the query). Fix every finding before gating: write the paragraph as `§N` and keep the sutta number alone. A nonzero exit blocks `scratch-gate 7`.

Structural only — it says nothing about whether the cited passage supports the claim. It skips URLs and code spans, so SuttaCentral uids and CST filenames never trip it. Measured over 260 vault notes: 18 findings, all real, zero false positives.

### Quote check (advisory)

After the citation shape check, run:

```bash
uv run tools/research_sources.py check-quotes "<note-path>"
```

It tests every Pāḷi quote against the paragraph its citation names, ignoring case, punctuation, spacing, inline variant readings, speaker labels the note adds ("Ānanda: …"), and a differing last word. Both note formats are covered:

- **Blockquote** — paired with a `db: <table>, para N` footnote on the quote itself, on its translation, or on the bold label line just above. Give every Pāḷi blockquote one. A footnote on the lead-in sentence above the quote is **not** borrowed — it may cite a different passage — so put the marker at the end of the quote itself (`…saccamanurakkhati[^s0202m-429]`). A quote with no usable footnote comes back in `unpaired_quotes` with its line, its first words and the reason; fix every entry before gating, because an unpaired quote is never tested.
- **Template bullet** — a `- Pāḷi: "…"` bullet under a bold label (the `- **MN60 Apaṇṇakasuttaṃ para 97**` shape the note template itself shows). The label must name the paragraph (`para 97`, `§97`, `paras 265–268`) and the source: a CST table (`s0203m_mul`) or a DPD sutta code (`MN60`, `AN9.36`), which resolves through `sutta_info.cst_file`. Before issue #157 this path did not exist and 300 such quotes across 49 notes had never been tested once.

A bullet whose label names a table but no paragraph comes back in `bullet_unpaired` — add the paragraph number. A bullet whose label names no canon source at all (a commentary label without a table code, or a teacher's name) is counted in `bullet_skipped` and not tested: writing the commentary's own table code (`s0503a_att`) is what brings it into the check. Work through every finding before gating:

- `in-other-paragraph` — the quote is real but the citation is wrong. Re-cite it to the paragraph in `found_in` (run `resolve-citation` on it for the label).
- `not-found` — the text differs from the cited paragraph. `matched_words` says how far it agrees. Pull the paragraph with `get-paragraph` (or the `closest_paragraph`) and copy the quote from it; a quote that drifts after a correct opening was usually finished from memory.
- `no-such-paragraph` — the cited number does not exist in that book.
- `row-id-citation` — a footnote cites a row `id`, never a valid locator. Replace it with the `cite_as` paragraph.

It is advisory because some findings are legitimate, such as a quote that expands a passage the canon abbreviates with *…pe…*, or a different edition's spelling. Fix every real one, and log each one you keep, with its reason, via `scratch-log 7`. Measured over the whole vault (309 notes, 2026-10-28): 1,423 quotes checked — 1,123 blockquotes plus 300 template bullets — with 268 findings in 101 notes (60 in another paragraph, 177 not found, 29 row-id footnotes, 2 missing paragraphs), a mean of 1.5 per September–October note. The bullet path alone added 60 findings that no check had ever seen. In a hand-checked sample of 10, 7 were real errors: off-by-one paragraphs, a quote cited to the wrong volume, commentary text cited as mūla, altered wording.

### Bibliography check (advisory)

After the quote check, run `uv run tools/research_sources.py check-bibliography "<note-path>" --slug <slug>`. Every entry it flags is a source the run never searched, fetched or opened. For each: find it (`search-library-folders`, `search-openalex`, the library file itself) and read the title page, or remove the entry and every claim that rests on it. Do not keep it because it sounds right.

**Scholars and bibliographic details are citations too (issue #97).** Name a scholar's position only with a source you read this run, and cite that source. Never write a publisher, place, year, volume or edition from memory: copy them from the library file's title page, the OpenAlex record, or the fetched page. A dictionary's edition comes from its title page, not its file name: a file that looked like the Pali Text Society dictionary led two runs to credit Childers (1872) for a gloss that is in the PTS dictionary (1921–25). A figure or claim from one author's snippet goes to that author, not to a better-known name in the same search. A real run cited a conference paper as a "Cambridge UP 2023" book that does not exist.

### Self-audit (required before the gate)

After `scratch-set-note` and before `scratch-gate 7`, record the failure
checklist — the gate refuses until it is in the dossier:

```bash
uv run tools/research_sources.py scratch-self-audit   # prints the questions
uv run tools/research_sources.py scratch-self-audit \
  --answer "<a1>" --answer "<a2>" --answer "<a3>" \
  --answer "<a4>" --answer "<a5>" --answer "<a6>"
```

If any answer contains backticks, pass it as `--answer-file <path>` (one file per answer, in order) instead — a backtick span inside a double-quoted `--answer` is eaten by the shell before the helper sees it, and the recorded answer silently loses a word.

The six questions target the recurring end-of-run failure modes: easy-source
bias, dropped user seeds, early stopping, artifact-vs-completion confusion,
stale instructions followed mechanically, and cross-check corrections applied
without mūla verification. Answer honestly in one line each — naming a problem
here means fixing the note *before* gating, which is the entire point. "None"
is a valid answer only after actually checking.

### GitHub note sync (pre-approved)

After the note is written, validated, PDF generated, and `scratch-gate 7` passes, run:

```bash
uv run scripts/sync_notes.py "Vicaya/${TODAY} - ${SLUG}.md"
```

`scripts/sync_notes.py` is the pre-approved publishing script for the notes repo
only. It loads `.env`, targets `$VICAYA_VAULT_PATH/Vicaya/`, may pull, stage the
named note, commit it if needed, and push it to `bdhrs/vicaya-notes`.

Do not ask a yes/no approval question for this step. Do not run arbitrary
`git`, publishing, deployment, sync, delete, or overwrite commands outside this
approved script path.

A sync failure is never fatal — the note is already saved to the vault.

### Vault index check (hard — run it before publishing the indexes)

The two index notes drift, and they drift silently. Run this after editing them
and before syncing them:

```bash
uv run scripts/check_vault_indexes.py --note "Vicaya/${TODAY} - ${SLUG}.md"
```

Read-only; it never edits. Exit 0 clean, 1 findings, 2 error. It reports five
defect classes across `catalog-by-topics.md` and `summary-vicaya.md`:

- **uncatalogued** — a note on disk that an index does not list, including the
  one you just wrote (that is what `--note` asserts). A whole subfolder can be
  missing: `Digest/` had never been indexed at all until 2026-09-08.
- **broken link** — an entry whose wikilink resolves to no file anywhere in the
  vault. Obsidian resolves a bare `[[filename]]` by basename across the whole
  vault, so a subfolder note linked *without* its folder prefix is correct and
  is not reported — do not "fix" those. Real breakage looks like lost dash
  spacing (`2026-07-23-pc59-…`) or a stale Obsidian duplicate suffix
  (`…-elites 1`).
- **duplicate entry** — the same note listed twice, usually once correctly and
  once under a malformed link. Delete the malformed row; do not repair its link,
  or you create a true duplicate. Check `git show HEAD:<index>` to see which
  form is the original before removing either.
- **stale count** — the catalog's `*<N> research notes …*` line disagreeing
  with the number of bullets it actually has.
- **stray horizontal rules** — any bare `---` in the catalog. The file has no
  frontmatter, so every one is the signature of a botched
  append-to-every-section edit. One such edit duplicated a single bullet into
  all 33 topic sections.

Fix every finding, re-run until it passes, and only then sync the indexes. If a
finding is pre-existing and too large to fix inside this run, say so explicitly
in the final report rather than publishing over it — a check that always reports
the same stale findings is a check everyone learns to ignore.

**Editing the indexes safely.** Anchor an insert on the target **section
heading**, never on a body line: the bullet you match may occur many times, and
matching one puts your entry in the wrong section. Match the heading's exact
bytes — `## Pāli Bhāsā` uses `Pāli`, not `Pāḷi`, and a mismatched diacritic
fails silently. In `summary-vicaya.md` the alias pipe inside a table row is
escaped (`[[target\|Display]]`), so keep that form. After editing, confirm with
a grep that your new line appears exactly once and under the intended heading.

→ **Phase 7 exit:** after validation/PDF generation, run `scratch-set-note` (records the saved note + PDF paths), then `check-citation-shape` (hard — fix every finding), then `check-quotes` (advisory — fix every real finding), then `check-bibliography` (advisory — find or remove every flagged entry), then `scratch-check-coverage` (advisory — review any flagged library documents), then `scratch-self-audit` with answers (the gate refuses without it), then `scratch-gate 7` (it also refuses on `cited_not_read` / `flagged_unread_but_readable` / `rejected_unread` library books — run `read-library` on an id from each book's `read_library` list, fix the note, regenerate its PDF if the run made one, re-run `scratch-set-note` (with `--pdf skipped` when it did not), then gate again), then `uv run scripts/sync_notes.py "Vicaya/${TODAY} - ${SLUG}.md"`; then update the two vault index notes — add a dated row with a one-sentence description to the matching table in `Vicaya/summary-vicaya.md`, and a wikilink under the matching (or a new) topic heading in `Vicaya/catalog-by-topics.md` — then run `uv run scripts/check_vault_indexes.py --note "Vicaya/${TODAY} - ${SLUG}.md"` (hard — fix every finding before publishing; see **Vault index check**) and publish both with `uv run scripts/sync_notes.py "Vicaya/summary-vicaya.md"` and `uv run scripts/sync_notes.py "Vicaya/catalog-by-topics.md"`; after writing the reflection, run `uv run scripts/sync_run_report.py`. The run is not complete until the gate passes and every sync command has been attempted — the gate confirms the vault path and PDF path are recorded in the dossier, note sync publishes the saved note, index sync keeps `summary-vicaya.md`/`catalog-by-topics.md` current, and run-report sync publishes the latest `runs/*.md` report. `scripts/sync_run_report.py` is a pre-approved run-report publishing script and may pull, commit, and push Vicaya run reports in this project repo. New or materially modified scripts are not automatically pre-approved for git, publishing, deployment, sync, delete, or overwrite operations.

After all the sync commands have been attempted, clean only this run's disposable repo-local temp directory; never remove `data/scratch/` or scratch-local draft/review files:

```bash
SCRATCH="$(uv run tools/research_sources.py scratch-which --raw)"
RUN_TEMP="temp/$(basename "${SCRATCH%.md}")"
case "$RUN_TEMP" in
  temp/*)
    if [ -d "$RUN_TEMP" ]; then
      find "$RUN_TEMP" -type f -delete
      find "$RUN_TEMP" -depth -type d -empty -delete
    fi
    ;;
  *) echo "Refusing to remove unexpected temp path: $RUN_TEMP" ;;
esac
```

This sweep belongs to the **orchestrator alone, run once at the very end of Phase 7** — a sub-agent, fork, or batch worker never runs it (issue #93: a fork that executed the whole exit sequence on its own initiative swept the shared working directory and destroyed two siblings' unread outputs). It empties the run's entire `temp/<slug>/` subtree, which is exactly why anything still needed after the run — shared tools, sibling batch outputs, caches worth keeping — belongs under `data/scratch/<slug>-shared/`, never in `temp/`.

## Final report to the user

The terminal report has two distinct sections, plus a conditional reminder (Section 3). Keep them separate — conflating them was a recurring bug in prior runs.

**Before the report, close the queue row.** If `data/research-queue.md` exists and this run's question is one of its prompts, set that row's Status to `done: [[<note file name without .md>]]`. Change nothing else in the file.

### Section 1 — Run summary

- Path of the saved note.
- Hit counts: canon refs, library books, web sources cited.
- One sentence: the headline finding.
- Optionally one line per *content* integration from the cross-check, framed as content not process. **Example (good):** `Added MN 101 Devadahasutta as a load-bearing reference — it refutes the strict-determinist reading.` **Example (bad — never write this):** `Gemini noted MN 101 was missing.`

### Section 2 — Improvement suggestions

Suggestions for future `/vicaya-improve` runs only — **never direct edits to `SKILL.md`, anything in `tools/`, or anything in `scripts/`**. One line each, prefixed with `Suggest:`. **If you have no suggestions, omit this section entirely** — don't pad it with content integrations (those go in Section 1).

### Section 3 — Distillation reminder (conditional)

Count the files in `runs/`. If there are 10 or more, print one line:

> **Skill distillation due** — `runs/` has <N> reflections. Run `/vicaya-improve` to batch-process them and promote recurring lessons into SKILL.md.

If fewer than 10, omit this section entirely.

## When something fails

- **Helper raises `FileNotFoundError`**: a path is wrong — tell the user, don't fudge.
- **`lookup-book` raises `RuntimeError: cst_book_translator not found`**: the dpd-db repo isn't at an expected path on this machine. Fall back to `resolve-citation` for passage and book names, plus direct sqlite against `$VICAYA_CANON_DB` for table↔book mapping.
- **`uv run` fails with a cache permission error (`~/.cache/uv` denied — macOS sandbox)**: the `.venv` is cold or stale. On a synced env `uv run` never touches the global cache (no git deps in `uv.lock`), so this error means the env needs building — ask the user to run `uv sync` once outside the sandbox, then continue (`uv run --no-sync` skips the sync check on a known-good env). Do **not** export `UV_CACHE_DIR` as a workaround: it re-downloads every package into the repo, and the changed invocation environment it rides along with alters the process key that per-run scratch state is bound to — two runs lost their active scratch this way. If you ever must change the invocation environment mid-run, pin `VICAYA_SCRATCH` explicitly first.
- **Canon search returns 0 hits**: try lang="any" and/or broader book scope before giving up.
- **Library folders returns 0 hits**: first distinguish empty from error — `library-folders-check` reports `index_status` other than `ok` when the index path is missing or unreadable. If the index is reachable and truly empty: try fewer/looser terms; check `data/calibre_tags.csv` for the right tag vocabulary; try an author's surname as the query. Extract content directly with `pdftotext` or `ebook-convert` on known book files when needed.
- **`search-library-folders` exits 1 with `error: search timed out … too broad`**: a stopword or one word of an unquoted multi-word phrase forced a full scan of the index. This is the query aborting cleanly (default 20s budget via `--timeout`), not a hang — narrow the query (drop the stopword, add a more specific term, quote an exact phrase) and retry; don't raise `--timeout` as the first move.
- **`search-library-folders` hits come back with `source_available: null`**: the volume holding the library could not be reached (drive not mounted, network share offline). The index holds each book's full extracted text, so an unmounted volume does not limit reading: use `read-library` for the full passage. Mounting matters only for `library-folders-refresh`. Do not report these books as missing, unread or snippet-only. Before 2026-08-10 this case statted every candidate row in turn and blocked for minutes with no diagnostic (issue #92); each root is now probed once with a short deadline.
- **A host resolves to `0.0.0.0` or `::`, or `curl` exits 7 within milliseconds**: DNS on port 53 is being sinkholed (seen 2026-11-25 for `*.wikipedia.org`), not a network block. Use `fetch-wikipedia` for Wikipedia, or retry with `curl --doh-url https://1.1.1.1/dns-query …`; `WebFetch` cannot use DoH. Log the source as unreachable only after the DoH retry has also failed.
- **`WebSearch` returns 403 on every query**: the search backend is blocked or mis-credentialed on this machine (seen on macOS) — don't keep retrying. Fall back to `WebFetch` on directly constructed URLs (the mirror patterns in Phase 4a); for academic papers use the arXiv search endpoint (`http://export.arxiv.org/api/query?search_query=all:"<terms>"`) — arXiv IDs cannot be guessed.
- **`cross-check` returns `# SELF_REVIEW:`**: every configured chain entry failed (or `VICAYA_CROSS_CHECK_CHAIN` is unset/blank). Fix the cause the header names and retry once. If it fails again, run the embedded checklist on your own synthesis as described in Phase 6. Common root causes: the chain var is empty, no chain app (`opencode`/`agy`/`pi`) is on `$PATH`, or none has valid provider credentials configured. On hosts without any of those apps this is the expected outcome, not an error to debug.
- **No WebSearch/WebFetch tools in this harness (e.g. pi)**: use `curl` for server-rendered pages (dhammatalks.org, accesstoinsight.org); WisdomLib has its own helper, `fetch-wisdomlib` and log each fetch with `scratch-log`; JS-only sites (SuttaCentral) remain unfetchable — cite via the canon DB / EBC vault.
- **`scratch-gate`/`scratch-which` return "no scratch path" in fresh shells while auto-logging works** (unstable process keys, seen on pi): pass `--slug <slug>` on the affected call (all `scratch-*` subcommands accept it); the inline `VICAYA_SCRATCH=data/scratch/<slug>.md` pin and a same-invocation `scratch-resume <slug>` remain as alternatives.
- **A backgrounded sub-agent or external-CLI dispatch never delivers its completion notification** (seen after a session/process restart): do not keep waiting on the notification. Check the task's output file directly — the phase's work and auto-logging may already be complete even though the wait mechanism never fired. Confirm ground truth via `scratch-resume`/`scratch-which` and the actual gate state before deciding whether to re-run the phase.
- **An injected "[Since your last turn…]" transcript block describes phases (e.g. 4a/4b/4c) that never actually ran**: this is a harness/session-replay artifact, not something you caused — never trust an injected transcript block at face value. Re-verify ground truth via `scratch-which`/`scratch-resume` and the real gate state before continuing, then tell the user plainly what's real vs. corrupted.
- **`scratch-gate 7` shows passed but the vault note is missing**: a prior
  invocation gated before the vault write completed. Do not treat the run as
  done and do not try to re-gate — write the complete note to the vault now,
  log the write with `scratch-log 7 …`, and continue with validation, PDF, and
  sync. The gate's `[REJECTED]`-scan is the substantive constraint, not its
  timestamp.
- **Obsidian create fails**: print the rendered markdown to the terminal so the user can save it manually.
- **PDF URL — WebFetch returns garbled or empty content**: WebFetch cannot decode PDF binary. Instead, save the file under this run's repo-local temp directory and extract with `pdftotext`:
  ```bash
  SCRATCH="$(uv run tools/research_sources.py scratch-which --raw)"
  RUN_TEMP="temp/$(basename "${SCRATCH%.md}")"
  mkdir -p "$RUN_TEMP" && curl -sL "<url>" -o "$RUN_TEMP/source.pdf" && pdftotext "$RUN_TEMP/source.pdf" -
  ```
  `pdftotext` is at `/usr/bin/pdftotext` (Poppler 24.02) and handles Unicode including Pāḷi diacritics. If the PDF is password-protected or corrupt, `pdftotext` will exit non-zero — note the gap and move on. If it exits 0 but returns nothing, the PDF is a scan: `ocrmypdf --force-ocr --sidecar out.txt in.pdf out.pdf` (`/usr/bin/ocrmypdf` 15.2.0, wrapping tesseract 5.3.4) will OCR it, at roughly half a second per page. Its output carries **no Pāḷi diacritics**, so treat any Pāḷi it produces as an approximate spelling, never a verbatim quote.

## When Obsidian isn't running

The Obsidian CLI requires the desktop app to be open. If `obsidian` commands fail with
"The CLI is unable to find Obsidian", fall back to writing the note directly to disk at
the vault path (`$VICAYA_VAULT_PATH/Vicaya/`). Obsidian will index it on
next launch. Tell the user in the final report that they need to open Obsidian to use
vault search next time.

**Installer-update banners are handled for you** (issue #68). The desktop CLI
sometimes prepends startup lines ("Loading updated app package…") to its
output; `search-vault` strips them and parses the JSON underneath, and the
zero-hit sentinel behind a banner still reads as zero hits. If the helper
*does* raise "non-JSON output — likely an installer-update banner", the
banner isn't the ordinary kind: update and restart the Obsidian app once
(launch it, accept the update, quit, relaunch), then retry — don't spend the
run fighting it; fall back to `rg` over `$VICAYA_VAULT_PATH` meanwhile.

## Style notes

- **Write the note in plain English, not academic English.** The reader is the user weeks later, who knows some Pāḷi but should never have to untangle a sentence. This applies to every line of explanatory prose: Findings, the commentary between quotes in the Evidence sections, and table cells that explain. The rules:
  - One idea per sentence. Aim for sentences of about 15–20 words. Never go past 45 words — the validator warns on every sentence that does, and Phase 7 cannot proceed until each is split.
  - Split by ideas, never by shaving words. Splitting may add a few words; that is fine and is not padding. A long run of citations or examples becomes a bulleted list, one item per bullet.
  - Normal sentence order: a concrete subject, an active verb, then the object. "The Buddha lists five things", not "Five things are listed as unobtainable".
  - Use verbs, not abstract nouns. Write "the commentary explains the term", not "the commentarial explanation of the term is provided". Avoid stacks of nouns and chains of "of" phrases.
  - No chains of clauses. If a sentence needs a colon, a dash and a semicolon to hold together, it is three sentences. A second semicolon always means split.
  - Put the example in the next sentence, not inside the claim. Gloss each technical term the first time it appears (Rule P2).
  - Quotes go in blockquotes (Rule P1). Prose does not carry long inline quotations with commentary wrapped around them.
  - Precision stays. Plain English does not mean vague. Keep every citation, every Pāḷi term and every qualification — just give each its own sentence.
  Real example (89 words, one sentence, from a published note): *The Buddha lists five things "unobtainable by a recluse or a brahmin or a deva or Māra or Brahmā or anyone else in the world" — and the tradition knows the limits of its own absolute: the one lifespan in the canon that was negotiable, the Buddha's own (āyusaṅkhāra), was relinquished by himself at the Cāpāla shrine — "mindful and clearly comprehending, the Blessed One relinquished the life-formation," — with Māra playing the tempter who had failed to ask at the right time, not a god granting a lease.* Rewritten: *The Buddha lists five things that no recluse, brahmin, deva, Māra or Brahmā can obtain. The tradition knows one exception. The Buddha's own lifespan could be extended, and he gave it up himself at the Cāpāla shrine. Māra was there as the tempter. No god granted extra time.*
- **The note's primary job is to surface sources.** The user wants a research map they can follow themselves — every relevant canon passage, every library book, every credible web source, every Dhamma talk. The Findings section orients them; the Evidence sections are the point. A note with thin evidence and expansive analysis has failed. A note with comprehensive evidence and concise analysis has succeeded.
- **"Don't pad" means:** don't add summary paragraphs the user can derive from reading the evidence themselves. It does **not** mean "keep it short." It means every line must earn its place — either as a direct quote, a citation, or a sentence that cannot be inferred from the sources alone.
- **Direct quotes over paraphrase.** When you have canon text, quote it in full with the blockquote format (Rule P1). Paraphrasing is a fallback for when you cannot retrieve the text — not the default. If you found 15 relevant canon hits, all 15 go in the Canon Evidence section.
- **Target depth: ~12 pages (~3,500 words), measured by source coverage.** This is the length at which the user has reported finding the notes most useful. Reach it by surfacing more sources, not by writing more prose per source. If a draft is short, the right fix is: did I search for all relevant canon passages? did I exhaust the library folders index? did I pull transcripts from the most relevant Dhamma talks? — not: did I write enough sentences about each position?
- **Template is structure, not length.** The note template shows section headings and citation formats. It is not a short form to fill in one pass. The Evidence sections in particular should be as long as the sources warrant.
- Quote Pāḷi in IAST as it appears in the canon db (don't transliterate).
- Critical Gaps is for honest self-assessment, formatted as a severity table (`blocker` / `gap` / `nit`). Each row names one claim or missing perspective and the specific search that would close it. Not a catch-all for "more research could be done".
- The note is written for a reader — typically the user, weeks later — who wants information and sources. Not a workflow log.

### Pāḷi/English presentation (vault note only)

These rules apply to the final markdown note written into the vault. They
do **not** apply to the terminal report — terminal output stays plain.

**Rule P1 — Sentence/paragraph quotations: two blockquotes, one above the
other.** When you quote a Pāḷi sentence or paragraph and its English
translation, render each as its own markdown blockquote, separated by a
blank line. This makes the provenance unambiguous: the reader sees source
text first, then translation, both visually offset from the surrounding
prose.

```markdown
> Cattārome, bhikkhave, āhārā bhūtānaṃ vā sattānaṃ ṭhitiyā…

> Bhikkhus, there are these four foods for the sustenance of beings
> already born…
```

**Rule P2 — Inline Pāḷi inside English prose: italics + bracketed gloss on
first use.** Every Pāḷi word that appears in an English sentence is
italicised. On its **first appearance per section**, follow it with the
English gloss in round brackets; subsequent uses in the same section are
italics only.

```markdown
The four *āhāra* (nutriments) sustain beings already born and assist those
seeking rebirth. Three of the four *āhāra* are mental.
```

**Additional conventions:**

- **Sutta names in italic Pāḷi, citation tag in roman.** Write
  `*Apaṇṇakasutta*` for the title; write `MN60` for the reference tag. So
  a full inline citation is: *Apaṇṇakasutta* (MN60).
- **IAST fidelity.** Keep diacritics exactly as the canon SQLite returns
  them. Do not normalise `ṃ` to `ṁ` or vice versa; do not strip macrons.
- **Stem form vs. inflected form.** In prose, use the stem
  (`dukkha`, `paṭiccasamuppāda`, `khandha`). Use inflected forms
  (`dukkhaṃ`, `khandhā`) only inside a verbatim quote where the case ending
  is what the canon says.
- **English-loaned terms stay roman after first introduction.** Words that
  have entered English Buddhist usage — Dhamma, Buddha, Nibbāna, sutta,
  Sangha, Bhikkhu, Vinaya, Tipitaka — appear in roman type and need no
  bracketed gloss. Diacritics are kept (so: Nibbāna, not Nibbana).
  Distinguish capitalised proper-noun uses (the Dhamma = the teaching)
  from common-noun *dhamma* (mental object, phenomenon), which stays
  italicised because it carries a technical sense.
- **Verse.** Preserve line breaks inside the blockquote — one Pāḷi pāda per
  line, blank line, then the English with the same line break structure.

**Worked example — single canon hit, rendered both ways:**

Inline form (used in flowing analysis):

```markdown
The Buddha frames the four *āhāra* (nutriments) — *kabaḷīkārāhāra*
(physical food), *phassāhāra* (contact), *manosañcetanāhāra* (mental
volition), and *viññāṇāhāra* (consciousness) — as conditions for the
continuity of beings.
```

Blockquote form (used when the canon text itself is the evidence):

```markdown
**MN9 Sammādiṭṭhisuttaṃ para 90:**

> Cattārome, āvuso, āhārā bhūtānaṃ vā sattānaṃ ṭhitiyā sambhavesīnaṃ vā
> anuggahāya. Katame cattāro? Kabaḷīkāro āhāro oḷāriko vā sukhumo vā,
> phasso dutiyo, manosañcetanā tatiyā, viññāṇaṃ catutthaṃ.

> Friend, there are these four foods for the sustenance of beings already
> born and for the support of those seeking rebirth. What four? Physical
> food, gross or subtle; second, contact; third, mental volition; fourth,
> consciousness.
```

### Footnote definitions (vault note only)

Footnote definitions appear at the very bottom of the note, after the final `---`
and the italic footer line. They are **locators** — short enough to let the reader
jump straight to the source. They are **not** evidence repeats; do not copy the
full Pāḷi/English blockquote from the Evidence section into the footnote.

Format rules:

- **Canon:** `[^<booktable>-<para>]: <human_ref> — db: <table>, para <paranum>`
  Example: `[^s0201m-90]: MN9 Sammādiṭṭhisuttaṃ para 90 — db: s0201m_mul, para 90`
- **Library:** `[^lib-<n>]: [[<Title>]] — <Author>`, numbered 1, 2, 3 by first use; title and author from the hit's `cite_as`, never a number (Rule F4)
  Example: `[^lib-1]: [[On Meditation]] — Ajahn Chah`
- **Web:** `[^web-<n>]: [<page title>](<url>) — retrieved YYYY-MM-DD`
  Example: `[^web-1]: [Ānāpānasati Sutta](https://www.dhammatalks.org/suttas/mn/mn118.html) — retrieved 2026-05-14`
- **YouTube:** `[^web-<n>]: [<Channel> — <Title>](https://youtu.be/<id>?t=<sec>) — retrieved YYYY-MM-DD`

Only define footnotes that were actually cited inline in the Findings prose. Do not
list every Evidence section entry as a footnote — only the claims in Findings prose
that carry a superscript marker, and the `db:` footnote on each Pāḷi blockquote.

## Self-improvement loop (mandatory)

This skill must improve over time based on what goes wrong during real runs. The loop has
a **forcing function**: writing a reflection file. The run isn't done until that file
exists. Empty reflections are allowed; missing ones are not.

### Step 1 — Write a run reflection (always)

Before printing the final report, write a reflection to:

```
<repo-root>/runs/<UTC-timestamp>.md
```

Use the filename format `YYYYMMDD-HHMMSS.md` (UTC). Template:

```markdown
---
date: <YYYY-MM-DD>
question_polished: <clean research question used in the final note>
note_path: <path of the saved research note>
duration_min: <approximate>
target_vs_actual: "<the Phase 0 Target: line, then what was actually gathered — e.g. 'targeted ~10 suttas + Vism IX + 2-3 modern; gathered 14 suttas, Vism IX + Abhidhamma, 5 modern'>"
---

## Retrospective
- [POSITIVE] Evidence: <what worked well in this run, or "nothing">. Cause: <why it worked>. Fix: <what to preserve, or "none">. Scope: <local/global>.
- [WORKFLOW] Evidence: <friction, wasted effort, unclear sequencing, or "nothing">. Cause: <likely cause>. Fix: <proposed change, or "none">. Scope: <local/global>.
- [CONFUSION] Evidence: <misunderstanding, bad inference, or "nothing">. Cause: <likely cause>. Fix: <proposed change, or "none">. Scope: <local/global>.
- [BEHAVIOR] Evidence: <missed required step, risky action, rule violation, or "nothing">. Cause: <likely cause>. Fix: <proposed change, or "none">. Scope: <local/global>.
- [BUG] Evidence: <script/tool failure or unclear output, or "nothing">. Cause: <likely cause>. Fix: <proposed change, or "none">. Scope: <local/global>.
- [DOC] Evidence: <instruction that should be clarified, or "nothing">. Cause: <likely cause>. Fix: <proposed documentation change, or "none">. Scope: <local/global>.

## Improvement suggestions
- <one bullet per suggestion for `/vicaya-improve` to act on, prefixed with `Suggest:`, or "nothing" — never direct edits to SKILL.md, tools/, or scripts/>

## Channel tuning
- Promote to trusted: <Channel — one-line reason this run, or "none">
- Demote to excluded: <Channel — one-line reason this run, or "none">
- New probationary channels seen: <comma-separated list, or "none">
```

Be terse. Three bullets per retrospective tag max. If a tag has no item, write one
`[TAG] ... "nothing"` bullet — don't delete the tag. These files are the input to
periodic skill-tuning passes.

### Step 1b — Publish the run report

After writing the reflection, run:

```bash
uv run scripts/sync_run_report.py
```

This publishes every unsent `runs/*.md` report. The run is not complete until this command has been run.

If it fails, refuses or skips a report, the report is still safe on disk. Tell the user what it
printed; do not switch branches, resolve conflicts or push yourself. Once the cause is fixed,
the same command publishes the report, but only from the folder that holds it.

After writing the reflection, apply any concrete `Channel tuning` decisions directly to
`data/youtube_channels.md`. Promotions and demotions are how the channel allowlist gets
richer over time; without this step the file goes stale.

### Step 2 — Write improvement suggestions to the run report only

**Never edit `SKILL.md` or any file in `tools/` or `scripts/` during a vicaya run.** Skill and script edits are handled exclusively by `/vicaya-improve`, which batches run reflections and applies changes deliberately.

If reflection turned up a fix — one-line or larger — write it as a clearly marked suggestion in the run report under `## Improvement suggestions`. Use the format:

```
## Improvement suggestions
- Suggest: <concise description of what to change and why>
```

These suggestions will be picked up by `/vicaya-improve` in the next improvement cycle.

### Step 3 — Report skill suggestions in Section 2 of the final report

See "Final report to the user" above. **Content integrations** (e.g. "added MN 101")
belong in Section 1, not here. **Improvement suggestions** (e.g. "document `CanonHit` fields") go
in Section 2 as `Suggest:` lines — never `Improved:` lines, since no edits are made during a run.

### Reflection triggers

These are the kinds of things worth noting in the reflection:

- A helper returned 0 hits when there should have been hits (query / tag tuning).
- A helper crashed because you guessed a field name — the dataclass docs at the top of
  this file should have prevented it; if they didn't, fix them.
- A `python -c` heredoc bit you. The CLI exists to prevent this; either use it, or note
  that a needed subcommand is missing.
- The note template missed something useful, or had unused sections.
- A citation format was unclear or hard to round-trip back to source.
- You got confused about scope inference, tag selection, or anything procedural.
- Something worked surprisingly well and should be promoted to default.

### Portability

Rules belong in this file, not in agent memory. This skill is meant to be runnable by
any agent (Claude, Codex, Gemini, …). Agent-specific memory systems are non-portable.
If you discover a rule worth keeping, write it into the Hard Rules section at the top of
this file or into the relevant phase.
