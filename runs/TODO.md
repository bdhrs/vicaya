# Vicaya skill improvements — work in progress

This file replaces the run-by-run reflection backlog. Processed reflections
live in `runs/processed/`. Finished issues live in `runs/DONE.md`; "see Done" points there.

Last triage: 2026-12-16 (2 runs: 20261210-145550, 20261215-033001). Result: 1 revival from Parked (#178), 5 new single sightings parked, 2 existing issues got new evidence (#171, #167), no regressions, no promote or demote action. Five new probationary channels added to `data/youtube_channels.md`.
Prior triage: 2026-12-09 (30 runs: 20261118-090556 to 20261209-120000, the 2026-11-18 morning runs through 2026-12-09). Result: 11 new ranked issues, 4 revivals from Parked, 1 REGRESSION. #164 (fixed 2026-12-09, see Done) was new and High: `search-youtube` returns an empty list whenever yt-dlp fails or times out, so a blocked or broken host looks like a search with no videos (3 runs; verified in `tools/research_sources.py`: a non-zero exit and a timeout both return `[]`, and the error text is thrown away; yt-dlp itself answered a live search on this host, so the failure on the reporting hosts is not reproduced here). #162 was a REGRESSION (fixed 2026-12-09, see Done): three runs after the zsh fix still broke on an unquoted variable, but the variable held a command prefix or a `--slug X` pair, which the fix paragraph does not name. #165 (fixed 2026-12-09, see Done) was new: the cross-check wait was capped at 600 s in code, five runs timed out, four of them on drafts of 25 KB or more, and two retries at 900 s worked. #166 (fixed 2026-12-09, see Done) to #171 are new Medium issues (silent cross-check start failures, gate 7 unread-book refusals, two `get-paragraph`/`lookup-book` input gaps, pi cost and dispatch, provider limits killing reviewers). #175 to #177 are new Low issues. #172, #173, #174 and #140 are revived from Parked on a second or later sighting. Eighteen single-sighting lines are parked. Staleness: since the oldest run the read-library index and its gate (10c9109, 11-18), cite-by-title (e987097, 11-19) and `fetch-wikipedia` (aa9e4a7, 11-25) landed; every `read-library` finding in this batch postdates 10c9109, and the library `cite_as` claim from 20261124-143151 postdates e987097 and is marked verify. Dropped as local or as already-handled: archive coverage gaps (SA961, SA301, SA809 untranslated), the SN43 uddāna note in an old vault note, an external reviewer's five wrong claims (all rejected by the run), and a cross-check that flagged a correct list. Channel tuning: one explicit promotion applied, Dharma Records (the channel that hosts Bhante Anandajoti's talks; 20261202-002548); every other channel is a probationary sighting, and Candana Bhikkhu (3 runs) and Pāli the Series (3 runs) are promotion candidates for you to judge.

Prior triage: 2026-11-18 (5 runs: 20261112-130642, 20261112-152000, 20261115-021400, 20261117-233128, 20261118-051705). Result: 3 new ranked issues, no regressions, no channel-tuning edit. #161 (fixed the same day, see Done) is new from two runs: `check-quotes` pairs a Pāḷi blockquote with a database footnote only when the `[^id]` marker sits on the quote, its translation, or the bold label line above, so a marker on the introducing sentence (the vault's usual habit) or an inline "— db: table, para N" leaves the quote untested — read in `tools/canon_paragraphs.py` (`_run_label_marker`, `_block_marker`) before merging. #162 is revived from a parked sighting and has three runs (fixed the same day, see Done): SKILL.md examples that pass "table paranum" as one variable break under zsh, and the Bash tool on the macOS host runs zsh. #163 is new from two runs: the Phase 7 template has no slot for a deliverable that reviews or fact-checks a document the user supplied. Eleven single-sighting lines are parked. One run's diagnosis was disproved in code before parking: 20261118-051705 says `get-paragraph` takes its English from the first occurrence of a repeating paragraph number, but `get_paragraph` returns each occurrence with the English of its own rows, so any mismatch is in the stored translation column, not the tool. Nothing was stale: since the oldest run only `chore: update runs` commits touched the repo, none touched `tools/` or `skill/`. Dropped as local: the macOS PDF fallback, the biology-page fetch blocks, the folder-number slip that `scratch-check-coverage` caught, the snippet-variant quote that `check-quotes` caught, the reviewer claim accepted before checking, the coverage tail that grows when verification searches add hits, a cross-check article title that was wrong, missing CBETA and 84000 paths and missing libreoffice on one machine, unmounted library volumes, and a Haiku agent that took a substring for a term. Channel tuning: no explicit promote or demote; twelve new probationary channels are each seen once (eleven in 20261112-152000, Nipako Bhikkhu in 20261117-233128, two more in 20261118-051705) and the file already treats an unlisted channel as probationary; Patisota is already listed and was rejected as off-topic in 20261115-021400.

Prior triage: 2026-11-11 (11 runs: 20261105-041821, 20261105-234812, 20261106-125243, 20261107-120000, 20261108-004316, 20261109-023517, 20261109-060117, 20261109-110446, 20261110-025010, 20261110-055349, 20261111-030152). Result: 3 new ranked issues, 1 revival, 1 regression, no channel-tuning edit. #158 (fixed 2026-11-11) is a REGRESSION of #130: `apply-edits` keeps its all-or-nothing guard but still prints `applied` for each matched edit when the batch is rolled back, and two runs read that as success. #159 (fixed 2026-11-11): `search-chinese` and `search-84000` return a normal zero-hit result when their corpus is not configured. #160 is revived from a parked sighting: `cross-check` has no handling for a large prompt. #156 moves from Low to Medium because two runs reported wrong answers from it, which was its own revive condition. 20 single-sighting lines are parked. Nothing was stale: no commit touched `tools/` or `skill/` since the oldest run. Verified against current code before merging: the `apply-edits` status text (`tools/note_edits.py`), the `search_chinese` docstring that promises "never a zero-hit result that looks like a genuine absence" while the code returns the empty shape, and the argument-list passing in all three cross-check runners. Three claims were dropped: `--quiet` stdout is valid JSON (`_dump` runs `json.dump` on the clipped object), so 20261110-055349's "not JSON" is disproved; the pi inline-review route 20261109-060117 asked for has been in SKILL.md since a9b22c6 (2026-10-17); and the thematic 2.5/3b reminder matches Done #51 with no failure shown. Channel tuning: Hillside Hermitage was already promoted in 5a31dad; Ajahn Kalyano Dhamma has been seen in 3 runs as probationary and is a promotion candidate for the user to judge.

Prior triage: 2026-11-04 (5 runs: 20261028-114136, 20261030-050713, 20261101-095657, 20261102-021026, 20261103-024959). Result: no new ranked issues, no regressions, no channel-tuning actions — every surviving new finding is a single sighting and is parked (13 lines). Two merges instead of new issues: 20261030-050713's control-query rule joins #114 (now 4 runs), and two *verified* check-quotes defects join #154's blind-spot list (a bold label carrying its table code outside the bold span is skipped silently; a quote that joins two utterances across a dropped quotative *ti* false-flags at the seam — reproduced live 2026-11-04 on MN44 §462 at 11/34 words, after the run's own diagnosis was disproved: the checker already does substring containment, so the proposed fix was already in place). Also verified live: the e08* grammar tables exist in the canon db (e0801n_nrf…e0813n_nrf) and the TPR db is present. One finding dropped as already-Done (scratch-which inside a compound command → #79 documents `--slug`).

Prior triage: 2026-10-28 (7 run files = 6 runs: 20261018-161500, 20261019-093720 and its duplicate 20261019-093751, 20261019-113000, 20261020-101500, 20261022-033438, 20261028-022154). Result: 1 new issue (#157, `check-quotes` cannot see the template's `- Pāḷi:` bullet form — 2 independent runs, and a vault census found 513 bullet quotes in 49 notes of which 0 are tested today), 16 single sightings parked, 4 findings dropped as already-Done, no regressions, no channel-tuning actions. Two claims were verified live before parking: `verify-citation "Vinaya 01 §459"` does return `rejected` for a correct ref that `resolve-citation` resolves, and the udāna note's 12 bullet quotes really do pass `check-quotes` with `checked: 2`.

Prior triage: 2026-10-17 (second pass, 2 runs: 20261017-054516, 20261017-140000 — both committed before every fix of that day). Result: 1 REGRESSION (#155, fixed 2026-10-18: two runs on one `opencode serve` share one state file, so one run's helper calls land in the other's dossier — confirmed on disk), #129 bumped to 8 runs, 4 single sightings parked, 3 POSITIVEs merged into Working well, no channel tuning.

Prior triage: 2026-10-17, covering 98 runs from 2026-08-15 to 2026-10-16 (349 global findings, extracted by 7 parallel batch agents and clustered by hand by mechanism, not wording — the user asked for this explicitly, since separate agents describe one cause in different words). Result: 28 new issues (#124–#151), 2 REGRESSIONS (#54 placeholder detector, #90 sub-agent summary drift), 10 parked items revived on fresh evidence (#96, #97, #100, #109, #111, #112, #118, #121; #123 merged into #126), #89/#113/#116 moved up, ~60 single sightings parked as one-liners, 3 stale findings dropped (library index rebuild and pre-commit hook, both fixed 2026-09-03). The cycle is dominated by **wrong locators**: library books cited by an unstable or wrong id (#113, 24 runs), row ids cited as paragraph numbers (#124, 16), resolver mislabels in restarting books (#125, 9), CST-vs-SuttaCentral numbering (#112, 9). The second theme is **prose rules that did not hold**: the absence rule (#116, landed 09-20, six later failures), quotes from memory (#96, 11 runs), carried-over claims in enrichment runs (#127, 9). Every one of those has a structural fix proposed by the runs themselves — a helper or validator check rather than more prose. Channel tuning: five content-farm channels excluded (20261009-150500); every promotion the runs requested was already applied.

Prior triage: 2026-08-14, covering 9 runs from
2026-08-09 to 2026-08-14 — 13 new issues (#111–#123; 2 Medium, 11 Low), zero
regressions, zero drops. No run named a component the 2026-08-10 fixes
touched; the note-14 route-guard mystery resolved as a non-issue (staged
routers are gone entirely, so `tests/test_skill_routes.py` wasn't lost — its
subject was removed). This cycle's signals: citation *verification timing*
(#111: an AN6.9/6.10 off-by-one reached the Phase 5 draft because rules
verify only the top citations, not all of them), one tool defect in the
verse-book numbering layer (#112: resolve-citation answers "TH233" where
scholarship cites "Thag 10.1"), and the cross-check picture flipping on this
host (#103: the chain is now configured and works — one run got a real
5-issue review — while another got a silent sentinel after 180s; the skill's
"SELF_REVIEW is the expected outcome on pi" line is now stale and actively
suppresses cross-check use). #68 (Obsidian CLI banner) reached 4 runs and is
now fully captured. Most other new items are doc/discipline Lows (Wikipedia
extracts-API recipe, absence-claims synonym sweep, thematic T1 headings,
teacher-identity setup, id-token clarification, orchestrator pin, Phase 0
library preflight, commit-SHA recording, three small helper ideas).
Prior triage: 2026-08-09, covering 21 runs from
2026-07-20 to 2026-08-08 — 19 new issues (#92–#110; 3 High, 9 Medium, 7 Low),
zero regressions, one backlog item dropped (#86). Five tool-behavior claims
were verified against current code before merging, and one run's own diagnosis
was rejected: the `search-library-folders` hang is NOT a query bypassing #61's
FTS timeout guard (that guard is intact) but a per-hit `Path.exists()` stat in
the post-query loop blocking on an unreachable library volume (#92) — which
also explains this cycle's recurring offline-volume friction. Dominant signals:
prose/quotes drifting from the data underneath them again, now at the *quoted
text* layer rather than the locator layer (#96 fabricated and mis-assigned Pāḷi
blockquotes, #97 scholarly position attributions), tool paths that return a
confident answer instead of an error (#94 resolve-citation on a nonexistent
paranum — picked and closed 2026-08-10; plus #92, #87), and one severe
autonomy failure (#93: a gather fork ran the
whole pipeline, published, and deleted two siblings' unread work). Prior
triage: 2026-07-17 (second pass, 1 run:
20260717-140500 — two new issues #90/#91, one POSITIVE added to Working well;
the run postdates all of the same day's fixes, so nothing was stale and
nothing regressed; #90, #79's residue, and #91 were all picked and closed
the same session). Prior triage: 2026-07-17, covering 25 runs from
2026-07-10 to 2026-07-16 — 20 new issues (#69–#88; 2 High, 10 Medium, 8 Low),
zero regressions. Every tool-behavior claim was verified against the current
code before merging (per the hypothesis-testing rule): confirmed real — the
sc-parallels range-uid miss (#69, reproduced live), the get-ebc-overview
--quiet gap (#81), the phase-6 content-check exemption (#72), the coverage
matcher's per-id prefix requirement (#77); rejected — the "thematic auto-skip
did not work" claim from 20260715-060000 (auto-skip only fires when gating a
LATER phase; an explicit `scratch-gate 2.5` demanding evidence is by design),
and the PDF-subfolder complaint (already fixed by `90f7781` the same day).
Dominant signals: scratch-check-coverage noise on broad FTS sweeps (7+ runs,
#77), pi-harness adaptation friction (7+ runs, #78/#79), and sub-agent /
reviewer prose drifting from the raw data underneath it (#70/#74/#75).
Prior triage: 2026-07-06 (incremental, 1 run:
20260706-074500 — one new Low issue #67; one POSITIVE confirmation added to
Working well). Prior triage 2026-07-05, covering 21 runs from
2026-06-22 to 2026-07-05 — 13 new issues (#54-#66; 3 High, 6 Medium, 5 Low),
zero regressions. Dominant new signal: multi-agent-on-one-scratch phase
bookkeeping (#55) and a previously-claimed-fixed bug (#54) that was verified
against current code and found to never have actually landed — closed for
real same session. Context for this cycle: `64e074a` (2026-06-30) restricted
vicaya from self-editing SKILL.md/tools, so runs from 07-01 onward carry
"Improvement suggestions" instead of direct edits — none of this cycle's
findings were fixed in-run by the runs themselves; #54 was picked and fixed
as this triage's chosen issue, and #55 was picked as a follow-on and fixed
the same session. Prior triage
2026-06-22 (incremental, 1 run: 20260622-053000 — one new Low issue #53; one
POSITIVE added to Working well). Prior triage 2026-06-20 (incremental, 1 run:
20260620-133500 — no new global issues; one POSITIVE confirming #46). Prior
triage 2026-06-20, covering 26 runs from 2026-06-11 to 2026-06-19 (and
2026-06-10/11, 81 runs).

Triage 2026-06-20: the dominant new signal was **sub-agent context exhaustion**
— the single all-phases gather sub-agent overflowed ("Prompt is too long") and
its crashes left silent empty-but-gated phases that `scratch-verify` passed.
**Fixed this session:** #46 (per-phase gather sub-agents + `--quiet` helper
output, including the Option-3 quiet-helper), #47 doc half (orchestrator
spot-checks content), and #35 (lookup-book / cst_book_translator stub). Closed
2026-06-20 in follow-up sessions: #48 (`sync_notes.py` stranded-commit — rebase
onto remote before an explicitly-qualified push) and #47 residue (structural
verify-content — `scratch-verify` now flags empty/placeholder gather phases and
checks the full 0–4c set, reconciling the 4b disagreement with `scratch-gate 5`).
#49 (sub-agent claim verification) closed 2026-06-20: Hard Rule 12 (0-hit
book-code recheck before "absent") + orchestrator re-verify step for the top
cited suttas after each agent returns. All High/Medium issues from this triage
cycle now closed. Staged-router subskills were removed (`2304ecd`), retiring
the premise behind dropped #5.

## Remaining — prioritized

### High severity

_(#157 moved to Done 2026-10-28 — `check-quotes` now pairs and tests the template's `- Pāḷi:` bullets, and the validator counts them as quoted lines, 2026-10-28)_

_(2026-08-14 single-sighting rule, per user: an issue reported by one run is
not an issue yet — it parks until a second run reports it. Parked from this
section: none; from Medium: #96, #97, #100, #101 keeps 2 runs, #111, #112;
from Low: #106, #108, #109, #110, #117, #118, #120, #121, #122, #123 —
see `### Parked`.)_

_(#61 moved to Done — FTS5 search now aborts on a wall-clock timeout instead of hanging, 2026-07-05)_

_(#69 moved to Done — range uids now expand into member uids at index
build, 2026-07-17)_

_(#70 moved to Done — parallel content-check IRON RULE documented in
Phase 2's EBC pull, Phase 2.5, and the EBC vault section, 2026-07-17)_

_(#92 moved to Done — each source root is probed once with a bounded stat and
`source_available` is tri-state, 2026-08-10)_

_(#93 moved to Done — every dispatch prompt, standard or custom, now carries a
hard-stop SCOPE block; shared fan-out tooling is durable data under
data/scratch/, and the Phase 7 cleanup sweep is orchestrator-only, 2026-08-14)_

- **#154 Quote-check findings already in the vault, and the check's known blind spots (residue of #124/#96).** Measured 2026-10-17 over 300 notes: 208 findings in 80 notes — 45 quotes cited to the wrong paragraph, 134 not found as written, 29 footnotes citing a row `id` — and in a hand sample 7 of 10 were real errors. Repairing them edits the vault, so it waits for the user's go-ahead, like #152. Known false negatives, from the 2026-10-17 Sonnet review: 2,141 Pāḷi quotes carry no `db:` footnote and are not tested (the skill now asks for one on every Pāḷi blockquote; #157 closed the same gap for template bullets, so the residue is only quotes with no resolvable label at all — `bullet_skipped` on the 2026-10-28 vault run reports them by reason); in books whose paragraph numbers restart (99 of 217 tables), a quote passes if it matches any occurrence of the number; fragments under 4 words and quotes with fewer than 3 Pāḷi diacritics are skipped; a changed last word is ignored by design. Elided forms (`pan'imassa` for `pana imassa`) still cause false flags. **Indented quotes (fixed 2026-12-16, see Done):** `check-quotes` now sees a quote indented under a list item and pairs it with the bold list-item label above it when that label names a table or sutta code and a paragraph number. Over the 15 vault notes that hold such quotes, tested quotes went from 39 to 102 and 13 new advisory findings appeared (12 not-found, 1 in-other-paragraph); the labels in 4 of them use the sutta number as the paragraph number, and 1 quote is a Vinaya line under an AN label. 26 indented quotes whose label line is not a bold bullet stay unpaired. Quotes whose `db:` footnote sits on the lead-in sentence stay untested by design (a borrowed footnote once paired a DN16 quote with an MN136 passage); since 2026-11-18 `unpaired_quotes` names each one, but the vault notes written in that style still need their markers moved by hand, a vault edit that waits for the same go-ahead. Two further checker defects were verified live 2026-11-04 and are not vault errors: a template bullet whose bold label carries its CST table code outside the bold span (`- **Commentary para 15** (db: s0305a_att)`) is skipped silently into `bullet_skipped`, so the quote is never tested; and a quote that joins two utterances of a dialogue across a dropped quotative *ti* false-flags at the seam (MN44 §462, `matched_words: 11/34` — the db reads `samādhibhāvanā’’ti?` and the note's model is `…samādhibhāvanā?`), where the honest fix is either a `…` at the seam or splitting the quote at an utterance boundary. (evidence: measurement and review 2026-10-17; underlying runs as #124 and #96; checker checks 2026-11-04 from 20261028-114136 and 20261101-095657)

- **#152 Finished vault notes cite library books by the wrong number (residue of #113).** The #113 fix stops new mistakes, but notes already published still carry them. Measured 2026-10-17 by running the new checker over the 73 dossiers written since the 2026-09-03 index rebuild (with the hit parser later found to skip 22% of logged books — see Done #89 — so this undercounts): 45 citations in finished notes use a book's Calibre folder number, which names a different document in the index (bhavaṅga note: Anālayo's *Luminous Mind* cited as Calibre #8904, which is a Piya Tan essay; madhupindaka note: Ñāṇananda cited as #696, which is an Ajahn Sumedho anthology). The checker's `cited_not_gathered` list adds more suspects (a Nyanatiloka *Buddhist Dictionary* citation whose number names an Anālayo paper). Whole-vault scan the same day (every `Calibre #N` / `calibre-N` mention, title on the citation line compared with the index title for N): 2,687 mentions name the right book; a strict match (citation line names the title, exactly one document has folder number N and that title) finds **945 fixable mentions in 123 notes**, 15/15 random samples correct (e.g. Gombrich *Theravada Buddhism* 923 → 10253, Sujato *Mystique of the Abhidhamma* 904 → 2560); a looser match (2,332) had false positives in long prose lines, so use the strict one; ~3,200 mentions in 198 notes cannot be matched by machine — mostly pre-rebuild index ids (no copy of the old index survives) and bare id lists in rejection tables. So most older notes cited the folder number, not the index number — the de facto vault convention until now. **User decision 2026-10-17: leave the vault for now.** When picked: apply the strict set only, keep each note's numbers consistent (footnote markers, frontmatter `library_refs`), skip a note where N also correctly names another book, regenerate those notes' PDFs, show the changed-notes list before syncing. The new `cited_not_gathered` list flags old numbers whenever a run reworks a note in the meantime. (evidence: measurements 2026-10-17; underlying runs as #113)

### Medium severity

_(#7 moved to Done — gate content check added 2026-06-20)_

_(#49 moved to Done — see Done table above)_

_(#56 moved to Done — --quiet flag added and verified live 2026-07-06)_

_(#59 moved to Done — under-quoted-evidence check now scopes to T1/T2
evidence-section footnotes only, 2026-07-06)_

_(#60 moved to Done — scratch-init now surfaces a reuse warning, 2026-07-06)_

_(#64 moved to Done — re-scoped after empirical audit found the broad
"thin drafts" hypothesis unsupported; a narrower library-coverage check
shipped instead, 2026-07-05)_

_(#71 moved to Done — chain entries now run in their own process group
with a hard kill on timeout; per-entry-timeout + redirect gotchas
documented in Phase 6, 2026-07-17)_

_(#72 moved to Done — phase 6 added to the gate content check, 2026-07-17)_

_(#73, #74, #75, #76 moved to Done — batched docs commit, 2026-07-17)_

_(#77 doc half moved to Done — consolidated-row convention + per-id token
rule documented in the coverage-check section and mirrored in the Phase 7
template example, 2026-07-17; tool residue split off as #89)_

_(#78 moved to Done — harness-fallbacks block added to Sub-agent dispatch
plus three "When something fails" bullets, 2026-07-17)_

_(#79 residue moved to Done — every scratch-* subcommand now accepts
--slug, 2026-07-17)_

_(#80 moved to Done — batched docs commit, 2026-07-17)_

_(#90 moved to Done — resolve-log-verbatim citation rule added to the
dispatch rules list and the dispatch prompt template, 2026-07-17)_

_(#95 moved to Done — vault-relative paths now resolve through one shared
resolver used by both commands, 2026-08-10)_

_(#98 moved to Done — --summary-file/--answer-file give the shell no chance
to eat logged prose, 2026-08-10)_

_(#99 moved to Done — any (T1)-tagged evidence heading now satisfies the
required section, 2026-08-10)_

_(#101 moved to Done — lexicographic/glossary run shape documented in
Phase 7 (shared lookup tool, primary-text-first, batch-parallel gather,
summary table + word-by-word findings), 2026-08-15)_

_(#102 moved to Done — parallel gather dispatch sanctioned with the
ascending-gate, batched-spot-check, one-agent-per-phase rules, 2026-08-15)_

_(#103 moved to Done — the sentinel names the failing entry and reason,
preflight probes the chain for seconds before the long wait, and the stale
"expect self-review" doc line is gone, 2026-08-15)_

- **#156 sweep-canon blind spots (residue of #116, from the 2026-10-18 reviews).** Not fixed because each needs a design choice, none caused a wrong answer in a check: (a) noise words are hard to find in `forms` for a common term (*ogha* has 459 distinct forms, 30 shown) — group forms by the letters before the match; (b) the stem probe ignores `--exclude`, so a hint can be satisfied by noise (*ogh* 2,524 rows against 938 real); (c) `rows` are database rows, not paragraphs, and nothing yet gives a paragraph count; (d) `variant_only_rows` also counts cross-references inside `<note>`, not only manuscript variants; (e) `tables[].paranums` carries no row id, and in restarting-paranum books three entries cannot be told apart; (f) a hit in a heading row takes the previous sutta's last paranum; (g) `vin04t_nrf` (Dvemātikā, a root Vinaya text), `vin05t_nrf` and `abh07t_nrf`/`abh09t_nrf` fall in the ṭīkā stratum by their file name, although the text is not a ṭīkā; (h) the vowel probe folds ā→a, so a root like *siṅga* picks up *siṃgāla*. Also still open: `canon_paragraphs.clean_text` deletes block tags without a space, the same fusion fixed here in the sweep. **Revived 2026-11-11 by two wrong-answer reports:** (i) `sweep-canon "puññabhāgiya"` reported 3 mula-ebt rows and left out MN 117, where a direct SQL count found 5 (the run's own suggestion says 8 — the two figures are not reconciled); cause unknown (20261109-023517); (j, fixed 2026-11-18, see Done) `--exclude` is one flag that takes a space-separated list (`nargs="*"`), so repeating the flag keeps only the last prefix and a "clean" count still held noise, visible only in the `excluded[]` field (20261110-025010); (k, rule added 2026-11-18, see Done) a stem sweep finds words, not suttas: a first draft said "none of them is a discourse on muditā" and missed four suttas whose tables the sweep had already returned, and the other run first wrote "exactly four early texts" from the sweep summary (both caught by reviewers or a direct count). Fix for (k): Hard Rule 13 gains "confirm any 'exactly N' or 'only in' claim with one direct SQL term count on the mūla tables, and run `sutta-numbers` on any sutta named for the term". (seen in 2 new runs: 20261109-023517, 20261110-025010; original evidence: reviews 2026-10-17 and 2026-10-18; underlying runs as #116)


- **#168 `get-paragraph` rejects a range paranum (2 runs: 20261123-140932, 20261123-234403).** `get-paragraph s0405t_tik 61-65` fails with "invalid int value" while `resolve-citation` accepts the same range. Cause read in the parser: `paranum` is declared `type=int`. Workaround named by the runs: `--row-id`. Fix: accept `N-M`, return each paragraph of the range in order, and keep a single number unchanged; add a test with a real range. (seen in 2 runs)

- **#169 `lookup-book` fails on the ṭīkā and `_nrf` tables (2 runs: 20261123-140932, 20261123-234403).** One run reports nothing returned for `abh0Nt_nrf` and `s0104t_nrf`; the other reports a traceback in the `lookup-book` handler for `abh01t_tik`, `abh04t_nrf` and `s0404t_tik`. `lookup_book` hands the code to the CST translator and returns `[]` when it has no row, so "nothing returned" is a gap in that table, and the traceback was not reproduced here (not run: the translator lives in the dpd-db checkout). Same two runs: the letter after the digits (m, a, t) gives the layer for `_nrf` tables too, and a first stratum filter filed ṭīkā as mūla. Fix: reproduce the traceback with a throwaway call, map the `_nrf` and `_tik` tables, and state the m/a/t rule in the book-code map. (seen in 2 runs)

- **#170 Inline gathering on pi costs about eighty times a normal run, and the dispatch template names only the Claude tool (2 runs: 20261207-092849, 20261202-002548; parked 20260908-084542 and 20260925-045957 are related).** The SKILL.md pi-harness note makes inline gathering the default and never says the context grows with every search; the 2026-12-07 run also patched 21 validator hits after drafting. The 2026-12-02 run found the working pi dispatch: `pi -p --no-session --provider deepseek --model deepseek-flash --thinking off --tools read,bash,grep,find,ls` with the brief in a file, eight agents in parallel, no misfiled entry. Fix: add that invocation to the pi fallback section, state the cost trade-off and a size ceiling, and put the validator limits (45-word sentences) in the drafting step. (seen in 2 runs)



- **#173 `check-quotes` reports false `not-found` for three known causes (revived from Parked; 3 runs: 20261118-141737, 20261123-140932, 20261125-100915; parked 20261111-030152).** (a) A translation line is read as Pāḷi and tested against the text: Kv §286, 0 of 18 (20261123-140932, parked 20261111-030152, and the `_is_pali` note in Parked from 2026-11-18); (b) a paragraph number that repeats in a book (Paṭisambhidāmagga §35 occurs four times) is tested against the wrong occurrence (20261118-141737; the blind spot is already listed under #154); (c) commentary bullets with `<hi rend="bold">` markup in the middle of a word are reported `not-found` (20261125-100915; unverified: `canon_paragraphs.py` strips every tag with one pattern, so the claim needs a live reproduction). Each wastes a repair round and trains agents to ignore the check. Fix: (a) skip lines with no Pāḷi letters in the pairing step; (b) test every occurrence and pass on any match; (c) reproduce first. Tests must name the real Kv and Paṭis paragraphs. (seen in 3 runs + 1 parked)

### Low severity

_(#38 moved to Done — WisdomLib skip clause added 2026-06-20)_
_(#51 moved to Done — thematic gate-vs-work clarification added 2026-06-20)_
_(#52 moved to Done — comparative-religion T1 section documented 2026-06-20)_
_(resolve-citation shell-loop pitfall moved to Done 2026-06-20)_
_(#68 moved to Done — search_vault now strips update banners from CLI
output, parses the JSON underneath, and its error names the real cause,
2026-08-15)_

_(#81 moved to Done — --quiet added to get-ebc-overview, 2026-07-17)_

_(#82 moved to Done — aṭṭhakathā-name table added to the book-code map, 2026-07-17)_

_(#83 moved to Done — N/A gate recipe + thematic explicit-gate caveat documented, 2026-07-17)_

_(#84 moved to Done — document_id instability warning at Rule F4, 2026-07-17)_

_(#85 moved to Done — obsidian create gotchas documented in Phase 7, 2026-07-17)_

_(#86 dropped 2026-08-09 — see Done; single sighting, never recurred across
the 21 runs since, and the workaround is one `rm`)_

_(#87 moved to Done — the timeout diagnostic now lands on stdout as JSON,
not stderr only, 2026-08-10)_

_(#88 moved to Done — search-craft one-liners folded into Phase 2 and Hard Rule 9, 2026-07-17)_

_(#91 moved to Done — --quiet accepted on resolve-citation, lookup-book,
verify-citation, and fetch-transcript, 2026-07-17)_

_(#104 moved to Done — --quiet accepted, folded into the #95 commit,
2026-08-10)_

_(#105 moved to Done — thematic gate map: exactly 2.5/3b auto-skip, every
other gather gate explicit, explicit calls on auto-skipped gates demand
evidence, 2026-08-15)_

_(#107 moved to Done — comparative Indo-Aryan dictionary access recorded
in Phase 4a: DSAL 404 + Wiktionary proxy, csl-orig SLP1 transliteration,
2026-08-15)_

- **#174 `search-canon` shows a paranum for a hit in an unnumbered block, and `get-paragraph` for that number does not hold the passage (revived from Parked; 3 runs: 20261119-055347, 20261125-081516, parked 20261107-120000).** `abh01a_att` 498 (niyāma passage in rows 1479-1555) and `s0201a_att` 146 (the Ps MN 12 six-sense gloss, rows 1399-1404) are two real cases: the number printed is the nearest numbered row above. The tool fails safe (the passage is missing, not wrong), and `--row-id` returns it. Fix: put the row id on every `search-canon` hit that sits in an unnumbered block and say so in the helper-table row; accept a `db: <table>, unnumbered block rows A-B` footnote in `check-quotes` (suggested by 20261119-055347). (seen in 3 runs)

- **#175 The vault-index check reports findings no run can fix, and misses a committed conflict marker (4 runs: 20261118-212800, 20261122-160755, 20261124-121917, 20261130-115949).** Findings that predate the run (two broken links to local-only dpd-feedback notes, an uncatalogued dpd-feedback note) are reported in every run; 20261124-121917 found `catalog-by-topics.md` committed with git conflict markers around a count line while the check printed PASS. Verified: `scripts/check_vault_indexes.py` has no conflict-marker test. This matches the vault-edit warning in CLAUDE.md. Fix: flag lines that start with `<<<<<<<`, `=======` or `>>>>>>>` in either index; say in Phase 7 which classes of finding belong to the run and which are standing. (seen in 4 runs)

- **#176 Per-run scratch state is lost or ignored in fresh shells (2 runs: 20261125-125618, 20261202-002548).** `scratch-log` and `scratch-which` failed with "no scratch path" twice, two `read-library` calls went unlogged and blocked gate 7 (see #167), and one unpinned `sweep-canon` call landed under Phase 7 through the run-pointer marker. Fix: SKILL.md Phase 7 and the dispatch template say to pass `--slug` or pin `VICAYA_SCRATCH` on every call that must reach the dossier, including the orchestrator's calls after Phase 1; consider an error (not a silent run-pointer entry) when a call logs under the run-pointer while a pinned run exists. (seen in 2 runs)

- **#177 Library gathering misses sources that coverage and an author search find later (5 runs: 20261118-090556, 20261123-234403, 20261124-003447, 20261124-143151, 20261124-233311).** Library agents hit their 10-document cap before ranking by relevance (20261123-234403), searched the full title against truncated titles and reported "not in library" for a book found at once by author plus one content word (20261124-233311, Vetter 1988), and the two best sources of one run arrived only from `scratch-check-coverage` after the draft (20261124-003447; the same help in 20261118-090556). A Calibre author field named the wrong author in 20261118-090556 (a Piya Tan essay credited to Anālayo). 20261124-143151 reports `cite_as` values that are truncated file names, but it postdates the cite-by-title commit (e987097), so check that claim live before acting. Fix: in the Phase 3 dispatch, require an author-surname plus one content-word query before logging a book absent, rank candidates by snippet before the cap, confirm the author from the document header, and run `scratch-check-coverage --note` before drafting on a doctrinal-but-narrative question. (seen in 5 runs)

- **#115 Thematic non-doctrinal notes: T1-section handling is allowed but
  undocumented.** A pure archaeology/epigraphy run renamed `## Canon
  Evidence (T1)` to `## Inscriptional Evidence (T1)` / `## Manuscript
  Evidence (T1)` and the validator accepted (post-#99, confirmed live) —
  but the agent had to discover the allowance; a directory run then had to
  read `tools/note_checks.py` to confirm that *omitting* the T1 section
  yields only a soft warning and is the correct choice when there is no
  canon content. Fix: one paragraph extending the comparative-religion
  clause to thematic material-culture/directory questions (artefact-
  appropriate headings; omission = soft warning = correct), plus the
  one-line statement in Phase 7. A secular run also read "fix every
  validator warning" as requiring a T1 section it could not honestly fill.
  (seen in 3 runs: 20260813-081200, 20260814-052550, 20260904-200000)

- **#140 Validator rules for T1 sections surprise agents (revived 2026-12-09; 3 runs).** H3 subsections under a `(T1)` H2 count against its quote ratio; a heading with a suffix after `(T1)` does not match; and splitting the section into several made `validate_note` report the section missing and then the evidence under-quoted, costing two rebuilds (20261203-104450). Fix: state in the Phase 7 template that a fixed-format note keeps one `## Canon Evidence (T1)` with `###` subsections. (seen in 3 runs: 20260925-112009, 20261010-171500, 20261203-104450)

- **#119 Run retrospectives don't record the vicaya repo commit they ran
  against.** The 2026-08-10 triage found 9 of 21 runs came from a machine
  whose checkout version can't be confirmed, forcing staleness to be
  reconstructed from commit authorship — which is why #96's evidence needed
  an authorship caveat and #108 needed a verify-first flag. Fix: add a
  `vicaya_commit:` field to the reflection template's frontmatter
  (`git rev-parse --short HEAD` at Phase 0) so every run's code vintage is
  self-declared. (evidence: triage 2026-08-10 note 14, confirmed again
  2026-08-14 while annotating #96)

### Parked — minor, revive only if it resurfaces

Two populations live here (user rule, 2026-08-14): single-sighting issues —
one run reported it, so it is not an issue yet; park it and revive only when
a *second, independent* run reports the same thing (ranked on this machine's
runs per the same day's machine directive) — and older dormant items with
real historical evidence. Never ranked in Phase 6; pull back into the ranked
list at original severity on a fresh report.

**Single-sighting (parked 2026-08-14):**
- [Low] A read of any one book clears a whole rejection row that names several books joined by commas (issue 167 follow-up). Kept on purpose; revive only if a note is found where an unread book hid behind a read one (20261203-002034).
- [Medium] A gather agent hit a limit with partial work and no findings file; tell a gather agent to write its findings file before any long sweep so a limit leaves something to gate (20261203-002034, residue of issue 171).
- [Medium] `apply-edits` splices into the middle of a footnote definition when `oldText` is only a prefix of the line, leaving a duplicate definition and a stray suffix (20261210-145550). Substring semantics, not line semantics. Revive on a second sighting. Possible fix: warn when the replacement adds a newline the old text lacked.
- [Low] `read-library --around` centres on the first match, which can be in front matter (Anālayo, Ledi); the run fell back to `--offset` or the open-access PDF (20261215-033001).
- [Low] The skill says to cite the Ariyadhamma biography, but the library index holds only a short bio; the real autobiography is online as a Na Uyana PDF (20261215-033001). Content-specific.
- [Low] Echo the gate 7 "rejected unread" reminder at Phase 5 exit, so books are read before the rejection row is written (20261210-145550). Related to #167.
- [Low] `scratch-check-coverage` leaves one document unaccounted when its indexed title is generic ("Chapter 1 (G) Rupavacara") even though the exact title appears in the rejection row (20261210-145550).

- **Agent reached for raw search engines instead of the skill's own channels.**
  On a non-sutta question (a Thai chant identification, `/vicaya-quick`,
  2026-10-30) the agent scraped DuckDuckGo and Bing SERPs before opening a
  dossier, and the user corrected it: "use the vicaya skill". The prescribed
  route exists — Phase 4a web search, `skill/vicaya/SKILL.md` line ~1144 pins the
  pi-host fallback (`curl` for server-rendered pages, `fetch-wisdomlib`, no
  WebSearch) — but line 1144 sits in the *pi-host limits* block, far from the
  gather phases, so it is easy to miss when the question is not sutta-anchored.
  Revive if a second run does the same; the fix direction is placement (state
  the channel order at the top of Phase 4a and in `vicaya-quick` Step 2), not
  another paragraph in the limits block.

- **#106 Gather dispatch prompts should name the hypothesis to test, not only
  the search terms.** A Phase 2 agent given the explicit proposition to check
  ("whether paṭigha ceasing at the anāgāmī stage implies domanassa ends before
  arahantship") searched the fetter/citta classification rather than thematic
  stems, and produced the run's cleanest structural argument. Fix: add to the
  dispatch-prompt guidance. (seen in 1 run: 20260730-060651)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

- **#108 Several Khuddaka texts have empty `english_translation` in the canon
  DB.** SNP7 Vasalasuttaṃ para 136 carried Pāḷi with no English; the run
  reports the same shape for other SNP and Thag rows. Not a skill bug — a data
  completeness question worth an audit (which books/how many rows) before
  deciding whether it needs filling or just documenting.
  *(Verify-first: the reporting run is SBS-resident with an unconfirmable
  checkout — audit the canon DB on this machine before treating it as a
  live data gap.)* (seen in 1 run: 20260726-logical-fallacies)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

- **#110 Undocumented what `subagent_type: "fork"` actually does in this
  harness.** A run planning a 5-way parallel fan-out found Agent calls
  resolving synchronously ("you are now the fork") rather than backgrounding,
  and fell back to serial in-session batch processing at high context cost.
  Fix: state the observed behavior in the Sub-agent dispatch section so a
  large task doesn't have to discover it mid-run.
  (seen in 1 run: 20260801-150452)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

- **#117 Teacher-identity runs need setup guardrails.** A teacher with a
  short, commonly-shared name ("Ajahn Poh") let the Phase 4a agent conflate
  two different monks (the Malaysian Chinese Kittisobhano/Huat Poh and an
  "Ajahn Poh" at Dipabhāvan/Suan Mokkh) — caught only by the orchestrator.
  Same run: for teachers with minimal English-language presence (two
  auto-captioned YouTube transcripts as primary source), the run shape
  (YouTube-heavy, T4-only) should be flagged at Phase 0 so expectations are
  set before dispatch. Fix: dispatch guidance for teacher questions —
  require the full formal name in retrieved content before treating an
  identity as established, and a Phase 0 note to flag YouTube-heavy shapes
  early. *(Sighting run is SBS-resident/outdated — verify the gap still
  bites on this machine before spending a session.)*
  (seen in 1 run: 20260813-155241)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

- **#120 Library availability is discovered mid-run, not at Phase 0.** A
  run lost the whole modern-scholarship gather (Anālayo, Bhikkhu Bodhi,
  Nyanaponika, Gethin, Ledi Sayadaw — all unreachable) because the offline
  library volume was only noticed at Phase 3; the blocker then had to be
  carried as a `blocker`-severity gap in the note. Since #92 the probe is
  cheap and honest (tri-state `source_available`). Fix: run
  `library-folders-check` at Phase 0, before gather dispatch, so an offline
  volume is a known condition the run plans around, not a mid-run surprise.
  *(Sighting run is SBS-resident/outdated — the offline-volume friction it
  reports is environment, though, and #92's tri-state probe is current
  here; the preflight idea stands on its own merits.)*
  (seen in 1 run: 20260809-230226)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

- **#122 Enrichment triage re-reads the old note by hand every time.** A
  run noted that identifying what an existing note already covers required
  manual re-reading; a helper that diffs a proposed topic against existing
  notes' frontmatter (`canon_refs`, tags) and highlights the uncovered
  residue would speed enrichment triage. Related Working-well discipline:
  the existing note's Critical Gaps table *is* the research plan — this
  would automate its discovery, not replace it.
  (seen in 1 run: 20260810-042343)
  *(parked 2026-08-14 under the single-sighting rule — revive on a second report)*

**Single-sighting (parked 2026-10-17, triage of 98 runs 20260815→20261016 — one line each, revive on a second report):**

- Append-a-section enrichment runs have no placement/footnote guidance (20260816-164754).
- Practice section for a multi-topic theory programme should be one built theme (20260817-034516).
- No `scratch-rename-slug` when the question is replaced mid-run (20260818-170240).
- GRETIL reformat counted as an independent witness — check the corpus provenance file (20260818-170240).
- sacred-texts.com 403s; local library holds the Ganguli Mahābhārata as text (20260818-170240).
- User-requested evidence heading form not covered by the template (20260818-191105).
- Quoted multi-word phrases to search-youtube 0-hit while keywords work (20260831-172511).
- Quality-form vs factor-form of a term stratify differently (dhutaguṇa / dhutaṅga) (20260831-185500).
- `scratch-log --summary-file` run twice duplicates a block (20260902-174106).
- SQLite rejects ORDER BY inside a UNION ALL subquery in canon-SQL recipes (20260903-bhikkhu-upahana-vinaya).
- `find` without `-iname`; `env` eval fails outside the repo root (20260904-161444).
- Chat-mode drift: agent answered instead of running the loaded workflow (20260904-200000).
- PubMed E-utilities needs retry-with-backoff (20260904-200000).
- get-agama / sc-parallels for mn36 returned DN3 material — compare fetched title to the requested code (20260904-213000).
- cross-check should auto-log its output path at write time (20260904-223000).
- EBC frontmatter titles can contradict the text (MĀ 101/102) (20260904-233056).
- Vault writes >10 KB should go through a subprocess `obsidian create` (20260904-233205).
- WisdomLib HTML stripping recipe for pi (20260904-233205).
- Peyyāla compression: refrains live only in a cross-referenced sutta (MN22 → MN54) (20260905-010740).
- Read 2–3 surrounding paragraphs before naming a verse's speaker (20260905-010740).
- Old note's textual claim ("BJT has no pe") contradicted the machine texts (20260905-014337).
- A promoted vicaya-quick run cannot backfill Phase 1 evidence into Phases 2–4c (20260905-sangha-light-item-borrow).
- Multi-session run: gate state had to be reconstructed (20260905-sangha-light-item-borrow).
- Parallel dispatch spent half the user's rate-limit quota; each agent re-reads the ~40k-token SKILL.md (20260908-084542).
- Integration delegated to a fork leaves no reviewer to message back (20260911-105106).
- search-canon returned empty for Vinaya queries in Phase 6 that worked in Phase 2 (20260911-162500).
- Term-meaning runs should state the DPD headword count from a query (20260911-163831).
- Channel promotions should record the name exactly as search-youtube returns it (20260911-163831).
- Parivāra/multi-section structural claims need a direct-SQL check (20260911-khandhaka-anadara-anapatti).
- A lighter Phase 3–4c path for narrow named-source enrichment runs (20260912-043103).
- Three Phase 6 review passes are unconditional; make the verification pass conditional (20260912-150000).
- Agent claimed completion of steps whose files were stale; raised a false misfiling alarm (20260912-160000).
- Agent interrupted the user with questions the sources could settle (20260912-160000).
- search-sanskrit `--folder` scoping under-returns and GRETIL index files dominate output (20260912-151050).
- Pre-2026 notes need `tool:` and `## Bibliography` backfilled on enrichment (20260913-154500).
- Machine English of *_att tables is unreliable — quote the Pāḷi (20260913-181500).
- T2 convention (Paṭis/Niddesa/Netti are T2) missing from the reviewer prompt (20260919-041931).
- Phase 5 draft filename diverged from the scratch stem (20260915-105500).
- DN book-code table wrong for this DB build: DN33/DN34 are in s0103m_mul; LIKE is case-sensitive on non-ASCII (20260915-105500).
- Second-reviewer verification pass as a checklist of finding ids (20260915-105500).
- Bare `--slug` created a new dossier instead of attaching to the dated one (20260924-100023).
- Thematic 3b auto-skip message reads as "not applicable" on cross-canon questions (20260924-190415).
- pi dispatch pin should be `VICAYA_SCRATCH=<absolute path>` + `VICAYA_PHASE` (20260925-045957).
- `search-chinese --text` ids are not Taishō numbers; wrong id returns an unrelated text (20260927-033629).
- "An earlier version of this note claimed X" sentences in Findings break Hard Rule 2 (20260927-100000).
- Dispatch prompts omitted step 1 (`scratch-resume`), so calls did not auto-log (20260927-111500).
- search-84000 body search misses TEI `<term>` glossary entries (20260927-111500).
- Note dated from the UTC clock, not local time (20260928-004814).
- Library PDFs that the index says are ok extract empty with pdftotext (20261002-123216).
- Vault path not in the shell env at the Phase 7 write (20261004-190500).
- vicaya-quick's scratch-init omits Target/Falsifier lines (20261008-133440).
- Enrichment rewrites should re-run set-note / citation-shape / validate (20261009-032200).
- DPD inflection tables: grey cells come from corpus membership at render time (20261010-171500).
- WebFetch returns summaries — fetch with curl for anything to be quoted (20261011-024434).
- Lexicographic runs: DPD/PED case frames right after the frequency scan (20261012-120548).
- Caller-named comparison artifacts (before/after) should be built and shown first, inside the note (20261013-103225).
- validate_note.py passes `canon_refs` entries that YAML parses as mappings (20261016-112900).
- Phase 7 should say the vault git repo is the Vicaya/ subfolder (20261016-112900).

**Single-sighting (parked 2026-10-17, second pass):**

- A count that reaches the note must name its basis — rows, occurrences, or paragraphs ("exactly ten times" was ten rows, eighteen occurrences) (20261017-054516).
- A journal article blocked at a third-party host (academia.edu 403) was open access at the publisher's own site — try the publisher before recording it as unobtainable (20261017-054516).
- `scratch-check-coverage` has no token to accept a reviewed, consolidated tail row, so it keeps reporting the tail as unaccounted. By design since Done #77 (a reviewed nonzero residual is an acceptable advisory outcome), and the run predates the #89 ranking; the ask is an `ack` / `Calibre #set:` marker (20261017-054516).
- The vault-index check and the coverage check report findings that belong to a different run's note; say in Phase 7 that those are not this run's to fix, or scope the checks to the run (20261017-054516). Re-reported 2026-10-22, where `check_vault_indexes.py` listed a pre-existing uncatalogued note and a stale count that the run then fixed by hand (20261022-033438).

**Single-sighting (parked 2026-10-28, triage of 6 runs 20261018→20261028 — one line each, revive on a second report):**

- Phase 0 can anchor on a misremembered locus: run one quoted-phrase library search before `scratch-init` when the question paraphrases a named scholarly claim (Dhp 278–279 was really 195/196) (20261018-161500).
- A Phase 0 Target named from memory should be `resolve-citation`-checked before it is written (the "seven ordinations" passage is seven rebirths) (20261019-093720).
- Vinaya citations should name the khanda as well as §N; §184/§185 blend between Khandhakas (20261019-093720).
- `verify-citation "Vinaya 01 §459"` returns `rejected` for a correct ref while `resolve-citation vin01m_mul 459` resolves it — verified live 2026-10-28; document the resolve-citation route for Vinaya paragraphs (20261022-033438).
- `subagent` single-mode dispatch failed twice with "Invalid parameters. Provide exactly one mode."; the one-task tasks-array form worked (20261019-113000).
- DPD `construction` labels sandhi forms (`saddamakattha`, `kalamakasi`) as unaugmented — read the top forms before quoting an automatic augment figure (20261020-101500).
- The skill's sync steps assume `git push`; a standing global rule forbids git without an explicit request. State the precedence where sync is described (20261020-101500).
- `scratch-check-coverage` cannot accept an id range (`#29903-#29906`) (20261020-101500).
- A helper that strips variant readings before any count over the canon tables (overlaps #156(d)) (20261020-101500).
- `structure-census BOOK`: per-paranum prose/verse row and character counts plus vagga/uddāna boundaries — any genre or layering question needs it and the forward-fill SQL is easy to get wrong (20261028-022154).
- `paranum` is empty on `gatha` rows and a lexicographic `MAX()` forward-fill fails on multi-digit numbers; use a correlated subquery (20261028-022154).
- Snapshot the draft as `<slug>.phase5-draft-v1.md` before applying review corrections so a verification pass can diff revisions (#76 covers the pre-Phase-6 draft, not the pre-edit copy) (20261022-033438).
- After integrating a review correction, re-read the whole source paragraph that generated it — the verification pass found seven errors introduced by the first round (20261022-033438).
- State what a list is for before citing it as the answer (the four supports are the minimal supports plus extra gains, not what a bhikkhu may accept) (20261022-033438).
- Devil's Advocate should require the thesis restated in the collection's own unit terms — the user's "verses vs stories" framing imported a false dichotomy (20261028-022154).
- `sc-parallels` on a range uid (`pdhp358-375`) needs the range's own text read to locate which mapped paragraph is missing — the absent mapping row is the finding (20261018-161500).
- Verify whether `scratch-check-coverage --note` really runs before the Devil's Advocate answers, or only before Phase 6 (SKILL.md:1886) (20261028-022154).

**Single-sighting (parked 2026-11-04, triage of 5 runs 20261028→20261103 — one line each, revive on a second report):**

- check-quotes silently skips a template bullet whose bold label carries its CST table code outside the bold span, counting it in `bullet_skipped` rather than testing it (verified in `_BULLET_LABEL_RE`; #157 does not cover it) (20261028-114136).
- pi has no `--agent` flag; the Phase 6 reviewer is reached through the `subagent` tool or the `pi -p --tools …` fallback, and SKILL.md never says the flag does not exist (20261028-114136).
- A reviewer's *count* claim (precepts, occurrences) is a lead, not a finding — re-derive it with `get-paragraph` or `sweep-canon` before accepting or rejecting (20261028-114136).
- Pull the paragraph before treating a compound's surface as an idiom (`attānaṃ upasaṃharitvā` is manifesting a body, not comparing with oneself) (20261028-114136).
- Each Phase 7 self-audit answer should name the single artefact it is about; one run attributed a fact-check to the reviewer that the reviewer never made (20261030-050713).
- Phase 6 placement: on pi the practical route is inline source-armed checks, and the doc buries that under three harness paragraphs (20261030-050713).
- A `check-attestation` helper taking a romanised token list and reporting per-token DPD `lookup` attestation, so a pseudo-Pāḷi count is reproducible (20261030-050713).
- check-quotes false-flags a quote that joins two utterances across a dropped quotative *ti* (verified live 2026-11-04, MN44 §462 at 11/34; also listed under #154) (20261101-095657).
- The canon db holds the grammar texts (`e0801n_nrf`…`e0813n_nrf`) and the book-code map does not mention them; Saddanīti's Suttamālā is in the TPR db (`books.id annya_sadda_09`), not the canon db (20261102-021026).
- `cross-check` passes its prompt on argv, so a 179 KB draft fails with "Argument list too long"; strip appendices from the review copy (ceiling ≈128 KB) (20261102-021026).
- `dpd_headwords.compound_type` (47,428 classified rows) and `compound_construction`, with the `> bahubbīhi` layering convention, are undocumented and are the fastest route for a compound question (20261102-021026).
- Read the whole commentary paragraph before inferring a term's scope from one sentence of it (a ṭīkā's three factors defined the pācittiya, not permission) (20261103-024959).
- Quote the rule sentence, not the origin story, when describing a Vinaya rule (the Cullavagga rule barring monks from the nuns' quarters is absolute; the story is not) (20261103-024959).

**Single-sighting (parked 2026-11-11, triage of 11 runs 20261105→20261111 — one line each, would-be severity in brackets, revive on a second report):**

- [Medium] A resumed slug inherits gates for phases an earlier session gated but never worked; `scratch-verify` checks presence only. Flag a gate whose timestamp precedes the first logged entry of its phase (20261110-055349; #60 warns on reuse but does not check this).
- [Low] `search-canon "Muditaṃ rāhula"` returned 0 hits for a phrase that `get-paragraph` shows at MN62 §120; a comma in the phrase is the suspect, unverified (20261110-025010).
- [Low] `get-paragraph` on a long sutta fills the context with the whole text; a `--window TERM` or `--max-chars` option (20261110-025010).
- [Low] `search-library-folders` returned nothing, with no error, for a query holding an apostrophe ("Mind's Abyss"); a quote-stripping fallback (`_safe_fts_query`) exists, so the real mechanism is unverified (20261110-055349).
- [Low] `--quiet` searches can return an error envelope (`ok: false`, `timed_out: true`) instead of a list; "Helper return shapes" does not say so (20261109-023517).
- [Low] A reviewer that reads a `search-canon` snippet (1,753 characters) instead of `get-paragraph` (5,926) can raise a false finding; the reviewer prompt should require `get-paragraph` for every quotation under review (20261105-041821).
- [Low] Phase 7 exit sequence does not say that any edit after the vault write means regenerate the PDF and re-run `scratch-set-note` (20261105-234812).
- [Low] The note template is silent on an empty T4 section (omit it, do not pad) and has no "what is not in the suttas" section for survey questions (20261105-234812, 20261109-110446).
- [Low] State the counting basis (stem or citation form; four Nikāyas or whole stratum) in the same sentence as a frequency, and re-derive a reviewer's corrected figures from the same sweep (20261109-110446).
- [Low] CST keeps the `…pe…` abbreviation in brahmavihāra formulas; attributing an abbreviated clause to one member of the set is an inference to declare, not a quote (20261109-110446).
- [Low] The self-audit's cross-check question should ask whether the reviewer's *own* corrections were verified (20261109-110446).
- [Low] Footnote markers written `^[^id]` stop the long-sentence splitter at every footnote (the caret is not in the `lstrip` set in `tools/note_checks.py`); write `[^id]`; unverified (20261108-004316).
- [Low] On a thematic parallel wave, the 2.5/3b auto-skip writes those gates when 4b gates first, while their agents are still working (20261106-125243).
- [Low] Resume stopped gather agents by `SendMessage` plus a `scratch-digest` of their own phase instead of re-running the searches (20261106-125243).
- [Low] The SKILL's `vault=Obsidian` example fails on a vault with another name; derive it from the `VICAYA_VAULT_PATH` folder name (20261106-125243).
- [Low] A user-named entry (a Ñāṇavīra "sati" note) may not exist; say so in the note instead of inventing one (20261109-060117).
- [Low] State the SuttaCentral-versus-DPD numbering convention once where the first divergence appears, and have the reviewer prompt ask whether it was explained (20261111-030152).

**Single-sighting (parked 2026-11-18, triage of 3 runs 20261112→20261115 — one line each, would-be severity first):**

- [Medium] A secondary source's claim about a third scholar ("Norman reports Helmer Smith") must be checked in the third scholar's own text when that text is in the library; two errors came from trusting the middleman. Related to the open named-scholar half of Done #97 (20261112-152000).
- [Low] The library extraction status has no `no_text_layer` flag, so image-only scans (von Hinüber 15295, four Norman Collected Papers volumes) are rediscovered one run at a time (20261112-152000).
- [Low] Rule F4 could name `scratch-check-coverage`'s `folder_number_cited` list as the detector for a folder number mistaken for a document id (20261112-152000).
- [Low] `resolve-citation` on a restarting-paranum aṭṭhakathā table prints only "near:"; list the section name of every occurrence (the AN commentary's §95 exists three times) (20261115-021400).
- [Low] `scratch-check-coverage` counts hits from verification-only searches (an id lookup for the rejection table) as unaccounted evidence, so closing the list regrows it; the run tagged it local (20261115-021400).

- [Medium] When `sc-parallels` and `get-ebc-overview` return nothing for a sutta in a questioner-named saṃyutta (SN 38 Jambukhādaka, SN 39, Vacchagotta), run `search-chinese` for the questioner's Chinese name before logging "no parallel": SA 490 is a composite of about 40 mini-suttas that `parallels.json` does not map one to one, and the source-armed reviewer found it after Phases 2 and 2.5 had both said none (20261118-051705).
- [Low] Phase 2.5 should check a Taishō label against page ranges (T 99 = pp. 1–373, T 100 = pp. 374–492, T 125 = pp. 549–830) so SĀ and SĀ² cannot be swapped; an agent mislabelled them from the `sc-parallels` uid (20261117-233128).
- [Low] In a run that checks a claim from an existing note, run `resolve-citation` on that note's footnote first; one footnote cited a paragraph that did not exist (20261117-233128).
- [Low] Document the raw CBETA fallback by volume path (`T/T27/T27n1545.xml`); it worked for T 1545 and T 1558 (20261117-233128).
- [Low] The English for two restarting-paranum paragraphs (Netti §11, Cūḷaniddesa §2) belonged to a different section than the Pāḷi. The code returns each occurrence's own rows, so check the stored English column before any tool change; a warning when the two halves disagree is the run's idea (20261118-051705).

**Parked 2026-11-18 (Low, last sighting 16 October or earlier, about 27 runs without a repeat):**

- **#137 Vault index edits clip rows or miss their anchor.** An insert into summary-vicaya.md clipped the next table row; byte-exact anchors on `Pāḷi` vs `Pāli` failed; one run found a bullet appended to all 33 catalog sections. The 2026-09-08 index check (`4ffeb30`) catches damage after the fact. Fix: anchor on the section heading, never a body line, and grep that the new line appears exactly once. (seen in 3 runs: 20260908-084542, 20260912-150000, 20260919-041931) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#138 Enrichment date and footer rule is unclear.** Runs disagree on whether an in-place enrichment keeps the original note date, takes the run date, or keeps the filename but updates the frontmatter date, and the footer convention is unstated. Fix: one sentence in Phase 7. (seen in 3 runs: 20260911-162500, 20260911-163831, 20260912-053133) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#139 Term-meaning searches skip the ṭīkā and Abhidhamma tables.** The key statement often lives only in `*_tik` (uddhacca-kukkucca: s0401t_tik §14) or in `abh*_mul` (Paṭṭhāna §417 for bhavaṅga), but Phase 2 targets name `s*_mul` and aṭṭhakathā. Fix: the Phase 2 dispatch target line lists `*_tik`, `abh*_mul`, Niddesa and Visuddhimagga for term questions. (seen in 3 runs: 20260911-163831, 20260925-043036, 20260925-142300) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#141 Gather sub-agents stall at the 600-second watchdog.** In parallel waves, several agents stopped with "no progress for 600s"; one had logged real content and could be gated, others succeeded on retry with a prescriptive numbered search list. Fix: check the dossier before relaunching; give gather prompts a numbered search list. (seen in 2 runs: 20260904-213800, 20260904-221900) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#142 Dispatch briefs do not carry the user's shell rules.** Sub-agents ran `awk`/`sed` against the user's standing rules because the brief did not repeat them, and left helper scripts in `temp/`. Fix: a fixed shell-rules line in the dispatch template. (seen in 2 runs: 20261007-025707, 20261011-062929) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#143 Obsidian update banner blocks vault search until the update finishes.** Post-#68 the banner is parsed around, but while an update is in progress the CLI prints only the banner and a relaunch does not clear it; `rg` fallback worked. Fix: add "wait for the update, then restart" to the banner note. (seen in 2 runs: 20260905-sangha-light-item-borrow, 20260908-saccanurakkhana-speech-ethics) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#144 The full ceremony runs on questions the user considers simple.** The user redirected twice to "just answer"; another bounded question needed >1000 lines of skill. `1e76682` added a research budget; 20261008-133440 postdates it. Fix: a Phase 0 cost triage that offers vicaya-quick for bounded questions. (seen in 2 runs: 20260912-151050, 20261008-133440) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#145 check-citation-shape flags things that are not citations.** A PTS page reference inside a rejection-table row (DN 2.222) and a manuscript siglum with a percentage ("KP 5.5%") were read as depth errors. Fix: skip table rows marked as rejected, whitelist sigla near `%`, document the roman-PTS form. (seen in 2 runs: 20260902-133109, 20260905-014337) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#146 Phase 1 vault search misses existing notes on the same topic.** An overlapping note surfaced only via summary-vicaya.md because the query lacked its key word; two adjacent bhavaṅga notes were found only at the index update. Fix: Phase 1 also greps the summary-vicaya.md rows for the topic terms. (seen in 2 runs: 20260904-161608, 20260925-142300) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#148 The tier of a GRETIL Sanskrit text is unclear.** One run tiered non-Buddhist Sanskrit primary texts as T1 (should be T3); another found the skill's blanket "GRETIL is T3" wrong for Buddhist canonical Sanskrit (Mahāvastu → T1b). Fix: tier by the text's own canonicity, not by the website. (seen in 2 runs: 20260912-151050, 20260924-190415) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#149 No rule for "enrich the old note or write a new one".** One run found an un-migrated older note on the same topic and wrote a sibling; another followed a handoff's "enrichment" label when the user wanted a full rewrite. Fix: one paragraph — when to enrich in place, when to write a sibling, cross-link either way, confirm a handoff's run type with the user. (seen in 2 runs: 20260920-023254, 20260927-061700) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#150 sync_notes.py cannot carry a deletion or rename.** A remote-side delete blocked the local push of the catalog; a `git mv` fix for a wrong date could not be staged by the script. Separate single sighting: an SSH "Repository not found" with valid https auth (20261016-112900). Fix: stage deletions/renames under the Vicaya/ pathspec; print the remote URL and protocol on failure. (seen in 2 runs: 2026-09-22-rebirth-cosmology-modern-research-ebt, 20260928-004814) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*
- **#151 Commentaries get flattened into one voice.** A note presented the tradition's deflationary reading of nibbāna as settled, and another described a "commentarial consensus" that hid a real DN-a vs MN-a/AN-a divergence. Fix: treat each commentary as a separate witness; pull the other side of a known dispute before drafting. (seen in 2 runs: 20261001-134330, 20261016-112900) *(parked 2026-11-18: no run reported it since 16 October or earlier; revive at its old severity on a new sighting)*

- [Low] Models write `web_refs: "None"` (or another placeholder) when a note has no web sources, and the validator rejects it as `invalid-web-ref`; 5 of 14 model-written notes in the issue 163 test failed this way; the note template and Phase 7 do not say to leave the list empty or omit the key (found 2026-11-18, 1 test).

**Older dormant items:**

- **Validator line numbers are one line too low when the body starts after a blank line (found 2026-11-18, 1 sighting).** `_validate_body` derives its line offset from the frontmatter length, but `extract_frontmatter` also strips the blank line after the closing `---`. Checked on the real vault: 69 of 70 `undefined-footnote` reports pointed one line above the marker; every other body check that reports a line has the same offset. The message names the marker, so it stays findable. Fix when a second sighting appears: compute the offset from the position of the body in the original text.

- **#111 (was Medium) gather citations are verified only after the draft is written — parked 2026-11-18.** A sub-agent's citation (DN3 §256 for a phrase from DN5 §331) was used unverified until review; GRETIL verse numbers stamp the number at the line end. Three runs (20260813-155241, 20260912-151050, 20260925-112009), none since 25 September; `audit-note`, `check-quotes`, `resolve-citation` range checks and the Hard Rule 13 sweep landed after them. Revive at Medium on a new sighting; the fix is then a pre-draft pass over every gather citation with `verify-citation`.

- **#90 (was High, REGRESSION) sub-agent summaries restate their own tool output wrongly — parked 2026-11-18.** Done #90 made "copy citations verbatim from your resolve log" a dispatch rule (rule 5 of the dispatch list, and the CITATIONS line of the prompt template, both still present). Three runs between 20260924-190415 and 20261011-062929 broke it anyway, and the orchestrator spot-check caught all three. Nothing since: no report in the 27 or so runs after 11 October, across the 2026-11-04, 2026-11-11 and 2026-11-18 triages. Revive at High on the next sighting; the fix direction then is a mechanical check (a summary's human refs must appear in a `resolve-citation` block logged in the same phase), not more prose.

- **#10 residue: optional `vault-write` wrapper** — disk fallback and
  final-report declaration are already documented (see Done); build the
  wrapper only if macOS demand recurs. (was Medium; 8+ runs, all macOS)
- **#22 Obsidian vault path assumptions across machines** — ongoing
  (iCloud path vs ~/MyFiles), handled per-run each time it comes up.
- **#8 Scope lock for user-named seeds** (was Medium) — original proposal
  (20260527-092930): a Phase 5 checklist confirming every user-named seed
  source was processed or explicitly deferred. Never actually built, and no
  confirmed violation has recurred since the single 2026-05-27 sighting; its
  only other citation was logged `Scope: local`, which shouldn't have counted
  as backlog evidence at all. Revive only if a real violation is reported.
- **#19 Weak-model design — explicit control points** (was Medium) — a
  standing direction, not a single bug: #29, #31, #33, #6, and #45 were all
  closed under this umbrella and #45 (the last-named concrete instance) has
  been Done since 2026-06-20. No live instance remains. Revive if a new
  weak-model-design gap is reported; don't reopen on the strength of this
  stale text alone.

- [Low] A first draft put Cūḷaniddesa in T1 and Vibhaṅga in T2; the tier table in `tools/canon_sweep.py` decides it (20261118-141737). The same run built the cross-check prompt from the pre-fix draft, so the external reviewer re-flagged fixed items.
- [Low] A Bodhi translation file may hold only note markers; his notes sit in a sibling `*NTS.doc` in the same folder (20261118-161150). Same run: `scratch-self-audit --answer-file` with one answer per line recorded nothing, and the format is not shown; 20261118-140948 had the matching `scratch-log 1 --summary-file` error ("tool" is a required positional). Done #98 added both flags; the SKILL.md examples do not show the exact form.
- [Low] A phrase search over all ṭīkās (`--books "*"`) found the commentary link that a search of the sutta's own aṭṭhakathā missed (20261118-140948); a Phase 2 Haiku agent reached 7 of 13 seed passages inside its call cap.
- [Low] A question asking which texts express one member of a doctrinal list should write at Phase 1 what separates it from its siblings (20261118-161150).
- [Low] A `cooccur-canon TERM_A TERM_B` helper; a compound-internal term (dukkhanirodhasassataṃ) escapes prefix sweeps, so Hard Rule 13 needs a substring pass before "never" (20261123-140932).
- [Low] `scratch-check-coverage`: `unaccounted[].queries` is an integer count, not a list; a footnote that names a book by a descriptive phrase is reported `cited_not_gathered` (20261124-003447, 20261124-233311). `read-library --offset` is a match index, not a character offset (20261124-003447, 20261125-084909): both postdate the read-library rewrite and were not re-checked.
- [Low] A `read-chinese <text_id> <line_marker> --chars N` helper, and a note that the SuttaCentral parallels table must be content-checked in CBETA both ways (MĀ 55 for SN 12.23 missing; T 150A for AN 3.76 weak); reading the whole sūtra before marking a parallel "cleared" (20261125-064511).
- [Low] `obsidian create` with a 60 KB body is impractical; copy the note to disk (20261125-081714). The same run: "10. Pariṇatasikkhāpadaṃ" under Nissaggiyakaṇḍa is NP30.
- [Low] For a long library document, `pdftotext` on the source path is cheaper than paging the index (20261125-084909).
- [Low] Name the web-search fallback order up front (Wikipedia API, known site URLs, library) when DuckDuckGo, Ecosia, Mojeek and Bing are blocked (20261125-100915).
- [Low] `fetch-wikipedia --quiet` clips the text to about 240 characters so the full article never reached the dossier (20261125-125618). The command was added at 12:06 on 2026-11-25 and the run is 12:56 the same day; check the live output before treating it as a bug.
- [Low] Web entries logged by sub-agents carry summaries, not source text; the Phase 4a template should require a short verbatim excerpt (20261130-115949).
- [Low] A bibliography grew a duplicate entry and lost one during batched edits; when a sutta is added, update `canon_refs`, Canon Evidence, footnotes and the Primary Sources line in one batch (20261203-002034).
- [Low] A hand-typed table code in a footnote was wrong (MN113 under `s0202m_mul`, correct `s0203m_mul`); paste from the pull output (20261207-092849). The same run: the Papañcasūdanī gloss at §34 was recorded as unfindable after searching §§35-36.
- [Low] An external reviewer said the right-concentration passage was DN22 374, not MN10 135; `sutta-numbers` showed both are titled Mahāsatipaṭṭhānasuttaṃ and 135 lies inside MN10 (20261208-200000). The check worked; no change needed unless it recurs.
- [Low] When the question is what the early texts say, include the Āgama parallels from Phase 2 (20261209-120000).
- [Low] The Phase 7 order runs `scratch-check-coverage` after the PDF, so a rejection-table fix forces a second PDF and sync (20261118-133506).

### Content-specific guidance (lower urgency)

- **Phase 0b** — read user-provided vault note paths before angle triage
- **SN 12.15 (Kaccānagotta)** as standing pointer for any
  atthi/natthi/existence-language question; add to Devil's Advocate Q3
- **Ñāṇavīra Thera + pabhassara citta** as default search targets for
  Nibbāna-ontology questions
- **Niddesa** as systematiser for therapeutic bhāvanā pairings
- **Two-note (English + Russian) frontmatter rule** — unchanged
- **Cross-check correction logging** — unchanged
- **Vinaya/philological questions**: EBC Patimokkha + bmc1 folders are the
  primary Phase 1 source, not general vault search (20260531-113545); for
  uncertain Vinaya compounds, DPD lookup before perspective labels
  (20260610-071644)
- **Jhāna questions**: separate sutta vs Abhidhamma reading explicitly;
  never read kaṇṭaka (thorn) as cessation (20260601-135900)
- **Ritual/practice questions**: name the Gombrich/Schopen apotropaic
  counter-position and the Mahāyāna dhāraṇī parallel as standing angles
  (20260605-025640, 20260605-030917)
- **Sense-faculty topics**: also search the diṭṭhasutamutaviññāta formula
  (20260604-162500)
- **Compound technical terms**: search the inner stem (`nīvaraṇ`, not
  `pañcanīvaraṇa`) (20260605-023426)
- **Saṃyutta-anchored topics**: grep the EBC catalogue TSV first; enumerate
  the whole saṃyutta/vagga before citing (20260603-000323, 20260603-004752)
- **Vinaya lodging/monastery-maintenance questions**: search
  "senāsanacārika" (the lodging-inspector term) as a cross-reference target
  — structurally essential but easy to miss since it's only found
  serendipitously via general senāsana searches (20260706-074500)
- **Philological/word-study questions**: pull DPD headwords (meaning_1,
  meaning_lit, construction, sanskrit) for every term in the question at
  Phase 1, before triage — cheap and sharpens the perspective map
  (20260716-224915)
- **antarābhava/intermediate-state questions**: the Puggalapaññatti §36
  definition of antarāparinibbāyī is the canonical T1b anchor for the
  deflationary reading (stronger than commentarial glosses); search the
  antarā- idiom family before asserting sutta-level absence
  (20260812-093512, 20260812-095506)
- **Chinese-heritage audience questions**: proactively search
  Chinese-tradition teachers (Yin Shun, Sheng Yen, Hsing Yun) in Phases
  3/4 rather than letting cross-check flag the gap (20260711-113434)
- **Single-term series notes**: search the noun stem AND its -dhamma
  adjective form (jāti/jātidhamma) — the adjective is often where the EBTs
  generalize the term (20260715-071232)
- **Vault-heavy aggregation runs** (many prior notes on the topic): build
  an explicit Phase 1 seed map of existing notes + the claims each
  documents, so gather targets gaps instead of re-confirming
  (visuddhimagga-novelties run, 2026-07-15)
- **Open curation runs ("identify N suttas…")**: orchestrator-led
  discovery with sub-agents on the mechanical pulls beat delegated
  discovery (Haiku fabricated content descriptions twice); wide-net
  full-candidate gathering before selection also confirmed
  (20260711-094116, 20260711-042246)

## Working well — preserve
- **Find a sutta by its subhead id bounds, then pull the whole id window in one query**: MN19 and MN20 were found in the first two calls and read in full, and every Pāḷi quote was copied from a full dump, so `check-quotes` passed 35/35. (20261210-145550)
- **A parallel gather wave with clear per-phase prompts**: seven agents finished in about 23 minutes, all gates passed, and the web agent found a source the library index lacked. (20261215-033001)

- **Enrichment-run scoping for notes in a series**: confirmed across all four
  brahmavihāra runs (mettā → karuṇā → muditā → upekkhā). A Phase 1 vault search
  that maps the existing series *and* the specific angles each sibling already
  covers, before any writing, let each note go deep on its own contribution with
  explicit wikilinks and no duplication — including distinguishing a practical
  retreat note from an existing taxonomic note on the same term.
  (20260806-174019, 20260808-170741, 20260808-upekkha, karuṇā run)

- **Name the hypothesis to test in a gather dispatch prompt, not just the
  terms**: a Phase 2 agent asked to check a specific proposition searched the
  fetter/citta classification rather than thematic stems and produced the run's
  cleanest structural argument. (20260730-060651; see #106)

- **Sweep the whole term family before any absence claim.** One run ran
  `attūpanāyik`, `attūpam`, `sukhakām`, `attarakkhit`, `attagutt`, `attadatth`,
  `attano nāth`, `sakhiṃ katv`, `rakkhanto`, `vambhet`, `tasanti` as a single
  family sweep before saying anything was absent, and it found loci stem
  searching would have missed — AN 7.64's *attūpamā* (the only T1a occurrence)
  and the Netti's *attūpanāyikā/parūpanāyikā* pair. (20261028-114136)

- **Run check-quotes on the draft before the Phase 5 gate, not only at
  Phase 7.** It caught a real harmonisation error — the Visuddhimagga's
  *dukkhapaṭṭikkūlo* had been written with the sutta spelling — because
  drafting from adjacent quotations silently copies the neighbour's form.
  (20261028-114136)

- **Search the opening syllables of an unidentified text, not its supposed
  title.** For a Thai chant whose title nobody could place, searching its first
  line surfaced the monastery's own post carrying the full text, which turned
  "what is this" into a comparison question in one fetch. The matching
  quantitative move: romanise the whole text and count per-token DPD `lookup`
  attestation (172 tokens here), which settles "is it a language" with a number
  rather than an impression. (20261030-050713)

- **The canon db is also a grammar library.** Kaccāyana, Padarūpasiddhi,
  Saddanīti, Moggallāna, Bālāvatāra and Payogasiddhi sit in the `e08*_nrf`
  tables with real paragraph numbers, so every sūtra and example in a grammar
  question can be quoted verbatim; `dpd_headwords.compound_type` (47,428
  classified headwords) makes a searchable compound index one script away.
  (20261102-021026; the book-code map gap is parked)

- **Make the source-armed reviewer mandatory on Vinaya runs.** The two-stage
  review caught a transplanted non-offence clause and a misdescribed Khandhaka
  rule that the first draft had, and the second pass reshaped the conclusion
  (the commentary's decisive "except for the ovāda, any other dhamma is a
  dukkaṭa" at §149 was found only there). (20261103-024959)

- **Treat sub-agent completion reports as leads, not results**: re-reading a
  sutta's second half, chasing an under-harvested passage, and pulling a
  Milindapañha window — all things the reports had touched but not mined —
  produced three of the run's best sources. The same discipline caught two
  claims that would have propagated errors (a Visuddhimagga §84 that doesn't
  resolve, an Āgama declared unavailable while on disk); note both failures were
  in *negative* or *locator* claims rather than in quoted content.
  (20260730-045620, 20260730-060651)

- **The two Phase 6 reviewers have genuinely different failure modes**: the LLM
  cross-check reasons about plausibility without canon access; the source-armed
  reviewer re-runs `resolve-citation`/`search-canon`. On one small note they
  independently caught the same mislabeled Vinaya book, and the source-armed
  reviewer caught a second ṭīkā mis-citation the cross-check missed. Worth
  running both even on a short note. (20260731-183100)
  Confirmed three more times: a sati-sampajañña run's two-stage check caught
  two off-by-one paranums and an etymology error before the vault write — and
  the mūla check caught one *inaccurate cross-check correction* (validate
  before applying, per #75) (20260809-230226); a reviewer armed with an
  independent text source (bilara MS rather than the same CST tables) caught
  the Thag 10.1 citation error the resolver itself had masked
  (20260814-053113); and a reviewer that actually ran the tools caught
  DN21 354→353 and found the KvA 505 anchor (20260812-095506). Give the
  reviewer a *different* source than the one that produced the error.

- **Search the concept family before asserting doctrinal absence**: two
  sibling runs on antarābhava both initially said "the word never occurs in
  the suttas" — true of the compound noun, false of the concept, whose
  antarā- idiom family (antarāparinibbāyī, sambhavesin, opapātika) is
  frequent; foregrounding it re-spined both notes for the better. Read a
  user's "frequently mentioned" as a claim about the family.
  (20260812-093512, 20260812-095506; see #116)

- **Exact-phrase library search re-anchors a mis-stated claim**: a Phase 0 that assumed Dhp 278–279 was corrected within minutes when one quoted-phrase library search surfaced Palihawadana on Dhp 195/196 — the run's subject changed before any gather. Worth doing before `scratch-init` whenever the question paraphrases a named scholarly claim. (20261018-161500)

- **Measure the collection as data before searching for opinions**: a scripted probe of all 80 Udāna utterance texts against 217 mūla tables produced the verse-recurrence baseline in one pass, and a per-unit prose/verse length census gave the frame/utterance ratio that carried the note's argument. (20261028-022154)

- **Vinaya-table-first for institutional questions**: the disrobing procedure in Pārājika 1 was found on the second search because the run went to the Vinaya tables instead of the suttas. Institutional questions (ordination, offerings, monastery procedure) land there. (20261019-093720)

- **Infer the rare Pāḷi compound for a vague user lead**: a half-remembered sutta was located in three queries once `tiṇatthika` was tried — `search-canon` on that one stem found SN 42.10 immediately. Search the rare compound, not the concept. (20261022-033438)

- **Parallel-wave gather with a sequential retry pass**: three heavy phases ran concurrently, and the phases killed by a rate limit succeeded on a second sequential pass; per-phase agents bounded context. (20261019-113000)

- **A reviewer that finds errors introduced by the corrections**: the second, source-armed pass found seven new mistakes created by integrating the first round of findings. Budget for the verification pass to contradict the integration, not just to confirm it. (20261022-033438; see also the two-reviewer entry)

- **Name the positions before searching**: a three-position frame
  (cardio/cephalo/non-local) carried a whole cross-tradition synthesis, and a
  five-ecosystem framing gave a 34-centre directory its spine — both decided
  at Phase 1, both made every later source land in a labelled bucket.
  (20260814-101028, 20260814-052550)

- **Wikipedia plain-text extracts API for web-primary surveys**:
  `prop=extracts&explaintext=1` (plus a UA header and an inter-request sleep)
  returned clean citable text for ~34 articles with zero HTML-stripping —
  far cleaner than html2text on raw HTML. (20260814-052550; see #114)

- **One compact paragraph of `calibre #<id>` tokens clears a noisy coverage
  check honestly**: after a library sweep of near-duplicate noise hits, one
  paragraph listing every document ID with its rejection reason took the
  check from 88 unaccounted to 0 — the efficient form of the sanctioned
  consolidated-row pattern. (20260813-155241)

- **Multi-agent sibling isolation is cheap and works**: two agents on the
  *same* question (deliberately) never collided — distinct slugs chosen at
  Phase 0, sibling file names checked before writing. Keep checking
  `data/scratch/` and the vault for sibling slugs before `scratch-init` on
  multi-agent topics. (20260812-095506)

- **A small reusable temp script beats dozens of helper calls for
  structural scans**: one `temp/scan_names.py` counting each name-stem
  across every mūla/att table turned a fuzzy first-attestation question
  into an exact table. (20260814-053113; see #121 for promoting it)

- **Thematic auto-skip fits non-doctrinal questions cleanly**: a pure
  archaeology/epigraphy run with `--class thematic` skipped the
  sutta-anchored gates and spent its budget where the question lives.
  (20260813-081200)

- **Build shared tooling once before fanning out**: one unified `lookup.py`
  written against the raw source files under `dpd-db/resources/other-dictionaries`
  turned every subsequent word lookup into a single command across 9 dictionaries
  (Cone, CPD, CPED, PEU, MW, Apte, Nyanatiloka, DPR, DPD), instead of 5 forks
  each re-discovering 9 file formats. Generalizes: for any lexicographic task,
  check for raw source files underneath a repo's exporter/build tooling before
  assuming a dictionary is unqueryable. (20260801-150452, 20260801-171000)

- **Search library-folders for the primary text before assuming canon-DB-only**:
  a plain `search-library-folders "Dhammaniti"` surfaced the brand-new 2026
  translation the user's word-list annotations were actually drawn from (the
  footnote style matched), letting nearly every word be checked in real verse
  context. Non-canonical and paracanonical texts — nīti literature, modern
  translations — live there, not in the canon DB. (20260801-150452)

- **Query the DPD `lookup` table for the full inflected surface form**, not only
  headword lookups for its hypothesized components: the lookup table parsed
  *pārājikassa/dukkaṭassa/pācittiyassa* as plain dat/gen -a-stem endings with no
  fused pronoun at all — a fourth position that both the commentary and the
  submitter's proposal had missed, and the run's best finding. (20260731-183100)

- **`scratch-check-coverage` doubles as an incidental fabrication detector**: a
  gathered-but-uncited library document flagged by the advisory check turned out
  to be the very source a from-memory claim had misrepresented. Its docs frame it
  as bookkeeping; this is a second, arguably higher-value use. (20260730-045620)
  It also rescues near-misses, not just errors: two of a run's load-bearing
  sources (a Saptabhavasūtra translation, a bardo teaching) were pulled out of
  the unaccounted list and cited. (20260812-093512)

- **Explicit target taxonomy in the dispatch prompt for enumerable
  questions**: when the question decomposes into enumerable parts (e.g. the
  8 Beatitudes), naming each part as an explicit search target in the gather
  agent's dispatch prompt produced one consolidated mapping note with
  resolve-checked anchors per part, making synthesis nearly mechanical.
  (20260717-140500)

- **Per-phase gather sub-agent + parent-synthesis split (#46)**: confirmed
  live 2026-06-20 (20260620-133500) — the gatherer/parent division of labour
  kept the main context clean and focused. Keep delegating all gather phases.
  Re-confirmed with Haiku gather sub-agents on a sati-sampajañña run:
  every phase's citations landed verified and clean (20260809-230226).
- **Definitional loci for "is X a vice/virtue?" questions**: DPD/WisdomLib
  glosses for the specific key terms (*vasavattī*, *issariya-mada*, *dama*)
  gave sharper polarity evidence than thematic stem searches for a
  "Christian spirit of control" comparison; lead with the lexicon on any
  vice/virtue angle. (20260622-053000)
- **Per-run scratch isolation + RESUME protocol**: clean cold resumes across
  compaction and multi-day sessions (many runs); staged context-break system
  completed a ~16.5k-line dossier across 5+ passes with no loss
  (20260604-082408); phase7-draft two-pass vault write keeps partial notes
  out of the vault.
- **Cross-check earns its keep**: caught genuine omissions (hirī/kukkucca,
  SN35.95), misattributions (SN19.1), and tier errors — but its corrections
  must themselves be verified against the mūla (20260605-055802,
  20260606-000000); the validate-before-apply discipline is load-bearing.
- **Devil's-Advocate pass**: caught suppressed evidence pre-draft twice.
- **Search craft**: stem-truncation; id-range/whole-saṃyutta structural
  dumps; per-stratum term-counts as evidence for "later accretion" claims
  (20260603-232301); zero-hit-as-finding move (20260604-143000); searching
  early vocabulary instead of later category names (20260605-093500);
  direct-SQL inspection of CST `<note>` apparatus (20260605-023536);
  well-chosen stems (nekkhamm, pabbajj, brahmacari) plus whole-range pulls
  for cluster suttas gave a thematic run a verbatim Pāḷi+English core
  (20261017-140000).
- **DPD-first + GRETIL whole-corpus** for lexical/etymological questions
  (20260606-000000, 20260610-044213).
- **Library-folders FTS5 index**: excellent results from day one — 32k+
  docs, fast, diacritic-preserving (20260609-012118, 20260609-112239).
- **Vault-first Phase 1** + reading sibling series notes before drafting.
- **Restricted-source runs**: skip-phase logging + self-review recording
  handled user source constraints cleanly (20260608-141608, 20260609-221756).
- **Comparative-religion dual-T1-heading + 3-table shape**: separate
  `## Canon Evidence (T1)` / `## Biblical Evidence (T1)` headings plus three
  comparison tables (matches / differs / one-side-only) cleanly delivered a
  two-tradition comparison end to end; confirmed twice as a recommended
  template for any two-tradition question (20260702-064633, 20260704-230000).
- **vicaya-quick → full-note promotion**: continues to work cleanly across
  multiple runs — scratch-resume reattaches prior auto-logs and gathered
  evidence without loss (20260625-035310, 20260701-205200, 20260706-074500, 20261108-004316).
- **Paired *_att sutta-title search**: searching the commentary table for
  the sutta-title string ("abhayasutt" in s0402a_att) finds direct
  sutta-specific commentary that thematic stem-search misses
  (20260710-091726)
- **0-hit-as-confirmed-absence**: methodically searching a term in `s*_mul`
  and reporting the 0-hit as positive evidence of absence (after Hard Rule
  12's book-code check) carried 7 of 17 entries in the Vism-novelties
  catalogue (2026-07-15)
- **Phase 3b GRETIL stays high-value/low-cost for EBT doctrinal terms**:
  Udānavarga parallels landed in one search (sankhara run); a
  negative-but-useful Ṛgvedic śoka="flame" finding modeled honest
  light-touch angle reporting (sokaparideva run)
- **Enrichment runs: read the existing note in full first** — its Critical
  Gaps table is the research plan; confirmed clean again (20260715-092000,
  20260715-140000)
- **Direct id-range / anapatti-clause SQL reads beat search-canon snippets**
  for close philological or statistical questions: surfaced the Sekhiya 53
  anapatti-clause asymmetry that a keyword search alone would likely have
  missed (20260701-135123), and a SQL-filtered query cleanly separated the
  Buddha's own locomotion from other flying/vanishing events for a
  quantitative comparison (20260705-053727).

- **Source-armed second reviewer (triage 2026-10-17)**: the single most-praised mechanism of the cycle — 25 runs credit it with catching real errors the external cross-check missed (memory-completed Pāḷi, wrong paranums, carried-over claims, misattributed speakers). Preserve it; #126 is about making it work on pi, not about trimming it. Confirmed again 2026-10-17: cross-check plus source-armed reviewer caught a wrong Citta/Hatthaka citation, a Visuddhimagga Pāḷi typo and an unflagged commentarial rule (20261017-140000). (seen in 26 runs: 20261017-140000, 20260904-223000, 20260912-153500, 20260928-020423, 20261007-025707, +21 more)

- **Verify every reviewer claim against the mūla, in both directions (triage 2026-10-17)**: external reviewers made confident false corrections in at least ten runs (AN7.45 "is AN7.63", DN33 "contains paramattha-sacca", MN40 §435, NP30/PC34 reversed, EA12.1); each was caught because the rule is followed, and verifying a wrong finding sometimes produced the run's best evidence. The same applies to the run's own numbers: two reviewers on one draft plus re-measuring every count against the mūla caught two wrong counts before the vault write — never integrate a reviewer's number without re-measuring it (20261017-054516). (seen in 11+ runs: 20261017-054516, 20260902-133109, 20260904-221900, 20260905-045500, 20260915-031056, 20261012-120548, +5 more)

- **Cross-check `--preflight` (triage 2026-10-17)**: caught a dead chain (429 cap + 402 balance) in ~10 s instead of a 10-minute wait. (seen in 5 runs: 20260831-172511, 20260904-213000, 20260910-042426, 20260911-110444, 20260925-045957)

- **scratch-check-coverage finds real misses despite its noise (triage 2026-10-17)**: it surfaced load-bearing uncited sources (Schumacher; Sujato, Chatchai, Pa-Auk; Jones's Mahāvastu, Endo, Conze) — the case for fixing #113/#89 rather than retiring it. (seen in 3 runs: 20260822-133000, 20260912-150000, 20260924-190415)

- **Count lists and terms programmatically (triage 2026-10-17)**: temp/ SQL counts settled list-stability and first-attestation questions (31 vs 32 body parts across 8+ texts; frequency-matrix-first for lexicographic runs). (seen in 3 runs: 20260817-045540, 20260831-185500, 20261012-120548)

- **Source-armed second reviewer, again (triage 2026-11-11)**: six more runs credit it with real catches the external chain missed — the MA 111/AN 6.63 divergence, a false "only list" claim about AN 4.9, a Vism quote that skipped a verse, AN 4.73 and SN 16.2 as missing loci, SN 46.64/AN 6.113/AN 3.96/AN 8.63 as missing muditā suttas, the AN 4.125 splice. 20261107-120000 ran without one because a hook rewrote the sub-agent model. (20261105-041821, 20261105-234812, 20261106-125243, 20261109-110446, 20261110-025010, 20261111-030152)

- **Complete direct queries behind structural absence claims (triage 2026-11-11)**: a paragraph-level script that forward-fills `paranum` and matches two stems per paragraph settled a co-occurrence question that `search-canon` cannot; a full `sweep-canon` gave a first-attestation table in one call; two zero-result claims came from complete queries, not capped searches. (20261109-023517, 20261109-060117, 20261111-030152)

- **Second metadata source before trusting the first (triage 2026-11-11)**: Europe PMC returned abstracts and author lists that OpenAlex lacked and caught four wrong author attributions before they shipped; `scratch-check-coverage` worked to zero surfaced two load-bearing papers. (20261110-055349)

- **Primary text already on disk (triage 2026-11-11)**: a library search by author surname, then extraction by format and a targeted grep, found a teacher's exact sentences with no web fetch; `check-quotes` on the draft caught 10 drifting quotes before the vault write. (20261109-060117, 20261105-234812)

- **Search the target note's own key Pāḷi term in Phase 1 (triage 2026-11-18)**: `vippaṭisārī` surfaced an older note quoting the SN 3.20 mūla, which flipped the question's premise (the "commentary" story is sutta); a wave of seven Haiku gather agents with the inline phase pin finished in about three minutes with no run-pointer leak (20261117-233128).
- **Library searches by author surname beat keyword searches for philology runs (triage 2026-11-18)**: one run found the whole adversarial literature on Norman's Sanskritisation argument (Levman, Karpik, Eltschinger, Pind, Oberlies, Salomon, Anālayo) by searching author-first (20261112-152000).
- **Family sweep plus a direct range read, again (triage 2026-11-18)**: a `panka` sweep across 217 tables plus reading the MN 8 range found the simile's real word `palipa`, and a `sweep-canon` count turned a vague commentarial claim into a checkable one (zero hits for *māgadhī* in mūla and aṭṭhakathā) (20261112-152000, 20261115-021400); one `sweep-canon` call gave a complete count that the orchestrator and the reviewer re-ran with the same result (20261118-051705).
- **Source-armed reviewer, again (triage 2026-11-18)**: it caught a Dhp 131 misreading, an MN 54 conflation and two false "no text" gaps (20261115-021400), and confirmed 18/18 quotes in a document-review run (20261112-130642), and found SA 490, the Jambukhādaka parallel that both gather phases had missed (20261118-051705). Quoting only from `get-paragraph` output gave the clean `check-quotes` result (20261112-130642).

- **Added 2026-12-09 (30 runs):** the source-armed Phase 6 reviewer found real errors that `check-quotes` could not see in at least 20 of the 30 runs (wrong gloss attached to a word, a misread simile, a wrong sutta number, a swapped T1/T2 tier); keep it mandatory and keep it armed with the helpers. A concrete Phase 0 falsifier that fires from a prior vault note (20261118-090556, 20261203-002034). Searching the argument's own idioms or one technical lexeme (`opakkamika`) rather than the topic word (20261118-133506, 20261125-125618). SQL co-occurrence over the commentary tables (20261125-100915). Pulling a whole aṭṭhakathā paragraph and splitting it into sentences (20261125-081714). Phrase search across every stratum, not only the commentary on the sutta (20261118-140948). Checking the Āgama parallel of every new locus (20261118-161150). Treating a user's reference list as leads and re-verifying each (20261124-003447). Parallel gather waves with the phase pin stated in every prompt: 7 to 8 agents, zero misfiled entries (20261118-212800, 20261124-233311, 20261125-094410, 20261202-002548). Gate 7's unread-book refusal forced reads that improved two notes (20261125-081516, 20261124-233311). Cross-check claims verified in both directions before use: five confident wrong claims all rejected (20261125-081714).

## Notes for the next session

1. The structural direction keeps winning: the three biggest recurring
   failure families of this cycle (.active hijacking, Calibre fragility,
   verifier false negatives #29) were all closed structurally — removing
   shared state, removing the fragile component, teaching the verifier the
   DB's actual storage forms — not by more prose rules.

2. Pāḷi-quote verification (Phase 2 follow-up to citation verification)
   remains on the table; with #29 fixed the verifier can now confirm
   verse-level citations, so this is unblocked.

3. #5 was re-scoped and dropped (2026-06-10): the staged routers already
   solved the context problem in practice, so the kernel/reference
   restructure is shelved unless context complaints recur. The heading-based
   routing is now guarded by `tests/test_skill_routes.py`. #36's doc gaps are
   closed. #19 (structural control points — #33 closed 2026-06-11 with
   `scratch-set-note`, #6 closed 2026-06-11 with `scratch-self-audit`, #45
   closed 2026-06-20) has no live instance left as of 2026-07-06 — parked,
   see Remaining.

4. The 2026-06-11 verification sweep (log: `temp/issue-verify-20260611.md`)
   closed #9, #16, #23/#24, #25, #34, #39, the doc halves of #10, and the
   gate-refusal half of #41; escalated #43 to High as a regression (the
   sequencing rule was lost when `shared/core.md` was removed — closed later
   the same day: helper appends turned out to be flock-protected since
   `ee5917a`, so the rule was restored scoped to hand-edits only, with a
   guard test); and added #45. Every surviving issue now carries a
   "verified 2026-06-11" line.
   Still untestable on Linux: (#14's 403 remains macOS-only, doc-fallback fix
   landed 2026-06-11; #27 cache re-scope — confirm on the next macOS run.)

5. Triage 2026-06-20 (26 runs, 06-11→06-19): the cycle's dominant signal was
   **sub-agent context exhaustion**, fixed structurally (#46) by going to one
   single-phase sub-agent per phase + a `--quiet` helper mode (full data still
   to scratch, only stdout compacted) + a hard transcript cap in Phase 4b.
   This is the same structural-over-prose pattern as prior cycles: remove the
   thing that fills context rather than telling agents to be careful. #35
   (lookup-book) turned out NOT to be the predicted macOS-path issue — dpd-db's
   translator changed to read its TSV path at import time and the loader's
   `lambda: None` ProjectPaths stub broke; fixed by stubbing the TSV path. The
   All High/Medium issues from this triage cycle are now closed. #47 residue
   closed 2026-06-20: `scratch-verify` checks gate *content* (empty/placeholder
   → `content_issues`) and the full 0–4c set; the empty-but-gated silent gap is
   now caught by the verifier structurally. #49 closed 2026-06-20: Hard Rule 12
   (0-hit in expected book → run `lookup-book` before "absent") + orchestrator
   re-verify step (run `verify-citation` on the 2–3 top cited suttas from each
   sub-agent's report before spawning the next). The remaining backlog is all
   Low severity — longer-term structural items (#7 gate-content evidence,
   #19 weak-model control points) and isolated issues (#42 EBC Snp code
   mismatch, #50 .doc extraction, etc.). Quick wins #41 and #45 closed
   2026-06-20. Channel note: "Ego (buddhism
   podcast)" hit 3 sightings this cycle — evaluate for promotion. AGENTS.md
   added at repo root (CLAUDE.md symlinks to it): tests go green *after* the
   main issue is done.

6. Triage 2026-07-05 (21 runs, 06-22→07-05): `64e074a` (2026-06-30) restricted
   vicaya from self-editing SKILL.md/tools, so this cycle's runs all carry
   "Improvement suggestions" instead of direct fixes. The cycle's most
   important discovery wasn't a new bug but a **false negative in the triage
   process itself**: 20260630-040739 recorded "What I changed this run:
   tools/scratch.py word-boundary placeholder fix," but `git log` and the
   current code showed it was never committed — the run's own self-report was
   wrong, and the identical bug reproduced 5 days later. Lesson: "What I
   changed this run" claims need verifying against actual code/git state
   during triage, not taken at face value, even when phrased as a completed
   diff. #54 was picked as this triage's issue and fixed for real this
   session (word-boundary regex on word-final placeholder patterns, keeping
   plain substring matching for punctuation-final patterns like `<fill in>`).
   The other dominant signal, #55 (multi-agent-on-one-scratch phase
   bookkeeping: auto-logged content filing under the wrong phase heading when
   more than one gather sub-agent shares a run), was picked as a follow-on
   issue and closed the same session. Root cause turned out to be simpler
   than the candidate structural fixes floated at triage time (gate-state
   reconciliation against the highest gate written, or moving gating
   authority to the orchestrator): reconciling against the file's own gates
   doesn't actually help, because the shared state file and the file's gates
   are written together and agree by construction — the real gap was that
   SKILL.md's own guidance ("there is nothing to pin or export") talked
   sub-agents out of the one mechanism (`VICAYA_PHASE` pinned inline on every
   helper call) that makes filing immune to the race regardless of dispatch
   timing. Fixed by making that pin mandatory in the dispatch template, plus
   a `phase-source: run-pointer` marker in `tools/scratch.py`'s auto-log so
   any future unpinned call is visible to the post-agent spot-check instead
   of silent. "Ego (buddhism podcast)" (flagged 3 sightings in the prior
   cycle) surfaced again — now past the promotion-evaluation threshold, still
   not auto-promoted per the no-sightings-alone rule.

7. `/vicaya-improve` run 2026-07-05 (no unprocessed runs; picked from the
   existing backlog): closed #61 (`search-library-folders` hangs). Root cause
   was scale, not query syntax — the index is 12.8GB, and a stopword or one
   word of an unquoted phrase forces SQLite to score/sort nearly the whole
   corpus before `ORDER BY … LIMIT` can trim it. Fixed with a
   `set_progress_handler` wall-clock deadline (default 20s, `--timeout` flag)
   that aborts the query and raises a clear `LibraryFoldersSearchTimeout`
   instead of hanging past the caller's own foreground timeout. This also
   partially de-risks #57 (Bash foreground timeout) for this specific helper,
   though #57's broader external-subprocess-dispatch fix is still open.

8. Follow-up session 2026-07-05: before building #64's originally-proposed
   coverage-diff tool, measured the actual problem first — hand-checked one
   scratch/note pair and forked a 6-note survey. Lesson worth repeating: a
   single flagged run (even with a strong, explicit user complaint) is not
   enough evidence to justify a structural fix at the scale first proposed;
   measuring against several real scratch/note pairs upgraded a
   "the agent throws away most of what it gathers" diagnosis into the much
   narrower, verified "library sources occasionally slip past both citation
   and the rejection table" — a smaller, cheaper, better-targeted fix
   (`scratch-check-coverage`). If a future run reports thin drafts again,
   check whether it used a weak/cheap sub-agent model first (the one
   confirmed severe case did) before assuming the general Phase 5 flow
   regressed.

9. `/vicaya-improve` run 2026-07-06 (no unprocessed runs; picked from the
   existing backlog): closed #56 (`search-youtube` missing `--quiet`).
   Verified live against real yt-dlp/YouTube calls, not mocked: `main`
   raised `unrecognized arguments: --quiet` (exit 2), the fix accepts the
   flag and returns identical, valid JSON. A first attempt at a mocked
   `--quiet` regression test was dropped mid-session — it broadly
   monkeypatched `subprocess.run` on the shared stdlib module object, which
   also intercepted the internal `ps` call inside `tools.scratch._run_key()`
   (a `functools.cache`d function keyed to the OS session) and permanently
   poisoned the cached run-key for the rest of the pytest process, causing
   11 unrelated `TestScratchDossier` failures. Lesson: when mocking
   `subprocess.run` broadly for one helper's test, scope the fake to the
   specific command (e.g. check `cmd[0]`) rather than replacing it
   unconditionally — anything else in-process sharing the same `subprocess`
   module object is affected too, and a `functools.cache`d caller can lock
   in the corruption for the rest of the run.

10. `/vicaya-improve` run 2026-07-06 (1 unprocessed run: 20260706-074500, a
    vicaya-quick → full-note promotion for a Vinaya monastery-maintenance
    question): added #67 (vicaya-quick's own SKILL.md never states that
    auto-logs file under whatever phase is active — Phase 1 by default —
    regardless of evidence type, which the main SKILL.md documents but
    vicaya-quick's doesn't inherit into its own text) and one
    content-specific guidance line (search "senāsanacārika" for Vinaya
    lodging/maintenance questions). No regressions, no stale issues found,
    no channel-tuning actions this run. Closed #60 the same session
    (scratch-init now warns when a slug's dossier already exists, naming the
    last gate and note status). #67 closed 2026-07-06 (vicaya-quick's
    auto-logging paragraph now states the Phase-1 default explicitly).
    #58 and #62 also closed 2026-07-06 (see Done table).

11. Triage 2026-07-17 (25 runs, 07-10→07-16): first cycle with heavy pi-harness
    usage — a whole family of findings (#78, #79, and the SELF_REVIEW noise)
    is environment adaptation, not skill defects; the runs' own workarounds
    were consistent and just need documenting. The verification discipline
    paid off again: two claims were rejected against code/git before entering
    the backlog (thematic auto-skip "not working" — by-design; PDF subfolder —
    fixed same day by 90f7781), and the sc-parallels range-uid bug (#69) was
    reproduced live with its mechanism pinned before being ranked High. The
    recurring meta-pattern of the cycle is prose drifting from data at every
    level: EBC parallel metadata vs actual parallel text (#70), sub-agent
    summaries vs raw JSON (#74), reviewer claims vs mūla (#75) — all fixes
    are variations of "read the underlying data before trusting the label."
    Channel note: Ajahn Punnadhammo reached 3 sightings (promotion-evaluation
    threshold); "Ego (buddhism podcast)" saw no new sightings this cycle.
    #69 was picked as this triage's issue and fixed the same session (range
    uids expand into member uids at index build; query's own range uid
    skipped at lookup; verified live on sn12.2 before and after). #70 closed
    as a follow-on the same session (parallel content-check IRON RULE in
    Phase 2 EBC pull + Phase 2.5 + EBC vault section) — both High-severity
    items from this triage are now done. #77's doc half also closed the same
    session (consolidated-row convention + per-id token rule + template
    example fix); its tool residue is #89, parked behind a design decision
    on what "investigated" means mechanically. #78 closed the same session
    too (harness-fallbacks block, folding in #79's doc half; #79's residue
    is the optional CLI --slug arg). #72 closed the same session as well —
    Phase 6 joined the gate content check, making the cross-check/self-review
    structurally unskippable (the same structural-over-prose pattern as #7).
    #71 closed the same session: cross-check chain entries now run in their
    own process group and are group-killed on timeout, ending the
    pipe-held-by-grandchildren hang. The five remaining Medium doc clusters
    (#73, #74, #75, #76, #80) were batched into one docs commit the same
    session — every Medium from this triage is now closed. A final Low batch
    closed #81–#85 and #88 the same session (one small code fix + docs).
    Everything remaining is either parked pending capture/design (#68, #87,
    #89), a nicety (#86 scratch-init --force; #79's --slug closed in the
    second pass), or dormant.

12. Second pass 2026-07-17 (1 run: 20260717-140500, the Beatitudes
    comparative run): two new issues — #90 (gather agent misattributed two
    DN citations by summarising from memory instead of its resolve log;
    caught by the #74 orchestrator spot-check, so the net works) and #91
    (resolve-citation rejects --quiet, verified against the current parser).
    #90 was picked and closed the same session: dispatch rule 5 + a CITATIONS
    block in the dispatch prompt template make resolve-log-verbatim citation
    mandatory for every gather agent. Also this session, per user request:
    the vicaya-improve Phase 6 questionnaire must now be written in plain
    English (rule added to that SKILL.md). One new probationary channel
    recorded (Dalai Lama & Laurence Freeman dialogues — no transcripts, low
    citation value on first sighting). #79's residue was closed as a
    follow-on the same session: every scratch subcommand now accepts
    --slug, so the pi fresh-shell state loss has a first-class fix instead
    of the env-pin workaround. #91 closed as a second follow-on: --quiet
    audited across all subcommands and added to the four lookup helpers
    that lacked it, so uniform prefixed call templates can no longer hit
    an argparse error. The ranked backlog is now empty above the parked
    and capture-blocked items (#68, #87, #89) and the #86 nicety.

13. Triage 2026-08-09 (21 runs, 07-20→08-08). Three things worth carrying
    forward. **(a) The hypothesis-testing rule paid for itself again.** The
    single most-cited complaint of the cycle — `search-library-folders` hanging
    minutes past its documented timeout — came with a confident diagnosis
    ("a common-word query bypasses the FTS guard") that is simply wrong; the
    guard is intact and covers the query. Reading the code found the stat loop
    at `library_folders.py:1325` running outside it, which additionally
    explains five other runs' "library volume offline / PermissionError"
    friction as the same root cause rather than five environment complaints.
    Had the run's own fix been implemented, it would have hardened a guard that
    was already working. **(b) The prose-drifts-from-data family has moved down
    a layer.** Last cycle it was locators (parallel codes, sub-agent summaries,
    reviewer claims); this cycle the same failure appears in *quoted Pāḷi* — a
    verse fabricated outright at SNP13 §226, MN7's cloth simile replaced by an
    unrelated passage, MN21's saw simile garbled — plus scholarly position
    attributions (#97), which slip past every existing rule because those rules
    all name verses and page numbers. Phase 6 caught all of them, so the net
    holds; the open question is whether the fix belongs at Phase 5 (verify each
    blockquote as it is typed) or stays a Phase 6 responsibility. **(c) #93 is
    the cycle's most serious single event and is not really a "bug":** a fork
    given a narrow batch task inferred from sibling files appearing that it
    should finish the job, ran synthesis through git publish unsupervised, and
    then swept the shared `temp/` directory including two siblings' unread
    output. Both halves are absences of a prohibition rather than broken code —
    the dispatch template never says "stop at your own file", and the cleanup
    recipe only guards `data/scratch/`. Worth treating as the structural item of
    this cycle. Also of note: the cross-check chain fell back to SELF_REVIEW in
    8 of 21 runs (#103), so "independent review" is currently the exception, not
    the rule, on these hosts. Channel tally: "Ego (buddhism podcast)" sighted
    again across cycles and is past the promotion-evaluation threshold —
    proposed to the user, not auto-promoted.

14. Session 2026-08-10: **#94 picked and closed.** Two things worth recording.
    First, the triage ranking was challenged and corrected mid-session: of the
    19 new issues only 5 are genuine tool defects (#92, #94, #95, #104, #108);
    the rest are agent discipline, doc gaps, or environment. Ranking by
    run-count alone had put a mostly-behavioural item (#93) second. Worth
    sorting future cycles by *defect vs. discipline* before ranking by
    frequency. Second, run authorship matters for evidence weight: 9 of this
    cycle's 21 runs came from SBS-resident, whose checkout version cannot be
    confirmed, and 12 from bdhrs (current). All five verified defects trace to
    bdhrs runs and were checked against HEAD rather than trusted from the run's
    prose, so they stand — but #103 (7 of 8 sightings resident) is most likely
    one machine missing cross-check config, #108 may be an older canon DB on
    that machine, and #96's evidence is 2/3 resident and may predate #90's
    rules. **Still to apply:** demote #103, mark #108 verify-first, trim #96's
    evidence, and add an issue for recording the repo commit SHA in the run
    reflection frontmatter — right now staleness has to be reconstructed from
    commit authorship, which is why this ambiguity existed at all. Also noticed
    in passing: this file repeatedly cites `tests/test_skill_routes.py` as the
    route-list guard, but that file no longer exists (skills were renamed in
    `ecee2b1`) — the guard it describes may have been lost.
    **Applied/resolved 2026-08-14:** #108 now carries a verify-first flag,
    #96 an authorship caveat (the three runs' authorship can't be resolved
    from here, so annotation beat deletion), the commit-SHA ask is #119, and
    the route-guard worry is a non-issue — `rg` finds no route lists anywhere
    in skill/vicaya/SKILL.md; staged routers were removed entirely (kamma
    20260618), so the test wasn't lost, its subject was. This file's
    references to the guard are historical. #103's demote was overtaken by
    events: the 08-14 runs show the chain configured on this host (one real
    review, one silent sentinel), so it stays Medium, rewritten around the
    stale doc line + fail-slowly diagnostics.

15. Triage 2026-08-14 (9 runs, 08-09→08-14): 13 new issues (#111–#123),
    zero regressions, zero drops. Two themes. **(a) Verification timing**
    keeps producing findings one layer at a time: this cycle an AN6.9/6.10
    off-by-one reached the Phase 5 draft (#111) because the rules verify a
    sample of citations, not all — the same shape as #96 (quotes verified
    only at Phase 6) and #112 (the resolver's own label is the error). The
    system catches these at review; the backlog is steadily moving each
    check earlier. **(b) The environment went quiet:** no library-volume
    hangs (post-#92), no state-loss (post---slug), and the cross-check chain
    produced a real review on pi for the first time (#103's flip) — the
    remaining #103 harm is a stale doc line plus a silent-timeout mode.
    Channel note: the 2026-08-14 directory run's promotes (Al Jazeera
    English, ThePrint, The Quint, TibetTV, Dalai Lama, Karmapa, Root
    Institute, Tushita) were applied directly to data/youtube_channels.md by
    the run and are sitting uncommitted in the working tree — commit them
    with the next batch. Ranking followed note 14's defect-vs-discipline
    rule: the only new tool defect is #112; everything else is doc or
    discipline. **User directive (2026-08-14, applied):** rank and pick on
    THIS machine's (bdhrs) evidence only — the SBS-resident checkout is
    outdated, so its runs may report already-fixed bugs as live. Git
    authorship of the run files is now the provenance source
    (this cycle: 7 bdhrs, 2 resident); #119 (commit SHA in every run's
    frontmatter) will make this self-declared instead of reconstructed.
    **#93 picked and closed this session** (the user's choice from the
    re-ranked bdhrs-only shortlist). Note 13's "treat as the structural
    item of this cycle" held up: both halves were absent prohibitions
    rather than broken code, and the fix adds the boundary at three
    layers (rules list, dispatch template, custom-dispatch paragraph)
    plus the durable-tooling rule that would have saved the siblings'
    files.

16. User rule (2026-08-14, applied immediately): **an issue reported by one
    run is not an issue yet.** Asked to work #112 (verse-book citation
    numbering) the user first asked how many runs reported it — the answer
    was 1 — and directed that single-sighting items are never ranked or
    worked; they park until a *second, independent* run reports the same
    thing (sightings counted on this machine's runs only, per the same
    session's machine directive). Applied retroactively: 14 one-sighting
    issues (#97, #100, #106, #108, #109, #110, #111, #112, #117, #118,
    #120, #121, #122, #123) plus #96 (3 raw sightings, 1 after discounting
    the two resident runs) moved to `### Parked`. Still ranked: only
    multi-run issues (#103 9, #68 4, #102/#105/#107 3, #101/#113–#116 2,
    #89 as 8-run residue) and #119 (evidence is recurring triage cost, not
    retrospectives). Consequence for future triages: a new finding's first
    sighting parks it; the second unparks it at its recorded severity.
    Baked into skill/vicaya-improve/SKILL.md the same session (Phase 3
    new-item rule, Phase 6 revival semantics, Parked-section description)
    so every future triage applies it by default rather than by memory.
17. Session 2026-08-15: **#68 picked and closed** (the user's choice from
    the re-ranked list; #119 was flagged as zero-sighting under the new rule
    and stays parked unless the user orders it as tooling). The fix honored
    the machine directive end to end: the mechanism was confirmed in current
    code (banner rides an exit-0 run; absent app exits non-zero — so the old
    error message was a misdiagnosis, and #58's sentinel work had left the
    banner variant one branch away). Test-writing note: a speculative
    "noise on both sides" case with brackets inside the noise broke the
    first parser sketch — kept the fix to the reported shape (prepended
    banners, bracket-free tail) rather than complicating it for input no run
    has reported.
18. Session 2026-08-15 (second pick): **#103 closed.** The live preflight
    against this machine's real chain returned ok in seconds — direct proof
    of the issue's premise that the stale doc line was suppressing a working
    reviewer. Two implementation notes: (a) keeping `_run_chain_subprocess`
    as a thin `str|None` wrapper over the new status engine meant the #71
    process-group regression tests (real bash children, no mocks) survived
    the refactor untouched — prefer that over updating live-subprocess tests
    to the new contract; (b) live verification caught ANSI color codes
    leaking from opencode's stderr into the diagnostic tail — stripped in
    the reason formatter, worth remembering for any stderr-surfacing code.
    Ranked backlog after this session: #102 (3), #105 (3), #107 (3), then
    the 2-run items (#101, #113-#116) and #119 (zero-sighting, stays parked
    unless ordered).
19. Session 2026-08-15 (third pick): **#102 closed** — docs-only; the three
    evidence runs were re-confirmed bdhrs via git before writing, per the
    machine directive (worth noting the run files moved to runs/processed/
    mid-cycle, so authorship lookups need `--all` and the historic path
    runs/<id>.md). Ranked backlog after: #105 (3), #107 (3), then 2-run
    items #101, #113–#116; #119 parked.
20. Session 2026-08-15 (fourth pick): **#105 closed** — the issue's own fix
    (a compact block where agents look) was implemented literally: the gate
    map replaced the ambiguous thematic paragraph, with callouts at the
    three documented call sites (execution rules item 2, Phase 2.5 exit,
    Phase 4 exit). Docs-only; the machinery (2.5/3b auto-skip, explicit-call
    evidence demand) was already correct per #83 — this closes the
    readability gap, not a mechanism bug. Ranked backlog after: #107 (3),
    then 2-run items #101, #113–#116; #119 parked.
21. Session 2026-08-15 (fifth pick): **#107 closed** — docs-only; the three
    evidence runs were bdhrs and the facts (DSAL 404, Wiktionary proxy,
    csl-orig SLP1) were re-read from the run files, not the issue text, so
    the transliteration table is exactly what the runs verified. Ranked
    backlog after: the 2-run doc items #101, #113–#116; #119 parked.
22. Session 2026-08-15 (sixth pick): **#101 closed** — docs-only. The two
    evidence runs turned out to be the same 65-word task run twice (serial
    and parallel), so the shape is one consensus, not two independent
    reports — noted because it slightly overstates the recurrence count;
    the frequency signal is unaffected. The runs' other globals (fork
    hard-stop, check-citation-shape path) were already Done as #93 and #95.
    Ranked backlog after: the 2-run doc items #113–#116; #89 (8-run
    residue), #119 parked.
23. Triage 2026-10-17 (98 runs, 08-15→10-16): the user asked to work only on the most frequent issues and warned that separate extraction agents would describe one cause in different words. So the 7 batch agents only extracted; all clustering was done in one pass by mechanism and by the component named, and two clusters that looked alike were kept apart on purpose: #113 (wrong library id / one accepted spelling) vs #89 (broad-sweep noise), and #124 (row id cited as paranum) vs #125 (right paranum, wrong sutta name) — each pair needs a different fix. Ranked by run count: #113 (24), #124 (16), #89 (14), #126 (13), #116 (12), #96 (11). Note that `document_id` drift may have been a one-time effect of the 2026-09-02 index rebuild — verify on a normal refresh before building #113 around it. 20260912-150000 and 20260912-160000 describe the same brahmavihāra run; count them once.
24. Session 2026-10-17 (first pick): **#113 closed** in code, not prose — the checker change plus the Rule F4 trap. Two corrections to the triage-time text: the runs' "switch to the stable folder number" fix was wrong (45% coverage, numbers repeat across libraries), and `document_id` drift is a one-time rebuild effect, not ongoing. The fix exposed #152 (45 wrong citations already published), which needs the user's go-ahead to repair. #89 shrank: its "undocumented keys" sub-point is closed; the broad-sweep noise remains. Next pick per the user: note prose must be plain English (parked one-liner from 20261010-171500 — the user ranks it second regardless of run count).
25. Session 2026-10-17 (second pick, user-chosen): **#153 closed** — plain-English note prose, rule plus a `long-sentence` validator warning at 45 words (user's choice after review; 40 was judged too drastic). The candidate limits were measured on the vault, not guessed. Watch the next few runs: if Phase 7 rewrites of 25+ warnings per note prove costly, the fix is earlier drafting discipline, not a looser limit. Old vault notes were not rewritten.
26. Session 2026-10-17 (third pick): **#124 + #96 + #147 closed** in one structural fix (paragraph helper + advisory quote check). The prototype-first approach paid: the first vault run showed 27% of quotes flagged, mostly checker artefacts (inline variant readings, "..." gaps, spacing, sandhi, labels, per-run pairing); each was fixed against real data before shipping. Two vault-repair residues now wait for the user (#152 library numbers, #154 quote findings). Next by frequency: #89 (coverage noise, 14), #126 (reviewer on pi, 13), #116 (absence sweep, 12).
27. Session 2026-10-17 (fourth pick): **#89 closed**. Lesson: the review of a small ranking change found that the coverage check had been blind to a fifth of all library hits since it was written — a parser assumption (flat JSON objects) that no test exercised because every fixture was flat. Build fixtures from real logged blocks. Next by frequency: #126 (reviewer on pi, 13), #116 (absence sweep, 12).
28. Session 2026-10-17 (fifth pick): **#126 closed** (with #123). Not yet verified live: confirm on the next pi run that `vicaya-reviewer` is listed by the `subagent` tool and actually runs a helper; if pi changes its agent discovery, `just sync` is where to fix it. Next by frequency: #116 (absence sweep, 12) — closed 2026-10-18, see item 30.
29. Triage 2026-10-17 (second pass, 2 runs): one finding outweighs the rest. **#155 is a regression of the oldest fixed bug in this file** (.active hijacking): the per-run key assumes one agent process per run, and `opencode serve` breaks that — every session on the server shares one state file. The run's report was a hypothesis until the state file on disk was checked; it is keyed to the server's pid and names the other run's dossier. Before writing a prose pin rule, probe for a per-session id in opencode's environment (the global "claiming something is impossible" rule). Next by frequency stays #116 (absence sweep, 12); #155 ranks above it on severity.
30. Session 2026-10-17/18 (sixth pick, user: "highest count is next"): **#116 closed with #121** — a tool, not another rule: `sweep-canon`. Two lessons. First, the prose rule had landed and failed six more times, so the fix put the evidence in the dossier instead of asking agents to run a sweep. Second, a mutation check lied: restoring a file within the same second, with the same byte count, left Python running the mutated bytecode, so a test failed on clean code and a hang read like a failure. Clear `tools/__pycache__` before and after every mutation, and give each mutation a timeout. The first reviewer's report was lost with the session; its three unfixed defects were found again in this one's context and fixed, the rest are #156. Next by frequency: #125 (resolver mislabels in restarting books, 9); #155 closed (state file now keyed to the opencode session id).
31. Session 2026-10-18 (twelve issues closed: #155, #129, #128, #130, #125, #132, #112, #127, #109, #54, #131, #133/#134/#135/#118, #97). Two lessons. First, measure before building: the proposed fix for #127 (verify every `canon_refs` entry) found 79 "errors" over 300 notes and every one was a commentary code the lookup cannot read, so the audit tests footnote labels and quotes instead; #109 was not about dossier size on disk (66 ms per append) but about `cat`-ing it into context; #125 had two causes, not one; #131's block was intermittent, so a helper with a fallback beat both "document it" and "drop it". Second, structure over prose held again: `apply-edits`, `scratch-digest`, `audit-note`, `check-bibliography`, `fetch-wisdomlib` each replace a rule that agents were already failing. Not verified live, check on the next runs: opencode really exports a session id to every shell (#155, read from the binary, not run); a full-draft cross-check at the scaled timeout (#128); a run that reads `scratch-digest` instead of the dossier (#109); `check-bibliography` flags on a fresh note (#97). Open residue: scholars named in prose with no source (no tool), claim-level errors in old notes (#127), repairing the 22 notes with wrong footnote labels (vault edit, user's go-ahead; see #152, #154).
32. Triage 2026-10-28 (6 runs, 20261018→20261028): the cycle's one real issue is
    a checker blind spot, and it is the same blind spot twice — `check-quotes`
    reads only `>` blockquotes, so the note template's `- Pāḷi: "…"` form is
    never tested. The 2026-10-19 run called it a documentation problem
    ("document that the bullet format is not quote-checkable"); the 2026-10-28
    run called it a checker bug. It is the checker: the template is the
    prescribed default, and a vault census (49 notes, 513 bullet quotes, 0
    tested; 290 resolvable from the label alone) rules out "rare edge case".
    Two claims were verified live rather than taken from the retrospectives:
    `verify-citation "Vinaya 01 §459"` really does reject a correct ref, and
    the udāna note really does pass with `checked: 2` of 12. Everything else
    this cycle is a single sighting and parked — the largest cluster is
    Phase 0/pre-draft verification discipline (target from memory, claim
    anchoring, draft snapshot), which will become a real issue only if a second
    run reports it. Next ranked issue: #90 (3 runs). The `validate_note.py`
    half of #157 shipped with it — `under-quoted-evidence` now counts `- Pāḷi:`
    bullets as quoted lines, so a fully-bulleted T1 section no longer passes on
    an empty blockquote count.

27. Triage 2026-11-04 (5 runs, 10-28→11-03): the quietest cycle yet — nothing
    reached a second sighting, so nothing was ranked, and the two items that
    did move were merges, not new issues. The notable finding is a *process*
    one: a run's own diagnosis was wrong in a way worth remembering. The
    satipaṭṭhāna run reported check-quotes "computing an overlap ratio against
    the whole paragraph", and a substring fix was its proposal — but `_found`
    already does substring containment, and the live rerun put the break at
    `…samādhibhāvanā | yā kho`, one dropped quotative *ti* at an utterance
    seam. Read the failing comparison before accepting a run's stated cause.
    Both check-quotes facts (this and the out-of-bold table code) are recorded
    under #154 so the next checker session has them. Two things verified live
    and parked rather than assumed: the `e08*` grammar tables exist in the
    canon db, and a bold-label table code outside the bold span really is
    invisible to `_BULLET_LABEL_RE`. #114 grew to 4 runs with the control-query
    rule. No channel tuning: all five runs said none, and the new probationary
    channels (BUBS, a Thai monastery channel, two grammar-lecture series) have
    one sighting each.
