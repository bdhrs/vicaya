# Spec — PR 48: list variant readings and stop rejecting Vinaya references

GitHub item: PR #48, https://github.com/bdhrs/vicaya/pull/48, by Devamitta (not the repo owner). Reviewed at head `5038aeb`, merge base `a8a7cbd`. Checked 2027-01-01 against `main` at `75545ca`.

## Overview

Diagnose the pull request, check its claims against the code and the real databases, propose what to do with it, and draft a short reply to the author. This thread changes no code.

## Request lines

- R1: "Run /kamma for the following GitHub items so each gets a proper thread with plan and review."
- R2: "The thread work is: diagnosis (facts checked against the code), the best proposal, and a short draft reply comment for the author when they are not the repo owner."
- R3: "Do NOT implement code changes."

## What the PR does

1. `tools/canon_paragraphs.py`: `get_paragraph` returns a new `variants` list per occurrence, `{after, reading}` for each `<note>` that `clean_text` removes. `after` is the last three words before the note in the same row.
2. `tools/research_sources.py`, `verify_citation`: a reference that matches the new `_VINAYA_REF_RE` gets the verdict `unverifiable-form` (exit 2), not `rejected` (exit 1).
3. `tools/research_sources.py`, `search_sanskrit`: grep output is decoded as UTF-8 with `errors="replace"`, not strictly.
4. Two rows of the command table in `skill/vicaya/SKILL.md`, and four tests.

## Diagnosis — verified facts

Base and head were run side by side in scratch copies, read-only, against the real canon database, `dpd.db` and the GRETIL folder.

**All three bugs are real.**

- Sanskrit crash: on base, `search_sanskrit("dharma")` and `search_sanskrit("ca")` raise `UnicodeDecodeError`. On head both return 20 hits. The corpus has 25 badly encoded lines in 5 of 4,626 files.
- Vinaya: on base, `verify-citation "Vinaya 01 §459"` is rejected, though `resolve-citation vin01m_mul 459` resolves it. `runs/TODO.md:455` already records this from run 20261022-033438. On head it is `unverifiable-form`, exit 2.
- The author's reason is right: `sutta_info` has 14 book codes and none is Vinaya.
- Variants: on base the removed readings are lost. On head, MN 95 para 429 lists both of its readings.

**Whole-data checks on head.**

- 217 canon tables, 128,295 paragraphs, 22,345 notes. 7 of them sit in heading rows, which `get_paragraph` has never returned. No unbalanced note tags, no empty readings, no markup left in the output.
- The largest `variants` list is 4,427 characters of JSON, beside 8,069 characters of text. Output size is not a problem.
- The Vinaya pattern matches none of the 14,996 distinct codes in `sutta_info`. A real match would win over the note in any case.

**Gaps.**

- G1. Many Vinaya references are still rejected, so the title promises more than the code does. Rejected on head: `Bhikkhunī Pācittiya 5`, `Bhikkhunī Pārājika 1`, `Bhikkhu Pācittiya 5`, `Pacittiya 35`, `Parajika 4`, `Sanghadisesa 2`, `Cullavagga 10`, `Mahavagga 1`. Also `Kd 1`, `Ss 2`, `Pj 1`, `Sk 5` and `pli-tv-bu-vb-pc35`.
- G2. The Vinaya test never runs on GitHub. It sits in `TestAnnotateCitations`, which is skipped when the canon database is missing, but it builds its own temporary database and needs neither real one. Confirmed: with both database variables unset it reports `SKIPPED … canon db not available`. It also tests `verify_citation`, not `annotate_citations`.
- G3. The Vinaya note says "check the rule in the vin* canon tables". It does not name `resolve-citation`, the command that checks a Vinaya paragraph. That command takes a table and a CST paragraph number (`vin01m_mul 459`), so it cannot check `Pācittiya 35` or `Vin III 45` directly: the note must say to find the paragraph first.
- G4. Not every removed note is a variant reading. 3,773 of 22,345 (17%) hold digits and no manuscript siglum. In a random sample of 12 of these, 9 were only cross-references or source references (`saṃ. ni. 1.23`), and 3 held a reading with its source. Most sit in the extra-canonical `e*` tables (2,725 of 3,617 notes); in the `_mul` tables it is 980 of 18,111, about 5%. The new SKILL.md text calls every item a "removed reading", so an agent could report a cross-reference as a variant.
- G5. 293 entries have an empty `after`, because the note opens its row. Harmless; the reading is still listed.
- G6. `Mahāvagga` and `Cūḷavagga` also name parts of the sutta collections. On head, `Mahāvagga Saṃyutta 3` and `Mahāvagga, SN 48` are called a "Vinaya reference", which is false. The prototype below has the same flaw. Rare, and softer wording is enough ("looks like a Vinaya reference").
- G7. `skill/vicaya/SKILL.md:1433`, the main instruction on quoting, still says variant readings are stripped and does not mention `variants`.

**Not a gap.** `cross-check` output does not change. `annotate_citations` stamps only what `_CITATION_RE` matches, and that pattern has no Vinaya prefix, so Vinaya references never got a `[REJECTED]` stamp there. Base and head give identical output on a mixed sample. The bug was only in the `verify-citation` command.

**Tests.** Head: 362 passed, 6 skipped in the two changed test files. The PR's tests on base code: 4 failed, 358 passed, 6 skipped, so each new test guards its change. GitHub's run on the PR: 906 passed, 75 skipped. The PR is mergeable; `main` is one commit ahead of its base, a run-report commit.

## Proposal

Accept the PR after one small round by the author. Apart from the false label in G6, no gap is worse than today, so merging now and fixing later is also safe.

Ask for one change before the merge:

1. G2: move the Vinaya test out of the skipped class, so GitHub runs it.

Offer these as optional:

2. G1: compare without diacritics, accept `Bhikkhu` / `Bhikkhunī` in front, and accept `Cullavagga`. A prototype matched all 22 sample Vinaya references, none of 9 non-Vinaya ones, and none of the 14,996 `sutta_info` codes. It is not complete: it misses joined forms such as `Nissaggiyapācittiya 3` and `Bhikkhunī-pācittiya 5`. The only Vinaya reference the run reports show being rejected is `Vinaya 01 §459`, which the PR already fixes. Leave out `Pj`, `Ss`, `Sk` and `Kd`: `Pj` is also the usual abbreviation for the Paramatthajotikā.
3. G3, G4, G6, G7, wording only: the note says "looks like a Vinaya reference" and points to `resolve-citation <table> <paranum>` once the paragraph is found; SKILL.md says at both places that `variants` exists and also holds cross-references.

Prototype pattern, applied to the reference after NFD, removal of combining marks and casefold:

```python
r"^\s*(?:bhikkhu(?:ni)?\s+)?(?:vinaya|vin|parajika|sa[nm]ghadisesa|aniyata|nissaggiya|pacittiya|patidesaniya|sekhiya|mahavagga|cu(?:l|ll)avagga|parivara|pc|np|mv|cv)(?!\w*[^\W\d])"
```

## Draft reply to the author

Not posted. The owner decides.

> Thank you, all three fixes are good. I ran them against the real databases: the Sanskrit search for "dharma" crashed before and now works, and the variant readings come out clean across all 217 canon tables.
>
> One thing before I merge: the Vinaya test is inside a class that is skipped without the canon database, so it never runs on GitHub. It makes its own database, so it can move out of that class.
>
> Two optional things, if you have time:
>
> - Some Vinaya references are still rejected, for example `Bhikkhunī Pācittiya 5`, `Pacittiya 35` (no diacritics) and `Cullavagga 10`.
> - Wording: "Mahāvagga" can also be a part of the SN or DN, so "looks like a Vinaya reference" is safer. And SKILL.md could say that `variants` also holds cross-references such as "saṃ. ni. 1.23", and mention the field where it explains how to quote a paragraph.

## Assumptions & uncertainties

- The 17% in G4 comes from a pattern (digits, no known siglum), not a hand count. The split inside it rests on 12 samples.
- The list of Vinaya forms in G1 is a sample of common citation styles, not a census of what runs have used.
- The owner wants this feature. The PR fixes a bug that the project's own backlog records, so this is likely.

## Constraints

- No code changes, no comment posted, no merge, no git writes.
- Databases are read-only.

## How we'll know it's done

- Each claim in the PR has been run against base and head.
- `spec.md` holds a proposal and a draft reply.
- An independent review has checked the facts, and `review.md` records it.

## What's not included

- The code changes in the proposal.
- The other text-mode grep calls in `tools/research_sources.py`, which were not tested for the same crash.
