"""Source helpers for the /vicaya skill.

Five functions that the skill calls in sequence:
    search_vault         - Obsidian vault full-text search
    search_canon         - SQL search across CST + translations
    resolve_citation     - Book-code + paranum -> human-readable sutta reference
    cross_check          - Pipe a synthesis through an app/model chain for a second opinion

Each helper subprocesses the relevant CLI tool. Returns plain Python data; no printing.
Empty lists on no-results. Raises on tool-missing.
"""

from __future__ import annotations

import fnmatch
import html
import json
import multiprocessing
import os
import re as _re
import sqlite3
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

# Ensure repo root is on sys.path so `tools._common` resolves when this file
# is executed directly as a script (not imported as part of the package).
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools._common import (  # noqa: E402
    REPO_ROOT as _REPO_ROOT,
    env_path as _env_path,
    load_dotenv as _load_dotenv,
    resolve_vault_path,
    strip_xml as _strip_xml,
)

_load_dotenv()


DEFAULT_VAULT_NAME = os.environ.get("VICAYA_VAULT_NAME", "Obsidian")
DEFAULT_VAULT_PATH = _env_path("VICAYA_VAULT_PATH", "~/Obsidian")
DEFAULT_CANON_DB = _env_path("VICAYA_CANON_DB")
DEFAULT_DPD_DB = _env_path("VICAYA_DPD_DB")
DEFAULT_EBC_VAULT_PATH = _env_path(
    "VICAYA_EBC_VAULT_PATH",
    "~/MyFiles/2_Resources/Early Buddhist Connections",
)
DEFAULT_GRETIL_PATH = _env_path(
    "VICAYA_GRETIL_PATH",
    "~/MyFiles/2_Resources/gretil",
)
DEFAULT_SC_DATA_PATH = _env_path("VICAYA_SC_DATA_PATH")
DEFAULT_CBETA_PATH = _env_path("VICAYA_CBETA_PATH", "~/MyFiles/2_Resources/cbeta")
DEFAULT_84000_PATH = _env_path("VICAYA_84000_PATH", "~/MyFiles/2_Resources/84000")

# CST text-type suffix → label used in fallback citations.
_TEXT_TYPE_LABELS: dict[str, str] = {
    "mul": "mūla",
    "att": "aṭṭhakathā",
    "tik": "ṭīkā",
    "nrf": "non-canonical",
}

# Fallback prefix map for when sutta_info lookup is unavailable.
_PITAKA_PREFIX_MAP: dict[str, str] = {
    "vin": "Vinaya",
    "s01": "DN",
    "s02": "MN",
    "s03": "SN",
    "s04": "AN",
    "s05": "KN",
    "abh": "Abh",
    "e": "Extra",
}


@dataclass
class ScholarHit:
    """One OpenAlex work. `abstract` is reconstructed from the inverted index."""

    openalex_id: str
    title: str
    year: int | None
    authors: list[str]
    venue: str
    doi: str
    url: str
    is_oa: bool
    oa_url: str
    cited_by: int
    abstract: str
    matched_term: str
    # How many works the index holds for `matched_term`, from OpenAlex's own
    # `meta.count`. Without it a full page is indistinguishable from the whole
    # literature — the capped-set trap Hard Rule 13 names.
    term_total: int = 0


@dataclass
class VaultHit:
    path: str
    snippet: str
    line: int | None = None


@dataclass
class CanonHit:
    book_code: str
    paranum: str
    pali: str
    english: str


@dataclass
class Citation:
    machine: str
    human: str
    pitaka: str
    text_type: str
    paranum: str
    # True/False when the canon DB could be consulted, None when it could not
    # (no VICAYA_CANON_DB, or the book has no table there). False means the
    # reference is bogus — never cite it.
    paranum_exists: bool | None = None
    # The SuttaCentral number for the sutta `human` names, only when it differs
    # from the DPD code in `human` (issue #112). Readers, reviewers and web
    # sources mostly use this scheme; the canon table and `human` do not.
    suttacentral: str | None = None


@dataclass
class YouTubeHit:
    video_id: str
    title: str
    channel: str
    channel_id: str
    duration: float | None
    url: str
    tier: str = "probationary"  # trusted | probationary | excluded


@dataclass
class YouTubeTranscript:
    video_id: str
    lang: str
    is_auto: bool
    segments: list[dict]  # [{"start": float, "duration": float, "text": str}, ...]
    fetched: str  # ISO-8601 date


@dataclass
class EBCOverview:
    code: str
    path: str
    pts: str = ""
    titles: list[str] = None  # type: ignore[assignment]
    nikaya: list[str] = None  # type: ignore[assignment]
    chapter: list[str] = None  # type: ignore[assignment]
    themes: list[str] = None  # type: ignore[assignment]
    topics: list[str] = None  # type: ignore[assignment]
    training: list[str] = None  # type: ignore[assignment]
    formula: list[str] = None  # type: ignore[assignment]
    audience: list[str] = None  # type: ignore[assignment]
    teacher: list[str] = None  # type: ignore[assignment]
    parallels_agama: list[str] = None  # type: ignore[assignment]
    parallels_partial: list[str] = None  # type: ignore[assignment]


# ---------- Vault search ----------


def search_vault(
    query: str,
    vault: str = DEFAULT_VAULT_NAME,
    folder: str | None = None,
    limit: int = 20,
) -> list[VaultHit]:
    """Run `obsidian search:context` and parse JSON output.

    Returns up to `limit` hits, each with file path and a snippet of matching context.
    """
    cmd = [
        "obsidian",
        f"vault={vault}",
        "search:context",
        f"query={query}",
        "format=json",
    ]
    if folder:
        cmd.append(f"path={folder}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(
            f"obsidian CLI exited {result.returncode}: {(result.stderr or result.stdout).strip()}"
        )
    stdout = result.stdout.strip()
    if not stdout or stdout == "No matches found.":
        return []
    # The zero-hit sentinel can be preceded by an installer-update banner.
    if stdout.endswith("No matches found."):
        return []
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        # The desktop CLI sometimes prepends installer-update banners or
        # startup lines ("Loading updated app package…") before the JSON
        # (issue #68). A genuinely absent app surfaces as a non-zero exit
        # above, not here — so extract the JSON payload from any noise and
        # only fail if there is none.
        starts = [i for i in (stdout.find("{"), stdout.find("[")) if i != -1]
        ends = [i for i in (stdout.rfind("}"), stdout.rfind("]")) if i != -1]
        data = None
        if starts and ends and min(starts) < max(ends):
            try:
                data = json.loads(stdout[min(starts) : max(ends) + 1])
            except json.JSONDecodeError:
                data = None
        if data is None:
            first_line = stdout.splitlines()[0] if stdout.splitlines() else ""
            raise RuntimeError(
                "obsidian CLI returned non-JSON output — likely an "
                "installer-update banner or startup line (first line: "
                f"{first_line!r}). Update and restart the Obsidian app, or "
                "fall back to rg over $VICAYA_VAULT_PATH. If the app truly "
                "isn't running, the CLI exits non-zero instead of printing "
                "this."
            )
    hits: list[VaultHit] = []
    # Output shape: list of {file, matches: [{line, text}, ...]}
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                # Obsidian CLI uses 'file'; tolerate 'path' too.
                path = item.get("file") or item.get("path", "")
                matches = item.get("matches") or [
                    {"text": item.get("snippet", ""), "line": None}
                ]
                for m in matches:
                    hits.append(
                        VaultHit(
                            path=path, snippet=m.get("text", ""), line=m.get("line")
                        )
                    )
                    if len(hits) >= limit:
                        return hits
    return hits[:limit]


# ---------- Canon search ----------

_TAG_RE = _re.compile(r"<[^>]+>")
_WS_RE = _re.compile(r"\s+")


def _normalise_for_match(text: str) -> str:
    """Make canon text and queries comparable.

    CST rows embed TEI markup mid-phrase (`su<pb ed="V" n="1.0001" />taṃ`),
    store the niggahita as ṃ (queries often arrive with SuttaCentral's ṁ),
    and capitalise sentence-initial words. Raw LIKE silently misses all of
    these — "evaṃ me sutaṃ" matches 123 rows raw but 460 normalised.
    """
    return _clean_for_match(text).casefold()


def _clean_for_match(text: str) -> str:
    """`_normalise_for_match` without the case folding, for text to display."""

    text = unicodedata.normalize("NFC", text)
    text = _TAG_RE.sub("", text)
    text = text.replace("ṁ", "ṃ").replace("ŋ", "ṃ")
    return _WS_RE.sub(" ", text).strip()


def _match_normalised(text, needle: str) -> bool:
    """SQLite UDF: does `needle` (already normalised) occur in `text`?"""
    if not text:
        return False
    return needle in _normalise_for_match(str(text))


def _nearest_preceding_paranum(conn, table: str, row_id: int) -> str:
    """Continuation rows carry no paranum; the nearest preceding numbered
    row is the paragraph they belong to."""
    try:
        row = conn.execute(
            f"SELECT paranum FROM {table} "
            "WHERE id < ? AND paranum IS NOT NULL AND paranum != '' "
            "ORDER BY id DESC LIMIT 1",
            (row_id,),
        ).fetchone()
    except sqlite3.OperationalError:
        return ""
    return str(row[0]) if row and row[0] else ""


def _list_canon_tables(db_path: Path) -> list[str]:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [r[0] for r in rows]


def _resolve_books(books: list[str] | None, db_path: Path) -> list[str]:
    """Expand book specifiers to actual table names.

    Specifiers may be:
    - Exact table names (e.g. 's0101m_mul')
    - Prefix patterns ending in '*' (e.g. 's*' = all sutta tables, 's02*' = all MN tables)
    - None -> default to all sutta mula tables (`s*_mul`)
    """
    all_tables = _list_canon_tables(db_path)
    if books is None:
        return [t for t in all_tables if t.startswith("s") and t.endswith("_mul")]
    out: list[str] = []
    for spec in books:
        if "*" in spec or "?" in spec:
            out.extend(t for t in all_tables if fnmatch.fnmatchcase(t, spec))
        elif spec in all_tables:
            out.append(spec)
    # Dedupe, preserve order.
    seen: set[str] = set()
    result: list[str] = []
    for t in out:
        if t not in seen:
            seen.add(t)
            result.append(t)
    return result


def search_canon(
    query: str,
    books: list[str] | None = None,
    lang: Literal["pali", "english", "any"] = "pali",
    limit: int = 20,
    db_path: Path | None = None,
) -> list[CanonHit]:
    """Federated substring search across CST tables on normalised text.

    Matching strips TEI markup, folds niggahita variants (ṁ/ŋ → ṃ),
    collapses whitespace, and ignores case on both the query and the stored
    text, so multi-word phrases match across embedded `<pb/>` tags and
    SuttaCentral-spelled queries match CST storage. Hits on continuation
    rows (no paranum of their own) carry the nearest preceding paranum —
    the paragraph they belong to — ready for `resolve_citation`.

    `lang` controls which column(s) are searched. Returns up to `limit`
    hits. The default book set (`s*_mul`, ~85k rows) scans in ~2-3s.
    """
    db_path = db_path or DEFAULT_CANON_DB
    if db_path is None or not db_path.exists():
        return []
    tables = _resolve_books(books, db_path)
    if not tables:
        return []

    if lang == "any":
        cols = ["pali_text", "english_translation"]
    elif lang == "pali":
        cols = ["pali_text"]
    elif lang == "english":
        cols = ["english_translation"]
    else:
        raise ValueError(f"unknown lang: {lang}")

    needle = _normalise_for_match(query)
    if not needle:
        return []
    hits: list[CanonHit] = []
    with sqlite3.connect(db_path) as conn:
        conn.create_function("vicaya_match", 2, _match_normalised, deterministic=True)
        for table in tables:
            where = " OR ".join(f"vicaya_match({c}, ?)" for c in cols)
            sql = (
                f"SELECT id, paranum, pali_text, english_translation "
                f"FROM {table} WHERE {where} LIMIT ?"
            )
            remaining = limit - len(hits)
            if remaining <= 0:
                break
            params = [needle] * len(cols) + [remaining]
            try:
                rows = conn.execute(sql, params).fetchall()
            except sqlite3.OperationalError:
                continue
            for row_id, paranum, pali, english in rows:
                paranum_str = str(paranum or "")
                if not paranum_str:
                    paranum_str = _nearest_preceding_paranum(conn, table, row_id)
                hits.append(
                    CanonHit(
                        book_code=table,
                        paranum=paranum_str,
                        pali=_strip_xml(pali or ""),
                        english=_strip_xml(english or ""),
                    )
                )
                if len(hits) >= limit:
                    break
    return hits


# ---------- Citation resolution ----------

# sutta_info's cst_paranum is not a usable paranum→sutta map for these stems:
# Khp's paranums restart per sutta (cst_paranum stores the sutta index, not a
# paragraph number), and Snp's entries have gaps (many suttas stored with an
# empty cst_paranum), so nearest-preceding lookup silently mislabels. The two
# Jātaka tables are the same case (issue #125): the second lists 27 of its ~110
# jātakas, so "para 57" resolved to JA527 although the verse sits in JA521, and
# every paragraph past the last row read as JA545.
_SUTTA_INFO_UNRELIABLE_STEMS = {"s0501m", "s0505m", "s0513m", "s0514m"}

_HEADING_RENDS = ("chapter", "title", "subhead")


def _nearest_heading(
    conn, table: str, rends: tuple[str, ...], lo: int, hi: int
) -> tuple[int, str] | None:
    """Nearest row with rend in `rends` and lo < id < hi, scanning backwards."""
    marks = ",".join("?" for _ in rends)
    sql = (
        f"SELECT id, pali_text FROM {table} "
        f"WHERE id > ? AND id < ? AND rend IN ({marks}) "
        f"ORDER BY id DESC LIMIT 1"
    )
    row = conn.execute(sql, (lo, hi, *rends)).fetchone()
    if not row:
        return None
    return row[0], _strip_xml(row[1] or "").strip()


def _canon_heading_lookup(
    book_code: str, paranum_int: int, canon_db: Path | None
) -> dict | None:
    """Name a citation from the canon table's own book/heading rows.

    Returns `{"book": str, "sections": [str], "candidates": [str]}`.
    `sections` is the chapter→title→subhead chain above the paranum's row
    when the paranum occurs exactly once in the book. When it repeats
    (books like Khp and Paṭisambhidāmagga restart numbering per section),
    `candidates` lists the nearest heading of each occurrence instead, so
    the caller can flag the ambiguity rather than guess.
    """
    if canon_db is None or not canon_db.exists():
        return None
    try:
        with sqlite3.connect(canon_db) as conn:
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (book_code,),
            ).fetchone()
            if not exists:
                return None
            book_row = conn.execute(
                f"SELECT pali_text FROM {book_code} WHERE rend='book' LIMIT 1"
            ).fetchone()
            if not book_row:
                # A few books (e.g. Milindapañha) carry their title as the
                # first chapter row instead of a book row.
                book_row = conn.execute(
                    f"SELECT pali_text FROM {book_code} "
                    f"WHERE rend='chapter' ORDER BY id LIMIT 1"
                ).fetchone()
            book = _strip_xml(book_row[0] or "").strip() if book_row else ""
            ids = [
                r[0]
                for r in conn.execute(
                    f"SELECT id FROM {book_code} "
                    f"WHERE paranum=? OR CAST(paranum AS INTEGER)=? ORDER BY id",
                    (str(paranum_int), paranum_int),
                ).fetchall()
            ]
            if not ids:
                if not book:
                    return None
                # Defensive: resolve_citation guards this case up front via
                # _canon_paranum_exists, so a book-only label should no longer
                # be reachable for a paranum with no row.
                return {"book": book, "sections": [], "candidates": []}
            if len(ids) > 1:
                candidates: list[str] = []
                for rid in ids:
                    h = _nearest_heading(conn, book_code, _HEADING_RENDS, -1, rid)
                    if (
                        h
                        and h[1]
                        and h[1] != book
                        and (not candidates or candidates[-1] != h[1])
                    ):
                        candidates.append(h[1])
                return {"book": book, "sections": [], "candidates": candidates}
            rid = ids[0]
            sections: list[str] = []
            lo = -1
            for rend in _HEADING_RENDS:
                h = _nearest_heading(conn, book_code, (rend,), lo, rid)
                if h:
                    lo = h[0]
                    if h[1] and h[1] != book:
                        sections.append(h[1])
            return {"book": book, "sections": sections, "candidates": []}
    except sqlite3.Error:
        return None


def _canon_paranum_exists(
    book_code: str, paranum_int: int, canon_db: Path | None
) -> bool | None:
    """Does `paranum_int` actually have a row in the book's canon table?

    Returns None for "cannot tell" — no canon DB configured, or the book has
    no table there — so callers can distinguish an unverifiable citation from
    a bogus one. Every naming path in `resolve_citation` resolves by *nearest
    preceding* heading or paranum, so without this check a paranum that
    exists nowhere still produces a confident-looking reference.
    """
    count = _canon_paranum_count(book_code, paranum_int, canon_db)
    return None if count is None else count > 0


def _canon_paranum_count(
    book_code: str, paranum_int: int, canon_db: Path | None
) -> int | None:
    """How many rows of the book's canon table carry `paranum_int`?

    More than one means the book restarts its numbering (verses per jātaka,
    paragraphs per saṃyutta), so the number alone names no single sutta.
    Returns None when the count cannot be taken.
    """
    if canon_db is None or not canon_db.exists():
        return None
    try:
        with sqlite3.connect(canon_db) as conn:
            table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (book_code,),
            ).fetchone()
            if not table:
                return None
            row = conn.execute(
                f"SELECT COUNT(*) FROM {book_code} "
                f"WHERE paranum=? OR CAST(paranum AS INTEGER)=?",
                (str(paranum_int), paranum_int),
            ).fetchone()
    except sqlite3.Error:
        return None
    return int(row[0])


def _dpd_code_for_sutta_name(
    stem: str, cst_type: str, heading: str, db_path: Path | None
) -> tuple[str, str] | None:
    """Match a canon heading text against sutta_info.cst_sutta for a book.

    Returns (dpd_code, sutta_name) e.g. ('SNP29', 'Subhāsitasuttaṃ'), or None.
    """
    if db_path is None or not db_path.exists():
        return None
    pattern = f"%{stem}.{cst_type}%"
    sql = """
        SELECT dpd_code, cst_sutta
        FROM sutta_info
        WHERE cst_file LIKE ?
          AND TRIM(cst_sutta) = ?
        ORDER BY LENGTH(dpd_code) ASC
        LIMIT 1
    """
    try:
        with sqlite3.connect(db_path) as conn:
            row = conn.execute(sql, (pattern, heading)).fetchone()
    except sqlite3.Error:
        return None
    if not row:
        return None
    dpd_code, raw_sutta = row
    sutta_name = _re.sub(r"^\d+\.\s+", "", raw_sutta or "").strip()
    return dpd_code, sutta_name


def _book_code_parts(book_code: str) -> tuple[str, str]:
    """Split 's0202m_mul' → ('s0202m', 'mul'). Returns ('', '') on no match."""
    for tt in _TEXT_TYPE_LABELS:
        suffix = f"_{tt}"
        if book_code.endswith(suffix):
            return book_code[: -len(suffix)], tt
    return book_code, ""


def _lookup_sutta_info(
    cst_stem: str, cst_type: str, paranum_int: int, db_path: Path
) -> tuple[str, str] | None:
    """Query sutta_info for the DPD code and sutta name at a given paranum.

    Returns (dpd_code, sutta_name) e.g. ('MN60', 'Apaṇṇakasuttaṃ'), or None.
    Prefers single-sutta entries (shortest dpd_code) over book-range entries.
    """
    if not db_path.exists():
        return None
    pattern = f"%{cst_stem}.{cst_type}%"
    sql = """
        SELECT dpd_code, cst_sutta
        FROM sutta_info
        WHERE cst_file LIKE ?
          AND CAST(cst_paranum AS INTEGER) <= ?
        ORDER BY CAST(cst_paranum AS INTEGER) DESC, LENGTH(dpd_code) ASC
        LIMIT 1
    """
    try:
        with sqlite3.connect(db_path) as conn:
            row = conn.execute(sql, (pattern, paranum_int)).fetchone()
    except sqlite3.Error:
        return None
    if not row:
        return None
    dpd_code, raw_sutta = row
    # Strip leading ordinal: "10. Apaṇṇakasuttaṃ" → "Apaṇṇakasuttaṃ"
    sutta_name = _re.sub(r"^\d+\.\s+", "", raw_sutta or "").strip()
    return dpd_code, sutta_name


def _fallback_human(stem: str, text_type: str, paranum: str) -> tuple[str, str]:
    """Produce a fallback (human_label, pitaka) when sutta_info is unavailable."""
    matched_prefix = ""
    nikaya_label = ""
    pitaka_label = ""
    for prefix, label in _PITAKA_PREFIX_MAP.items():
        if stem.startswith(prefix) and len(prefix) > len(matched_prefix):
            matched_prefix = prefix
            if prefix.startswith("s") and len(prefix) > 1:
                nikaya_label = label
                pitaka_label = "Sutta"
            elif prefix == "vin":
                pitaka_label = "Vinaya"
            elif prefix == "abh":
                pitaka_label = "Abhidhamma"
            elif prefix == "e":
                pitaka_label = "Extra"
    rest = stem[len(matched_prefix) :] if matched_prefix else stem
    digits = ""
    for ch in rest:
        if ch.isdigit():
            digits += ch
        else:
            break
    short_label = nikaya_label or pitaka_label or "?"
    book_num = digits or rest or ""
    core = (
        f"{short_label} {book_num} §{paranum}"
        if book_num
        else f"{short_label} §{paranum}"
    )
    tt_label = _TEXT_TYPE_LABELS.get(text_type, "")
    human = f"{core} ({tt_label})" if tt_label and tt_label != "mūla" else core
    return human, pitaka_label or "Unknown"


def _normalise_code(code: str) -> str:
    return _re.sub(r"\s+", "", code).upper()


def _suttacentral_number(human: str, db_path: Path | None) -> str | None:
    """The SuttaCentral code of the sutta a `human` label starts with, if it differs.

    `sutta_info` carries both numberings per sutta. The label's first token is
    the DPD code (`AN3.66`); the row with that dpd_code gives its `sc_code`
    (`AN3.65`). Returns None when they agree, the label starts with no DPD
    code (commentary and book-level labels), or the db is unavailable.
    """
    if db_path is None or not db_path.exists():
        return None
    token = human.split(" ", 1)[0]
    try:
        with sqlite3.connect(db_path) as conn:
            row = conn.execute(
                "SELECT sc_code FROM sutta_info WHERE dpd_code=? LIMIT 1", (token,)
            ).fetchone()
    except sqlite3.Error:
        return None
    sc = (row[0] if row else "") or ""
    if not sc:
        return None
    a, b = _normalise_code(sc), _normalise_code(token)
    # "SN45" and "SN45.1" are one sutta at two levels of detail, not two numberings.
    if a == b or a.startswith(b + ".") or b.startswith(a + "."):
        return None
    return sc


def sutta_numbers(code: str, dpd_db: Path | None = None) -> dict:
    """Every sutta that `code` names in the DPD scheme or the SuttaCentral one.

    The two schemes collide: `AN3.65` is Kesamutti in SuttaCentral and
    Sarabha in the DPD/CST scheme, so a reviewer's number and a canon number
    differ without either being wrong. Each match says which scheme the input
    matched, with both codes, so the caller can pick by sutta name (#112).
    """
    db_path = dpd_db or DEFAULT_DPD_DB
    if db_path is None or not db_path.exists():
        return {"ok": False, "error": "VICAYA_DPD_DB is not set or missing"}
    wanted = _normalise_code(code)
    sql = """
        SELECT dpd_code, sc_code, cst_sutta, sc_eng_sutta, cst_file, cst_paranum
        FROM sutta_info
        WHERE REPLACE(UPPER(dpd_code), ' ', '') = ?
           OR REPLACE(UPPER(sc_code), ' ', '') = ?
        ORDER BY dpd_code
    """
    try:
        with sqlite3.connect(db_path) as conn:
            rows = conn.execute(sql, (wanted, wanted)).fetchall()
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"sutta_info query failed: {exc}"}
    matches = []
    for dpd, sc, cst_sutta, eng, cst_file, cst_paranum in rows:
        as_dpd = _normalise_code(dpd) == wanted
        as_sc = _normalise_code(sc or "") == wanted
        table = _re.match(r"romn/(.+)\.(mul|att|tik)\.xml", cst_file or "")
        matches.append(
            {
                "matched_as": "both"
                if as_dpd and as_sc
                else "dpd"
                if as_dpd
                else "suttacentral",
                "dpd_code": dpd,
                "suttacentral": sc or None,
                "name": _re.sub(r"^\d+\.\s+", "", cst_sutta or "").strip() or None,
                "english": eng or None,
                "canon_table": f"{table.group(1)}_{table.group(2)}" if table else None,
                "cst_paranum": cst_paranum or None,
            }
        )
    return {"ok": True, "code": code, "matches": matches}


def resolve_citation(
    book_code: str,
    paranum: str,
    dpd_db: Path | None = None,
    canon_db: Path | None = None,
) -> Citation:
    """`_resolve_citation_core` plus the SuttaCentral number when it differs."""
    citation = _resolve_citation_core(book_code, paranum, dpd_db, canon_db)
    citation.suttacentral = _suttacentral_number(
        citation.human, dpd_db or DEFAULT_DPD_DB
    )
    return citation


def _resolve_citation_core(
    book_code: str,
    paranum: str,
    dpd_db: Path | None = None,
    canon_db: Path | None = None,
) -> Citation:
    """Map a CST table name + paranum to a human-readable reference.

    Uses the sutta_info table in dpd.db for precise sutta names and DPD codes.
    For books sutta_info doesn't cover (Vism, abh*, KN exegetical texts) or
    covers unreliably (Khp, Snp), names the citation from the canon table's
    own book/heading rows instead, mapping the heading back to a DPD code
    when possible. Falls back to a basic label when both DBs are unavailable.

    Examples:
        ('s0202m_mul', '97')   → 'MN60 Apaṇṇakasuttaṃ para 97'
        ('s0505m_mul', '452')  → 'SNP29 Subhāsitasuttaṃ para 452'
        ('e0101n_mul', '176')  → 'Extra 0101 §176 — Visuddhimaggo,
                                  8. Anussatikammaṭṭhānaniddeso, Maraṇassatikathā'
        ('s0202a_att', '92')   → 'MNa60 para 92'
    """
    machine = f"{book_code}:{paranum}"
    stem, text_type = _book_code_parts(book_code)
    if not text_type:
        raise ValueError(
            f"resolve-citation expects a CST table name (e.g. 's0202m_mul'), "
            f"not a DPD/GUI code like {book_code!r}. "
            f"Run: uv run tools/research_sources.py lookup-book {book_code!r}"
        )
    db_path = dpd_db or DEFAULT_DPD_DB

    # Parse paranum: may be "97", "97-99", or "_subhead" etc.
    exists: bool | None = None
    para_match = _re.match(r"(\d+)(?:-(\d+))?", paranum)
    if para_match:
        first_para = int(para_match.group(1))
        para_display = paranum.replace("-", "–")  # en-dash for ranges

        tt_label = _TEXT_TYPE_LABELS.get(text_type, text_type)

        # Every naming path below resolves by nearest *preceding* heading or
        # sutta_info row, so none of them can tell "this paranum exists" from
        # "this paranum is somewhere after a heading I recognise". Check the
        # book's own table once, up front, and refuse to name a paranum that
        # has no row rather than interpolating a plausible-looking label.
        row_count = _canon_paranum_count(
            book_code, first_para, canon_db or DEFAULT_CANON_DB
        )
        exists = None if row_count is None else row_count > 0
        # A number found in several rows names no single sutta, so the
        # sutta_info shortcut below (nearest earlier cst_paranum) would pick
        # one at random. Skip it and let the heading lookup list the candidates.
        restarts = row_count is not None and row_count > 1
        if exists is False:
            base, pitaka = _fallback_human(stem, text_type, para_display)
            return Citation(
                machine=machine,
                human=(
                    f"{base} — NO SUCH PARANUM: {book_code} has no row for "
                    f"paranum {para_display}; do not cite this reference. "
                    f"Search the book for the passage you mean, or check the "
                    f"book code with lookup-book."
                ),
                pitaka=pitaka,
                text_type=tt_label,
                paranum=paranum,
                paranum_exists=False,
            )

        if (
            db_path is not None
            and not restarts
            and text_type == "mul"
            and stem not in _SUTTA_INFO_UNRELIABLE_STEMS
        ):
            result = _lookup_sutta_info(stem, "mul", first_para, db_path)
            if result:
                dpd_code, sutta_name = result
                human = f"{dpd_code} {sutta_name} para {para_display}"
                return Citation(
                    machine=machine,
                    human=human,
                    pitaka="Sutta",
                    text_type=tt_label,
                    paranum=paranum,
                    paranum_exists=exists,
                )

        elif db_path is not None and not restarts and text_type in ("att", "tik"):
            # Derive sutta from the mūla equivalent (same stem, replace a→m or t→m)
            mula_stem = stem[:-1] + "m" if stem[-1] in ("a", "t") else stem
            result = _lookup_sutta_info(mula_stem, "mul", first_para, db_path)
            if result:
                dpd_code, _ = result
                suffix = "a" if text_type == "att" else "t"
                nikaya = _re.match(r"([A-Z]+)", dpd_code)
                sutta_num = dpd_code[len(nikaya.group(1)) :] if nikaya else ""
                commentary_code = (
                    f"{nikaya.group(1)}{suffix}{sutta_num}"
                    if nikaya
                    else f"{dpd_code}{suffix}"
                )
                human = f"{commentary_code} para {para_display}"
                return Citation(
                    machine=machine,
                    human=human,
                    pitaka="Commentary",
                    text_type=tt_label,
                    paranum=paranum,
                    paranum_exists=exists,
                )

        canon = _canon_heading_lookup(
            book_code, first_para, canon_db or DEFAULT_CANON_DB
        )
        if canon:
            base, pitaka = _fallback_human(stem, text_type, para_display)
            if canon["candidates"]:
                shown = canon["candidates"][:3]
                more = len(canon["candidates"]) - len(shown)
                near = " / ".join(shown) + (f" +{more} more" if more > 0 else "")
                human = (
                    f"{base} — {canon['book']}; paranum repeats per section, "
                    f"near: {near}"
                )
                return Citation(
                    machine=machine,
                    human=human,
                    pitaka=pitaka,
                    text_type=tt_label,
                    paranum=paranum,
                    paranum_exists=exists,
                )
            if text_type == "mul":
                for heading in reversed(canon["sections"]):
                    hit = _dpd_code_for_sutta_name(stem, "mul", heading, db_path)
                    if hit:
                        dpd_code, sutta_name = hit
                        human = f"{dpd_code} {sutta_name} para {para_display}"
                        return Citation(
                            machine=machine,
                            human=human,
                            pitaka="Sutta",
                            text_type=tt_label,
                            paranum=paranum,
                            paranum_exists=exists,
                        )
            parts = ", ".join(p for p in [canon["book"], *canon["sections"]] if p)
            if parts:
                human = f"{base} — {parts}"
                return Citation(
                    machine=machine,
                    human=human,
                    pitaka=pitaka,
                    text_type=tt_label,
                    paranum=paranum,
                    paranum_exists=exists,
                )

    # Fallback
    human, pitaka = _fallback_human(stem, text_type, paranum)
    return Citation(
        machine=machine,
        human=human,
        paranum_exists=exists,
        pitaka=pitaka,
        text_type=_TEXT_TYPE_LABELS.get(text_type, ""),
        paranum=paranum,
    )


# ---------- YouTube search + transcripts ----------

DEFAULT_CHANNELS_FILE = _REPO_ROOT / "data" / "youtube_channels.md"
DEFAULT_YT_CACHE = _REPO_ROOT / "data" / "youtube_cache"


def load_channel_allowlist(
    path: Path = DEFAULT_CHANNELS_FILE,
) -> dict[str, list[dict]]:
    """Parse the channel allowlist Markdown into three tier lists.

    Returns `{"trusted": [...], "probationary": [...], "excluded": [...]}` where
    each entry is `{"name": str, "channel_id": str | ""}`. Entries in the file
    look like `- Display Name` or `- Display Name | UCxxxxxxxxxxxxxxxxxxxxxx`.
    Unknown headings are ignored; missing file returns empty lists.
    """
    tiers: dict[str, list[dict]] = {"trusted": [], "probationary": [], "excluded": []}
    if not path.exists():
        return tiers
    current: str | None = None
    in_fence = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            heading = line[3:].strip().lower()
            current = heading if heading in tiers else None
            continue
        if current is None or not line.startswith("- "):
            continue
        body = line[2:].strip()
        if "|" in body:
            name, cid = (s.strip() for s in body.split("|", 1))
        else:
            name, cid = body, ""
        if name:
            tiers[current].append({"name": name, "channel_id": cid})
    return tiers


def _classify_channel(
    channel: str, channel_id: str, allowlist: dict[str, list[dict]]
) -> str:
    """Return tier for a hit. New channels default to 'probationary'."""
    name_lc = (channel or "").strip().lower()
    cid = (channel_id or "").strip()
    for tier in ("excluded", "trusted", "probationary"):
        for entry in allowlist.get(tier, []):
            ename = (entry.get("name") or "").strip().lower()
            ecid = (entry.get("channel_id") or "").strip()
            if ecid and cid and ecid == cid:
                return tier
            if ename and name_lc and ename == name_lc:
                return tier
    return "probationary"


def search_youtube(
    query: str,
    channels: dict[str, list[dict]] | None = None,
    limit: int = 20,
) -> list[YouTubeHit]:
    """Search YouTube via `yt-dlp ytsearchN:`.

    Queries should be in English with Pāḷi sutta names + numeric references as
    anchor terms (see SKILL.md). Channels in the `excluded` tier are filtered
    out; `trusted` and `probationary` pass through with their tier on the hit.

    Pass `channels=load_channel_allowlist()` explicitly or let the helper load
    the default file. Pass `channels={}` to disable filtering entirely.
    """
    allowlist = channels if channels is not None else load_channel_allowlist()
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--no-warnings",
        "--print",
        "%(id)s|||%(title)s|||%(channel)s|||%(channel_id)s|||%(duration)s",
        f"ytsearch{int(limit)}:{query}",
    ]
    # An empty list must mean "no videos found". A failed or hung yt-dlp is an
    # error: returning [] logged a broken host as a search with no hits (#164).
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(
            "search-youtube: yt-dlp timed out after 120 s; YouTube is "
            "unavailable, which is not the same as no videos found"
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"search-youtube: yt-dlp could not run ({exc}); YouTube is unavailable"
        ) from exc
    if result.returncode != 0:
        tail = " | ".join((result.stderr or "").strip().splitlines()[-3:])
        raise ValueError(
            f"search-youtube: yt-dlp exited {result.returncode} "
            f"({tail or 'no error text'}); YouTube is unavailable, which is "
            "not the same as no videos found"
        )
    hits: list[YouTubeHit] = []
    for line in result.stdout.splitlines():
        parts = line.split("|||")
        if len(parts) < 5:
            continue
        vid, title, channel, channel_id, duration = parts[:5]
        if not vid:
            continue
        try:
            dur = float(duration) if duration and duration != "NA" else None
        except ValueError:
            dur = None
        tier = _classify_channel(channel, channel_id, allowlist)
        if tier == "excluded":
            continue
        hits.append(
            YouTubeHit(
                video_id=vid,
                title=title,
                channel=channel,
                channel_id=channel_id,
                duration=dur,
                url=f"https://youtu.be/{vid}",
                tier=tier,
            )
        )
    return hits


def fetch_youtube_transcript(
    video_id: str,
    cache_dir: Path = DEFAULT_YT_CACHE,
    languages: tuple[str, ...] = ("en",),
) -> YouTubeTranscript | None:
    """Fetch a YouTube transcript, caching to disk.

    Returns the cached transcript if `<cache_dir>/<video_id>.json` exists;
    otherwise fetches via `youtube-transcript-api` and writes the cache.

    Returns `None` if the video has no transcript in any requested language.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{video_id}.json"
    if cache_file.exists():
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        return YouTubeTranscript(**data)

    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        return None

    api = YouTubeTranscriptApi()
    try:
        fetched_list = api.list(video_id)
        # Prefer human-uploaded over auto-generated, in language preference order.
        chosen = None
        is_auto = False
        for lang in languages:
            try:
                chosen = fetched_list.find_manually_created_transcript([lang])
                is_auto = False
                break
            except Exception:
                pass
        if chosen is None:
            for lang in languages:
                try:
                    chosen = fetched_list.find_generated_transcript([lang])
                    is_auto = True
                    break
                except Exception:
                    pass
        if chosen is None:
            return None
        snippets = chosen.fetch()
        segments = [
            {"start": s.start, "duration": s.duration, "text": s.text} for s in snippets
        ]
        lang_code = getattr(chosen, "language_code", languages[0])
    except Exception:
        return None

    import datetime as _dt

    transcript = YouTubeTranscript(
        video_id=video_id,
        lang=lang_code,
        is_auto=is_auto,
        segments=segments,
        fetched=_dt.date.today().isoformat(),
    )
    from dataclasses import asdict

    cache_file.write_text(
        json.dumps(asdict(transcript), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return transcript


# ---------- EBC (Early Buddhist Connections) vault ----------

# Nikāya prefixes seen in EBC sutta codes. Used to locate the overview-card
# directory `+Suttas/Overviews Suttas/<NIK>/`. Longest prefixes first so
# `THAG` is matched before `T`.
_EBC_NIKAYA_PREFIXES: tuple[str, ...] = (
    "PDHP",
    "THAG",
    "THIG",
    "SNP",
    "DHP",
    "ITI",
    "MN",
    "DN",
    "SN",
    "AN",
    "UD",
    "MA",
    "DA",
    "EA",
    "SA",
    "T",
)

# Āgama nikāya → (Dhamma-pearls folder stem, BDK folder stem or None).
# Longest prefixes must be checked first (handled by _EBC_NIKAYA_PREFIXES order).
_AGAMA_FOLDER_MAP: dict[str, tuple[str, str | None]] = {
    "MA": ("ma-patton", "ma-bdk"),
    "DA": ("da-patton", "da-bdk"),
    "EA": ("ea-patton", None),
    "SA": ("sa-patton", None),
    "T": ("t-patton", None),
}


def _normalise_sutta_code(s: str) -> str:
    """`mn 10`, `MN-10`, `mn10` → `MN10`. Idempotent on already-normalised codes."""
    return s.strip().upper().replace(" ", "").replace("-", "").replace("_", "")


def _ebc_nikaya_for(code: str) -> str | None:
    for prefix in _EBC_NIKAYA_PREFIXES:
        if code.startswith(prefix):
            return prefix
    return None


def _find_ebc_overview_path(code: str, vault: Path) -> Path | None:
    nik = _ebc_nikaya_for(code)
    if not nik:
        return None
    base = vault / "+Suttas" / "Overviews Suttas" / nik
    if not base.exists():
        return None
    for match in base.rglob(f"{code}.md"):
        return match
    return None


def _parse_ebc_yaml(text: str) -> dict[str, str | list[str]]:
    """Parse the leading `---\\n...\\n---` block.

    Supports scalar `key: "value"` and one-level lists rendered as
    `key:\\n  - "a"\\n  - "b"`. Strips surrounding quotes. Skips everything else.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: dict[str, str | list[str]] = {}
    current_key: str | None = None
    current_list: list[str] | None = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("  - "):
            if current_list is not None:
                current_list.append(line[4:].strip().strip('"').strip("'"))
            continue
        if current_list is not None and current_key is not None:
            out[current_key] = current_list
            current_list = None
            current_key = None
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if val == "":
            current_key = key
            current_list = []
        else:
            out[key] = val.strip('"').strip("'")
    if current_list is not None and current_key is not None:
        out[current_key] = current_list
    return out


def _split_parallel_refs(raw: str) -> list[str]:
    """Extract sutta codes from a `parallels_*` value like
    `"[[EA12.1]]; [[MA98]], [[MA31]]"`. Returns a de-duplicated list preserving order.
    """
    if not raw:
        return []
    out: list[str] = []
    seen: set[str] = set()
    buf = ""
    for ch in raw:
        if ch == "[":
            buf = ""
        elif ch == "]":
            ref = buf.strip()
            if ref and ref not in seen:
                seen.add(ref)
                out.append(ref)
            buf = ""
        else:
            buf += ch
    if not out:
        for token in raw.replace(";", ",").split(","):
            ref = token.strip().strip("[]")
            if ref and ref not in seen:
                seen.add(ref)
                out.append(ref)
    return out


def _as_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if str(x).strip()]
    s = str(v).strip()
    return [s] if s else []


def get_ebc_overview(
    code: str,
    vault: Path | None = DEFAULT_EBC_VAULT_PATH,
) -> EBCOverview | None:
    """Return the structured overview card for an EBC sutta, or None if missing."""
    if vault is None:
        return None
    normalised = _normalise_sutta_code(code)
    # "Sn N.N" (mixed case, no trailing p) is ambiguous — Saṃyutta or Suttanipāta.
    # Extract the raw prefix before uppercasing; try SNP first when ambiguous,
    # mirroring the same logic in _normalise_citation.
    raw_m = _re.match(r"^([A-Za-z]+)", "".join(code.split()))
    raw_p = raw_m.group(1) if raw_m else ""
    if raw_p.lower() == "sn" and raw_p != "SN" and normalised.startswith("SN"):
        candidates = [f"SNP{normalised[2:]}", normalised]
    else:
        candidates = [normalised]
    for candidate in candidates:
        path = _find_ebc_overview_path(candidate, vault)
        if path is not None:
            yaml = _parse_ebc_yaml(path.read_text(encoding="utf-8"))
            return EBCOverview(
                code=str(yaml.get("sutta_code") or candidate),
                path=str(path),
                pts=str(yaml.get("sutta_pts") or ""),
                titles=_as_list(yaml.get("sutta_title")),
                nikaya=_as_list(yaml.get("nikaya")),
                chapter=_as_list(yaml.get("sutta_chapter")),
                themes=_as_list(yaml.get("sutta_theme")),
                topics=_as_list(yaml.get("sutta_topic")),
                training=_as_list(yaml.get("sutta_training")),
                formula=_as_list(yaml.get("sutta_formula")),
                audience=_as_list(yaml.get("sutta_audience")),
                teacher=_as_list(yaml.get("sutta_teacher")),
                parallels_agama=_split_parallel_refs(
                    str(yaml.get("parallels_agama") or "")
                ),
                # EBC frontmatter uses the (sic) key `parallels_partilal`.
                parallels_partial=_split_parallel_refs(
                    str(yaml.get("parallels_partilal") or "")
                ),
            )
    return None


def _find_agama_path(code: str, vault: Path) -> tuple[Path | None, str]:
    """Return (path, translator_label) for an Āgama code like MA98, EA12.1, SA104.

    Tries Patton (Dhamma pearls) first, then BDK. For SA sub-numbered refs
    (e.g. SA1.167) also checks sa-patton-1 where dots become underscores.
    Returns (None, "") when no file exists on disk.
    """
    nik = _ebc_nikaya_for(code)
    if nik not in _AGAMA_FOLDER_MAP:
        return None, ""
    code_lower = code.lower()
    agama_root = vault / "+Suttas" / "Sutta Texts"
    patton_stem, bdk_stem = _AGAMA_FOLDER_MAP[nik]

    candidates: list[tuple[Path, str]] = [
        (
            agama_root
            / "Agamas Dhamma pearls"
            / patton_stem
            / f"{code_lower}-patton.md",
            "Patton",
        ),
    ]
    if nik == "SA" and "." in code_lower:
        code_underscore = code_lower.replace(".", "_")
        candidates.append(
            (
                agama_root
                / "Agamas Dhamma pearls"
                / "sa-patton-1"
                / f"{code_underscore}-unknown.md",
                "Patton",
            )
        )
    if bdk_stem:
        candidates.append(
            (
                agama_root / "Agamas BDK" / bdk_stem / f"{code_lower}-bdk.md",
                "BDK",
            )
        )
    for path, translator in candidates:
        if path.exists():
            return path, translator
    return None, ""


def get_agama_texts(
    sutta_code: str,
    vault: Path | None = DEFAULT_EBC_VAULT_PATH,
    max_parallels: int = 5,
) -> dict:
    """Fetch Āgama parallel translations for a sutta.

    Calls get_ebc_overview(), then resolves each parallels_agama code to its
    Patton or BDK file and reads the full text. Returns a dict with:
      sutta_code, parallels_found (list of dicts), parallels_missing (list of codes).
    Codes with no file on disk appear in parallels_missing — never silently dropped.
    """
    if vault is None or not vault.exists():
        return {
            "sutta_code": sutta_code,
            "parallels_found": [],
            "parallels_missing": [],
            "error": "EBC vault not configured",
        }
    # An Āgama code asked for directly (MA211) names a text on disk of its own;
    # its overview note only lists that text's parallels, so reading the
    # overview alone returned nothing while the file existed.
    own_code = _normalise_sutta_code(sutta_code)
    own_path, own_translator = _find_agama_path(own_code, vault)
    found: list[dict] = []
    if own_path is not None:
        found.append(
            {
                "code": own_code,
                "path": str(own_path),
                "translator": own_translator,
                "text": own_path.read_text(encoding="utf-8"),
            }
        )
    overview = get_ebc_overview(sutta_code, vault=vault)
    if overview is None:
        if found:
            return {
                "sutta_code": own_code,
                "parallels_found": found,
                "parallels_missing": [],
            }
        return {
            "sutta_code": sutta_code,
            "parallels_found": [],
            "parallels_missing": [],
            "error": f"no EBC overview for {sutta_code!r}",
        }
    missing: list[str] = []
    for code in (overview.parallels_agama or [])[:max_parallels]:
        path, translator = _find_agama_path(code, vault)
        if path is None:
            missing.append(code)
        else:
            found.append(
                {
                    "code": code,
                    "path": str(path),
                    "translator": translator,
                    "text": path.read_text(encoding="utf-8"),
                }
            )
    return {
        "sutta_code": overview.code,
        "parallels_found": found,
        "parallels_missing": missing,
    }


def search_ebc(
    query: str,
    folder: str | None = None,
    vault: Path | None = DEFAULT_EBC_VAULT_PATH,
    limit: int = 20,
) -> list[VaultHit]:
    """Recursive fixed-string grep across the EBC vault (markdown files only).

    Uses `grep -rn -F --include='*.md'` so no ripgrep dependency. ~40ms on
    the full 22k-file vault for a typical Pāḷi query.
    """
    if vault is None or not vault.exists():
        return []
    root = vault / folder if folder else vault
    if not root.exists():
        return []
    cmd = [
        "grep",
        "-rn",
        "-F",
        "-a",
        "--include=*.md",
        "--",
        query,
        str(root),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    # grep exits 1 when there are no matches; only treat >1 as an error.
    if result.returncode > 1:
        return []
    hits: list[VaultHit] = []
    for line in result.stdout.splitlines():
        # `path:line:text` — `grep -n` always emits two colons before the text.
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        path, lineno, text = parts
        snippet = text.strip()
        if len(snippet) > 300:
            snippet = snippet[:297] + "..."
        try:
            line_int: int | None = int(lineno)
        except ValueError:
            line_int = None
        hits.append(VaultHit(path=path, snippet=snippet, line=line_int))
        if len(hits) >= limit:
            break
    return hits


# ---------- Sanskrit (GRETIL) search ----------


def search_sanskrit(
    query: str,
    folder: str | None = None,
    path: Path | None = None,
    limit: int = 20,
    centre: bool = False,
) -> list[VaultHit]:
    """Fixed-string grep across the local GRETIL corpus (.htm files, Unicode IAST).

    A snippet is the first 300 characters of the line, which can miss a match
    further on; `centre=True` returns the text around the match instead.

    Use `Path(hit.path).stem` to derive the text name from the file path
    (e.g. `avs___u.htm` → `avs___u`). Files contain IAST text with light HTML
    markup; grep matches cleanly against the text lines.
    Returns [] silently when VICAYA_GRETIL_PATH is unset or the path doesn't exist.
    """
    root_path = path or DEFAULT_GRETIL_PATH
    if root_path is None or not root_path.exists():
        return []
    root = root_path / folder if folder else root_path
    if not root.exists():
        return []
    cmd = [
        "grep",
        "-rn",
        "-F",
        "-a",
        "--include=*.htm",
        "--",
        query,
        str(root),
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",  # a few GRETIL lines are not valid UTF-8
        timeout=60,
    )
    if result.returncode > 1:
        return []
    hits: list[VaultHit] = []
    for line in result.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        hit_path, lineno, text = parts
        snippet = _around_match(text, query) if centre else text.strip()
        if len(snippet) > 300:
            snippet = snippet[:297] + "..."
        try:
            line_int: int | None = int(lineno)
        except ValueError:
            line_int = None
        hits.append(VaultHit(path=hit_path, snippet=snippet, line=line_int))
        if len(hits) >= limit:
            break
    return hits


# ---------- CBETA (Chinese canon) search ----------
#
# Layout under VICAYA_CBETA_PATH (a clone of cbeta-org/xml-p5):
#   <collection>/<collection><vol>/<collection><vol>n<id>.xml
#   e.g. T/T02/T02n0099.xml (Saṃyuktāgama). T0220 spans three volumes.
# `<lb n="0120a06" ed="T"/>` opens Taishō line 0120a06. Lines are joined before
# matching, because a phrase routinely runs across a line break. X files also
# carry <lb> for reprint editions (ed="R150" …); only the file's own edition
# numbers its lines, or a citation would name an X volume with a reprint page.
# Measured 2026-09-24: 13.9 s one-core vs 2.7 s at 12 workers for a Taishō-wide
# search, same hit count — hence the pool instead of a text cache.

_CBETA_WORKERS = min(12, os.cpu_count() or 1)
# Shared with search_84000. Listing every matching text made one 涅槃 search
# 116 KB (1,234 texts), and every call is copied into the research dossier.
_BY_TEXT_MAX = 50
_CBETA_SNIPPET_SIDE = 60
_CBETA_COMMENT_RE = _re.compile(r"<!--.*?-->", _re.S)
_CBETA_DROP_RE = _re.compile(
    r"<(note|rdg|back|mulu|cb:mulu|cb:docNumber|figure)\b.*?</\1>", _re.S
)
# Dhāraṇīs give each syllable twice, Siddham (Unicode-less glyphs) beside
# Chinese; left in, the glyphs split every Chinese transliteration phrase.
_CBETA_SKT_RE = _re.compile(r'<cb:t xml:lang="sa[^"]*"[^>]*>.*?</cb:t>', _re.S)
# Siddham (SD-) and Rañjanā (RJ-) glyphs have no Unicode form; 72 esoteric
# texts also hold whole paragraphs of them, which only add noise to snippets.
_CBETA_SIDD_G_RE = _re.compile(r'<g ref="#(?:SD|RJ)-[^"]*"[^>]*?(?:/>|>.*?</g>)', _re.S)
_CBETA_LB_RE = _re.compile(r"<lb\b([^>]*)/>")
_CBETA_N_RE = _re.compile(r'\bn="([0-9a-z]+)"')
_CBETA_ED_RE = _re.compile(r'\bed="([^"]*)"')
_CBETA_CHAR_RE = _re.compile(r'<char xml:id="(CB\d+)">(.*?)</char>', _re.S)
# Real files write <g ref="#CB…">glyph</g>; the glyph is often a private-use
# code point, so the declared mapping replaces the whole element.
_CBETA_G_RE = _re.compile(r'<g ref="#(CB\d+)"[^>]*?(?:/>|>(.*?)</g>)', _re.S)
_CBETA_TITLE_RE = _re.compile(r'<title level="m"[^>]*>(.*?)</title>', _re.S)
_CBETA_STEM_RE = _re.compile(r"^([A-Z]+)\d+n(.+)$")
_TAG_RE = _re.compile(r"<[^>]+>")
_WS_RE = _re.compile(r"\s+")


def _cbeta_text_id(stem: str) -> str:
    """'T02n0099' → 'T0099'; suffix letters survive ('T02n0128a' → 'T0128a')."""
    m = _CBETA_STEM_RE.match(stem)
    return m.group(1) + m.group(2) if m else stem


def _cbeta_gaiji(raw: str) -> dict[str, str]:
    # Each <char> block is parsed on its own: one regex spanning blocks ran
    # into the neighbouring declaration and left real characters unresolved.
    out: dict[str, str] = {}
    for cid, block in _CBETA_CHAR_RE.findall(raw):
        uni = _re.search(r'<mapping type="unicode">U\+([0-9A-Fa-f]+)</mapping>', block)
        norm = _re.search(r"normalized form</localName>\s*<value>(.*?)</value>", block)
        comp = _re.search(r"composition</localName>\s*<value>(.*?)</value>", block)
        if uni:
            out[cid] = chr(int(uni.group(1), 16))
        elif norm:
            out[cid] = norm.group(1)
        elif comp:
            out[cid] = comp.group(1)
    return out


def _cbeta_flatten(path: Path) -> tuple[str, list[int], list[str], str]:
    """Return (joined text, line-start offsets, line numbers, title) for one file."""
    raw = path.read_text(encoding="utf-8")
    title_m = _CBETA_TITLE_RE.search(raw)
    title = title_m.group(1).strip() if title_m else ""
    gaiji = _cbeta_gaiji(raw)
    stem_m = _CBETA_STEM_RE.match(path.stem)
    edition = stem_m.group(1) if stem_m else ""
    _, found, rest = raw.partition("<body")
    body = rest.split(">", 1)[-1] if found else raw
    body = _CBETA_COMMENT_RE.sub("", body)
    body = _CBETA_DROP_RE.sub("", body)
    body = _CBETA_SKT_RE.sub("", body)
    body = _CBETA_SIDD_G_RE.sub("", body)
    body = _CBETA_G_RE.sub(lambda m: gaiji.get(m.group(1)) or (m.group(2) or ""), body)
    parts: list[str] = []
    starts: list[int] = []
    lines: list[str] = []
    pos = 0
    last = 0
    for m in _CBETA_LB_RE.finditer(body):
        n = _CBETA_N_RE.search(m.group(1))
        ed = _CBETA_ED_RE.search(m.group(1))
        if n is None or (ed is not None and ed.group(1) != edition):
            continue
        # Unescape per line so offsets count characters, not entity spellings.
        chunk = html.unescape(_WS_RE.sub("", _TAG_RE.sub("", body[last : m.start()])))
        parts.append(chunk)
        pos += len(chunk)
        starts.append(pos)
        lines.append(n.group(1))
        last = m.end()
    parts.append(html.unescape(_WS_RE.sub("", _TAG_RE.sub("", body[last:]))))
    return "".join(parts), starts, lines, title


def _cbeta_scan(args: tuple[str, str, int]) -> tuple[str, str, int, list[dict]]:
    """Worker: count matches in one file and keep up to `limit` snippets."""
    import bisect

    path_s, query, limit = args
    path = Path(path_s)
    text, starts, lines, title = _cbeta_flatten(path)
    tid = _cbeta_text_id(path.stem)
    count = text.count(query)
    hits: list[dict] = []
    start = 0
    while len(hits) < limit:
        i = text.find(query, start)
        if i < 0:
            break
        idx = bisect.bisect_right(starts, i) - 1
        lo = max(0, i - _CBETA_SNIPPET_SIDE)
        hi = i + len(query) + _CBETA_SNIPPET_SIDE
        hits.append(
            {
                "id": tid,
                "title": title,
                "vol": path.stem.split("n", 1)[0],
                "line": lines[idx] if idx >= 0 else "",
                "snippet": text[lo:hi],
            }
        )
        start = i + len(query)
    return tid, title, count, hits


def _cbeta_map(
    jobs: list[tuple[str, str, int]],
) -> list[tuple[str, str, int, list[dict]]]:
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool

    # forkserver, not the fork default: forking a process that already runs
    # threads (pytest, any embedding host) can deadlock the child. Windows
    # has only spawn.
    methods = multiprocessing.get_all_start_methods()
    ctx = multiprocessing.get_context(
        "forkserver" if "forkserver" in methods else "spawn"
    )
    try:
        with ProcessPoolExecutor(max_workers=_CBETA_WORKERS, mp_context=ctx) as ex:
            return list(ex.map(_cbeta_scan, jobs, chunksize=16))
    except BrokenProcessPool:
        # A calling script without an `if __name__ == "__main__"` guard is
        # re-run inside each worker and kills it; search on one core instead.
        return [_cbeta_scan(job) for job in jobs]


def _cbeta_collections(root: Path) -> list[str]:
    return sorted(
        d.name
        for d in root.iterdir()
        if d.is_dir() and d.name != "schema" and not d.name.startswith(".")
    )


def search_chinese(
    query: str,
    collection: str = "T",
    text: str | None = None,
    path: Path | None = None,
    limit: int = 20,
) -> dict:
    """Fixed-string search across the local CBETA canon (TEI XML).

    `collection` is a top-level CBETA folder (T, X, J, …) or 'all'. `text`
    limits the search to one text id ('T0099', 't99' and 'T99' all work); its
    collection is taken from the id. Whitespace in the query is ignored, as
    the flattened text has none. Returns {query, total_hits, total_texts,
    by_text, hits}: `by_text` lists the `_BY_TEXT_MAX` texts with most matches,
    `total_texts` counts all of them, and `hits` holds up to `limit` snippets
    with the volume and line each match starts on. Raises ValueError when no
    CBETA clone is configured, for an empty query, an unknown collection or a
    text id that matches no file — never a zero-hit result that looks like a
    genuine absence.
    """
    query = _WS_RE.sub("", query or "")
    root = path or DEFAULT_CBETA_PATH
    if root is None or not root.exists():
        raise ValueError(
            "CBETA corpus not configured: set VICAYA_CBETA_PATH to a clone of "
            "cbeta-org/xml-p5. This is not a zero-hit result."
        )
    if not query:
        raise ValueError("empty query")
    known = _cbeta_collections(root)
    if text:
        text = text.strip()
        prefix = next(
            (
                c
                for c in sorted(known, key=len, reverse=True)
                if text.upper().startswith(c)
            ),
            None,
        )
        if prefix is None:
            raise ValueError(
                f"text id {text!r} names no CBETA collection ({', '.join(known)})"
            )
        rest = text[len(prefix) :]
        text = prefix + (rest.zfill(4) if rest.isdigit() else rest)
        collection = prefix
    if collection.lower() == "all":
        dirs = [root / c for c in known]
    elif collection.upper() in known:
        dirs = [root / collection.upper()]
    else:
        raise ValueError(
            f"unknown CBETA collection {collection!r} ({', '.join(known)}, all)"
        )
    files = [f for d in dirs for f in sorted(d.rglob("*.xml"))]
    if text:
        files = [f for f in files if _cbeta_text_id(f.stem).lower() == text.lower()]
        if not files:
            raise ValueError(f"no CBETA text {text!r}")
    counts: dict[str, list] = {}
    hits: list[dict] = []
    total = 0
    for tid, title, count, file_hits in _cbeta_map(
        [(str(f), query, limit) for f in files]
    ):
        if not count:
            continue
        total += count
        entry = counts.setdefault(tid, [title, 0])
        if entry[0] != title:
            # T0220 spans three files titled '…(第1卷-第200卷)' etc., B0088
            # two titled '…（上）'/'…（下）'; the merged entry keeps the shared name.
            entry[0] = _re.split(r"[(（]", entry[0], maxsplit=1)[0]
        entry[1] += count
        if len(hits) < limit:
            hits.extend(file_hits[: limit - len(hits)])
    for hit in hits:
        hit["title"] = counts[hit["id"]][0]
    by_text = [
        {"id": tid, "title": title, "count": n}
        for tid, (title, n) in sorted(counts.items(), key=lambda kv: -kv[1][1])
    ]
    return {
        "query": query,
        "total_hits": total,
        "total_texts": len(by_text),
        "by_text": by_text[:_BY_TEXT_MAX],
        "hits": hits,
    }


# ---------- 84000 (Tibetan canon in English) search ----------
#
# Layout under VICAYA_84000_PATH (a clone of 84000/data-tei): published
# translations live in translations/kangyur/translations/ and
# translations/tengyur/publications/; the placeholders/ folders are stubs.
# Toh numbers come from the filename ('071-011_toh297-…', '…_toh540,1078-…'):
# every file carries them there, while the in-file <bibl key> is missing in 3.

_84000_DIRS = ("translations/kangyur/translations", "translations/tengyur/publications")
_84000_TOH_RE = _re.compile(r"toh(\d+[a-z]?(?:-\d+)?(?:,\d+[a-z]?(?:-\d+)?)*)")
_84000_TITLE_RE = _re.compile(
    r'<title type="mainTitle" xml:lang="en">(.*?)</title>', _re.S
)
_84000_TEXT_RE = _re.compile(r"<text\b[^>]*>")
_84000_FRONT_RE = _re.compile(r"<front\b.*?</front>", _re.S)
_84000_BACK_RE = _re.compile(r"<back\b.*?</back>", _re.S)
_84000_P_RE = _re.compile(r"<p\b[^>]*>(.*?)</p>", _re.S)
# Endnote anchors are self-closing (<note … />): a plain <note>.*?</note>
# starting at one swallowed real translation text up to the next </note>.
# Refusing to cross another <note stops that, and strips nested notes too.
_84000_NOTE_RE = _re.compile(r"<note\b[^>]*>(?:(?!<note\b).)*?</note>", _re.S)
_84000_SNIPPET_MAX = 400


def _84000_strip_notes(xml: str) -> str:
    while True:
        # Innermost first, so a nested note cannot leave its parent's tail behind.
        stripped = _84000_NOTE_RE.sub("", xml)
        if stripped == xml:
            return xml
        xml = stripped


def _84000_translator(raw: str) -> str:
    for role in ("translatorEng", "translatorMain"):
        m = _re.search(rf'<author role="{role}"[^>]*>(.*?)</author>', raw, _re.S)
        if m:
            return _WS_RE.sub(" ", _TAG_RE.sub("", m.group(1))).strip()
    return ""


def search_84000(
    query: str,
    toh: str | None = None,
    path: Path | None = None,
    limit: int = 20,
) -> dict:
    """Case-insensitive paragraph search across the local 84000 translations.

    `toh` limits the search to files carrying that Toh number ('297', 'Toh
    297', '44-31', or '1' for every chapter file 'toh1-1', 'toh1-2', …).
    Returns {query, total_hits, total_texts, by_text, hits}: `by_text` lists
    the `_BY_TEXT_MAX` texts with most matching paragraphs (grouped by Toh),
    `total_texts` counts all of them, and `hits` holds up to `limit`
    paragraphs with toh, title, translator, `section` ('front' = the
    translator's summary/introduction, 'body' = the translation, 'back' = the
    translator's glossary and bibliography), a snippet
    around the match and the 84000 reader URL. Raises ValueError when no 84000
    clone is configured or the query is empty — never a zero-hit result that
    looks like a genuine absence.
    """
    query = _WS_RE.sub(" ", query or "").strip()
    root = path or DEFAULT_84000_PATH
    if root is None or not root.exists():
        raise ValueError(
            "84000 corpus not configured: set VICAYA_84000_PATH to a clone of "
            "84000/data-tei. This is not a zero-hit result."
        )
    if not query:
        raise ValueError("empty query")
    if toh:
        toh = _re.sub(r"(?i)^\s*toh\s*", "", toh).strip()
    needle = query.lower()
    counts: dict[str, dict] = {}
    hits: list[dict] = []
    total = 0
    for d in _84000_DIRS:
        for f in sorted((root / d).glob("*.xml")):
            m = _84000_TOH_RE.search(f.name)
            if not m:
                continue
            tohs = m.group(1).split(",")
            if toh and not any(t == toh or t.startswith(f"{toh}-") for t in tohs):
                continue
            raw = f.read_text(encoding="utf-8")
            text_m = _84000_TEXT_RE.search(raw)
            text_xml = _84000_strip_notes(raw[text_m.end() :] if text_m else raw)
            front_m = _84000_FRONT_RE.search(text_xml)
            back_m = _84000_BACK_RE.search(text_xml)
            front = front_m.group(0) if front_m else ""
            back = back_m.group(0) if back_m else ""
            body = text_xml
            for part in (front, back):
                if part:
                    body = body.replace(part, "", 1)
            matched: list[tuple[str, str]] = []
            for section, xml in (("front", front), ("body", body), ("back", back)):
                for p in _84000_P_RE.findall(xml):
                    para = html.unescape(_WS_RE.sub(" ", _TAG_RE.sub("", p))).strip()
                    if needle in para.lower():
                        matched.append((section, para))
            if not matched:
                continue
            title_m = _84000_TITLE_RE.search(raw)
            title = _WS_RE.sub(" ", title_m.group(1)).strip() if title_m else ""
            translator = _84000_translator(raw)
            url = f"https://84000.co/translation/toh{tohs[0]}"
            total += len(matched)
            # Two files can carry one Toh (toh44-45 exists under two titles).
            key = ",".join(tohs)
            entry = counts.setdefault(key, {"toh": key, "title": title, "count": 0})
            entry["count"] += len(matched)
            for section, para in matched[: max(0, limit - len(hits))]:
                at = para.lower().find(needle)
                lo = max(0, at - (_84000_SNIPPET_MAX - len(needle)) // 2)
                hits.append(
                    {
                        "toh": key,
                        "title": title,
                        "translator": translator,
                        "section": section,
                        "snippet": para[lo : lo + _84000_SNIPPET_MAX],
                        "url": url,
                    }
                )
    by_text = sorted(counts.values(), key=lambda t: -t["count"])
    return {
        "query": query,
        "total_hits": total,
        "total_texts": len(by_text),
        "by_text": by_text[:_BY_TEXT_MAX],
        "hits": hits,
    }


# ---------- SuttaCentral offline archive ----------
#
# Layout under VICAYA_SC_DATA_PATH:
#   relationship/parallels.json          — list of {"parallels": [refs...]}.
#     `~` prefix on a ref means "resemblance" (loose parallel).
#     `#a.b-#c.d` suffix is a paragraph range.
#   sc_bilara_data/root/<lang>/...       — root texts keyed "<uid>:<seg>" → text.
#       langs: pli (Pāḷi), lzh (Literary Chinese / Āgamas), san, pra, en, misc.
#   sc_bilara_data/translation/en/<author>/... — English translations, same keys.
#   html_text/lzh/**/<uid>.html          — legacy Chinese texts with Taishō anchors.
#
# Bilara holds only 66 Chinese files (55 of the 1,911 Āgama uids parallels.json
# names); html_text/lzh holds 4,620 and covers the rest, so sc_parallels falls
# back to it for Chinese. Other gaps are still flagged in `text_gaps`.

_SC_REF_RE = _re.compile(r"^([a-z-]+)(\d+(?:\.\d+)?)?")


@dataclass
class SCParallel:
    ref: str  # e.g. "ma115" or "ea40.10"
    resemblance: bool = False  # True if listed with `~` prefix
    paragraph_range: str = ""  # e.g. "16.1-18.1" if present, else ""
    text_pali: str = ""
    text_lzh: str = ""
    text_san: str = ""
    text_pra: str = ""
    translation_en: str = ""
    text_gaps: list[str] = None  # type: ignore[assignment]


def _sc_parse_ref(raw: str) -> tuple[str, bool, str]:
    """Split a parallels.json ref into (uid, resemblance, paragraph_range)."""
    resemblance = raw.startswith("~")
    body = raw.lstrip("~")
    if "#" in body:
        uid, _, prange = body.partition("#")
    else:
        uid, prange = body, ""
    return uid.strip(), resemblance, prange.strip()


_SC_RANGE_UID_RE = _re.compile(r"^(.*?)(\d+)-(\d+)$")
_SC_RANGE_EXPANSION_CAP = 400


def _sc_expand_range_uid(uid: str) -> list[str]:
    """Member uids of a range-stored uid: 'sn12.1-2' → ['sn12.1', 'sn12.2'].

    parallels.json stores some suttas only under a range uid (e.g. sn12.1-2,
    an3.183-352), so a bare-uid lookup for a member ('sn12.2') would miss them.
    Returns [] when uid is not a numeric-tail range — collection names with a
    hyphen ('ea-2.1') don't match because no digits directly precede the '-'.
    Inverted or implausibly wide ranges are also skipped.
    """
    m = _SC_RANGE_UID_RE.match(uid)
    if not m:
        return []
    prefix, start, end = m.group(1), int(m.group(2)), int(m.group(3))
    if not any(c.isalpha() for c in prefix):
        return []
    if end <= start or end - start > _SC_RANGE_EXPANSION_CAP:
        return []
    return [f"{prefix}{n}" for n in range(start, end + 1)]


def _sc_collection_for_uid(uid: str) -> str | None:
    """Guess the collection folder for a uid (e.g. 'ma115' → 'ma', 'mn18' → 'mn')."""
    m = _SC_REF_RE.match(uid)
    if not m:
        return None
    return m.group(1).rstrip("-") or None


def _sc_find_root_file(uid: str, lang: str, sc_root: Path) -> Path | None:
    """Locate a root-text JSON file for a uid under root/<lang>/.

    Tries the most common SC layout: sc_bilara_data/root/<lang>/<source>/sutta/<coll>/<uid>_*.json
    and falls back to any *<uid>_root-<lang>*.json under root/<lang>/.
    """
    base = sc_root / "sc_bilara_data" / "root" / lang
    if not base.exists():
        return None
    coll = _sc_collection_for_uid(uid)
    candidates: list[Path] = []
    if coll:
        for parent in base.rglob(f"sutta/{coll}"):
            candidates.extend(parent.glob(f"{uid}_root-{lang}-*.json"))
            candidates.extend(parent.glob(f"{uid}_root-*.json"))
    if not candidates:
        candidates.extend(base.rglob(f"{uid}_root-{lang}-*.json"))
        candidates.extend(base.rglob(f"{uid}_root-*.json"))
    return candidates[0] if candidates else None


def _sc_find_translation_file(uid: str, sc_root: Path, lang: str = "en") -> Path | None:
    base = sc_root / "sc_bilara_data" / "translation" / lang
    if not base.exists():
        return None
    matches = list(base.rglob(f"{uid}_translation-{lang}-*.json"))
    return matches[0] if matches else None


def _sc_read_segments(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    if not isinstance(data, dict):
        return ""
    return "\n".join(str(v).strip() for v in data.values() if str(v).strip())


_SC_T_LINE_RE = _re.compile(
    r"<a class='ref t' id='t(\d{4}[a-c]\d{2})'[^>]*>.*?</a>", _re.S
)
# Other 'ref t' anchors ('t-juan20' fascicle marks) are not lines; drop them.
_SC_T_OTHER_RE = _re.compile(r"<a class='ref t'[^>]*>.*?</a>", _re.S)
_SC_FOOTER_RE = _re.compile(r"<footer\b.*?</footer>", _re.S)
_SC_PARA_RE = _re.compile(r"<p[^>]*>(.*?)</p>", _re.S)
# Only the Āgamas (sa, ma, ea, da and their -2/-3/-ot series): other uids such
# as t32 or whole Vinaya chapters (lzh-dg-kd1, 85 KB) would bloat every result.
_SC_AGAMA_UID_RE = _re.compile(r"^(?:sa|ma|ea|da)(?:-(?:\d+|ot))?[\d.]")


def _sc_read_lzh_html(uid: str, sc_root: Path) -> str:
    """Chinese text for an Āgama uid from the legacy html_text/lzh tree, or ''.

    Taishō anchors become inline '[0120a01]' markers (each opens that line), so
    any quote can be cited to its line. A range uid with no file of its own
    ('ma107-108') is read from its member files, joined in order.
    """
    base = sc_root / "html_text" / "lzh"
    if not base.exists() or not _SC_AGAMA_UID_RE.match(uid):
        return ""
    texts: list[str] = []
    for member in [uid] + _sc_expand_range_uid(uid):
        path = next(base.rglob(f"{member}.html"), None)
        if path is None:
            continue
        body = path.read_text(encoding="utf-8").split("</header>", 1)[-1]
        body = _SC_FOOTER_RE.sub("", body)
        body = _SC_T_OTHER_RE.sub("", _SC_T_LINE_RE.sub(r"[\1]", body))
        paras = (
            html.unescape(_TAG_RE.sub("", p)).strip() for p in _SC_PARA_RE.findall(body)
        )
        texts.append("\n".join(p for p in paras if p))
        if member == uid:
            break
    return "\n\n".join(texts)


def _sc_load_parallels_index(sc_root: Path) -> dict[str, list[list[str]]]:
    """Read parallels.json and index by bare uid for cheap lookup.

    Range-stored uids are also indexed under each member uid, so a lookup for
    'sn12.2' finds the group stored as 'sn12.1-2'.
    """
    path = sc_root / "relationship" / "parallels.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    index: dict[str, list[list[str]]] = {}
    for entry in data:
        refs = entry.get("parallels") if isinstance(entry, dict) else None
        if not isinstance(refs, list):
            continue
        for raw in refs:
            uid, _, _ = _sc_parse_ref(raw)
            index.setdefault(uid, []).append(refs)
            for member in _sc_expand_range_uid(uid):
                index.setdefault(member, []).append(refs)
    return index


def sc_parallels(
    citation: str,
    sc_root: Path | None = None,
    include_text: bool = True,
) -> list[SCParallel]:
    """Look up parallels for a SuttaCentral-style citation (e.g. 'mn18').

    Returns one SCParallel per parallel ref *other than* the query itself.
    parallels.json coverage is comprehensive; text retrieval is best-effort.
    Chinese comes from bilara, else from html_text/lzh with inline Taishō
    '[0120a01]' line markers. Unread texts are recorded in `text_gaps` rather
    than silently omitted.

    `citation` is normalised (lowercased, whitespace stripped). On unknown
    archive path or empty match, returns [].
    """
    sc_root = sc_root or DEFAULT_SC_DATA_PATH
    if sc_root is None or not sc_root.exists():
        return []
    target = (citation or "").strip().lower()
    if not target:
        return []
    index = _sc_load_parallels_index(sc_root)
    groups = index.get(target, [])
    out: list[SCParallel] = []
    seen: set[str] = set()
    for refs in groups:
        for raw in refs:
            uid, resemblance, prange = _sc_parse_ref(raw)
            if uid == target or uid in seen:
                continue
            if target in _sc_expand_range_uid(uid):
                # The range uid that carries the query itself (e.g. 'sn12.1-2'
                # for target 'sn12.2') is the query, not one of its parallels.
                continue
            seen.add(uid)
            parallel = SCParallel(
                ref=uid,
                resemblance=resemblance,
                paragraph_range=prange,
                text_gaps=[],
            )
            if include_text:
                for lang, attr in (
                    ("pli", "text_pali"),
                    ("lzh", "text_lzh"),
                    ("san", "text_san"),
                    ("pra", "text_pra"),
                ):
                    if _sc_collection_for_uid(uid) is None:
                        continue
                    p = _sc_find_root_file(uid, lang, sc_root)
                    if p is None:
                        if lang == "lzh":
                            parallel.text_lzh = _sc_read_lzh_html(uid, sc_root)
                        continue
                    setattr(parallel, attr, _sc_read_segments(p))
                t = _sc_find_translation_file(uid, sc_root, "en")
                parallel.translation_en = _sc_read_segments(t)
                if not any(
                    [
                        parallel.text_pali,
                        parallel.text_lzh,
                        parallel.text_san,
                        parallel.text_pra,
                    ]
                ):
                    parallel.text_gaps.append("no root text in offline archive")
                if not parallel.translation_en:
                    parallel.text_gaps.append("no en translation in offline archive")
            out.append(parallel)
    return out


def sc_search(
    query: str,
    lang: str = "pli",
    sc_root: Path | None = None,
    limit: int = 20,
) -> list[VaultHit]:
    """Fixed-string grep across SuttaCentral root texts in one language.

    `lang` is the directory under `sc_bilara_data/root/` (pli, lzh, san, pra,
    en, misc). Returns VaultHit-shaped results (path + snippet + line). Hits
    files holding JSON segment dicts — the snippet is the matched line as-is.
    """
    sc_root = sc_root or DEFAULT_SC_DATA_PATH
    if sc_root is None or not sc_root.exists():
        return []
    root = sc_root / "sc_bilara_data" / "root" / lang
    if not root.exists():
        return []
    cmd = ["grep", "-rn", "-F", "-a", "--include=*.json", "--", query, str(root)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return []
    if result.returncode > 1:
        return []
    hits: list[VaultHit] = []
    for line in result.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        hit_path, lineno, text = parts
        snippet = text.strip()
        if len(snippet) > 300:
            snippet = snippet[:297] + "..."
        try:
            line_int: int | None = int(lineno)
        except ValueError:
            line_int = None
        hits.append(VaultHit(path=hit_path, snippet=snippet, line=line_int))
        if len(hits) >= limit:
            break
    return hits


# ---------- OpenAlex (scholarly index) ----------

OPENALEX_API = "https://api.openalex.org/works"
#: OpenAlex asks callers to identify themselves; doing so gets the faster
#: "polite pool". Deliberately NOT defaulted to a real address — a hardcoded
#: one would make every other installation send the maintainer's email on every
#: request. Unset means the parameter is simply omitted; the API still works.
OPENALEX_MAILTO = os.environ.get("VICAYA_OPENALEX_MAILTO", "").strip()


class OpenAlexError(RuntimeError):
    """A query to OpenAlex failed. Never conflate this with a zero-hit result.

    A bare `except` here would print "no scholarship found" for a broken query,
    which is indistinguishable from a genuine empty result and gets quoted back
    as if it were evidence of absence.
    """


def _ascii_fold(text: str) -> str:
    """Strip combining marks: 'brahmavihāra' -> 'brahmavihara'.

    One-way by necessity — diacritics can be removed but not invented, which is
    why callers must pass the other direction (and Sanskrit cognates, and
    English glosses) explicitly via `also`.
    """

    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize(
        "NFC", "".join(c for c in decomposed if not unicodedata.combining(c))
    )


def _reconstruct_abstract(inverted: dict[str, list[int]] | None) -> str:
    """OpenAlex ships abstracts as {word: [positions]}; put them back in order."""
    if not inverted:
        return ""
    positions: list[tuple[int, str]] = []
    for word, slots in inverted.items():
        for slot in slots:
            positions.append((slot, word))
    positions.sort()
    return " ".join(word for _, word in positions)


def _openalex_fetch(url: str, opener: Any = None, timeout: int = 30) -> dict:
    import urllib.error
    import urllib.request

    if opener is None:
        opener = urllib.request.urlopen
    try:
        with opener(url, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise OpenAlexError(f"OpenAlex returned HTTP {status} for {url}")
            raw = response.read()
    except OpenAlexError:
        raise
    except urllib.error.HTTPError as exc:
        raise OpenAlexError(f"OpenAlex returned HTTP {exc.code} for {url}") from exc
    except Exception as exc:  # network down, DNS, timeout, malformed URL
        raise OpenAlexError(f"OpenAlex request failed for {url}: {exc}") from exc
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        raise OpenAlexError(f"OpenAlex returned unparseable JSON for {url}") from exc
    # Shape, not just parseability. Valid JSON of the wrong shape would
    # otherwise reach the caller as zero hits or an unnamed AttributeError —
    # a broken query wearing the face of an empty result.
    if not isinstance(payload, dict):
        raise OpenAlexError(
            f"OpenAlex returned {type(payload).__name__}, expected an object, for {url}"
        )
    if "results" not in payload:
        raise OpenAlexError(f"OpenAlex response has no 'results' key for {url}")
    if not isinstance(payload["results"], list):
        raise OpenAlexError(
            f"OpenAlex 'results' is {type(payload['results']).__name__}, "
            f"expected a list, for {url}"
        )
    return payload


#: Reserved in OpenAlex's filter grammar. Left in a term they produce HTTP 400
#: *after* percent-decoding, so urlencode does not save you — one stray comma
#: in an `--also` term used to abort the whole fan-out.
_OPENALEX_RESERVED = str.maketrans({c: " " for c in ",|+!<>="})


def _clean_term(term: str) -> str:
    return " ".join(term.translate(_OPENALEX_RESERVED).split())


def openalex_terms(query: str, also: list[str] | None = None) -> list[str]:
    """The spelling variants actually queried, in order, deduplicated."""
    terms = [_clean_term(query)]
    folded = _clean_term(_ascii_fold(query))
    if folded and folded.lower() != terms[0].lower():
        terms.append(folded)
    for extra in also or []:
        extra = _clean_term(extra)
        if extra:
            terms.append(extra)
    terms = [t for t in terms if t]
    seen: set[str] = set()
    ordered: list[str] = []
    for term in terms:
        key = term.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(term)
    return ordered


def search_openalex(
    query: str,
    also: list[str] | None = None,
    limit: int = 25,
    per_term: int | None = None,
    opener: Any = None,
    timeout: int = 30,
) -> list[ScholarHit]:
    """Search the OpenAlex scholarly index over spelling variants of one term.

    Queries `title_and_abstract.search` — never free-text `search=`, which is
    bag-of-words and degrades to whichever term is commonest (a probe on
    2026-09-20 got 111 hits with 0-2 on topic that way, and a search naming an
    author returned not one work by them).

    Diacritic and plain spellings return *disjoint* result sets in both
    directions, so every variant is queried and the results merged. The ASCII
    fold is derived here; Sanskrit cognates and English glosses cannot be, and
    come from `also` — the Pāḷi `appamāṇa` returns 2 hits where the Sanskrit
    `apramāṇa` returns 8 (live counts, 2026-09-20), and Martini's own appamāṇa
    article is indexed under the mangled string "Appamāas" with the retroflex
    eaten on ingestion, so it answers to neither.

    Raises OpenAlexError on any transport or parse failure, so a broken query
    can never be reported as "no results".
    """
    import urllib.parse

    terms = openalex_terms(query, also)
    page_size = max(1, min(per_term if per_term is not None else limit, 200))
    per_term_hits: dict[str, list[ScholarHit]] = {t: [] for t in terms}
    failures: list[str] = []
    seen_ids: set[str] = set()
    for term in terms:
        params = urllib.parse.urlencode(
            {
                "filter": f"title_and_abstract.search:{term}",
                "per-page": page_size,
                **({"mailto": OPENALEX_MAILTO} if OPENALEX_MAILTO else {}),
            }
        )
        try:
            payload = _openalex_fetch(
                f"{OPENALEX_API}?{params}", opener=opener, timeout=timeout
            )
        except OpenAlexError as exc:
            # One bad variant must not discard the variants that worked.
            failures.append(f"{term}: {exc}")
            continue
        hits = per_term_hits[term]
        term_total = int((payload.get("meta") or {}).get("count") or 0)
        for work in payload["results"]:
            work_id = work.get("id") or ""
            if work_id and work_id in seen_ids:
                continue
            if work_id:
                seen_ids.add(work_id)
            location = work.get("primary_location") or {}
            source = location.get("source") or {}
            oa = work.get("open_access") or {}
            authors = [
                (a.get("author") or {}).get("display_name", "")
                for a in work.get("authorships") or []
            ]
            hits.append(
                ScholarHit(
                    openalex_id=work_id,
                    title=work.get("display_name") or work.get("title") or "",
                    year=work.get("publication_year"),
                    authors=[a for a in authors if a],
                    venue=source.get("display_name") or "",
                    doi=work.get("doi") or "",
                    url=location.get("landing_page_url") or work.get("id") or "",
                    is_oa=bool(oa.get("is_oa")),
                    oa_url=oa.get("oa_url") or "",
                    cited_by=work.get("cited_by_count") or 0,
                    abstract=_reconstruct_abstract(work.get("abstract_inverted_index")),
                    matched_term=term,
                    term_total=term_total,
                )
            )
    if failures and not any(per_term_hits.values()):
        raise OpenAlexError("every OpenAlex query failed — " + "; ".join(failures))
    if failures:
        print(
            f"warning: some OpenAlex spellings failed: {'; '.join(failures)}",
            file=sys.stderr,
        )
    # Interleave, then truncate. Concatenating variant-by-variant and slicing
    # would let the first spelling fill `limit` and discard every later one —
    # which silently makes `--also` do nothing, the very bug the fan-out
    # exists to avoid. Round-robin guarantees each spelling is represented.
    merged: list[ScholarHit] = []
    for row in _zip_longest_lists([per_term_hits[t] for t in terms]):
        merged.extend(row)
    return merged[:limit]


def _zip_longest_lists(lists: list[list[Any]]) -> list[list[Any]]:
    """Round-robin the lists together: [[a1,a2],[b1]] -> [[a1,b1],[a2]]."""
    if not lists:
        return []
    depth = max((len(item) for item in lists), default=0)
    return [[item[i] for item in lists if i < len(item)] for i in range(depth)]


# ---------- Cross-check (app/model chain) ----------


def _parse_cross_check_chain() -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    raw = os.environ.get("VICAYA_CROSS_CHECK_CHAIN", "")
    for segment in raw.split("|"):
        segment = segment.strip()
        if not segment:
            continue
        parts = segment.split(":", 1)
        if len(parts) != 2:
            continue
        app, model = parts[0].strip(), parts[1].strip()
        if app and model:
            entries.append((app, model))
    return entries


def _run_chain_subprocess_status(
    cmd: list[str], timeout: int
) -> tuple[str | None, str]:
    """Run one cross-check chain entry with a hard wall-clock ceiling.

    Returns `(text, "")` on success and `(None, reason)` on failure, the
    reason naming which of the four failure modes fired (issue #103: all
    failures previously collapsed into a silent `None`, so a sentinel could
    not say whether the binary was missing, auth failed, the entry timed
    out, or the model returned nothing).

    `subprocess.run(timeout=…)` kills only the direct child; a CLI like
    opencode spawns node grandchildren that inherit the stdout pipe, and the
    post-kill drain then blocks on the open pipe indefinitely — a real run
    observed the helper hanging 5m+ past its own timeout. Launching the entry
    as its own session (= process group) and SIGKILLing the whole group on
    timeout takes every pipe-holder down with it.
    """
    import signal

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
    except OSError as e:
        return None, f"could not start ({e.strerror or e})"
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        try:
            proc.communicate(timeout=5)
        except (subprocess.TimeoutExpired, ValueError, OSError):
            pass
        return None, f"timed out after {timeout}s"
    if proc.returncode != 0:
        tail = (stderr or "").strip()
        tail = _re.sub(
            _re.escape("\x1b") + r"\[[0-9;]*m", "", tail
        )  # strip ANSI colors
        tail = tail.replace("\n", " ")[:120]
        detail = f": {tail}" if tail else ""
        return None, f"exited {proc.returncode}{detail}"
    text = (stdout or "").strip()
    if not text:
        return None, "no output"
    return text, ""


def _run_chain_subprocess(cmd: list[str], timeout: int) -> str | None:
    """Backward-compatible text-or-None view of `_run_chain_subprocess_status`."""
    text, _reason = _run_chain_subprocess_status(cmd, timeout)
    return text


# Linux caps one argument string at 128 KiB (MAX_ARG_STRLEN); a longer draft
# fails to start with "Argument list too long" (issue 160).
_MAX_ARGUMENT_BYTES = 120_000


def _argument_too_long(app: str, prompt: str) -> str | None:
    size = len(prompt.encode("utf-8"))
    if size <= _MAX_ARGUMENT_BYTES:
        return None
    return (
        f"the prompt is {size // 1024} KB, over the {_MAX_ARGUMENT_BYTES // 1000} KB "
        f"limit for one {app} command-line argument — send the Findings and "
        "evidence headings only"
    )


def _run_opencode(prompt: str, model: str, timeout: int) -> tuple[str | None, str]:
    if too_long := _argument_too_long("opencode", prompt):
        return None, too_long
    return _run_chain_subprocess_status(
        ["opencode", "run", "-m", model, prompt], timeout
    )


def _run_agy(prompt: str, model: str, timeout: int) -> tuple[str | None, str]:
    if too_long := _argument_too_long("agy", prompt):
        return None, too_long
    return _run_chain_subprocess_status(
        ["agy", "--print", prompt, "--model", model], timeout
    )


def _run_pi(prompt: str, model: str, timeout: int) -> tuple[str | None, str]:
    # The prompt travels as an attached file: pi has no command-line size limit
    # for `@file`, and a 200 KB prompt came back answered (issue 160).
    import tempfile

    with tempfile.TemporaryDirectory(prefix="vicaya-cross-check-") as folder:
        prompt_file = Path(folder) / "prompt.md"
        prompt_file.write_text(prompt, encoding="utf-8")
        return _run_chain_subprocess_status(
            [
                "pi",
                "-p",
                "--model",
                model,
                "--no-tools",
                "--no-session",
                "--no-extensions",
                "--no-skills",
                "--offline",
                "--no-context-files",
                f"@{prompt_file}",
                "Follow the instructions in the attached file.",
            ],
            timeout,
        )


_SELF_REVIEW_CHECKLIST = """Run the Phase 6 checklist on your own synthesis before writing the note.
For each item, either fix the synthesis or note "no issue":

1. Perspective coverage — Are named positions underrepresented or
   mischaracterised? Are major schools, teachers, or scholarly voices
   missing from this topic entirely?
2. Tier integrity — Is any claim attributed to the root canon (mūla) that
   actually originates in the commentarial tradition (aṭṭhakathā / ṭīkā)?
   Is any teacher's interpretation presented as if it were canonical?
3. Disputed consensus — Is any live interpretive dispute presented as
   settled? Are there scholars or lineages who hold a substantially
   different position that the synthesis does not mention?
4. Factual accuracy — Are there errors in Pāḷi terminology, sutta
   references, historical claims, or scholarly attributions?
5. General — Any other factual errors, oversights, or alternative
   interpretations not captured above.
"""


def _self_review_sentinel(detail: str) -> str:
    """Build the SELF_REVIEW sentinel, stating exactly why the chain failed."""
    return (
        "# SELF_REVIEW: cross-check unavailable.\n\n"
        + detail.strip()
        + "\n\n"
        + _SELF_REVIEW_CHECKLIST
    )


# ---------- Citation verification ----------
#
# Cross-checkers (Phase 6 AI reviewers) sometimes fabricate sutta references or
# misread them. verify_citation queries the sutta_info table in dpd.db to confirm
# a human reference exists. Existence only — no claim about whether the cited
# content matches what the model said about it (that is Phase 2 work).


_CITATION_RE = _re.compile(
    r"\b(DN|MN|SN|AN|SNP|Snp?|Dhp|Ud|Iti|Thag|Thig|Vv|Pv|Bv|Ja|Mil|Khp|Kp)"
    r"\s?(\d+(?:\.\d+)?(?:-\d+)?)\b",
    _re.IGNORECASE,
)

# Books whose sutta_info codes carry a different prefix than the scholarly
# abbreviation (book_code column in parentheses).
_PREFIX_ALIASES = {
    "THAG": ["TH"],  # dpd_code uses TH1…TH264 (book_code TH)
    "THIG": ["THI"],
    "KP": ["KHP"],
    "KHP": ["KP"],
}

# Books cited by a global verse number that has no per-verse row in
# sutta_info (Dhp does — its codes are verse ranges — these don't).
_VERSE_NUMBERED_BOOKS = {"SNP", "THAG", "THIG"}

# citation prefix → sutta_info.book_code, for the range-containment scan.
_BOOK_CODE_FOR_PREFIX = {
    "DHP": "DHP",
    "AN": "AN",
    "SN": "SN",
    "MN": "MN",
    "DN": "DN",
    "SNP": "SNP",
    "THAG": "TH",
    "THIG": "THI",
    "ITI": "ITI",
    "UD": "UD",
    "JA": "JA",
    "PV": "PV",
    "VV": "VV",
    "KHP": "KHP",
    "KP": "KHP",
}

# Vinaya references: sutta_info holds suttas only, so none can be checked there.
# Matched without diacritics, because references are often typed without them.
_VINAYA_REF_RE = _re.compile(
    r"^\s*(?:bhikkhu(?:ni)?[\s-]*)?"
    r"(?:vinaya|vin|parajika|sa[nm]ghadisesa|aniyata|(?:nissaggiya[\s-]*)?pacittiya|"
    r"nissaggiya|patidesaniya|sekhiya|mahavagga|cull?avagga|parivara|pc|np|mv|cv)"
    r"(?!\w*[^\W\d])",
    _re.IGNORECASE,
)

_RANGE_CODE_RE = _re.compile(r"^([A-Z]+)(?:(\d+)\.)?(\d+)-(\d+)$")
_SINGLE_CODE_RE = _re.compile(r"^([A-Z]+)(?:(\d+)\.)?(\d+)$")


def _normalise_citation(ref: str) -> list[str]:
    """Return one or more canonical sc_code candidates for an input ref.

    Scholarly convention:
      - `SN` (all caps)      → Saṃyutta Nikāya only.
      - `Sn` / `sn` / `sN`   → ambiguous: Saṃyutta or Suttanipāta. Return both.
      - `Snp` / `SNP` / etc. → Suttanipāta only (any case, since the `p` disambiguates).
    Other prefixes are uppercased verbatim. Prefix aliases (Thag→TH,
    Thig→THI, Kp↔Khp) are appended so refs match the codes sutta_info
    actually stores.
    """
    s = "".join(ref.split())
    m = _CITATION_RE.match(s)
    if not m:
        return [s.upper()]
    prefix, tail = m.group(1), m.group(2)
    lo = prefix.lower()
    if prefix == "SN":
        candidates = [f"SN{tail}"]
    elif lo == "sn":
        candidates = [f"SN{tail}", f"SNP{tail}"]
    else:
        candidates = [f"{lo.upper()}{tail}"]
    for cand in list(candidates):
        head = _re.match(r"^[A-Z]+", cand)
        if head and head.group(0) in _PREFIX_ALIASES:
            rest = cand[len(head.group(0)) :]
            for alias in _PREFIX_ALIASES[head.group(0)]:
                candidates.append(f"{alias}{rest}")
    return candidates


def _range_end(start: int, end: int, end_str: str) -> int:
    """Repair truncated range ends like DHP90-00 (meaning 90–100)."""
    while end < start:
        end += 10 ** len(end_str)
    return end


def _row_to_match(row) -> dict:
    return {
        "sc_code": row[0],
        "cst_code": row[1],
        "dpd_code": row[2],
        "dpr_code": row[3],
        "bjt_sutta_code": row[4],
        "sc_eng_sutta": row[5],
        "dpd_sutta": row[6],
        "cst_file": row[7],
    }


_SUTTA_INFO_COLS = (
    "sc_code, cst_code, dpd_code, dpr_code, bjt_sutta_code, "
    "sc_eng_sutta, dpd_sutta, cst_file"
)


def _exact_matches(conn, cand: str) -> list[dict]:
    sql = (
        f"SELECT {_SUTTA_INFO_COLS} FROM sutta_info "
        "WHERE sc_code = ? OR cst_code = ? OR dpd_code = ? "
        "   OR dpr_code = ? OR bjt_sutta_code = ?"
    )
    return [_row_to_match(r) for r in conn.execute(sql, (cand,) * 5)]


def _containment_matches(conn, cand: str) -> list[dict]:
    """Match a single-sutta/verse ref against range-form codes.

    sutta_info stores some books as ranges — `DHP116-128`, `AN2.21-31`,
    `AN8.117-626` — so `Dhp 128` or `AN8.119` never match exactly. Scan the
    book's rows and test numeric containment on sc_code and dpd_code.
    """
    m = _SINGLE_CODE_RE.match(cand)
    if not m:
        return []
    prefix, chapter, num = m.group(1), m.group(2), int(m.group(3))
    book_code = _BOOK_CODE_FOR_PREFIX.get(prefix)
    if book_code is None:
        return []
    sql = f"SELECT {_SUTTA_INFO_COLS} FROM sutta_info WHERE book_code = ?"
    matches = []
    for row in conn.execute(sql, (book_code,)):
        for code in (row[0], row[2]):
            rm = _RANGE_CODE_RE.match(code or "")
            if not rm:
                continue
            r_chapter, r_start = rm.group(2), int(rm.group(3))
            r_end = _range_end(r_start, int(rm.group(4)), rm.group(4))
            if (chapter or None) != (r_chapter or None):
                continue
            if r_start <= num <= r_end:
                matches.append(_row_to_match(row))
                break
    return matches


def _resolve_candidate(conn, cand: str) -> list[dict]:
    """Exact lookup across all five coding systems, then range containment.

    Coding systems: sc_code (SuttaCentral), cst_code (CST Pāḷi), dpd_code
    (DPD — sometimes book-range like DN1-13), dpr_code (Digital Pali
    Reader), bjt_sutta_code (Buddha Jayanthi). A ref may resolve under any.
    """
    matches = _exact_matches(conn, cand)
    if matches:
        return matches
    return _containment_matches(conn, cand)


def _split_range_candidate(cand: str) -> tuple[str, str] | None:
    """`SN48.9-10` → (`SN48.9`, `SN48.10`); `DHP256-272` → (`DHP256`, `DHP272`)."""
    m = _RANGE_CODE_RE.match(cand)
    if not m:
        return None
    prefix, chapter, start, end = m.groups()
    head = f"{prefix}{chapter}." if chapter else prefix
    return (f"{head}{start}", f"{head}{end}")


def verify_citation(ref: str, dpd_db: Path | None = None) -> dict:
    """Confirm that `ref` (a human sutta reference) exists in dpd.db sutta_info.

    Returns {ref, normalised, verdict, exists, matches: [...]}. Verdict is one of:
      - "verified"          — found (exactly, by range containment for
                              range-stored books like Dhp/AN ones-twos, or by
                              resolving both endpoints of a hyphenated range)
      - "unverifiable-form" — a global verse number (Snp/Thag/Thig) that has
                              no per-verse row in sutta_info; cannot be
                              checked, NOT evidence of fabrication; or a
                              Vinaya reference, which sutta_info does not hold
      - "rejected"          — not found under any coding system
    `exists` stays True only for "verified" (backward compatible). Multiple
    matches when the ref is ambiguous (e.g. "Sn 4.8" → both SN and SNP).
    Existence-only — does NOT claim the content matches the reviewer's gloss.
    """
    db_path = dpd_db or DEFAULT_DPD_DB
    if db_path is None or not db_path.exists():
        return {
            "ref": ref,
            "normalised": [],
            "verdict": "rejected",
            "exists": False,
            "matches": [],
            "error": "dpd.db not available",
        }
    candidates = _normalise_citation(ref)
    matches: list[dict] = []
    seen: set[tuple] = set()
    unverifiable_note: str | None = None
    if _VINAYA_REF_RE.match(_ascii_fold(ref)):
        unverifiable_note = (
            f"{ref}: looks like a Vinaya reference — sutta_info holds suttas "
            "only; find the paragraph in the vin* canon tables, then check it "
            "with `resolve-citation <table> <paranum>`"
        )
    try:
        with sqlite3.connect(db_path) as conn:
            for cand in candidates:
                found = _resolve_candidate(conn, cand)
                if not found:
                    endpoints = _split_range_candidate(cand)
                    if endpoints:
                        lo = _resolve_candidate(conn, endpoints[0])
                        hi = _resolve_candidate(conn, endpoints[1])
                        if lo and hi:
                            found = lo + hi
                for row in found:
                    key = (row["sc_code"], row["cst_code"])
                    if key not in seen:
                        seen.add(key)
                        matches.append(row)
                if not found:
                    m = _SINGLE_CODE_RE.match(cand)
                    if m and m.group(1) in _VERSE_NUMBERED_BOOKS and not m.group(2):
                        unverifiable_note = (
                            f"{cand}: global verse number — sutta_info has no "
                            "per-verse rows for this book; cite by "
                            "chapter.sutta (e.g. Snp 4.14, Thag 16.1) to verify"
                        )
    except sqlite3.Error as e:
        return {
            "ref": ref,
            "normalised": candidates,
            "verdict": "rejected",
            "exists": False,
            "matches": [],
            "error": str(e),
        }
    if matches:
        verdict = "verified"
    elif unverifiable_note:
        verdict = "unverifiable-form"
    else:
        verdict = "rejected"
    result = {
        "ref": ref,
        "normalised": candidates,
        "verdict": verdict,
        "exists": bool(matches),
        "matches": matches,
    }
    if unverifiable_note and not matches:
        result["note"] = unverifiable_note
    return result


_VERDICT_LABELS = {
    "verified": "[VERIFIED]",
    "unverifiable-form": "[UNVERIFIABLE — global verse number, no per-verse "
    "row in sutta_info; cite by chapter.sutta to verify]",
    "rejected": "[REJECTED — not in sutta_info]",
}


def annotate_citations(text: str, dpd_db: Path | None = None) -> str:
    """Stamp every Pāḷi sutta citation in `text` with its verification verdict.

    [VERIFIED] / [REJECTED — not in sutta_info] / [UNVERIFIABLE — …] for
    global verse numbers (Snp/Thag/Thig) that sutta_info cannot confirm or
    deny. The label is existence-only — `[VERIFIED]` means the citation
    exists in sutta_info, NOT that the reviewer's content claim about it is
    correct. Pāḷi-quote verification is separate (deferred Phase 2 work).
    """
    cache: dict[str, str] = {}

    def _stamp(m: _re.Match) -> str:
        raw = m.group(0)
        if raw not in cache:
            result = verify_citation(raw, dpd_db=dpd_db)
            cache[raw] = result.get("verdict", "rejected")
        return f"{raw} {_VERDICT_LABELS[cache[raw]]}"

    return _CITATION_RE.sub(_stamp, text)


# Maximum addressing segments per collection: how many dot-separated numbers
# address a single text. MN suttas take one (MN 22), SN takes two
# (saṃyutta.sutta). A reference carrying more segments than its collection has
# is a paranum glued onto the sutta number — the error Hard Rule 9 exists to
# prevent: `MN118.150` means MN118 §150.
#
# Depth only, no leading-segment maximum. A maximum looked appealing but is
# unsound: Ud, Iti, Snp, Thag and Thig are each cited *both* by chapter.sutta
# (`Ud 5.5`) and by global number (`Ud 73`, `Iti 75`), so no single ceiling
# holds. Second-segment range checking would need per-section sutta counts,
# i.e. a database, which this check deliberately avoids — verify_citation
# already covers that ground.
CITATION_SHAPES: dict[str, int] = {
    "MN": 1,
    "DN": 1,
    "SN": 2,
    "AN": 2,
    "DHP": 1,
    "KHP": 1,
    "KP": 1,
    "SNP": 2,
    "UD": 2,
    "ITI": 2,
    "IT": 2,
    "THAG": 2,
    "THIG": 2,
}

# Collections left unhandled on purpose: Vinaya/Vin (cited as book + §paranum,
# not a sutta address), and the commentarial/exegetical works (Vism, Nett, Mil,
# Ps) which have no uniform numeric addressing.
_SHAPE_UNHANDLED = frozenset({"VIN", "VINAYA", "VISM", "NETT", "MIL", "PS", "JA"})

_SHAPE_COLLECTIONS = sorted(
    {*CITATION_SHAPES, *_SHAPE_UNHANDLED}, key=len, reverse=True
)
# Numeric part: dotted segments, optionally a range, optionally a §/para
# suffix. The suffix is NOT a segment — `Vinaya 02 §679` and `AN1.41-50 §48`
# must not read as extra depth.
_SHAPE_RE = _re.compile(
    r"\b(?P<coll>" + "|".join(_SHAPE_COLLECTIONS) + r")"
    r"(?P<sep>\s?\.?\s?)"
    r"(?P<num>\d+(?:\.\d+)*)"
    r"(?P<range>\s*[-–—]\s*\d+(?:\.\d+)*)?"
    r"(?P<suffix>\s*(?:§\s*\d+|para(?:graph)?\.?\s*\d+))?",
    _re.IGNORECASE,
)


# Regions where a collection-plus-number token is machine data, not a prose
# citation: URLs (SuttaCentral uids like `.../ud73/` or `/an107/`) and code
# spans (CST filenames like `dn.02.0`). Scanning these produced 519 false
# positives against 31 real findings on the first backtest run.
_URL_RE = _re.compile(r"https?://\S+|www\.\S+")
_CODE_SPAN_RE = _re.compile(r"`[^`\n]*`")


def _masked_spans(line: str) -> list[tuple[int, int]]:
    spans = [m.span() for m in _URL_RE.finditer(line)]
    spans += [m.span() for m in _CODE_SPAN_RE.finditer(line)]
    return spans


def check_citation_shape(text: str) -> list[dict]:
    """Flag structurally malformed canon references in `text`.

    A finding means the reference carries more addressing segments than its
    collection has — e.g. `MN118.150`, which is MN118 §150 with the paragraph
    number glued onto the sutta number.

    Returns one dict per finding: {line, ref, collection, verdict, context}.
    URLs and code spans are skipped: a SuttaCentral uid or a CST filename is
    machine data, not a citation. Well-formed references, unhandled
    collections, and non-canonical works produce no finding.

    Structural only: no database, and no claim that the cited passage supports
    the surrounding text.
    """
    findings: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        masked = _masked_spans(line)
        for m in _SHAPE_RE.finditer(line):
            if any(start <= m.start() < end for start, end in masked):
                continue
            coll = m.group("coll").upper()
            if coll in _SHAPE_UNHANDLED or coll not in CITATION_SHAPES:
                continue
            segments = CITATION_SHAPES[coll]
            parts = m.group("num").split(".")
            if len(parts) <= segments:
                continue
            findings.append(
                {
                    "line": lineno,
                    "ref": m.group(0).strip(),
                    "collection": coll,
                    "verdict": "depth",
                    "expected_segments": segments,
                    "found_segments": len(parts),
                    "context": line.strip()[:200],
                }
            )
    return findings


def check_citation_shape_file(path: Path) -> list[dict]:
    """check_citation_shape over a note on disk, with `file` added per finding."""
    findings = check_citation_shape(path.read_text(encoding="utf-8"))
    for f in findings:
        f["file"] = str(path)
    return findings


_CROSS_CHECK_BASE_TIMEOUT = 180
_CROSS_CHECK_MAX_TIMEOUT = 900


def _cross_check_timeout(prompt: str) -> int:
    """Wait time per chain entry, scaled to the prompt size (issue #128).

    A flat 180 s timed out on full drafts (~20 KB) in several runs, while
    retries at 420-480 s succeeded. 120 s plus 18 s per KB gives 480 s at
    20 KB; short prompts keep the old 180 s and nothing exceeds 900 s. The cap
    was 600 s until issue 165: from about 27 KB it bound, and two runs timed
    out at 600 s on 45-50 KB drafts that a 900 s retry then completed.
    """
    kilobytes = len(prompt.encode("utf-8")) / 1024
    scaled = int(120 + 18 * kilobytes)
    return max(_CROSS_CHECK_BASE_TIMEOUT, min(scaled, _CROSS_CHECK_MAX_TIMEOUT))


def cross_check(prompt: str, timeout: int | None = None) -> str:
    """Cross-check `prompt` via the app/model chain in VICAYA_CROSS_CHECK_CHAIN.

    Returns the model's text on success. On any failure (empty chain, every
    entry failing, unknown app tokens) returns the `# SELF_REVIEW:` sentinel
    so the calling agent can run the checklist on its own synthesis instead.
    The sentinel header states which entry failed and why (issue #103) —
    fix the named cause and retry once before accepting self-review.

    Chain format: pipe-separated `app:model` entries, tried in order.
    Supported apps: `opencode`, `agy`, `pi`.

    `timeout` is per entry; left unset it scales with the prompt size.
    """
    if timeout is None:
        timeout = _cross_check_timeout(prompt)
    chain = _parse_cross_check_chain()
    if not chain:
        return _self_review_sentinel(
            "VICAYA_CROSS_CHECK_CHAIN is not set (or has no valid app:model "
            "entry) — configure a pipe-separated chain, e.g. "
            "pi:zai/glm-5.3, or run the checklist below."
        )
    failures: list[str] = []
    for app, model in chain:
        if app == "opencode":
            text, reason = _run_opencode(prompt, model, timeout)
        elif app == "agy":
            text, reason = _run_agy(prompt, model, timeout)
        elif app == "pi":
            text, reason = _run_pi(prompt, model, timeout)
        else:
            failures.append(
                f"{app}:{model} — unknown app (supported: opencode, agy, pi)"
            )
            continue
        if text is not None:
            return annotate_citations(text)
        failures.append(f"{app}:{model} — {reason}")
    return _self_review_sentinel(
        "Every VICAYA_CROSS_CHECK_CHAIN entry failed:\n"
        + "\n".join(f"- {f}" for f in failures)
        + "\n\nFix the named cause and retry once; if it fails again, run the "
        "checklist below."
    )


_CROSS_CHECK_PREFLIGHT_PROMPT = "Reply with exactly: OK"


def cross_check_preflight(timeout: int = 60) -> dict:
    """Cheap reachability probe of every chain entry before the long wait.

    Runs a tiny prompt through each entry with a short per-entry budget and
    reports per-entry status (issue #103: a failing chain previously waited
    out the full cross-check timeout before failing silently). Returns a
    dict with `ok` (any entry answered) and per-entry `entries` results.
    """
    chain = _parse_cross_check_chain()
    entries: list[dict] = []
    for app, model in chain:
        if app == "opencode":
            text, reason = _run_opencode(_CROSS_CHECK_PREFLIGHT_PROMPT, model, timeout)
        elif app == "agy":
            text, reason = _run_agy(_CROSS_CHECK_PREFLIGHT_PROMPT, model, timeout)
        elif app == "pi":
            text, reason = _run_pi(_CROSS_CHECK_PREFLIGHT_PROMPT, model, timeout)
        else:
            entries.append(
                {
                    "app": app,
                    "model": model,
                    "ok": False,
                    "reason": "unknown app (supported: opencode, agy, pi)",
                }
            )
            continue
        entries.append(
            {"app": app, "model": model, "ok": text is not None, "reason": reason}
        )
    return {
        "ok": any(e["ok"] for e in entries) if entries else False,
        "chain_configured": bool(entries),
        "entries": entries,
    }


# ---------- CST book translator (sibling dpd-db) ----------

_DPD_REPO_CANDIDATES = (
    _REPO_ROOT.parent / "dpd-db",
    Path.home() / "MyFiles" / "3_Active" / "dpd-db",
)
_cst_translator_module = None


def _load_cst_translator():
    """Import dpd-db's cst_book_translator live from the sibling repo.

    Loaded by file path under a unique module name to avoid colliding with
    vicaya's own `tools` package.
    """
    global _cst_translator_module
    if _cst_translator_module is not None:
        return _cst_translator_module

    import importlib.util
    import sys
    import types

    tried = []
    for repo in _DPD_REPO_CANDIDATES:
        target = repo / "tools" / "cst_book_translator.py"
        tried.append(str(target))
        if not target.exists():
            continue

        # The translator imports `from tools.paths import ProjectPaths` and reads
        # `ProjectPaths().cst_book_translator_tsv_path` at import time (plus
        # `.cst_xml_dir` in the cst_xml_path property, which lookup_book never
        # calls). Inject a stub pointing at the TSV that ships next to the module
        # so the import works regardless of which `tools` package is on sys.path
        # (vicaya's, dpd-db's, or none).
        original_tools = sys.modules.get("tools")
        original_tools_paths = sys.modules.get("tools.paths")
        shim_tools = types.ModuleType("tools")
        shim_tools.__path__ = []
        shim_paths = types.ModuleType("tools.paths")
        _stub_paths = types.SimpleNamespace(
            cst_book_translator_tsv_path=target.parent / "cst_book_translator.tsv",
            cst_xml_dir=target.parent,
        )
        setattr(shim_paths, "ProjectPaths", lambda *a, **kw: _stub_paths)
        sys.modules["tools"] = shim_tools
        sys.modules["tools.paths"] = shim_paths
        try:
            spec = importlib.util.spec_from_file_location(
                "_dpd_cst_book_translator", target
            )
            if spec is None or spec.loader is None:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:
            tried[-1] = f"{target}: {e}"
            continue
        finally:
            if original_tools is not None:
                sys.modules["tools"] = original_tools
            else:
                sys.modules.pop("tools", None)
            if original_tools_paths is not None:
                sys.modules["tools.paths"] = original_tools_paths
            else:
                sys.modules.pop("tools.paths", None)
        _cst_translator_module = mod
        return mod

    raise RuntimeError(
        "cst_book_translator not found. Expected dpd-db as a sibling of vicaya. "
        "Looked in:\n  " + "\n  ".join(tried)
    )


def lookup_book(value: str) -> list[dict]:
    """Translate any CST book identifier into the other forms.

    Accepts cst_filename (s0101m.mul), vicaya SQLite-table form (s0101m_mul),
    cst_book_name (Pāḷi title), gui_book_code (dn1), or dpd_book_code (DN/DNa).
    Returns a list of dicts; empty list on no match.
    """
    if not value:
        return []
    translator = _load_cst_translator()

    # The 217 books are identified two equivalent ways:
    #   dot form:        's0101m.mul'  — XML filename stem; what the translator uses.
    #   underscore form: 's0101m_mul'  — what vicaya uses (SQL table names can't contain dots).
    # 1:1 mapping, no semantic difference. Convert underscore input before lookup.
    query = value
    if "." not in value and "_" in value:
        stem, _, suffix = value.rpartition("_")
        if suffix in ("mul", "att", "tik", "nrf") and stem:
            query = f"{stem}.{suffix}"

    matches = translator.translate(query)
    return [
        {
            "cst_filename": b.cst_filename,
            "cst_table": b.cst_filename.replace(".", "_"),
            "cst_book_name": b.cst_book_name,
            "gui_book_code": b.gui_book_code,
            "dpd_book_code": b.dpd_book_code,
        }
        for b in matches
    ]


# ---------- Scratch dossier (delegated to tools/scratch.py) ----------

from tools.scratch import (  # noqa: E402, F401
    _SCRATCH_DIR,
    _AUTO_SKIP_PHASES,
    _run_key,
    _state_file,
    _file_lock,
    _read_state,
    _write_state,
    _STATE_PHASE_UNSET,
    _SCRATCH_PHASES,
    _PHASE_INDEX,
    _PHASE_ALIASES,
    _normalize_phase,
    _next_worked_phase,
    _scratch_path,
    _run_class,
    scratch_init,
    _phase_section_header,
    _append_under_phase,
    scratch_log,
    _gate_marker,
    scratch_gate,
    scratch_set_note,
    scratch_self_audit,
    scratch_verify,
    scratch_check_coverage,
    scratch_resume,
    scratch_digest,
    _maybe_autolog,
)


# ---------- CLI ----------
#
# Thin argparse wrapper so agents can call helpers without `python -c` quoting hell.
# Every subcommand prints a JSON array (or object) to stdout. Errors -> stderr, exit 1.
#
# Examples:
#     uv run tools/research_sources.py search-canon "paṭiccasamuppāda" --books "s*_mul" --limit 10
#     uv run tools/research_sources.py resolve-citation s0201m_mul 23
#     uv run tools/research_sources.py search-vault "paṭiccasamuppāda" --limit 5
#     uv run tools/research_sources.py search-library-folders "dependent origination" --limit 5


_QUIET_MAXLEN = 200


def _compact(obj, maxlen: int = _QUIET_MAXLEN) -> Any:
    """Recursively truncate long string fields for the ``--quiet`` stdout view.

    Every key is preserved (so references like ``book_code``/``paranum``/
    ``document_id``/``ref``/``path`` survive intact for follow-up calls);
    only bulky text fields are clipped to a snippet. This shapes ONLY what the
    helper prints to stdout — the full, untruncated result is what gets written
    to the scratch dossier via ``result_for_autolog``, so the dossier and the
    synthesised note are unaffected. Used by gather sub-agents to keep their
    context small.
    """
    from dataclasses import asdict, is_dataclass

    if isinstance(obj, str):
        if len(obj) <= maxlen:
            return obj
        return obj[:maxlen] + f"… (+{len(obj) - maxlen} chars; full text in scratch)"
    if is_dataclass(obj) and not isinstance(obj, type):
        return _compact(asdict(obj), maxlen)
    if isinstance(obj, dict):
        return {k: _compact(v, maxlen) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_compact(v, maxlen) for v in obj]
    return obj


_BRIEF_SIDE = 60
_BRIEF_LINES_PER_NOTE = 3


def _bare(text: str) -> str:
    """`text` without diacritics, one character for each, so offsets still hold."""

    return "".join(unicodedata.normalize("NFD", char)[0] for char in text)


def _around_match(text: str, query: str, side: int = _BRIEF_SIDE) -> str:
    """The first match of `query` in `text` with `side` characters around it.

    Obsidian ignores diacritics ("jhana" finds "jhāna"), so a query that is not
    there as spelled is looked for without them. It also matches separate words;
    then the start of the text is returned, marked as such.
    """
    shown = _clean_for_match(text)
    folded = shown.casefold()
    if len(folded) != len(shown):  # rare letters fold to two; keep offsets valid
        shown = folded
    needle = _normalise_for_match(query)
    if needle not in folded:
        folded, needle = _bare(folded), _bare(needle)
    at = folded.find(needle)
    if at < 0:
        return f"[match not shown] {shown[: 2 * side]}"
    lo, hi = max(0, at - side), at + len(needle) + side
    count = folded.count(needle)
    return (
        ("…" if lo else "")
        + shown[lo:hi]
        + ("…" if hi < len(shown) else "")
        + (f" (×{count})" if count > 1 else "")
    )


def _brief(cmd: str, query: str, result, limit: int, lang: str = "any") -> str:
    """Plain-text ``--brief`` view: one line per hit, centred, grouped by source.

    `result` is what the search returned: a list of `CanonHit` or `VaultHit`,
    or the `search_chinese` dict. Only vault notes are capped, at
    `_BRIEF_LINES_PER_NOTE` lines each, with the rest counted. `lang` is the
    language a canon search was limited to.
    """
    hits = result["hits"] if isinstance(result, dict) else result
    # Obsidian takes a quoted phrase; the quotes are not part of the text.
    wanted = query.strip('"') if cmd == "search-vault" else query
    groups: dict[str, list[str]] = {}
    for hit in hits:
        if isinstance(hit, CanonHit):
            source, place = hit.book_code, hit.paranum
            in_pali = lang != "english" and _match_normalised(
                hit.pali, _normalise_for_match(query)
            )
            text = _around_match(hit.pali if in_pali else hit.english, query)
        elif isinstance(hit, VaultHit):
            source = hit.path if cmd == "search-vault" else Path(hit.path).stem
            place = str(hit.line or "?")
            # Sanskrit snippets arrive already centred.
            text = (
                _around_match(hit.snippet, wanted)
                if cmd == "search-vault"
                else hit.snippet
            )
        else:
            source = f"{hit['id']} {hit['title']}"
            place = f"{hit['vol']} {hit['line']}"
            text = hit["snippet"]
        groups.setdefault(source, []).append(f"  {place}: {text}")

    header = f'{cmd} "{query}": {len(hits)} hits in {len(groups)} sources'
    if len(hits) >= limit:
        header += f" (stopped at --limit {limit}: there may be more)"
    lines = [header]
    if isinstance(result, dict):
        counts = "; ".join(
            f"{t['id']} {t['title']} {t['count']}" for t in result["by_text"]
        )
        lines.append(
            f"All matches: {result['total_hits']} in {result['total_texts']} texts"
            + (f": {counts}" if counts else "")
        )
        if len(result["by_text"]) < result["total_texts"]:
            lines.append(f"(only the top {len(result['by_text'])} texts are named)")
    for source, found in groups.items():
        lines.append(source)
        cap = _BRIEF_LINES_PER_NOTE if cmd == "search-vault" else len(found)
        lines += found[:cap]
        if len(found) > cap:
            lines.append(f"  +{len(found) - cap} more")
    return "\n".join(lines)


def _dump(obj, quiet: bool = False) -> None:
    import sys
    from dataclasses import asdict, is_dataclass

    def _default(o):
        if is_dataclass(o) and not isinstance(o, type):
            return asdict(o)
        raise TypeError(f"not serialisable: {type(o)}")

    if quiet:
        obj = _compact(obj)

    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2, default=_default)
    sys.stdout.write("\n")


def _load_library_folders_module():
    import importlib.util
    import sys

    module_path = Path(__file__).with_name("library_folders.py")
    spec = importlib.util.spec_from_file_location("vicaya_library_folders", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load library folders module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _cli() -> int:
    import argparse
    import sys

    p = argparse.ArgumentParser(prog="research_sources")
    sub = p.add_subparsers(dest="cmd", required=True)

    def _done(
        autolog_argv: list[str] | None = None,
        result_for_autolog: object = None,
        *,
        exit_code: int = 0,
        autolog: bool = True,
    ) -> tuple[int, list[str], object, bool]:
        return exit_code, autolog_argv or [], result_for_autolog, autolog

    def _show(args, result) -> None:
        if args.brief:
            lang = getattr(args, "lang", "any")
            print(_brief(args.cmd, args.query, result, args.limit, lang))
        else:
            _dump(result, quiet=args.quiet)

    def _handle_search_vault(args):
        result = search_vault(args.query, folder=args.folder, limit=args.limit)
        argv = (
            [args.query]
            + (["--folder", args.folder] if args.folder else [])
            + ["--limit", str(args.limit)]
        )
        _show(args, result)
        return _done(argv, result)

    def _handle_search_canon(args):
        result = search_canon(
            args.query,
            books=args.books,
            lang=args.lang,
            limit=args.limit,
        )
        argv = (
            [args.query]
            + (["--books"] + list(args.books) if args.books else [])
            + ["--lang", args.lang, "--limit", str(args.limit)]
        )
        _show(args, result)
        return _done(argv, result)

    def _handle_resolve_citation(args):
        result = resolve_citation(args.book_code, args.paranum)
        _dump(result, quiet=getattr(args, "quiet", False))
        # Exit 1 on a paranum with no row so a shell loop or a `&&` chain can't
        # carry a bogus reference forward silently. An unverifiable paranum
        # (no canon DB) stays exit 0 — unknown is not the same as wrong.
        code = 1 if getattr(result, "paranum_exists", None) is False else 0
        return _done([args.book_code, str(args.paranum)], result, exit_code=code)

    def _handle_sutta_numbers(args):
        result = sutta_numbers(args.code)
        _dump(result)
        return _done([args.code], result, exit_code=0 if result["ok"] else 1)

    def _handle_env(args):
        import shlex

        for key in sorted(k for k in os.environ if k.startswith("VICAYA_")):
            value = os.path.expanduser(os.environ[key])
            print(f"export {key}={shlex.quote(value)}")
        return _done(autolog=False)

    def _handle_search_youtube(args):
        # Loaded outside the guard below: a bad allowlist file is not "YouTube
        # unavailable".
        channels = {} if args.no_filter else load_channel_allowlist()
        try:
            result = search_youtube(args.query, channels=channels, limit=args.limit)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            _dump({"error": str(exc), "query": args.query})
            return _done(exit_code=1, autolog=False)
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([args.query, "--limit", str(args.limit)], result)

    def _handle_fetch_transcript(args):
        tr = fetch_youtube_transcript(args.video_id, languages=tuple(args.lang))
        if tr is None:
            print("error: no transcript available", file=sys.stderr)
            return _done(exit_code=1, autolog=False)
        _dump(tr, quiet=getattr(args, "quiet", False))
        return _done([args.video_id, "--lang"] + list(args.lang), tr)

    def _handle_lookup_book(args):
        _dump(lookup_book(args.value), quiet=getattr(args, "quiet", False))
        return _done()

    def _handle_cross_check(args):
        # The scratch-* commands take --slug, so runs pass it here too; a parser
        # that rejects it exits 2 at once, and the shell has already created an
        # empty review file that looks like a SELF_REVIEW fallback (issue 166).
        # The slug picks the dossier for the auto-log; an explicit
        # VICAYA_SCRATCH wins. A slug that matches no file must not pin a dead
        # path, or the auto-log would drop the review without a word.
        if args.slug and not os.environ.get("VICAYA_SCRATCH"):
            slug_path = _scratch_path(args.slug)
            if slug_path.exists():
                os.environ["VICAYA_SCRATCH"] = str(slug_path)
            else:
                print(
                    f"warning: no scratch matches --slug {args.slug!r}; the "
                    "review is logged to the active run, if there is one",
                    file=sys.stderr,
                )
        if args.preflight:
            result = cross_check_preflight(timeout=args.timeout or 60)
            _dump(result, quiet=args.quiet)
            return _done(
                ["<stdin>"],
                {"preflight": result},
                exit_code=0 if result["ok"] else 1,
                autolog=False,
            )
        prompt = sys.stdin.read()
        if not prompt.strip():
            print("error: empty prompt on stdin", file=sys.stderr)
            return _done(exit_code=1, autolog=False)
        text = cross_check(prompt, timeout=args.timeout)
        sys.stdout.write(text + "\n")
        return _done(["<stdin>"], {"output": text})

    def _handle_get_ebc_overview(args):
        result = get_ebc_overview(args.code)
        if result is None:
            print(f"error: no EBC overview for {args.code!r}", file=sys.stderr)
            return _done(exit_code=1, autolog=False)
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([args.code], result)

    def _handle_get_agama(args):
        result = get_agama_texts(args.code, max_parallels=args.max_parallels)
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([args.code, "--max", str(args.max_parallels)], result)

    def _handle_search_ebc(args):
        result = search_ebc(args.query, folder=args.folder, limit=args.limit)
        argv = (
            [args.query]
            + (["--folder", args.folder] if args.folder else [])
            + ["--limit", str(args.limit)]
        )
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(argv, result)

    def _handle_search_sanskrit(args):
        result = search_sanskrit(
            args.query, folder=args.folder, limit=args.limit, centre=args.brief
        )
        argv = (
            [args.query]
            + (["--folder", args.folder] if args.folder else [])
            + ["--limit", str(args.limit)]
        )
        _show(args, result)
        return _done(argv, result)

    def _handle_search_chinese(args):
        try:
            result = search_chinese(
                args.query, collection=args.collection, text=args.text, limit=args.limit
            )
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            _dump({"error": str(exc), "query": args.query})
            return _done(exit_code=1, autolog=False)
        argv = (
            [args.query]
            + (
                ["--text", args.text]
                if args.text
                else ["--collection", args.collection]
            )
            + ["--limit", str(args.limit)]
        )
        _show(args, result)
        return _done(argv, result)

    def _handle_search_84000(args):
        try:
            result = search_84000(args.query, toh=args.toh, limit=args.limit)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            _dump({"error": str(exc), "query": args.query})
            return _done(exit_code=1, autolog=False)
        argv = (
            [args.query]
            + (["--toh", args.toh] if args.toh else [])
            + ["--limit", str(args.limit)]
        )
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(argv, result)

    def _handle_search_openalex(args):
        try:
            result = search_openalex(args.query, also=args.also, limit=args.limit)
        except OpenAlexError as exc:
            print(f"error: {exc}", file=sys.stderr)
            _dump({"error": str(exc), "query": args.query})
            return _done(exit_code=1, autolog=False)
        argv = (
            [args.query]
            + [flag for term in (args.also or []) for flag in ("--also", term)]
            + ["--limit", str(args.limit)]
        )
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(argv, result)

    def _handle_library_folders_check(args):
        library_folders = _load_library_folders_module()
        result = library_folders.check()
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([], result)

    def _handle_library_folders_refresh(args):
        library_folders = _load_library_folders_module()
        result = library_folders.refresh(
            limit=args.limit,
            retry_failed=args.retry_failed,
        )
        argv = ["--limit", str(args.limit)] if args.limit is not None else []
        if args.retry_failed:
            argv.append("--retry-failed")
        _dump(result)
        return _done(argv, result)

    def _handle_search_library_folders(args):
        library_folders = _load_library_folders_module()
        try:
            result = library_folders.search(
                args.query,
                limit=args.limit,
                include_duplicates=args.include_duplicates,
                timeout=args.timeout,
            )
        except library_folders.LibraryFoldersSearchTimeout as exc:
            # Also emit the diagnostic as JSON on stdout. Callers parse stdout;
            # a stderr-only message left them with empty stdout and a JSON
            # decode error, which is what #61's clear-diagnostic fix was meant
            # to replace (issue #87).
            print(f"error: {exc}", file=sys.stderr)
            _dump({"ok": False, "error": str(exc), "timed_out": True})
            return _done(exit_code=1, autolog=False)
        argv = [args.query, "--limit", str(args.limit)]
        if args.include_duplicates:
            argv.append("--include-duplicates")
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(argv, result)

    def _handle_read_library(args):
        library_folders = _load_library_folders_module()
        result = library_folders.read_document(
            args.document_id, around=args.around, offset=args.offset, chars=args.chars
        )
        # Never compacted, like get-paragraph: the passage is what this command
        # is for. --quiet is accepted only so a uniform call template works.
        _dump(result)
        argv = [str(args.document_id)]
        if args.around is not None:
            argv += ["--around", json.dumps(args.around, ensure_ascii=False)]
        if args.offset is not None:
            argv += ["--offset", str(args.offset)]
        argv += ["--chars", str(args.chars)]
        return _done(argv, result, exit_code=0 if result.get("ok") else 1)

    def _handle_library_folders_duplicates(args):
        library_folders = _load_library_folders_module()
        result = library_folders.duplicates(samples=args.samples)
        _dump(result)
        return _done(["--samples", str(args.samples)], result)

    def _handle_sc_parallels(args):
        result = sc_parallels(args.citation, include_text=not args.no_text)
        argv = [args.citation] + (["--no-text"] if args.no_text else [])
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(argv, result)

    def _handle_sc_search(args):
        result = sc_search(args.query, lang=args.lang, limit=args.limit)
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done(
            [args.query, "--lang", args.lang, "--limit", str(args.limit)], result
        )

    def _handle_scratch_init(args):
        pre_existing_path = _scratch_path(args.slug)
        pre_existing_text = (
            pre_existing_path.read_text(encoding="utf-8")
            if pre_existing_path.exists()
            else None
        )
        path = scratch_init(
            args.slug,
            run_class=args.run_class,
            question_original=args.question_original,
            question_polished=args.question_polished,
            scope_assumptions=args.scope_assumptions,
            ambiguity=args.ambiguity,
        )
        gate0_written = "### PHASE 0 EXIT GATE" in path.read_text(encoding="utf-8")
        reuse_warning = None
        if pre_existing_text is not None:
            last_gate = None
            for pid, _title, _evidence in _SCRATCH_PHASES:
                if _gate_marker(pid) in pre_existing_text:
                    last_gate = pid
            note_match = _re.search(r"\*\*Vault note:\*\*\s*(.+)", pre_existing_text)
            note_val = note_match.group(1).strip() if note_match else ""
            note_set = bool(note_val) and note_val != "<set at Phase 7>"
            reuse_warning = (
                f"slug '{args.slug}' already exists at {path}; "
                f"last gate: {last_gate or 'none'}; "
                f"note {'set' if note_set else 'not set'}. "
                "If this is an independent run of a question another agent "
                "already handled, pick a different slug — this call reused "
                "the existing dossier instead of starting a new one."
            )
        _dump(
            {
                "ok": True,
                "path": str(path),
                "slug": args.slug,
                "class": args.run_class,
                "phase0_gate": (
                    "written — proceed to Phase 1"
                    if gate0_written
                    else "NOT written — pass --question-polished, --scope-assumptions "
                    "and --ambiguity, or run scratch-gate 0 after recording them"
                ),
                "isolation": (
                    "auto-logging is isolated to this run (keyed to the agent "
                    "process); parallel runs never collide — nothing to pin or export"
                ),
                **({"warning": reuse_warning} if reuse_warning else {}),
            }
        )
        return _done()

    def _slug_scratch(args):
        return _scratch_path(args.slug) if args.slug else None

    def _read_text_arg(inline: str | None, path: Path | None) -> str | None:
        """Prefer file/stdin text over an inline shell argument.

        `-` reads stdin. The file form is the only channel the shell cannot
        mangle: an unquoted backtick span inside a double-quoted --summary is
        command-substituted away before the process ever sees it (issue #98).
        """
        if path is None:
            return inline
        if str(path) == "-":
            return sys.stdin.read()
        return path.read_text(encoding="utf-8")

    def _shell_mangled_warning(text: str | None) -> str | None:
        """Flag text that the shell probably ate part of.

        A matched backtick pair is substituted away leaving no trace, so the
        only detectable residue is an odd backtick count — one span consumed
        while another survived. Advisory: a lone backtick can be legitimate.
        """
        if text and text.count("`") % 2 == 1:
            return (
                "text contains an unpaired backtick — if you passed it inside "
                "double quotes, the shell may have command-substituted part of "
                "it away and silently dropped a word. Check the logged entry, "
                "and prefer --summary-file/--answer-file or single quotes."
            )
        return None

    def _handle_scratch_log(args):
        try:
            summary = _read_text_arg(args.summary, args.summary_file)
        except OSError as e:
            _dump({"ok": False, "error": f"could not read --summary-file: {e}"})
            return _done(exit_code=1, autolog=False)
        try:
            path = scratch_log(
                args.phase,
                args.tool,
                args=args.rest or None,
                summary=summary,
                results_file=args.results,
                hits=args.hits,
                scratch=_slug_scratch(args),
            )
        except (FileNotFoundError, ValueError) as e:
            _dump({"ok": False, "error": str(e)})
            return _done(exit_code=1, autolog=False)
        payload = {
            "ok": True,
            "path": str(path),
            "phase": args.phase,
            "tool": args.tool,
        }
        warning = _shell_mangled_warning(summary)
        if warning:
            payload["warning"] = warning
        _dump(payload)
        return _done()

    def _handle_scratch_gate(args):
        try:
            result = scratch_gate(args.phase, scratch=_slug_scratch(args))
        except (FileNotFoundError, ValueError) as e:
            result = {"ok": False, "error": str(e)}
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_set_note(args):
        result = scratch_set_note(
            args.note_path, pdf=args.pdf, scratch=_slug_scratch(args)
        )
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_self_audit(args):
        answers = args.answer
        if args.answer_file:
            try:
                answers = [_read_text_arg(None, p) or "" for p in args.answer_file]
            except OSError as e:
                _dump({"ok": False, "error": f"could not read --answer-file: {e}"})
                return _done(exit_code=1, autolog=False)
        try:
            result = scratch_self_audit(answers=answers, scratch=_slug_scratch(args))
        except (FileNotFoundError, ValueError) as e:
            result = {"ok": False, "error": str(e)}
        warnings = [w for a in (answers or []) if (w := _shell_mangled_warning(a))]
        if warnings and result.get("ok"):
            result["warning"] = warnings[0]
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_verify(args):
        result = scratch_verify(through=args.through, scratch=_slug_scratch(args))
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_check_coverage(args):
        note = resolve_vault_path(args.note) if args.note else None
        result = scratch_check_coverage(scratch=_slug_scratch(args), note=note)
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_resume(args):
        result = scratch_resume(slug=args.slug)
        _dump(result)
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_scratch_digest(args):
        try:
            text = scratch_digest(
                slug=args.slug, phase=args.phase, top=args.top, width=args.width
            )
        except (ValueError, OSError) as e:
            print(f"error: {e}", file=sys.stderr)
            return _done(exit_code=1, autolog=False)
        sys.stdout.write(text)
        return _done(autolog=False)

    def _handle_scratch_which(args):
        try:
            path = str(_scratch_path(args.slug))
        except ValueError as e:
            print(e, file=sys.stderr)
            return _done(exit_code=1, autolog=False)
        if args.raw:
            print(path)
        else:
            _dump({"path": path})
        return _done(autolog=False)

    def _handle_verify_citation(args):
        result = verify_citation(args.ref)
        _dump(result, quiet=getattr(args, "quiet", False))
        # 0 verified · 2 unverifiable-form (verse number or Vinaya, not fabrication) · 1 rejected
        if result.get("exists"):
            code = 0
        elif result.get("verdict") == "unverifiable-form":
            code = 2
        else:
            code = 1
        return _done(exit_code=code, autolog=False)

    def _handle_get_paragraph(args):
        from tools.canon_paragraphs import get_paragraph

        if (args.paranum is None) == (args.row_id is None):
            _dump({"ok": False, "error": "give exactly one of: a paranum, or --row-id"})
            return _done(exit_code=2, autolog=False)
        result = get_paragraph(
            args.book_code,
            args.paranum,
            row_id=args.row_id,
            canon_db=DEFAULT_CANON_DB,
        )
        # Never compacted: the full paragraph text is what this command is for,
        # and --quiet would clip it to a snippet. The flag is accepted only so a
        # uniform call template does not error.
        _dump(result)
        argv = [args.book_code] + (
            [str(args.paranum)]
            if args.paranum is not None
            else ["--row-id", str(args.row_id)]
        )
        return _done(argv, result, exit_code=0 if result.get("ok") else 1)

    def _handle_apply_edits(args):
        from tools.note_edits import apply_edits

        try:
            edits = json.loads(sys.stdin.read())
        except json.JSONDecodeError as exc:
            edits = None
            print(f"error: stdin is not valid JSON: {exc}", file=sys.stderr)
        result = (
            apply_edits(resolve_vault_path(args.file), edits)
            if edits is not None
            else {"ok": False, "error": "stdin is not valid JSON"}
        )
        _dump(result)
        return _done(exit_code=0 if result["ok"] else 1, autolog=False)

    def _handle_audit_note(args):
        from tools.note_audit import audit_note

        path = resolve_vault_path(args.note)
        if not path.exists():
            _dump({"ok": False, "error": f"note not found: {path}"})
            return _done(exit_code=2, autolog=False)
        result = audit_note(
            path.read_text(encoding="utf-8"), DEFAULT_CANON_DB, DEFAULT_DPD_DB
        )
        _dump({"note": str(path), **result}, quiet=getattr(args, "quiet", False))
        return _done(exit_code=0 if result.get("ok") else 1)

    def _handle_fetch_wisdomlib(args):
        from tools.wisdomlib import fetch_wisdomlib

        result = fetch_wisdomlib(
            args.term,
            archive=not args.no_archive,
            max_chars=None if args.full else 2500,
        )
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([args.term], result, exit_code=0 if result["ok"] else 1)

    def _handle_fetch_wikipedia(args):
        from tools.wikipedia import fetch_wikipedia

        result = fetch_wikipedia(args.title)
        _dump(result, quiet=getattr(args, "quiet", False))
        return _done([args.title], result, exit_code=0 if result["ok"] else 1)

    def _handle_check_bibliography(args):
        from tools.note_audit import check_bibliography

        path = resolve_vault_path(args.note)
        if not path.exists():
            _dump({"ok": False, "error": f"note not found: {path}"})
            return _done(exit_code=2, autolog=False)
        try:
            dossier = _slug_scratch(args) or _scratch_path()
        except ValueError as e:
            _dump({"ok": False, "error": str(e)})
            return _done(exit_code=2, autolog=False)
        if not dossier.exists():
            _dump({"ok": False, "error": f"dossier not found: {dossier}"})
            return _done(exit_code=2, autolog=False)
        result = check_bibliography(
            path.read_text(encoding="utf-8"), dossier.read_text(encoding="utf-8")
        )
        _dump(
            {"note": str(path), "dossier": str(dossier), **result},
            quiet=getattr(args, "quiet", False),
        )
        return _done(exit_code=0 if result["ok"] else 1, autolog=False)

    def _handle_sweep_canon(args):
        from tools.canon_sweep import sweep_canon

        result = sweep_canon(
            args.terms,
            books=args.books,
            exclude=args.exclude,
            canon_db=DEFAULT_CANON_DB,
        )
        shown = result
        if getattr(args, "quiet", False) and result.get("ok"):
            # The per-table list is the bulky part; the dossier keeps it.
            # A clipped forms list must say so, or a frequency claim off the
            # 10 shown forms reads a truncated set as complete.
            shown = {
                **result,
                "terms": [
                    {
                        **{k: v for k, v in t.items() if k != "tables"},
                        "tables_with_hits": len(t["tables"]),
                        "forms": t["forms"][:10],
                        # The full result may already hold a count of forms
                        # beyond its own cap; clipping adds to it.
                        **(
                            {
                                "forms_not_shown": t.get("forms_not_shown", 0)
                                + len(t["forms"])
                                - 10
                            }
                            if len(t["forms"]) > 10
                            else {}
                        ),
                    }
                    for t in result["terms"]
                ],
            }
        _dump(shown)
        argv = (
            list(args.terms)
            + (["--books"] + list(args.books) if args.books else [])
            + (["--exclude"] + list(args.exclude) if args.exclude else [])
        )
        return _done(argv, result, exit_code=0 if result.get("ok") else 1)

    def _handle_check_quotes(args):
        from tools.canon_paragraphs import check_quotes

        path = resolve_vault_path(args.note)
        if not path.exists():
            _dump({"ok": False, "error": f"note not found: {path}"})
            return _done(exit_code=2, autolog=False)
        result = check_quotes(
            path.read_text(encoding="utf-8"), DEFAULT_CANON_DB, DEFAULT_DPD_DB
        )
        _dump({"note": str(path), **result}, quiet=getattr(args, "quiet", False))
        return _done(exit_code=0 if result.get("ok") else 1, autolog=False)

    def _handle_check_citation_shape(args):
        path = resolve_vault_path(args.note)
        if not path.exists():
            _dump(
                {
                    "error": f"note not found: {path}",
                    "hint": (
                        "pass an absolute path, or a vault-relative one "
                        "(Vicaya/<file>.md) with VICAYA_VAULT_PATH set"
                    ),
                }
            )
            return _done(exit_code=2, autolog=False)
        findings = check_citation_shape_file(path)
        for f in findings:
            print(
                f"{f['file']}:{f['line']}:{f['verdict'].upper()}:"
                f"{f['ref']}:{f['context']}"
            )
        _dump(
            {"note": str(path), "findings": findings, "count": len(findings)},
            quiet=getattr(args, "quiet", False),
        )
        return _done(exit_code=1 if findings else 0, autolog=False)

    _QUIET_HELP = (
        "Compact stdout: truncate long text fields to a snippet. The FULL result "
        "is still written to the scratch dossier — use in gather sub-agents to "
        "keep context small."
    )
    _BRIEF_HELP = (
        "Plain text instead of JSON: one line per hit, centred on the match and "
        "grouped by source. Takes precedence over --quiet."
    )
    _QUIET_NOOP_HELP = (
        "Accepted so one call template fits every command; no effect here."
    )
    _SLUG_NOOP_HELP = (
        "Accepted so the Phase 7 exit commands share one call template; this "
        "command reads the note file, not a scratch, so it has no effect."
    )
    _SLUG_HELP = (
        "Target the scratch by slug (same resolution as scratch-resume), "
        "bypassing VICAYA_SCRATCH and the per-process state file — use on "
        "hosts where run state doesn't survive between shells."
    )

    pv = sub.add_parser("search-vault")
    pv.add_argument("query")
    pv.add_argument("--folder", default=None)
    pv.add_argument("--limit", type=int, default=20)
    pv.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pv.add_argument("--brief", action="store_true", help=_BRIEF_HELP)
    pv.set_defaults(func=_handle_search_vault)

    pc = sub.add_parser("search-canon")
    pc.add_argument("query")
    pc.add_argument(
        "--books",
        nargs="*",
        default=None,
        help="Book specifiers, e.g. 's*_mul' '*_att'. Default: sutta mūla.",
    )
    pc.add_argument("--lang", choices=["pali", "english", "any"], default="pali")
    pc.add_argument("--limit", type=int, default=20)
    pc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pc.add_argument("--brief", action="store_true", help=_BRIEF_HELP)
    pc.set_defaults(func=_handle_search_canon)

    pr = sub.add_parser("resolve-citation")
    pr.add_argument("book_code")
    pr.add_argument("paranum")
    pr.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pr.set_defaults(func=_handle_resolve_citation)

    pcc = sub.add_parser(
        "cross-check",
        help="App/model chain cross-check per VICAYA_CROSS_CHECK_CHAIN; "
        "falls back to # SELF_REVIEW: sentinel if unreachable. "
        "Reads prompt from stdin.",
    )
    pcc.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="seconds per chain entry; default scales with prompt size "
        "(180 s minimum, 900 s maximum). Preflight uses 60 when unset.",
    )
    pcc.add_argument(
        "--preflight",
        action="store_true",
        help="probe every chain entry with a tiny prompt (uses --timeout, "
        "typically passed as --timeout 60) and print per-entry status JSON "
        "instead of running a full cross-check",
    )
    pcc.add_argument(
        "--slug",
        default=None,
        help="log the review into this scratch (same resolution as "
        "scratch-resume) unless VICAYA_SCRATCH is set",
    )
    pcc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pcc.set_defaults(func=_handle_cross_check)

    py = sub.add_parser("search-youtube")
    py.add_argument("query")
    py.add_argument("--limit", type=int, default=20)
    py.add_argument(
        "--no-filter",
        action="store_true",
        help="Disable channel allowlist filtering (mostly for debug).",
    )
    py.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    py.set_defaults(func=_handle_search_youtube)

    pt = sub.add_parser("fetch-transcript")
    pt.add_argument("video_id")
    pt.add_argument("--lang", nargs="*", default=["en"])
    pt.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pt.set_defaults(func=_handle_fetch_transcript)

    pb = sub.add_parser(
        "lookup-book", help="Translate any CST book identifier into the others."
    )
    pb.add_argument(
        "value",
        help="cst_filename (s0101m.mul), table name (s0101m_mul), "
        "Pāḷi title, gui code (dn1), or DPD code (DN/DNa).",
    )
    pb.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pb.set_defaults(func=_handle_lookup_book)

    peo = sub.add_parser(
        "get-ebc-overview", help="Parse the EBC per-sutta overview card for SUTTA_CODE."
    )
    peo.add_argument("code", help="Sutta code, e.g. MN10, mn-10, mn 10, DN22, MA98.")
    peo.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    peo.set_defaults(func=_handle_get_ebc_overview)

    pga = sub.add_parser(
        "get-agama",
        help="Fetch Āgama parallel translations for a sutta. "
        "Reads get-ebc-overview parallels_agama, resolves each "
        "to its Patton or BDK file, and returns the full text. "
        "Missing codes are listed in parallels_missing.",
    )
    pga.add_argument("code", help="Sutta code, e.g. MN10, DN22.")
    pga.add_argument(
        "--max",
        dest="max_parallels",
        type=int,
        default=5,
        help="Maximum parallels to fetch (default: 5).",
    )
    pga.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pga.set_defaults(func=_handle_get_agama)

    pes = sub.add_parser(
        "search-ebc",
        help="Fixed-string grep across the Early Buddhist Connections vault.",
    )
    pes.add_argument("query")
    pes.add_argument(
        "--folder", default=None, help="Restrict to a subfolder of the EBC vault."
    )
    pes.add_argument("--limit", type=int, default=20)
    pes.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pes.set_defaults(func=_handle_search_ebc)

    pss = sub.add_parser(
        "search-sanskrit",
        help="Fixed-string grep across the local GRETIL Sanskrit corpus (.txt files).",
    )
    pss.add_argument("query")
    pss.add_argument(
        "--folder",
        default=None,
        help="Restrict to a subfolder, given as the full path from the clone root (e.g. 'gretil.sub.uni-goettingen.de/gretil/1_sanskr/1_veda').",
    )
    pss.add_argument("--limit", type=int, default=20)
    pss.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pss.add_argument("--brief", action="store_true", help=_BRIEF_HELP)
    pss.set_defaults(func=_handle_search_sanskrit)

    pcb = sub.add_parser(
        "search-chinese",
        help="Fixed-string search across the local CBETA Chinese canon (TEI XML).",
    )
    pcb.add_argument("query")
    pcb.add_argument(
        "--collection",
        default="T",
        help="CBETA collection folder (T = Taishō, X, J, …) or 'all'. Default: T.",
    )
    pcb.add_argument(
        "--text",
        default=None,
        help="Limit to one text id, e.g. 'T0099'. Overrides --collection.",
    )
    pcb.add_argument("--limit", type=int, default=20)
    pcb.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pcb.add_argument("--brief", action="store_true", help=_BRIEF_HELP)
    pcb.set_defaults(func=_handle_search_chinese)

    p84 = sub.add_parser(
        "search-84000",
        help="Case-insensitive paragraph search across the local 84000 translations "
        "of the Tibetan canon (English).",
    )
    p84.add_argument("query")
    p84.add_argument(
        "--toh",
        default=None,
        help="Limit to one Tohoku number, e.g. '297' ('1' also matches toh1-1, toh1-2, …).",
    )
    p84.add_argument("--limit", type=int, default=20)
    p84.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    p84.set_defaults(func=_handle_search_84000)

    poa = sub.add_parser(
        "search-openalex",
        help=(
            "Search the OpenAlex scholarly index (journal articles, chapters, "
            "monographs). Queries title+abstract over every spelling variant "
            "and merges. Returns metadata and abstracts, not full text."
        ),
    )
    poa.add_argument("query")
    poa.add_argument(
        "--also",
        action="append",
        default=None,
        metavar="TERM",
        help=(
            "Extra spelling to query, repeatable. The ASCII fold of the query "
            "is added automatically; pass the Sanskrit cognate, the hyphenated "
            "form and the English gloss here — those cannot be derived. The "
            "Pāḷi 'appamāṇa' returns 2 hits where the Sanskrit 'apramāṇa' "
            "returns 8."
        ),
    )
    poa.add_argument("--limit", type=int, default=25)
    poa.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    poa.set_defaults(func=_handle_search_openalex)

    plfc = sub.add_parser(
        "library-folders-check",
        help="Probe configured library folders paths and index health.",
    )
    plfc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    plfc.set_defaults(func=_handle_library_folders_check)

    pfr = sub.add_parser(
        "library-folders-refresh", help="Refresh the configured library folders index."
    )
    pfr.add_argument("--limit", type=int, default=None)
    pfr.add_argument(
        "--retry-failed",
        action="store_true",
        help="Re-extract unchanged files whose previous extraction "
        "did not succeed (e.g. after adding extractor support).",
    )
    pfr.set_defaults(func=_handle_library_folders_refresh)

    psfc = sub.add_parser(
        "search-library-folders", help="Search the configured library folders index."
    )
    psfc.add_argument("query")
    psfc.add_argument("--limit", type=int, default=20)
    psfc.add_argument("--include-duplicates", action="store_true")
    psfc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    psfc.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Abort the FTS5 query after N seconds (a stopword or common "
        "short phrase can otherwise force a full scan of a large index); "
        "prints a clear error instead of hanging.",
    )
    psfc.set_defaults(func=_handle_search_library_folders)

    prl = sub.add_parser(
        "read-library",
        help="Read a passage of one library document's full extracted text "
        "from the index (works with the source volume unmounted). --around "
        "centres on a phrase and lists the first 20 match offsets; --offset jumps "
        "to one.",
    )
    prl.add_argument("document_id", type=int, help="document_id from a library hit.")
    prl.add_argument("--around", default=None, help="Phrase to centre the window on.")
    prl.add_argument("--offset", type=int, default=None, help="Start offset.")
    prl.add_argument(
        "--chars", type=int, default=4000, help="Window size (default 4000, max 20000)."
    )
    prl.add_argument("--quiet", action="store_true", help=_QUIET_NOOP_HELP)
    prl.set_defaults(func=_handle_read_library)

    pfd = sub.add_parser(
        "library-folders-duplicates",
        help="Summarize duplicate clusters in the library folders index.",
    )
    pfd.add_argument("--samples", type=int, default=5)
    pfd.set_defaults(func=_handle_library_folders_duplicates)

    psp = sub.add_parser(
        "sc-parallels",
        help="SuttaCentral offline archive: list parallels for a citation "
        "(e.g. 'mn18') and return text + en translation where present.",
    )
    psp.add_argument("citation")
    psp.add_argument(
        "--no-text",
        action="store_true",
        help="Skip text retrieval; report parallel refs only.",
    )
    psp.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    psp.set_defaults(func=_handle_sc_parallels)

    pscs = sub.add_parser(
        "sc-search", help="Fixed-string grep across SuttaCentral offline root texts."
    )
    pscs.add_argument("query")
    pscs.add_argument(
        "--lang",
        default="pli",
        help="Root-text language: pli, lzh (Chinese Āgamas), san, pra, en, misc.",
    )
    pscs.add_argument("--limit", type=int, default=20)
    pscs.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pscs.set_defaults(func=_handle_sc_search)

    psi = sub.add_parser(
        "scratch-init", help="Create the scratch dossier file for a run."
    )
    psi.add_argument("slug")
    psi.add_argument(
        "--class",
        dest="run_class",
        default="sutta-anchored",
        choices=["sutta-anchored", "thematic"],
        help="thematic = non-sutta-anchored; auto-skips Phase 2.5/3b gates.",
    )
    psi.add_argument(
        "--question-original", default=None, help="The user's exact request wording."
    )
    psi.add_argument(
        "--question-polished",
        default=None,
        help="The polished research question (Phase 0 evidence).",
    )
    psi.add_argument(
        "--scope-assumptions",
        default=None,
        help="Inferred textual/interpretive scope, depth, seeds (Phase 0 evidence).",
    )
    psi.add_argument(
        "--ambiguity",
        default=None,
        choices=["clear", "minor_uncertainty", "unclear"],
        help="Ambiguity status (Phase 0 evidence). Providing this plus "
        "--question-polished and --scope-assumptions writes the "
        "Phase 0 gate automatically.",
    )
    psi.set_defaults(func=_handle_scratch_init)

    psl = sub.add_parser(
        "scratch-log",
        help="Append a manual entry to the scratch dossier under a phase.",
    )
    psl.add_argument(
        "phase", help="Phase id: 0, 1, 2, 2.5, 3, 3b, 4 (alias: 4a), 4b, 4c, 5, 6, 7"
    )
    psl.add_argument("tool", help="Tool/source name (free text).")
    psl.add_argument(
        "rest", nargs="*", help="Free-form args / query string (logged verbatim)."
    )
    psl.add_argument("--summary", default=None)
    psl.add_argument(
        "--summary-file",
        default=None,
        type=Path,
        help="Read the summary from this file (or '-' for stdin) instead of "
        "--summary. Use for any prose containing backticks or quotes: inside "
        "a double-quoted --summary the shell command-substitutes a backtick "
        "span away and silently drops the enclosed word.",
    )
    psl.add_argument(
        "--results",
        default=None,
        type=Path,
        help="Path to a JSON file whose contents will be embedded verbatim.",
    )
    psl.add_argument("--hits", default=None, type=int)
    psl.add_argument("--slug", default=None, help=_SLUG_HELP)
    psl.set_defaults(func=_handle_scratch_log)

    psg = sub.add_parser(
        "scratch-gate", help="Append the canonical exit-gate checklist for a phase."
    )
    psg.add_argument(
        "phase", help="Phase id: 0, 1, 2, 2.5, 3, 3b, 4 (alias: 4a), 4b, 4c, 5, 6, 7"
    )
    psg.add_argument("--slug", default=None, help=_SLUG_HELP)
    psg.set_defaults(func=_handle_scratch_gate)

    pssn = sub.add_parser(
        "scratch-set-note",
        help="Record the saved vault note (and PDF) path in the scratch "
        "header — sets the target of the Phase 7 [REJECTED] hard gate.",
    )
    pssn.add_argument(
        "note_path",
        help="Path to the saved vault note; absolute, or vault-relative "
        "(resolved against VICAYA_VAULT_PATH).",
    )
    pssn.add_argument(
        "--pdf",
        default=None,
        help="PDF path, or 'skipped' if PDF generation was skipped.",
    )
    pssn.add_argument("--slug", default=None, help=_SLUG_HELP)
    pssn.set_defaults(func=_handle_scratch_set_note)

    psa = sub.add_parser(
        "scratch-self-audit",
        help="Record the pre-completion failure checklist — "
        "scratch-gate 7 refuses until it is recorded.",
    )
    psa.add_argument(
        "--answer",
        action="append",
        default=None,
        metavar="TEXT",
        help="One answer per checklist question, in order; run with "
        "no --answer flags to print the questions.",
    )
    psa.add_argument(
        "--answer-file",
        action="append",
        default=None,
        type=Path,
        metavar="PATH",
        help="Read one answer per file, in order (or '-' for stdin), instead "
        "of --answer. Shell-safe: a backtick span inside a double-quoted "
        "--answer is substituted away and silently loses a word.",
    )
    psa.add_argument("--slug", default=None, help=_SLUG_HELP)
    psa.set_defaults(func=_handle_scratch_self_audit)

    psv = sub.add_parser(
        "scratch-verify",
        help="Verify every prior phase has its exit gate. Exits 1 on failure.",
    )
    psv.add_argument(
        "--through",
        default=None,
        help="Check gates through this phase id; default = highest gate written.",
    )
    psv.add_argument("--slug", default=None, help=_SLUG_HELP)
    psv.set_defaults(func=_handle_scratch_verify)

    pscc = sub.add_parser(
        "scratch-check-coverage",
        help="Flag library-folder hits gathered but absent from the vault "
        "note's citations or its Sources Investigated, Not Used table. "
        "Advisory — run before the Phase 7 gate, not a hard blocker.",
    )
    pscc.add_argument("--slug", default=None, help=_SLUG_HELP)
    pscc.add_argument(
        "--note",
        default=None,
        help="Check this file (e.g. the Phase 5 draft) instead of the "
        "recorded vault note.",
    )
    pscc.set_defaults(func=_handle_scratch_check_coverage)

    psr = sub.add_parser(
        "scratch-resume",
        help="Print the last gate written and the suggested next phase.",
    )
    psr.add_argument(
        "slug",
        nargs="?",
        default=None,
        help="Slug for the scratch file; omit if VICAYA_SCRATCH is set.",
    )
    psr.set_defaults(func=_handle_scratch_resume)

    psd = sub.add_parser(
        "scratch-digest",
        help="Print a short, line-numbered digest of the dossier: your own "
        "notes in full, each auto-logged call as one line with its first hits. "
        "Read this instead of `cat`-ing a dossier that can reach megabytes.",
    )
    psd.add_argument("--slug", default=None, help=_SLUG_HELP)
    psd.add_argument("--phase", default=None, help="Only this phase, e.g. 2 or 3b.")
    psd.add_argument("--top", type=int, default=2, help="Hits shown per call.")
    psd.add_argument("--width", type=int, default=90, help="Characters per snippet.")
    psd.set_defaults(func=_handle_scratch_digest)

    psw = sub.add_parser(
        "scratch-which",
        help="Print this run's active scratch path.",
    )
    psw.add_argument(
        "--raw",
        action="store_true",
        help='Print a bare path string instead of JSON — for shell variable assignment, e.g. SCRATCH="$(... scratch-which --raw)".',
    )
    psw.add_argument("--slug", default=None, help=_SLUG_HELP)
    psw.set_defaults(func=_handle_scratch_which)

    pvc = sub.add_parser(
        "verify-citation",
        help="Confirm a human sutta reference exists in dpd.db sutta_info.",
    )
    pvc.add_argument("ref", help='Reference, e.g. "SN 46.42", "MN60", "Sn 4.8".')
    pvc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pvc.set_defaults(func=_handle_verify_citation)

    pgp = sub.add_parser(
        "get-paragraph",
        help="Every row of one CST paragraph, under its real paragraph number, "
        "with variant readings removed. Give the paranum, or --row-id for any "
        "row inside the paragraph (a row id is never a citation number).",
    )
    pgp.add_argument("book_code", help="CST table name, e.g. s0202m_mul")
    pgp.add_argument("paranum", nargs="?", type=int, help="Paragraph number.")
    pgp.add_argument("--row-id", type=int, help="Any row id inside the paragraph.")
    pgp.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pgp.set_defaults(func=_handle_get_paragraph)

    pae = sub.add_parser(
        "apply-edits",
        help="Apply a JSON list of {old, new} text edits to a file, all or "
        "nothing: every old string must be found (exactly once unless "
        '"all": true) or the file is left untouched. Edits arrive on stdin.',
    )
    pae.add_argument("file", help="Absolute path of the draft or note to edit.")
    pae.set_defaults(func=_handle_apply_edits)

    pan = sub.add_parser(
        "audit-note",
        help="Test the claims an existing note makes about its references "
        "(quotes against the paragraph cited, footnote labels against the "
        "paragraph's real sutta, canon_refs codes) and list its Critical "
        "Gaps to search again. Run it on the old note at the start of an "
        "enrichment run.",
    )
    pan.add_argument("note", help="Path to the existing note.")
    pan.set_defaults(func=_handle_audit_note)

    pwl = sub.add_parser(
        "fetch-wisdomlib",
        help="Definitions of one term from WisdomLib (Phase 4c): the live "
        "page, else the newest Wayback snapshot. Each definition has its "
        "section, text and source. If both fail it returns blocked=true: "
        "record one gap and do not retry.",
    )
    pwl.add_argument("term", help="One term, with or without diacritics.")
    pwl.add_argument(
        "--no-archive", action="store_true", help="Do not fall back to Wayback."
    )
    pwl.add_argument(
        "--full",
        action="store_true",
        help="Keep each definition whole (default cuts each at 2,500 characters).",
    )
    pwl.set_defaults(func=_handle_fetch_wisdomlib)

    pwp = sub.add_parser(
        "fetch-wikipedia",
        help="Plain-text extract of one English Wikipedia article (Phase 4). "
        "Uses the system resolver, else DNS-over-HTTPS when DNS is sinkholed "
        "(0.0.0.0) or the connection fails. If both fail it returns "
        "blocked=true: record one gap and do not retry.",
    )
    pwp.add_argument("title", help="One article title, e.g. 'Atthakavagga'.")
    pwp.set_defaults(func=_handle_fetch_wikipedia)

    pcb = sub.add_parser(
        "check-bibliography",
        help="Flag bibliography entries (secondary, online, media) whose "
        "author or title appears nowhere in this run's dossier: those were "
        "written from memory. Advisory; a source read outside the helpers "
        "must be logged with scratch-log. Run before saving the note.",
    )
    pcb.add_argument("note", help="Path to the note (or the Phase 5 draft).")
    pcb.add_argument("--slug", default=None, help=_SLUG_HELP)
    pcb.set_defaults(func=_handle_check_bibliography)

    psc = sub.add_parser(
        "sweep-canon",
        help="Complete counts of each term in every canon table, grouped by "
        "evidence tier, with the word forms matched, stem and vowel-length "
        "probes, and hints. Run it before any absence or frequency claim.",
    )
    psc.add_argument("terms", nargs="+", help="Pāḷi terms or stems (one family).")
    psc.add_argument(
        "--books",
        nargs="*",
        action="extend",
        default=None,
        help="Table patterns to limit the sweep, e.g. 's*_mul'. Default: every "
        "table. A limited sweep is not canon-wide and says so.",
    )
    psc.add_argument(
        "--exclude",
        nargs="*",
        action="extend",
        default=None,
        help="Drop word forms that begin with any of these prefixes, e.g. "
        "mogha when sweeping ogha. Dropped forms are listed.",
    )
    psc.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    psc.set_defaults(func=_handle_sweep_canon)

    pcq = sub.add_parser(
        "check-quotes",
        help="Check each cited Pāḷi quote in a note against the paragraph its "
        "citation names — both a `>` blockquote with a `db:` footnote and the "
        "note template's `- Pāḷi:` bullet under a bold label. Advisory: reports "
        "quotes found in another paragraph, not found as written, or citing a "
        "missing paragraph.",
    )
    pcq.add_argument("note", help="Note path (absolute, or Vicaya/<file>.md).")
    pcq.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pcq.set_defaults(func=_handle_check_quotes)

    pcs = sub.add_parser(
        "check-citation-shape",
        help="Flag structurally malformed canon references in a note "
        "(too many addressing segments, or a leading segment over the "
        "collection's size). Structural only — no database lookups.",
    )
    pcs.add_argument("note", help="Path to a note file.")
    pcs.add_argument("--quiet", action="store_true", help=_QUIET_HELP)
    pcs.set_defaults(func=_handle_check_citation_shape)

    psn = sub.add_parser(
        "sutta-numbers",
        help="Look a sutta number up in both schemes (DPD/CST and "
        "SuttaCentral). A bare AN3.65 can name two different suttas; every "
        "match shows both codes and which one matched.",
    )
    psn.add_argument("code", help="A sutta code such as AN3.65 or SN45.175.")
    psn.set_defaults(func=_handle_sutta_numbers)

    pe = sub.add_parser(
        "env",
        help="Print VICAYA_* config as shell export lines (~ expanded, "
        'shell-quoted). Usage: eval "$(uv run tools/research_sources.py env)"',
    )
    pe.set_defaults(func=_handle_env)

    # The skill's call template prefixes every helper with the same flags, so a
    # subcommand that rejects one fails the whole call (issue #132: two chained
    # scratch-log notes were silently lost). Accept them everywhere; a flag a
    # command has no use for does nothing.
    for sp in sub.choices.values():
        try:
            sp.add_argument("--quiet", action="store_true", help=_QUIET_NOOP_HELP)
        except argparse.ArgumentError:
            pass  # the command already defines its own --quiet
    for name in ("check-citation-shape", "check-quotes"):
        sub.choices[name].add_argument("--slug", default=None, help=_SLUG_NOOP_HELP)

    args = p.parse_args()

    exit_code, autolog_argv, result_for_autolog, autolog = args.func(args)
    if autolog:
        _maybe_autolog(args.cmd, autolog_argv, result_for_autolog)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(_cli())
