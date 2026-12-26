# Vicaya

A research tool for Pāḷi and Buddhist topics.

Three commands handle research at different depths:

- `/vicaya-pre <topic>` — scans your vault for existing coverage and recommends whether a fast answer (`/vicaya-quick`) or a full research note (`/vicaya`) is the right fit.
- `/vicaya-quick <question>` — searches your sources and answers directly in chat with full citations. No vault note, no gates — fast and direct.
- `/vicaya <question>` — full multi-source research across your vault, the Pāḷi canon, library folders, YouTube, and the open web. Produces a single curated Markdown note with citations, a cross-check review, and a bibliography, saved into your vault under `Vicaya/`. Notes link back to existing related notes, so the vault accumulates as a connected body of work.

All three are invoked as slash commands inside Claude Code, OpenCode, or any agent that reads a Markdown skill file. `/vicaya` runs as a single orchestrating session that delegates evidence-gathering phases to sub-agents — each sub-agent writes findings to a shared scratch file, keeping the main session's context clear for synthesis and review. `skill/vicaya/SKILL.md` is the behavioral source of truth for all three. For periodic maintenance, use `/vicaya-improve` to process run retrospectives into the improvement backlog.

If an old note is too unclear to ask a question from, `/vicaya-seed <note>` finds its source, offers research options, and after you choose writes ready `/vicaya` prompts into `data/research-queue.md` (private, not in git). With no note, `/vicaya-seed` checks which of those prompts are not researched yet and suggests the next one. It never does the research.

A separate command, `/vicaya-digest <topic>`, is not a research note — it's a short (~1200-word), plain-English quick-study essay on any topic, modeled on the 1960s Monarch Notes/CliffsNotes study-guide pamphlets. No inline citations, just a further-reading link list at the end; saved into your vault under `Vicaya Digest/`.

`/vicaya-doctor` checks the health of this repo and your notes repo (stashes, hooks, waiting run reports, PDFs, indexes, skill links). It explains each warning and fixes only what you approve. To run only the check, use `just doctor`. It does not change your files, notes or git state.

## Sources

Each source is optional — if the tool or path isn't configured it is silently skipped.

| Source | What it searches |
|---|---|
| **Obsidian vault** | Your existing research notes |
| **Pāḷi canon** | Local SQLite DB — CST text, translations, commentaries |
| **Library folders** | One or more document trees (including Calibre libraries) indexed into a local SQLite FTS database; Calibre metadata (author, tags) is auto-detected and included |
| **Sanskrit (GRETIL)** | Local clone of the GRETIL corpus — Vedic, Epic, Upaniṣadic, and philosophical Sanskrit texts in IAST plain text |
| **Chinese canon (CBETA)** | Local clone of the CBETA TEI XML — the Taishō (Āgamas, Mahāyāna sūtras, Abhidharma, commentaries) and other collections, searched with Taishō line references |
| **Tibetan canon (84000)** | Local clone of the 84000 English translations of the Kangyur and Tengyur — what Tibetan-canon texts say on a topic, with translator and reader link |
| **YouTube** | Dhamma talks and sutta studies via a curated channel allowlist |
| **Web** | General search and page fetch |
| **Cross-check** | Second model (via `VICAYA_CROSS_CHECK_CHAIN`) reviews the draft before the note is written |

## Setup

> **Setting up with an AI agent?** Jump to
> [Autonomous agent setup](#autonomous-agent-setup) — a step-by-step guide
> written for agents to install and verify everything without human help.

1. `cp .env.example .env` and edit the paths to match your vault, library,
   and canon database.
2. Install whichever of these you want to use: `obsidian` CLI, `yt-dlp`, `sqlite3`, `opencode` CLI, `agy`, `pi` CLI.
   For richer text extraction from library folders: `pdftotext`, `ebook-convert` (ships with Calibre).
3. `uv sync` to install Python dependencies.
4. Link every skill into your agents' skills directories. OpenCode,
   Antigravity CLI and omp read the shared `~/.agents/skills` folder, so
   create it once and point OpenCode's and Antigravity's skills folders at it
   (omp reads it directly):

   ```bash
   mkdir -p ~/.agents/skills
   ln -sfn ~/.agents/skills ~/.config/opencode/skills
   ln -sfn ~/.agents/skills ~/.gemini/antigravity-cli/skills
   ```

   Then link every skill:

   ```bash
   just sync
   ```

   This symlinks every skill under `skill/` into each coding agent installed
   on this machine (Claude Code, OpenCode, Antigravity CLI, omp, Pi, Codex,
   Kilo Code, Qwen and Cline), plus OpenCode's command stubs and Pi's
   `vicaya-reviewer` agent. Symlinks ensure that changes made in this
   repository are immediately reflected in all agents. Re-run it after adding
   a skill; it also drops its own links to skills, stubs or agents that were
   renamed or removed. Pi exposes skills natively as `/skill:name` and
   forwards arguments, so no prompt-template stubs are installed there (the
   bare `/name` form is intentionally absent to keep one entry point per
   skill).

   Open a fresh agent session after adding a new skill symlink; skill discovery
   happens when the session starts.

5. (Optional) Download the databases and clone the GRETIL corpus — see
   [Getting the databases](#getting-the-databases) and
   [Getting the GRETIL corpus](#getting-the-gretil-corpus) below.
   For other schools' canons, also see [Getting the CBETA canon](#getting-the-cbeta-canon) and [Getting the 84000 translations](#getting-the-84000-translations).

6. Run `/vicaya <a question>` in Claude Code, OpenCode, or `agy`.

Full setup notes are in [`skill/vicaya/SKILL.md`](skill/vicaya/SKILL.md).

### Getting the databases

If `dpd.db` and `tipitaka-translation-data.db` are not already on your machine,
download them into `resources/` inside this repository (that folder is gitignored,
so keeping both databases here puts everything in one place):

```bash
mkdir -p resources

# DPD dictionary database (tar.bz2 — extracts to resources/dpd.db)
curl -L https://github.com/digitalpalidictionary/dpd-db/releases/latest/download/dpd.db.tar.bz2 \
  | tar -xj -C resources

# Canon database (zip — extracts to resources/tipitaka-translation-data.db)
curl -L https://github.com/digitalpalidictionary/tipitaka-translation-db/releases/latest/download/tipitaka-translation-data.db.zip \
  -o resources/tipitaka-translation-data.db.zip
unzip -o resources/tipitaka-translation-data.db.zip -d resources
rm resources/tipitaka-translation-data.db.zip
```

Then point `.env` at the downloaded files (use the absolute repo path):

```
VICAYA_DPD_DB=/path/to/vicaya/resources/dpd.db
VICAYA_CANON_DB=/path/to/vicaya/resources/tipitaka-translation-data.db
```

### Getting the GRETIL corpus

The GRETIL Sanskrit corpus is a `git clone` — several GB, skip if you do not need
Sanskrit source search:

```bash
git clone https://github.com/wujastyk/GRETIL-mirror.git ~/MyFiles/2_Resources/gretil
```

Set `VICAYA_GRETIL_PATH` in `.env` to match the clone destination. The repository
is a plain-text mirror maintained by Dominik Wujastyk at
[github.com/wujastyk/GRETIL-mirror](https://github.com/wujastyk/GRETIL-mirror);
the canonical upstream is the Göttingen Register of Electronic Texts in Indian Languages
(gretil.sub.uni-goettingen.de).

### Getting the CBETA canon

The CBETA Chinese canon is a shallow `git clone` of about 2.6 GB (about 16 minutes); skip it if you do not need Chinese canon search:

```bash
git clone --depth 1 https://github.com/cbeta-org/xml-p5.git ~/MyFiles/2_Resources/cbeta
```

Set `VICAYA_CBETA_PATH` in `.env` to match the clone destination. `search-chinese` reads the TEI XML directly on several cores, so there is no build step; `git pull` in the clone picks up new CBETA releases. The texts are published by the Chinese Buddhist Electronic Text Association ([cbeta.org](https://www.cbeta.org)) under CC BY-NC; quote with attribution.

### Getting the 84000 translations

The 84000 English translations of the Tibetan canon are a shallow `git clone` of about 250 MB:

```bash
git clone --depth 1 https://github.com/84000/data-tei.git ~/MyFiles/2_Resources/84000
```

Set `VICAYA_84000_PATH` in `.env` to match the clone destination. `search-84000` reads the published translations (`translations/kangyur/translations/` and `translations/tengyur/publications/`) and skips the placeholder stubs. The translations are published by 84000: Translating the Words of the Buddha ([84000.co](https://84000.co)) under CC BY-NC-ND 3.0; quote with attribution.

### Library folders search

Configure one or more document trees to index together into a single SQLite FTS
database. A Calibre library is just another library folder: when Vicaya detects
a `metadata.db` inside a folder it automatically prepends author and tag metadata
to each book's FTS text, so tag/author searches work through the unified index.

- `VICAYA_LIBRARY_FOLDERS`: one or more source paths, pipe-separated (`|`). May be local, external, or server-mounted.
- `VICAYA_LIBRARY_FOLDERS_INDEX`: a local SQLite index path outside this repository.
- `VICAYA_LIBRARY_FOLDERS_EXCLUDE` (optional): comma-separated folders to skip during refresh. Excluded subtrees are never walked, and a later unbounded refresh drops any rows previously indexed under them.

Normal research search uses only the SQLite index. Source files are touched
during `library-folders-refresh` or later manual inspection, not during
`search-library-folders`. The index stores each document's full extracted
text, so `read-library` reads whole passages even when the source folders are
on a volume that is not mounted; mounting is needed only to refresh.

Build and verify the index after setting `.env`:

```bash
uv run tools/research_sources.py library-folders-check
uv run tools/research_sources.py library-folders-refresh
uv run tools/research_sources.py library-folders-refresh --retry-failed
uv run tools/research_sources.py search-library-folders "dhamma" --limit 5
uv run tools/research_sources.py read-library 322 --around "dhamma" --chars 2000
uv run tools/research_sources.py library-folders-duplicates --samples 10
```

If [`just`](https://github.com/casey/just) is installed, the same commands have
short recipes (run `just` to list them):

```bash
just lf-check                      # read-only preflight: config + index health (run before refreshing)
just lf-refresh                    # build/update the index by walking the tree (skips unchanged files; slow first run; add --limit N to bound it)
just lf-refresh-text               # rebuild pass 1 of 2: every file, PDF OCR fallback off (fast; scanned PDFs stay empty)
just lf-refresh-retry              # rebuild pass 2 of 2: re-extract only what pass 1 could not read, OCR on (slow); also the recipe to run after adding extractor support
just lf-search "dhamma" --limit 5  # full-text search the index
just lf-dups --samples 10          # read-only duplicate diagnostic
```

The first unbounded refresh may take a long time on a large or mounted tree
because it must walk and hash every accepted file. Search covers files where
text extraction succeeds; metadata-only files are still tracked for path,
hash, and duplicate diagnostics but are not searchable by body text. Optional
local tools such as `pdftotext`, `textutil`, `antiword`, `catdoc`, and
`ebook-convert` (ships with Calibre — handles the Kindle/Mobipocket family
`.mobi`, `.azw3`, `.azw`, `.prc`, `.lit`, `.pdb`, `.chm`, plus `.rtf`) improve
extraction coverage when installed. `.zip`, `.bz2`, and `.7z` archives are also
searchable: each archive is indexed as a single document whose text is the
concatenation of its text-bearing members (binary/noise members are skipped),
bounded by per-archive caps of 5,000 members, 2 GB uncompressed, and a 5-minute
wall-clock. A normal refresh skips files whose size and
mtime are unchanged, so after installing a new extractor re-run with
`--retry-failed` / `just lf-refresh-retry` once; later refreshes skip them again.

Scanned PDFs (no usable text layer) are OCR'd as a fallback during refresh, whole
books at a time, by shelling out to `ocrmypdf`. **That is a system package, not a
Python one — `uv sync` will not install it.** Run `sudo apt install ocrmypdf`
once; without it, scanned PDFs simply stay unindexed rather than failing loudly.
OCR is slow — around half a second per page, so hours across a large library —
which is why a full rebuild is best run as three passes: `just lf-refresh-text`
first to get every readable file indexed fast, then `just lf-refresh-retry` to
OCR only what the first pass could not read, then `just lf-refresh-retry` once
more, because an OCR failure can be intermittent. `just
lf-rebuild-from-scratch` runs all three in order. Set
`VICAYA_LIBRARY_FOLDERS_OCR=0` to turn the fallback off. A refresh commits as it
goes, so an interrupted run keeps the files it had finished.

OCR'd text carries **no Pāḷi diacritics** — the engine drops them, so a scanned
book indexes `Akasagarbha` where the page reads `Ākāśagarbha`. Search is
unaffected, because the index folds diacritics on both sides of every query, but
a passage quoted straight out of a scanned book is not a verbatim reading of the
page. A handful of scans defeat the OCR engine entirely; those are recorded as
`error: pdf ocr output implausibly short …` rather than being counted as read.

Duplicate handling is conservative. Exact byte duplicates and identical
normalized extracted text are collapsed by default; `--include-duplicates`
returns every member. Filename-only matches are surfaced as
`possible_duplicate_of` hints for the researcher to judge, not auto-hidden.
Junk names such as `metadata.opf` and `Picasa.ini` are filtered from those
hints.

### Obsidian CLI

The `obsidian` command is part of the Obsidian desktop app — install Obsidian
from https://obsidian.md and the CLI comes with it.

The skill opens Obsidian automatically at startup if it is not already running.
If for some reason you need to start it manually:

| Platform | Command |
|---|---|
| macOS | `open -a Obsidian` |
| Linux | `setsid obsidian </dev/null >/dev/null 2>&1 &` |
| Windows | `Start-Process obsidian` |

Verify the CLI is reachable: `obsidian version`

---

## Autonomous agent setup

> These instructions are written for AI agents (Claude Code, GitHub Copilot,
> etc.) that need to set up this project without human intervention. Read this
> section in full before running any commands. Every step includes a
> verification check — do not proceed past a failed check without telling the
> user.

### 0 — Prerequisites check

Run the following and note what is missing:

```bash
which uv          # Python package manager — required
which obsidian    # Obsidian CLI — optional (vault search)
which ebook-convert  # Calibre — optional (extracts Kindle/Mobipocket ebooks in library folders)
which yt-dlp      # yt-dlp — optional (YouTube search)
which opencode    # opencode CLI — optional (cross-check chain)
which agy         # agy CLI — optional (cross-check chain)
which pi          # pi CLI — optional (cross-check chain; original Z.ai/DeepSeek APIs)
python3 --version # system Python — only needed if uv is absent
```

`uv` is the only hard requirement. Install it if missing:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Install optional CLI tools only if the user wants those sources. Skip any
tool the user does not need — the skill degrades gracefully.

```bash
# yt-dlp (YouTube search + transcript)
pip install -U yt-dlp          # or: uv tool install yt-dlp

# Calibre (optional — provides ebook-convert for Kindle/Mobipocket extraction in library folders)
# Install Calibre from https://calibre-ebook.com/download; ebook-convert is included.

# opencode CLI (optional — cross-check chain)
brew install opencode               # macOS; or: curl -fsSL https://opencode.ai/install | bash

# agy CLI (optional — cross-check chain)
brew install antigravity           # macOS; or check https://github.com/google-gemini for other platforms

# pi CLI (optional — cross-check chain via original Z.ai/DeepSeek APIs)
npm install -g --ignore-scripts @earendil-works/pi-coding-agent   # then: pi auth check --provider zai

# Gemini CLI — requires Google AI Studio API key
npm install -g @google/gemini-cli   # or follow https://github.com/google-gemini/gemini-cli
```

The `obsidian` CLI is bundled with the Obsidian desktop app on some platforms.
Check `which obsidian`; if missing, the vault search source is disabled.

### Runtime requirements

Some sources require a desktop application to be open:

| Source | Requirement | Impact if not running |
|---|---|---|
| **Obsidian vault** | Obsidian desktop app (opened automatically by the skill) | Vault search and note-write are disabled if the app fails to start; note is written directly to disk instead |

### 1 — Python environment

```bash
uv sync
```

Verify:

```bash
uv run python -c "import youtube_transcript_api; print('ok')"
```

### 2 — Discover local paths

The `.env` file maps local paths to the user's local data. Discover them
automatically before writing:

```bash
# Obsidian vault — find the vault directory (contains .obsidian/)
find ~ -maxdepth 4 -name ".obsidian" -type d 2>/dev/null | head -5

# Library folders — find candidate root paths (may include Calibre libraries)
# Ask the user which directories to include before setting VICAYA_LIBRARY_FOLDERS.
# The index path (VICAYA_LIBRARY_FOLDERS_INDEX) should be local and outside this repository.

# Canon DB — tipitaka-translation-data.db (from dpd-db project)
find ~ -maxdepth 8 -name "tipitaka-translation-data.db" 2>/dev/null | head -3

# DPD DB — dpd.db (from dpd-db project)
find ~ -maxdepth 8 -name "dpd.db" 2>/dev/null | head -3

# GRETIL corpus — check if already cloned
find ~ -maxdepth 6 -name "gretil.html" 2>/dev/null | head -3

# CBETA Chinese canon — check if already cloned (prints the Saṃyuktāgama file)
find ~ -maxdepth 8 -name "T02n0099.xml" 2>/dev/null | head -3

# 84000 translations — check if already cloned
find ~ -maxdepth 8 -path "*/translations/kangyur/translations" -type d 2>/dev/null | head -3

# EBC vault — Early Buddhist Connections (read-only reference vault)
find ~ -maxdepth 6 -name "early-buddhist-connections" -type d 2>/dev/null | head -3

# SC data — SuttaCentral offline archive (look inside dpd-db first)
find ~ -maxdepth 8 -path "*/dpd-db/resources/sc-data" -type d 2>/dev/null | head -3

# VICAYA_USER — short label for this user (used in run-report sync commits)
# Choose any short name, e.g. your first name or a hostname.

# VICAYA_PDF_PATH — any non-empty value turns PDF generation on (leave blank to skip).
# All PDFs land in the single Vicaya/PDF/ tree, whose subfolders mirror the notes'
# own vault subfolders — this value is not used as the output directory.
```

**Canon DB and DPD DB — choose one:**

- **Found on disk** → use the path returned by `find` directly in `.env`.
- **Not found** → download both into `resources/` (gitignored):

  ```bash
  mkdir -p resources

  # DPD dictionary database (tar.bz2 — extracts to resources/dpd.db)
  curl -L https://github.com/digitalpalidictionary/dpd-db/releases/latest/download/dpd.db.tar.bz2 \
    | tar -xj -C resources

  # Canon database (zip — extracts to resources/tipitaka-translation-data.db)
  curl -L https://github.com/digitalpalidictionary/tipitaka-translation-db/releases/latest/download/tipitaka-translation-data.db.zip \
    -o resources/tipitaka-translation-data.db.zip
  unzip -o resources/tipitaka-translation-data.db.zip -d resources
  rm resources/tipitaka-translation-data.db.zip
  ```

  Use the absolute paths `<repo>/resources/dpd.db` and
  `<repo>/resources/tipitaka-translation-data.db` as the `.env` values.

**GRETIL corpus — choose one (several GB; skip if Sanskrit source search is not needed):**

- **Found on disk** → use the directory returned by `find` as `VICAYA_GRETIL_PATH`.
- **Not found, and `~/MyFiles/2_Resources/` exists** → clone there:
  ```bash
  git clone https://github.com/wujastyk/GRETIL-mirror.git ~/MyFiles/2_Resources/gretil
  ```
  Set `VICAYA_GRETIL_PATH=~/MyFiles/2_Resources/gretil`.
- **Not found, `~/MyFiles/2_Resources/` absent** → clone into `resources/` (gitignored):
  ```bash
  git clone https://github.com/wujastyk/GRETIL-mirror.git resources/gretil
  ```
  Set `VICAYA_GRETIL_PATH=<repo>/resources/gretil`.

**CBETA canon and 84000 translations — choose one each (2.6 GB and 250 MB; skip if other schools' canons are not needed):**

- **Found on disk** → `VICAYA_CBETA_PATH` is the folder three levels above `T02n0099.xml` (the one holding `T/`); `VICAYA_84000_PATH` is the folder three levels above `translations/kangyur/translations`.
- **Not found** → clone into `~/MyFiles/2_Resources/` if it exists, else into `resources/` (gitignored):
  ```bash
  git clone --depth 1 https://github.com/cbeta-org/xml-p5.git ~/MyFiles/2_Resources/cbeta
  git clone --depth 1 https://github.com/84000/data-tei.git ~/MyFiles/2_Resources/84000
  ```
  Set `VICAYA_CBETA_PATH` and `VICAYA_84000_PATH` to the clone folders.

**EBC vault — choose one:**

- **Found on disk** → use the directory returned by `find` as `VICAYA_EBC_VAULT_PATH`.
- **Not found** → clone into `resources/` (gitignored):
  ```bash
  git clone https://github.com/dhamma-vinaya-connections/early-buddhist-connections.git resources/early-buddhist-connections
  ```
  Set `VICAYA_EBC_VAULT_PATH=<repo>/resources/early-buddhist-connections`.

**SC data — choose one:**

- **Found inside dpd-db** → use the path returned by `find` (e.g. `~/path/to/dpd-db/resources/sc-data`) as `VICAYA_SC_DATA_PATH`.
- **Not found** → clone into `resources/` (gitignored):
  ```bash
  git clone https://github.com/digitalpalidictionary/sc-data.git resources/sc-data
  ```
  Set `VICAYA_SC_DATA_PATH=<repo>/resources/sc-data`.

Resources that are skipped should be left blank in `.env` — the corresponding
source will be silently disabled.

### 3 — Write .env

Copy the template and fill in the discovered paths:

```bash
cp .env.example .env
```

Edit `.env` with the values found in step 2. Use `~` for the home directory.
Example layout (adjust to actual paths):

```
# Short label for this user (used in run-report sync commits)
VICAYA_USER=yourname
VICAYA_VAULT_NAME=Obsidian
VICAYA_VAULT_PATH=~/Obsidian
VICAYA_LIBRARY_FOLDERS=
VICAYA_LIBRARY_FOLDERS_INDEX=
VICAYA_LIBRARY_FOLDERS_EXCLUDE=
# Use path found in step 2, or <repo>/resources/tipitaka-translation-data.db if downloaded there
VICAYA_CANON_DB=
# Use path found in step 2, or <repo>/resources/dpd.db if downloaded there
VICAYA_DPD_DB=
# Use path found in step 2, or ~/MyFiles/2_Resources/gretil or <repo>/resources/gretil
VICAYA_GRETIL_PATH=
# Use path found in step 2, or ~/MyFiles/2_Resources/cbeta or <repo>/resources/cbeta
VICAYA_CBETA_PATH=
# Use path found in step 2, or ~/MyFiles/2_Resources/84000 or <repo>/resources/84000
VICAYA_84000_PATH=
# Use path found in step 2, or <repo>/resources/early-buddhist-connections if cloned there
VICAYA_EBC_VAULT_PATH=
# Use path found in step 2 (inside dpd-db), or <repo>/resources/sc-data if cloned there
VICAYA_SC_DATA_PATH=
# Any non-empty value turns PDF generation on (leave blank to skip). The PDF is
# written into the Vicaya/PDF/ tree under the note's own subfolder, not to this value.
VICAYA_PDF_PATH=
VICAYA_CROSS_CHECK_CHAIN=
```

Verify the file was written and does not contain placeholder text:

```bash
cat .env
```

`.env` is gitignored and will never be committed.

### 4 — Run the test suite

```bash
uv run pytest tests/ -q
```

Expected: all tests pass or are skipped (skipped = optional tool not
installed, which is fine). Zero failures.

If DPD-backed citation tests are skipped because `VICAYA_DPD_DB` is blank
but you did find a `dpd.db` in step 2, go back and fill in that path.

### 5 — Symlink the skill

To make the main skill available across all your agents while keeping it in
sync with this repository, run:

```bash
just sync
```

This symlinks every skill under `skill/` into each coding agent installed
on this machine (Claude Code, OpenCode, Antigravity CLI, omp, Pi, Codex,
Kilo Code, Qwen and Cline), plus OpenCode's command stubs and Pi's
`vicaya-reviewer` agent, and drops its own links to skills, stubs or agents
that were renamed or removed. OpenCode, Antigravity and omp read the shared
`~/.agents/skills` folder, so create it once and point OpenCode's and
Antigravity's skills folders at it (omp reads it directly):

```bash
mkdir -p ~/.agents/skills
ln -sfn ~/.agents/skills ~/.config/opencode/skills
ln -sfn ~/.agents/skills ~/.gemini/antigravity-cli/skills
```

Pi exposes skills natively as `/skill:name` and forwards arguments, so no
prompt-template stubs are installed (the bare `/name` form is intentionally
absent to keep one entry point per skill).

**If `just` is not installed, create the links by hand. For OpenCode,
Antigravity CLI, Gemini CLI, Codex, omp and any other agent that reads
`~/.agents/skills`:**

```bash
mkdir -p ~/.agents/skills
ln -sfn ~/.agents/skills ~/.config/opencode/skills
ln -sfn ~/.agents/skills ~/.gemini/antigravity-cli/skills
ln -sf "$(pwd)/skill/vicaya" ~/.agents/skills/vicaya
ln -sf "$(pwd)/skill/vicaya-improve" ~/.agents/skills/vicaya-improve
ln -sf "$(pwd)/skill/vicaya-pre" ~/.agents/skills/vicaya-pre
ln -sf "$(pwd)/skill/vicaya-quick" ~/.agents/skills/vicaya-quick
ln -sf "$(pwd)/skill/vicaya-seed" ~/.agents/skills/vicaya-seed
ln -sf "$(pwd)/skill/vicaya-align" ~/.agents/skills/vicaya-align
ln -sf "$(pwd)/skill/vicaya-digest" ~/.agents/skills/vicaya-digest
ln -sf "$(pwd)/skill/vicaya-pdf" ~/.agents/skills/vicaya-pdf
ln -sf "$(pwd)/skill/vicaya-doctor" ~/.agents/skills/vicaya-doctor
ln -sf "$(pwd)/skill/vicaya-what-the-suttas-say" ~/.agents/skills/vicaya-what-the-suttas-say
```

**For Claude Code:**

```bash
mkdir -p ~/.claude/skills
ln -sf "$(pwd)/skill/vicaya" ~/.claude/skills/vicaya
ln -sf "$(pwd)/skill/vicaya-improve" ~/.claude/skills/vicaya-improve
ln -sf "$(pwd)/skill/vicaya-pre" ~/.claude/skills/vicaya-pre
ln -sf "$(pwd)/skill/vicaya-quick" ~/.claude/skills/vicaya-quick
ln -sf "$(pwd)/skill/vicaya-seed" ~/.claude/skills/vicaya-seed
ln -sf "$(pwd)/skill/vicaya-align" ~/.claude/skills/vicaya-align
ln -sf "$(pwd)/skill/vicaya-digest" ~/.claude/skills/vicaya-digest
ln -sf "$(pwd)/skill/vicaya-pdf" ~/.claude/skills/vicaya-pdf
ln -sf "$(pwd)/skill/vicaya-doctor" ~/.claude/skills/vicaya-doctor
ln -sf "$(pwd)/skill/vicaya-what-the-suttas-say" ~/.claude/skills/vicaya-what-the-suttas-say
```

**Verification:**

```bash
# Check the shared hub and its OpenCode and Antigravity links
ls ~/.agents/skills/vicaya/SKILL.md
ls ~/.agents/skills/vicaya-improve/SKILL.md
ls ~/.agents/skills/vicaya-pre/SKILL.md
ls ~/.agents/skills/vicaya-quick/SKILL.md
ls ~/.agents/skills/vicaya-seed/SKILL.md
ls ~/.agents/skills/vicaya-align/SKILL.md
ls ~/.agents/skills/vicaya-digest/SKILL.md
ls ~/.agents/skills/vicaya-pdf/SKILL.md
ls ~/.agents/skills/vicaya-doctor/SKILL.md
ls ~/.agents/skills/vicaya-what-the-suttas-say/SKILL.md
ls ~/.config/opencode/skills/vicaya/SKILL.md
ls ~/.gemini/antigravity-cli/skills/vicaya/SKILL.md

# Check Claude
ls ~/.claude/skills/vicaya/SKILL.md
ls ~/.claude/skills/vicaya-improve/SKILL.md
ls ~/.claude/skills/vicaya-pre/SKILL.md
ls ~/.claude/skills/vicaya-quick/SKILL.md
ls ~/.claude/skills/vicaya-seed/SKILL.md
ls ~/.claude/skills/vicaya-align/SKILL.md
ls ~/.claude/skills/vicaya-digest/SKILL.md
ls ~/.claude/skills/vicaya-pdf/SKILL.md
ls ~/.claude/skills/vicaya-doctor/SKILL.md
ls ~/.claude/skills/vicaya-what-the-suttas-say/SKILL.md

# Check Pi
ls ~/.pi/agent/skills/vicaya/SKILL.md
```

If you ever move or rename this repository, re-run `just sync` (or the manual
commands above) to update the symlinks.

### 6 — Install git hooks

Install pre-push hooks that restrict direct `git push` in both this repo and
the notes vault repo, allowing pushes only through the approved sync scripts.
Requires `.env` to be written (step 3) so the notes vault path is known.

```bash
uv run scripts/install_hooks.py
```

Expected output:

```
Installed project repo pre-push → <repo>/.git/hooks/pre-push
Installed notes vault pre-push  → <vault>/Vicaya/.git/hooks/pre-push
All hooks installed.
```

Verify the block is active:

```bash
git push  # must fail with "Direct git push is restricted in this repo."
```

Non-coders submit their work through the sync scripts, which are allowed
through the hook automatically — nothing more to do.

If you write code in either repo (and so need to push directly), opt out once
per machine:

```bash
git config --global vicaya.allowpush true
```

After that `git push` works normally for you, while the block stays in place
for everyone who has not opted in.

### 7 — Final verification

```bash
# Resolve a known citation (requires VICAYA_DPD_DB to be set)
uv run tools/research_sources.py resolve-citation s0202m_mul 97
# Expected: { "human": "MN60 Apaṇṇakasuttaṃ para 97", ... }

# Search canon (requires VICAYA_CANON_DB to be set)
uv run tools/research_sources.py search-canon "dukkha" --limit 3
# Expected: list of CanonHit objects

# Check optional library folders configuration
uv run tools/research_sources.py library-folders-check
# Expected: JSON status; unavailable is fine when the source is not configured
```

Setup is complete when both return results without errors. The skill is
ready to use: `/vicaya <your question>` in Claude Code.

## Layout

```
vicaya/
├── tools/research_sources.py   # source helpers + CLI subcommands
├── tools/library_folders.py     # library folders SQLite index/search
├── tools/align_translations.py  # compare translator renderings of a Pāḷi term
├── tests/                       # pytest suite
├── data/
│   ├── calibre_tags.csv         # tag vocabulary
│   ├── youtube_channels.md      # YouTube channel allowlist
│   └── youtube_cache/           # cached transcripts (gitignored)
├── skill/vicaya/                # the main skill prompt
├── skill/vicaya-improve/        # retrospective triage skill
├── skill/vicaya-*/              # staged skill routers
└── kamma/                       # design history
```

## Development

If you are contributing to this project, please install the pre-commit hooks to ensure code quality:

```bash
uv sync
uv run pre-commit install
```

`pre-commit` ships in the `dev` dependency group, so `uv sync` installs it. Do not install it with `uv pip install` — a later `uv sync` removes it, and the generated hook then fails on every commit with `No module named pre_commit`.
