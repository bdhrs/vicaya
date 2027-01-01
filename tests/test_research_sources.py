"""Integration tests for research_sources helpers.

Some tests hit real local systems (Obsidian CLI, SQLite canon db). Tests that
need optional tools or data are skipped automatically when unavailable, so the
suite stays green on a machine that doesn't have everything wired up yet.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.research_sources import (  # noqa: E402
    DEFAULT_CANON_DB,
    DEFAULT_DPD_DB,
    DEFAULT_GRETIL_PATH,
    CanonHit,
    VaultHit,
    lookup_book,
    resolve_citation,
    search_canon,
    search_sanskrit,
    search_vault,
)

# ---------- skip markers ----------

obsidian_available = pytest.mark.skipif(
    shutil.which("obsidian") is None, reason="obsidian CLI not installed"
)
_canon_db_present = DEFAULT_CANON_DB is not None and DEFAULT_CANON_DB.exists()
canon_available = pytest.mark.skipif(
    not _canon_db_present, reason="canon db not available"
)
dpd_available = pytest.mark.skipif(
    DEFAULT_DPD_DB is None or not DEFAULT_DPD_DB.exists(),
    reason="dpd.db not configured (VICAYA_DPD_DB)",
)


def _dpd_translator_present() -> bool:
    for candidate in (
        Path(__file__).resolve().parents[2]
        / "dpd-db"
        / "tools"
        / "cst_book_translator.py",
        Path.home()
        / "MyFiles"
        / "3_Active"
        / "dpd-db"
        / "tools"
        / "cst_book_translator.py",
    ):
        if candidate.exists():
            return True
    return False


cst_translator_available = pytest.mark.skipif(
    not _dpd_translator_present(),
    reason="dpd-db sibling repo with cst_book_translator.py not available",
)


# ---------- resolve_citation ----------


class TestResolveCitation:
    """Fallback behaviour — no dpd.db needed."""

    def test_machine_field(self):
        c = resolve_citation("s0201m_mul", "23")
        assert c.machine == "s0201m_mul:23"

    def test_mn_fallback_contains_nikaya_and_paranum(self):
        c = resolve_citation("s0201m_mul", "23")
        assert "MN" in c.human
        assert "23" in c.human
        assert c.pitaka == "Sutta"
        assert c.text_type == "mūla"

    def test_dn_fallback(self):
        c = resolve_citation("s0101m_mul", "1")
        assert "DN" in c.human
        assert c.pitaka == "Sutta"

    def test_vinaya_attakatha_fallback(self):
        c = resolve_citation("vin01a_att", "5")
        assert c.pitaka == "Vinaya"
        assert "aṭṭhakathā" in c.human
        assert "5" in c.human

    def test_abhidhamma_tika_fallback(self):
        c = resolve_citation("abh02t_tik", "7")
        assert c.pitaka == "Abhidhamma"
        assert "ṭīkā" in c.human

    def test_extra(self):
        c = resolve_citation("e0101n_mul", "1")
        assert c.pitaka == "Extra"

    def test_unknown_falls_back_gracefully(self):
        c = resolve_citation("xyz999_mul", "1")
        assert "1" in c.human

    def test_dpd_code_raises_with_lookup_book_hint(self):
        import pytest

        with pytest.raises(ValueError, match="lookup-book"):
            resolve_citation("VISM", "166")

    def test_gui_code_raises_with_lookup_book_hint(self):
        import pytest

        with pytest.raises(ValueError, match="lookup-book"):
            resolve_citation("DN", "1")


@dpd_available
class TestResolveCitationWithDPD:
    """DPD-backed lookup — skipped when VICAYA_DPD_DB is not set."""

    def test_mn60_para_97(self):
        c = resolve_citation("s0202m_mul", "97")
        assert c.human == "MN60 Apaṇṇakasuttaṃ para 97"
        assert c.machine == "s0202m_mul:97"
        assert c.pitaka == "Sutta"

    def test_an_kesamutti(self):
        c = resolve_citation("s0402m2_mul", "66")
        assert "Kesamutti" in c.human
        assert "para 66" in c.human

    def test_suttacentral_number_shown_when_it_differs(self):
        # #112: Kesamutti is AN3.66 in the DPD scheme and AN3.65 in SuttaCentral.
        c = resolve_citation("s0402m2_mul", "66")
        assert "AN3.66" in c.human
        assert c.suttacentral == "AN3.65"

    def test_suttacentral_number_absent_when_the_schemes_agree(self):
        assert resolve_citation("s0202m_mul", "97").suttacentral is None

    def test_sutta_numbers_returns_both_readings_of_a_bare_number(self):
        from tools.research_sources import sutta_numbers

        result = sutta_numbers("AN3.65")
        by_scheme = {m["matched_as"]: m for m in result["matches"]}
        assert by_scheme["dpd"]["name"] == "Sarabhasuttaṃ"
        assert by_scheme["suttacentral"]["name"] == "Kesamuttisuttaṃ"
        assert by_scheme["suttacentral"]["dpd_code"] == "AN3.66"
        assert by_scheme["suttacentral"]["canon_table"] == "s0402m2_mul"

    def test_sutta_numbers_accepts_spaces_and_unknown_codes(self):
        from tools.research_sources import sutta_numbers

        assert len(sutta_numbers("SN 45.175")["matches"]) == 2
        assert sutta_numbers("XX9.9")["matches"] == []

    def test_commentary_mn60(self):
        c = resolve_citation("s0202a_att", "92")
        assert c.human == "MNa60 para 92"
        assert c.pitaka == "Commentary"

    def test_range_paranum(self):
        c = resolve_citation("s0202m_mul", "97-99")
        assert "MN60" in c.human
        assert "para 97–99" in c.human

    def test_dn1(self):
        c = resolve_citation("s0101m_mul", "1")
        assert "DN1" in c.human
        assert "Brahmajāla" in c.human


@canon_available
class TestResolveCitationCanonHeadings:
    """Canon-DB heading naming for books sutta_info doesn't cover (#44)."""

    @dpd_available
    def test_snp_global_verse_resolves_to_correct_sutta(self):
        # Verse 452 is in Subhāsitasutta (SNP29); the old sutta_info
        # nearest-preceding lookup mislabelled it SNP28 (Padhānasutta).
        c = resolve_citation("s0505m_mul", "452")
        assert "SNP29" in c.human
        assert "Subhāsita" in c.human
        assert "SNP28" not in c.human

    def test_khp_repeating_paranum_flags_ambiguity(self):
        # Khp paranums restart per sutta: §10 occurs in several suttas, so
        # the resolver must not assert one sutta name (was: KHP9 Mettasuttaṃ).
        c = resolve_citation("s0501m_mul", "10")
        assert "Khuddakapāṭha" in c.human
        assert "Mettasutta" not in c.human or "repeats" in c.human
        assert "repeats" in c.human

    @dpd_available
    def test_jataka_repeating_verse_number_is_flagged_not_named(self):
        # #125: s0513m_mul numbers verses per nipāta, so §88 sits in 16 rows.
        # sutta_info's nearest-earlier lookup named "JA88 Sārambhajātakaṃ" for
        # a verse the agent had read in the Dasaratha jātaka.
        c = resolve_citation("s0513m_mul", "88")
        assert "repeats" in c.human
        assert not c.human.startswith("JA88")

    @dpd_available
    def test_jataka_two_never_borrows_a_neighbouring_jataka(self):
        # #125: sutta_info lists 27 of ~110 jātakas for s0514m_mul, so the
        # paragraph in Vessantara read as JA545 and §57 (in JA521) as JA527.
        assert "JA545" not in resolve_citation("s0514m_mul", "2113").human
        assert "JA527" not in resolve_citation("s0514m_mul", "57").human

    @dpd_available
    def test_restarting_commentary_numbers_are_flagged(self):
        # #125: the aṭṭhakathā path built "ANa…" labels from the mūla table
        # even where the commentary restarts its numbering.
        c = resolve_citation("s0506a_att", "5")
        assert "repeats" in c.human
        assert not c.human.startswith("VVa")

    def test_vism_gets_book_and_chapter_name(self):
        c = resolve_citation("e0101n_mul", "176")
        assert "Visuddhimagg" in c.human
        assert "Anussatikammaṭṭhānaniddes" in c.human
        assert "176" in c.human

    def test_patisambhidamagga_named(self):
        c = resolve_citation("s0517m_mul", "5")
        assert "Paṭisambhidāmagga" in c.human

    def test_nettippakarana_named(self):
        c = resolve_citation("s0519m_mul", "1")
        assert "Nettippakaraṇ" in c.human

    def test_kathavatthu_named(self):
        c = resolve_citation("abh03m3_mul", "1")
        assert "Kathāvatthu" in c.human

    def test_milindapanha_named_from_chapter_row(self):
        # s0518m_nrf has no rend='book' row; the title lives in the first
        # chapter row.
        c = resolve_citation("s0518m_nrf", "1")
        assert "Milindapañha" in c.human


class TestResolveCitationParanumExists:
    """#94 — a paranum with no row must not get a confident label.

    Every naming path resolves by nearest *preceding* heading/sutta_info row,
    so before this check `resolve-citation e0102n_mul 84` returned
    "Extra 0102 §84 — Visuddhimaggo" for a paranum with zero rows, and a
    sub-agent reported it as a real citation.
    """

    @staticmethod
    def _canon_db(tmp_path, paranums):
        """A minimal canon DB with one book table holding `paranums`."""
        db = tmp_path / "canon.db"
        with sqlite3.connect(db) as conn:
            conn.execute(
                "CREATE TABLE e0999n_mul "
                "(id INTEGER PRIMARY KEY, paranum TEXT, rend TEXT, pali_text TEXT)"
            )
            conn.execute(
                "INSERT INTO e0999n_mul (id, paranum, rend, pali_text) "
                "VALUES (1, '', 'book', 'Testabook')"
            )
            for i, p in enumerate(paranums, start=2):
                conn.execute(
                    "INSERT INTO e0999n_mul (id, paranum, rend, pali_text) "
                    "VALUES (?, ?, 'para', 'text')",
                    (i, str(p)),
                )
        return db

    def test_missing_paranum_is_flagged_and_not_named(self, tmp_path):
        db = self._canon_db(tmp_path, [10, 375])
        c = resolve_citation("e0999n_mul", "84", canon_db=db)
        assert c.paranum_exists is False
        assert "NO SUCH PARANUM" in c.human
        assert "do not cite" in c.human
        # The book name alone must not read as a resolved citation.
        assert not c.human.endswith("Testabook")

    def test_present_paranum_still_resolves_and_is_marked(self, tmp_path):
        db = self._canon_db(tmp_path, [10, 375])
        c = resolve_citation("e0999n_mul", "375", canon_db=db)
        assert c.paranum_exists is True
        assert "NO SUCH PARANUM" not in c.human
        assert "375" in c.human

    def test_unknown_when_canon_db_unavailable(self, tmp_path):
        # No canon DB to consult: unverifiable is not the same as bogus, so
        # the label is unchanged and the flag stays None.
        c = resolve_citation("e0999n_mul", "84", canon_db=tmp_path / "absent.db")
        assert c.paranum_exists is None
        assert "NO SUCH PARANUM" not in c.human

    def test_unknown_when_book_has_no_table(self, tmp_path):
        db = self._canon_db(tmp_path, [10])
        c = resolve_citation("e0998n_mul", "84", canon_db=db)
        assert c.paranum_exists is None
        assert "NO SUCH PARANUM" not in c.human

    def test_range_paranum_checks_first_endpoint(self, tmp_path):
        db = self._canon_db(tmp_path, [10, 375])
        c = resolve_citation("e0999n_mul", "84-86", canon_db=db)
        assert c.paranum_exists is False


@canon_available
class TestResolveCitationParanumExistsLive:
    """The reported case, against the real canon DB."""

    def test_vism_missing_paranum_flagged(self):
        c = resolve_citation("e0102n_mul", "84")
        assert c.paranum_exists is False
        assert "NO SUCH PARANUM" in c.human

    def test_vism_present_paranum_resolves(self):
        c = resolve_citation("e0101n_mul", "176")
        assert c.paranum_exists is True
        assert "Visuddhimagg" in c.human


# ---------- search_canon ----------


@canon_available
class TestSearchCanon:
    def test_pali_search_in_mn(self):
        hits = search_canon("dukkha", books=["s0201m_mul"], lang="pali", limit=3)
        assert len(hits) > 0
        for h in hits:
            assert isinstance(h, CanonHit)
            assert h.book_code == "s0201m_mul"
            assert "dukkha" in h.pali.lower()

    def test_english_search(self):
        hits = search_canon("suffering", books=["s0201m_mul"], lang="english", limit=3)
        # English translations may be sparse; tolerate empty result but not crash.
        for h in hits:
            assert "suffering" in h.english.lower()

    def test_prefix_expansion(self):
        hits = search_canon("dukkha", books=["s02*"], lang="pali", limit=5)
        assert len(hits) > 0
        # All hits should come from s02* tables.
        for h in hits:
            assert h.book_code.startswith("s02")

    def test_default_scope_is_suttas(self):
        # No `books` arg -> defaults to s*_mul tables.
        hits = search_canon("buddho", limit=3)
        for h in hits:
            assert h.book_code.startswith("s")


class TestSearchCanonNormalisation:
    """Hermetic tests for the normalised matcher against a fixture db.

    Each test reproduces a failure mode raw LIKE had: TEI tags breaking
    phrases, ṁ-vs-ṃ niggahita, sentence-initial capitals, NFD queries, and
    empty paranum on continuation rows.
    """

    @pytest.fixture
    def canon_db(self, tmp_path):
        db = tmp_path / "canon.db"
        import sqlite3

        with sqlite3.connect(db) as conn:
            conn.execute(
                "CREATE TABLE s0201m_mul (id INTEGER PRIMARY KEY, rend TEXT, "
                "paranum TEXT, pali_text TEXT, english_translation TEXT)"
            )
            conn.executemany(
                "INSERT INTO s0201m_mul (id, rend, paranum, pali_text, "
                "english_translation) VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        0,
                        "bodytext",
                        "1",
                        '<p rend="bodytext">Evaṃ me su<pb ed="V" n="1.0001" />taṃ – '
                        "ekaṃ samayaṃ bhagavā…</p>",
                        "Thus have I heard. On one   occasion the Blessed One…",
                    ),
                    (
                        1,
                        "gatha",
                        "",
                        '<p rend="gatha1">Karuṇāsītalahadayaṃ, paññāpajjota…</p>',
                        "",
                    ),
                    (
                        2,
                        "bodytext",
                        "5",
                        '<p rend="bodytext">Sabbe saṅkhārā aniccā.</p>',
                        "All conditioned things are impermanent.",
                    ),
                ],
            )
        return db

    def test_phrase_matches_across_embedded_tags(self, canon_db):
        hits = search_canon("evaṃ me sutaṃ", books=["s0201m_mul"], db_path=canon_db)
        assert len(hits) == 1
        assert hits[0].paranum == "1"

    def test_sutta_central_niggahita_matches_cst_storage(self, canon_db):
        hits = search_canon("evaṁ me sutaṁ", books=["s0201m_mul"], db_path=canon_db)
        assert len(hits) == 1

    def test_case_insensitive_pali(self, canon_db):
        # Stored text has sentence-initial "Evaṃ"; query is lowercase.
        hits = search_canon("evaṃ", books=["s0201m_mul"], db_path=canon_db)
        assert len(hits) >= 1

    def test_nfd_query_matches_nfc_storage(self, canon_db):
        import unicodedata

        nfd_query = unicodedata.normalize("NFD", "saṅkhārā aniccā")
        hits = search_canon(nfd_query, books=["s0201m_mul"], db_path=canon_db)
        assert len(hits) == 1
        assert hits[0].paranum == "5"

    def test_continuation_row_gets_preceding_paranum(self, canon_db):
        hits = search_canon(
            "karuṇāsītalahadayaṃ", books=["s0201m_mul"], db_path=canon_db
        )
        assert len(hits) == 1
        assert hits[0].paranum == "1"

    def test_english_multiword_whitespace_collapse(self, canon_db):
        # Stored English has irregular internal spacing.
        hits = search_canon(
            "on one occasion", books=["s0201m_mul"], lang="english", db_path=canon_db
        )
        assert len(hits) == 1

    def test_empty_query_returns_nothing(self, canon_db):
        assert search_canon("  ", books=["s0201m_mul"], db_path=canon_db) == []


# ---------- search_vault ----------


@obsidian_available
class TestSearchVault:
    def test_search_returns_list(self):
        # We don't know what's in the vault; just verify the call shape works.
        try:
            hits = search_vault("the", limit=3)
        except RuntimeError as e:
            if "unable to find Obsidian" in str(e):
                pytest.skip("Obsidian app not running")
            raise
        except subprocess.TimeoutExpired:
            pytest.skip("Obsidian CLI not responding")
        assert isinstance(hits, list)
        for h in hits:
            assert isinstance(h, VaultHit)


class TestSearchLibraryFoldersTimeout:
    def test_cli_reports_clean_error_on_timeout(self, monkeypatch, capsys):
        import tools.research_sources as rs
        from tools.library_folders import LibraryFoldersSearchTimeout as _Timeout

        fake_library_folders = MagicMock()
        fake_library_folders.LibraryFoldersSearchTimeout = _Timeout
        fake_library_folders.search.side_effect = _Timeout(
            "search timed out after 20s — query 'of' is too broad"
        )

        monkeypatch.setattr(
            rs, "_load_library_folders_module", lambda: fake_library_folders
        )
        monkeypatch.setattr(
            sys, "argv", ["research_sources", "search-library-folders", "of"]
        )

        assert rs._cli() == 1
        assert "too broad" in capsys.readouterr().err

    def test_timeout_diagnostic_also_lands_on_stdout_as_json(self, monkeypatch, capsys):
        # #87: callers parse stdout. A stderr-only diagnostic left them with
        # empty stdout and a JSON decode error — the very confusion #61's
        # clear-error fix was written to remove.
        import json

        import tools.research_sources as rs
        from tools.library_folders import LibraryFoldersSearchTimeout as _Timeout

        fake_library_folders = MagicMock()
        fake_library_folders.LibraryFoldersSearchTimeout = _Timeout
        fake_library_folders.search.side_effect = _Timeout(
            "search timed out after 20s — query 'of' is too broad"
        )
        monkeypatch.setattr(
            rs, "_load_library_folders_module", lambda: fake_library_folders
        )
        monkeypatch.setattr(
            sys, "argv", ["research_sources", "search-library-folders", "of"]
        )

        assert rs._cli() == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["ok"] is False
        assert payload["timed_out"] is True
        assert "too broad" in payload["error"]


class TestChannelAllowlist:
    def test_channel_allowlist_parses(self, tmp_path):
        from tools.research_sources import load_channel_allowlist

        f = tmp_path / "channels.md"
        f.write_text(
            "# header\n\n"
            "## Format\n\n"
            "```\n## trusted\n- Example In Fence\n```\n\n"
            "## trusted\n- Trusted A | UC1111111111111111111111\n\n"
            "## probationary\n- Prob A\n- Prob B | UC2222222222222222222222\n\n"
            "## excluded\n- Bad Channel\n",
            encoding="utf-8",
        )
        a = load_channel_allowlist(f)
        assert sorted(a.keys()) == ["excluded", "probationary", "trusted"]
        assert [c["name"] for c in a["trusted"]] == ["Trusted A"]
        assert a["trusted"][0]["channel_id"] == "UC1111111111111111111111"
        assert [c["name"] for c in a["probationary"]] == ["Prob A", "Prob B"]
        assert [c["name"] for c in a["excluded"]] == ["Bad Channel"]
        assert not any(c["name"] == "Example In Fence" for c in a["trusted"])

    def test_seeded_allowlist_loads_with_probationary_entries(self):
        from tools.research_sources import load_channel_allowlist

        a = load_channel_allowlist()
        assert len(a["probationary"]) >= 9


class TestSearchYouTube:
    def test_search_youtube_parses_yt_dlp_stdout(self, monkeypatch):
        from tools.research_sources import YouTubeHit, search_youtube

        fake_stdout = (
            "vid1|||Talk One|||Buddhist Insights @ Empty Cloud|||UCabc|||1234.5\n"
            "vid2|||Talk Two|||Random Slop Channel|||UCdef|||NA\n"
            "vid3|||Talk Three|||Buddha Tube|||UCghi|||60.0\n"
        )

        class Result:
            returncode = 0
            stdout = fake_stdout

        monkeypatch.setattr(
            "tools.research_sources.subprocess.run",
            MagicMock(return_value=Result()),
        )
        allowlist = {
            "trusted": [{"name": "Buddhist Insights @ Empty Cloud", "channel_id": ""}],
            "probationary": [],
            "excluded": [{"name": "Buddha Tube", "channel_id": ""}],
        }
        hits = search_youtube("anything", channels=allowlist, limit=10)
        assert len(hits) == 2
        assert all(isinstance(h, YouTubeHit) for h in hits)
        first = hits[0]
        assert first.video_id == "vid1"
        assert first.title == "Talk One"
        assert first.tier == "trusted"
        assert first.duration == 1234.5
        assert first.url == "https://youtu.be/vid1"
        assert hits[1].duration is None
        assert hits[1].tier == "probationary"

    def test_timeout_raises_instead_of_returning_empty(self, monkeypatch):
        import subprocess

        from tools.research_sources import search_youtube

        def boom(*a, **k):
            raise subprocess.TimeoutExpired(cmd="yt-dlp", timeout=120)

        monkeypatch.setattr("tools.research_sources.subprocess.run", boom)
        with pytest.raises(ValueError, match="timed out"):
            search_youtube("jhana", channels={})

    @pytest.mark.parametrize("error", [FileNotFoundError, PermissionError])
    def test_tool_that_cannot_run_raises_instead_of_a_traceback(
        self, monkeypatch, error
    ):
        from tools.research_sources import search_youtube

        def boom(*a, **k):
            raise error("yt-dlp")

        monkeypatch.setattr("tools.research_sources.subprocess.run", boom)
        with pytest.raises(ValueError, match="could not run"):
            search_youtube("jhana", channels={})

    def test_failed_exit_raises_with_error_text(self, monkeypatch):
        from tools.research_sources import search_youtube

        class Result:
            returncode = 1
            stdout = ""
            stderr = "ERROR: Sign in to confirm you're not a bot"

        monkeypatch.setattr(
            "tools.research_sources.subprocess.run",
            MagicMock(return_value=Result()),
        )
        with pytest.raises(ValueError, match="not a bot"):
            search_youtube("jhana", channels={})

    def test_cli_exits_1_with_error_json_and_no_autolog(self, monkeypatch, capsys):
        import json

        import tools.research_sources as rs

        monkeypatch.setattr(
            rs, "search_youtube", MagicMock(side_effect=ValueError("yt-dlp broke"))
        )
        logged = MagicMock()
        monkeypatch.setattr(rs, "_maybe_autolog", logged)
        monkeypatch.setattr(sys, "argv", ["research_sources", "search-youtube", "x"])
        assert rs._cli() == 1
        out, err = capsys.readouterr()
        assert json.loads(out)["error"] == "yt-dlp broke"
        assert "yt-dlp broke" in err
        logged.assert_not_called()


class TestTranscriptCache:
    def test_transcript_cache_hit_skips_network(self, tmp_path, monkeypatch):
        import json
        from dataclasses import asdict

        from tools.research_sources import (
            YouTubeTranscript,
            fetch_youtube_transcript,
        )

        cached = YouTubeTranscript(
            video_id="cachedvid",
            lang="en",
            is_auto=False,
            segments=[{"start": 0.0, "duration": 1.0, "text": "hello"}],
            fetched="2026-05-12",
        )
        (tmp_path / "cachedvid.json").write_text(
            json.dumps(asdict(cached)), encoding="utf-8"
        )

        try:
            import youtube_transcript_api

            monkeypatch.setattr(
                youtube_transcript_api.YouTubeTranscriptApi,
                "__init__",
                MagicMock(
                    side_effect=AssertionError(
                        "network must not be called on cache hit"
                    )
                ),
            )
        except ImportError:
            pass

        result = fetch_youtube_transcript("cachedvid", cache_dir=tmp_path)
        assert result is not None
        assert result.video_id == "cachedvid"
        assert result.is_auto is False
        assert result.segments[0]["text"] == "hello"


# ---------- search_sanskrit ----------

gretil_available = pytest.mark.skipif(
    DEFAULT_GRETIL_PATH is None or not DEFAULT_GRETIL_PATH.exists(),
    reason="GRETIL corpus not available (VICAYA_GRETIL_PATH)",
)


class TestSearchSanskrit:
    def test_returns_empty_when_unconfigured(self, tmp_path):
        from tools.research_sources import search_sanskrit

        result = search_sanskrit("atman", path=tmp_path / "nonexistent")
        assert result == []

    @gretil_available
    def test_returns_vault_hits(self):
        hits = search_sanskrit("atman", limit=5)
        assert isinstance(hits, list)
        for h in hits:
            assert isinstance(h, VaultHit)
            assert h.path.endswith(".htm")
            assert h.snippet


# ---------- search_chinese (CBETA) ----------


def _cbeta_file(root: Path, rel: str, title: str, body: str, chars: str = "") -> None:
    """Write a minimal CBETA TEI file shaped like the real xml-p5 layout."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt>'
        f'<title level="m" xml:lang="zh-Hant">{title}</title>'
        "</titleStmt></fileDesc>"
        f"<encodingDesc><charDecl>{chars}</charDecl></encodingDesc></teiHeader>"
        f"<text><body>{body}</body></text></TEI>",
        encoding="utf-8",
    )


@pytest.fixture
def cbeta_root(tmp_path):
    root = tmp_path / "cbeta"
    _cbeta_file(
        root,
        "T/T02/T02n0099.xml",
        "雜阿含經",
        '<lb n="0120a05" ed="T"/><p>愚癡無聞凡夫身觸\n'
        '<lb n="0120a06" ed="T"/>生諸受，苦痛逼迫。</p>'
        '<lb n="0120a07" ed="T"/><p>比丘<note place="inline">校勘記涅槃</note>'
        "<app><lem>正</lem><rdg>異讀涅槃</rdg></app>觀"
        '<g ref="#CB00145">\U000f0091</g>字<g ref="#CB00166">傭</g>。</p>'
        '<!-- <anchor xml:id="x1"/>校注涅槃 -->',
        chars=(
            '<char xml:id="CB00145"><charProp><localName>composition</localName>'
            '<value>[少/兔]</value></charProp><mapping type="unicode">U+3779</mapping></char>'
            '<char xml:id="CB00166"><charProp><localName>normalized form</localName>'
            "<value>傭</value></charProp></char>"
        ),
    )
    for vol, part in (("T05", "第1卷-第200卷"), ("T06", "第201卷-第400卷")):
        _cbeta_file(
            root,
            f"T/{vol}/{vol}n0220.xml",
            f"大般若波羅蜜多經({part})",
            '<lb n="0001a01" ed="T"/><p>涅槃涅槃</p>',
        )
    return root


class TestSearchChinese:
    def test_raises_when_unconfigured(self, tmp_path):
        from tools.research_sources import search_chinese

        with pytest.raises(ValueError, match="VICAYA_CBETA_PATH"):
            search_chinese("涅槃", path=tmp_path / "nonexistent")

    def test_phrase_across_line_break_reports_start_line(self, cbeta_root):
        from tools.research_sources import search_chinese

        result = search_chinese("凡夫身觸生諸受", path=cbeta_root)
        assert result["total_hits"] == 1
        assert result["hits"][0]["id"] == "T0099"
        assert result["hits"][0]["vol"] == "T02"
        assert result["hits"][0]["line"] == "0120a05"

    def test_notes_and_variant_readings_are_not_matched(self, cbeta_root):
        from tools.research_sources import search_chinese

        result = search_chinese("涅槃", text="T0099", path=cbeta_root)
        assert result["total_hits"] == 0

    def test_gaiji_resolves_through_chardecl(self, cbeta_root):
        from tools.research_sources import search_chinese

        # Real files write <g ref="#CB…">glyph</g>; the whole element must
        # become one character, not mapping + glyph.
        assert search_chinese("㝹字傭。", path=cbeta_root)["total_hits"] == 1
        assert search_chinese("傭傭", path=cbeta_root)["total_hits"] == 0

    def test_siddham_syllables_do_not_split_chinese_dharani(self, tmp_path):
        from tools.research_sources import search_chinese

        # A romanised Sanskrit line splits the Chinese as surely as Siddham.
        syllable = (
            '<cb:tt><cb:t xml:lang="san-tr">ta</cb:t>'
            '<cb:t xml:lang="zh-Hant">{}</cb:t></cb:tt>'
        )
        _cbeta_file(
            tmp_path,
            "T/T07/T07n0220.xml",
            "大般若波羅蜜多經",
            '<lb n="1110a26" ed="T"/><p>'
            + "".join(syllable.format(c) for c in "怛儞也他")
            + "</p>"
            '<p xml:lang="sa-Sidd"><g ref="#SD-A557">\U00104557</g><g ref="#SD-DA4A">'
            "\U00107a4a</g></p><p>唵娑婆訶</p>",
        )
        assert search_chinese("怛儞也他", path=tmp_path)["total_hits"] == 1
        # Whole Siddham paragraphs leave no glyphs in the snippet.
        snippet = search_chinese("唵娑婆訶", path=tmp_path)["hits"][0]["snippet"]
        assert "\U00104557" not in snippet

    def test_xml_comments_are_not_searched(self, cbeta_root):
        from tools.research_sources import search_chinese

        assert search_chinese("校注", path=cbeta_root)["total_hits"] == 0

    def test_foreign_edition_line_breaks_do_not_number_lines(self, tmp_path):
        from tools.research_sources import search_chinese

        _cbeta_file(
            tmp_path,
            "X/X01/X01n0005.xml",
            "某經",
            '<lb n="0001a01" ed="X"/><p>前文</p><lb n="0710b09" ed="R150"/><p>涅槃在此</p>'
            '<lb n="0001a02" ed="X"/><p>後文</p>',
        )
        hit = search_chinese("涅槃", collection="X", path=tmp_path)["hits"][0]
        assert (hit["vol"], hit["line"]) == ("X01", "0001a01")

    def test_loose_ids_and_whitespace_are_normalised(self, cbeta_root):
        from tools.research_sources import search_chinese

        for tid in ("T99", "t99", "t0099"):
            assert (
                search_chinese("凡夫身觸", text=tid, path=cbeta_root)["total_hits"] == 1
            )
        assert search_chinese("凡夫 身觸", path=cbeta_root)["total_hits"] == 1
        assert (
            search_chinese("涅槃", collection="t", path=cbeta_root)["total_hits"] == 4
        )

    def test_bad_input_raises_instead_of_zero_hits(self, cbeta_root):
        from tools.research_sources import search_chinese

        with pytest.raises(ValueError):
            search_chinese("涅槃", collection="Q", path=cbeta_root)
        with pytest.raises(ValueError):
            search_chinese("涅槃", collection="/", path=cbeta_root)
        with pytest.raises(ValueError):
            search_chinese("涅槃", text="T9999", path=cbeta_root)
        with pytest.raises(ValueError):
            search_chinese("  ", path=cbeta_root)

    def test_text_limits_scope_and_merges_split_text(self, cbeta_root):
        from tools.research_sources import search_chinese

        result = search_chinese("涅槃", text="T0220", path=cbeta_root)
        assert result["by_text"] == [
            {"id": "T0220", "title": "大般若波羅蜜多經", "count": 4}
        ]
        assert {h["id"] for h in result["hits"]} == {"T0220"}
        # Hits use the merged title too, not the per-volume one.
        assert {h["title"] for h in result["hits"]} == {"大般若波羅蜜多經"}

    def test_by_text_is_capped_but_total_texts_counts_all(
        self, cbeta_root, monkeypatch
    ):
        import tools.research_sources as rs

        _cbeta_file(
            cbeta_root,
            "T/T01/T01n0001.xml",
            "長阿含經",
            '<lb n="0001a01" ed="T"/><p>涅槃</p>',
        )
        monkeypatch.setattr(rs, "_BY_TEXT_MAX", 1)
        result = rs.search_chinese("涅槃", path=cbeta_root)
        assert result["total_texts"] == 2
        assert [t["id"] for t in result["by_text"]] == ["T0220"]

    def test_by_text_sorted_by_count(self, cbeta_root):
        from tools.research_sources import search_chinese

        _cbeta_file(
            cbeta_root,
            "T/T01/T01n0001.xml",
            "長阿含經",
            '<lb n="0001a01" ed="T"/><p>涅槃</p>',
        )
        result = search_chinese("涅槃", path=cbeta_root)
        assert [t["id"] for t in result["by_text"]] == ["T0220", "T0001"]
        assert result["total_hits"] == 5


@pytest.mark.parametrize(
    ("command", "env_var"),
    [("search-chinese", "VICAYA_CBETA_PATH"), ("search-84000", "VICAYA_84000_PATH")],
)
def test_unconfigured_corpus_cli_exits_1_with_error(tmp_path, command, env_var):
    # The path an agent actually takes: no clone on this machine must be an
    # error, not a zero-hit result that gets logged as an absence.
    import json
    import subprocess
    import sys

    run = subprocess.run(
        [sys.executable, "tools/research_sources.py", command, "x"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
        env={
            "VICAYA_SCRATCH": "/dev/null/none",
            "PATH": "/usr/bin:/bin",
            env_var: str(tmp_path / "missing"),
        },
    )
    assert run.returncode == 1
    assert "not configured" in json.loads(run.stdout)["error"]
    assert env_var in run.stderr


# ---------- search_84000 ----------


def _84000_file(root: Path, rel: str, title: str, body: str, key: str = "") -> None:
    """Write a minimal 84000 TEI file shaped like the real data-tei layout."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    bibl = f'<bibl key="{key}"/>' if key else "<bibl/>"
    path.write_text(
        "<TEI><teiHeader><fileDesc><titleStmt>"
        f'<title type="mainTitle" xml:lang="en">{title}</title>'
        '<author role="translatorEng">Jane\n   Doe</author>'
        f"</titleStmt><sourceDesc>{bibl}</sourceDesc></fileDesc></teiHeader>"
        f"<text><body>{body}</body></text></TEI>",
        encoding="utf-8",
    )


@pytest.fixture
def e84000_root(tmp_path):
    root = tmp_path / "84000"
    kg = "translations/kangyur/translations"
    _84000_file(
        root,
        f"{kg}/088-035_toh540,1078-the_dharani_surupa.xml",
        "The Dhāraṇī\n   Surūpa",
        "<p>The Four Immeasurables are taught.</p>",
        key="toh540",
    )
    _84000_file(
        root,
        f"{kg}/043-009_toh72-sutra_of_viradattas_questions.xml",
        "Vīradatta",
        "<p>Love and compassion<note>four immeasurables</note>.</p>"
        "<p>four immeasurables again</p><p>and the four immeasurables once more</p>",
    )
    _84000_file(
        root,
        "translations/tengyur/publications/093-001_toh3808-long_explanation.xml",
        "Long Explanation",
        "<p>the four immeasurables</p>",
        key="toh3808",
    )
    _84000_file(
        root,
        "translations/kangyur/placeholders/001-001_toh9999-stub.xml",
        "Stub",
        "<p>four immeasurables</p>",
    )
    return root


class TestSearch84000:
    def test_self_closing_and_nested_notes_keep_translation_text(self, tmp_path):
        from tools.research_sources import search_84000

        _84000_file(
            tmp_path,
            "translations/kangyur/translations/001-001_toh555-sutra.xml",
            "Golden Light",
            '<p>Kings<note index="1" xml:id="n1"/> rule.</p>'
            "<p>The ministers will be in harmony.</p>"
            "<p>End<note>outer <note>inner</note> tail replace-me</note>.</p>",
        )
        assert (
            search_84000("ministers will be in harmony", path=tmp_path)["total_hits"]
            == 1
        )
        assert search_84000("replace-me", path=tmp_path)["total_hits"] == 0
        assert search_84000("tail", path=tmp_path)["total_hits"] == 0

    def test_front_matter_is_labelled_and_snippet_holds_the_match(self, tmp_path):
        from tools.research_sources import search_84000

        long_para = "x " * 400 + "the four immeasurables here"
        _84000_file(
            tmp_path,
            "translations/kangyur/translations/001-001_toh8-pp.xml",
            "Hundred Thousand",
            f"</body><front><p>Summary: four immeasurables.</p></front><body><p>{long_para}</p>"
            "</body><back><gloss><p>Glossary: the four immeasurables.</p></gloss></back><body>",
        )
        hits = search_84000("four immeasurables", toh="Toh 8", path=tmp_path)["hits"]
        assert [h["section"] for h in hits] == ["front", "body", "back"]
        assert "four immeasurables" in hits[1]["snippet"]

    def test_empty_query_raises(self, e84000_root):
        from tools.research_sources import search_84000

        with pytest.raises(ValueError):
            search_84000("   ", path=e84000_root)

    def test_raises_when_unconfigured(self, tmp_path):
        from tools.research_sources import search_84000

        with pytest.raises(ValueError, match="VICAYA_84000_PATH"):
            search_84000("x", path=tmp_path / "nonexistent")

    def test_counts_paragraphs_skips_notes_and_placeholders(self, e84000_root):
        from tools.research_sources import search_84000

        result = search_84000("four immeasurables", path=e84000_root)
        assert result["total_hits"] == 4
        assert [t["toh"] for t in result["by_text"]] == ["72", "540,1078", "3808"]
        assert result["by_text"][0]["count"] == 2

    def test_toh_from_filename_and_hit_fields(self, e84000_root):
        from tools.research_sources import search_84000

        result = search_84000("four immeasurables", toh="1078", path=e84000_root)
        assert result["total_hits"] == 1
        hit = result["hits"][0]
        assert hit["toh"] == "540,1078"
        assert hit["title"] == "The Dhāraṇī Surūpa"
        assert hit["translator"] == "Jane Doe"
        assert hit["url"] == "https://84000.co/translation/toh540"

    def test_file_without_bibl_key_is_found_by_toh(self, e84000_root):
        from tools.research_sources import search_84000

        result = search_84000("again", toh="72", path=e84000_root)
        assert result["total_hits"] == 1
        assert result["hits"][0]["url"] == "https://84000.co/translation/toh72"

    def test_toh_prefix_matches_chapter_files(self, tmp_path):
        from tools.research_sources import search_84000

        _84000_file(
            tmp_path,
            "translations/kangyur/translations/001-001_toh1-1_chapter.xml",
            "Going Forth",
            "<p>going forth</p>",
        )
        assert search_84000("going", toh="1", path=tmp_path)["total_hits"] == 1
        assert search_84000("going", toh="11", path=tmp_path)["total_hits"] == 0

    def test_two_files_with_one_toh_share_a_row(self, tmp_path):
        from tools.research_sources import search_84000

        kg = "translations/kangyur/translations"
        for name in (
            "037-007_toh44-45-chapter_45_the_gandhavyuha_sutra",
            "037-007_toh44-45-chapter_45_the_stem_array",
        ):
            _84000_file(tmp_path, f"{kg}/{name}.xml", "The Stem Array", "<p>jewel</p>")
        result = search_84000("jewel", path=tmp_path)
        assert result["by_text"] == [
            {"toh": "44-45", "title": "The Stem Array", "count": 2}
        ]
        assert result["total_texts"] == 1


@cst_translator_available
class TestLookupBook:
    EXPECTED_KEYS = {
        "cst_filename",
        "cst_table",
        "cst_book_name",
        "gui_book_code",
        "dpd_book_code",
    }

    def _dn1(self, hits):
        assert len(hits) == 1
        h = hits[0]
        assert set(h.keys()) == self.EXPECTED_KEYS
        assert h["cst_filename"] == "s0101m.mul"
        assert h["cst_table"] == "s0101m_mul"
        assert h["gui_book_code"] == "dn1"
        assert h["dpd_book_code"] == "DN"
        assert "Sīlakkhandha" in h["cst_book_name"]

    def test_cst_filename(self):
        self._dn1(lookup_book("s0101m.mul"))

    def test_table_underscore(self):
        self._dn1(lookup_book("s0101m_mul"))

    def test_book_name(self):
        self._dn1(lookup_book("Dīghanikāya, Sīlakkhandhavaggapāḷi"))

    def test_gui_code(self):
        self._dn1(lookup_book("dn1"))

    def test_dpd_code_returns_all_dn_mula(self):
        hits = lookup_book("DN")
        assert len(hits) == 3
        assert all(h["dpd_book_code"] == "DN" for h in hits)
        assert {h["cst_table"] for h in hits} == {
            "s0101m_mul",
            "s0102m_mul",
            "s0103m_mul",
        }

    def test_empty_on_no_match(self):
        assert lookup_book("bogus") == []

    def test_empty_input(self):
        assert lookup_book("") == []


# ---------- _strip_xml ----------


class TestStripXml:
    def test_strips_tei_markup(self):
        from tools.research_sources import _strip_xml

        sample = '<p rend="bodytext">Sā <pb ed="T" n="1.0131" /> papañcārāmassa</p>'
        assert _strip_xml(sample) == "Sā papañcārāmassa"

    def test_decodes_common_entities(self):
        from tools.research_sources import _strip_xml

        assert _strip_xml("a &amp; b &lt;c&gt;") == "a & b <c>"

    def test_collapses_whitespace_and_preserves_diacritics(self):
        from tools.research_sources import _strip_xml

        assert _strip_xml("\n  ñāṇa   ā\n") == "ñāṇa ā"

    def test_handles_empty_and_none_safe(self):
        from tools.research_sources import _strip_xml

        assert _strip_xml("") == ""


# ---------- get-agama ----------

from tools.research_sources import DEFAULT_EBC_VAULT_PATH  # noqa: E402

_ebc_vault_present = (
    DEFAULT_EBC_VAULT_PATH is not None and DEFAULT_EBC_VAULT_PATH.exists()
)
ebc_available = pytest.mark.skipif(
    not _ebc_vault_present, reason="EBC vault not available (VICAYA_EBC_VAULT_PATH)"
)


class TestGetAgama:
    def test_returns_error_when_vault_missing(self, tmp_path):
        from tools.research_sources import get_agama_texts

        result = get_agama_texts("MN10", vault=tmp_path / "nonexistent")
        assert "error" in result
        assert result["parallels_found"] == []
        assert result["parallels_missing"] == []

    def test_returns_error_on_unknown_sutta(self):
        from tools.research_sources import get_agama_texts

        result = get_agama_texts("XX999")
        assert "error" in result

    def test_agama_code_returns_its_own_text(self, tmp_path):
        # 20260730-060651: `get-agama MA211` returned found: [] while the BDK
        # file was on disk, because only the code's parallels were looked up.
        from tools.research_sources import get_agama_texts

        folder = tmp_path / "+Suttas" / "Sutta Texts" / "Agamas BDK" / "ma-bdk"
        folder.mkdir(parents=True)
        (folder / "ma211-bdk.md").write_text("MA 211 text", encoding="utf-8")
        overviews = tmp_path / "+Suttas" / "Overviews Suttas" / "MA"
        overviews.mkdir(parents=True)
        (overviews / "MA211.md").write_text(
            "---\nparallels_agama: SA251\n---\n", encoding="utf-8"
        )

        result = get_agama_texts("ma 211", vault=tmp_path)

        assert [(f["code"], f["translator"]) for f in result["parallels_found"]] == [
            ("MA211", "BDK")
        ]
        assert result["parallels_found"][0]["text"] == "MA 211 text"
        assert result["parallels_missing"] == ["SA251"]

    def test_agama_code_without_overview_still_returns_its_text(self, tmp_path):
        from tools.research_sources import get_agama_texts

        folder = tmp_path / "+Suttas" / "Sutta Texts" / "Agamas BDK" / "ma-bdk"
        folder.mkdir(parents=True)
        (folder / "ma211-bdk.md").write_text("MA 211 text", encoding="utf-8")

        result = get_agama_texts("MA211", vault=tmp_path)

        assert "error" not in result
        assert result["parallels_found"][0]["code"] == "MA211"

    @ebc_available
    def test_mn10_returns_agama_texts(self):
        from tools.research_sources import get_agama_texts

        result = get_agama_texts("MN10")
        assert result["sutta_code"] == "MN10"
        assert len(result["parallels_found"]) >= 1
        first = result["parallels_found"][0]
        assert first["code"] in ("EA12.1", "MA31", "MA81", "MA98")
        assert first["translator"] in ("Patton", "BDK")
        assert len(first["text"]) > 100

    @ebc_available
    def test_missing_codes_reported_not_dropped(self):
        from tools.research_sources import get_agama_texts

        result = get_agama_texts("MN10")
        # EA27.1 exists in parallels_agama but has no file in the vault
        assert len(result["parallels_missing"]) >= 1

    @ebc_available
    def test_max_parallels_limits_results(self):
        from tools.research_sources import get_agama_texts

        result = get_agama_texts("MN10", max_parallels=2)
        assert len(result["parallels_found"]) + len(result["parallels_missing"]) <= 2

    @ebc_available
    def test_find_agama_path_sa_underscore(self):
        from tools.research_sources import _find_agama_path

        # SA1.167-style codes stored as sa1_167-unknown.md in sa-patton-1
        assert DEFAULT_EBC_VAULT_PATH is not None
        path, _ = _find_agama_path("SA1.167", DEFAULT_EBC_VAULT_PATH)
        if path is not None:
            assert path.exists()
            assert "sa-patton-1" in str(path)


class TestGetEbcOverviewQuietFlag:
    def test_get_ebc_overview_accepts_quiet_flag(self, monkeypatch):
        # Regression for issue #81: the dispatch prompt says to pass --quiet on
        # every search helper call, but get-ebc-overview's parser rejected it
        # (argparse exits 2 on an unrecognized argument).
        import tools.research_sources as rs

        monkeypatch.setattr(rs, "get_ebc_overview", lambda _code: None)
        monkeypatch.setattr(
            sys, "argv", ["research_sources.py", "get-ebc-overview", "XX99", "--quiet"]
        )
        assert rs._cli() == 1  # clean not-found exit, not an argparse error


class TestShellSafeLoggedText:
    """#98 — logged prose must survive the shell.

    Backticks inside a double-quoted --summary/--answer are command-substituted
    before the process sees the argument, silently deleting the enclosed word
    from the audit trail. Two runs lost logged content this way.
    """

    def test_bash_eats_backticks_in_double_quotes(self):
        # The failure mode itself, through a real shell: the word vanishes.
        out = subprocess.run(
            ['printf %s "a `gap` b"'],
            shell=True,
            capture_output=True,
            text=True,
        )
        assert "gap" not in out.stdout
        assert out.stdout == "a  b"

    def test_single_quotes_and_files_preserve_backticks(self, tmp_path):
        out = subprocess.run(
            ["printf %s 'a `gap` b'"], shell=True, capture_output=True, text=True
        )
        assert out.stdout == "a `gap` b"
        f = tmp_path / "summary.txt"
        f.write_text("a `gap` b", encoding="utf-8")
        assert f.read_text(encoding="utf-8") == "a `gap` b"

    def test_scratch_log_reads_summary_from_file(self, tmp_path, monkeypatch):
        import tools.research_sources as rs

        captured = {}

        def _fake_log(*_a, **kw):
            captured.update(kw)
            return tmp_path / "scratch.md"

        monkeypatch.setattr(rs, "scratch_log", _fake_log)
        summary = tmp_path / "summary.txt"
        summary.write_text("kept the `backticked` word", encoding="utf-8")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources.py",
                "scratch-log",
                "2",
                "search-canon",
                "--summary-file",
                str(summary),
            ],
        )

        assert rs._cli() == 0
        assert captured["summary"] == "kept the `backticked` word"

    def test_scratch_log_warns_on_unpaired_backtick(
        self, tmp_path, monkeypatch, capsys
    ):
        # An odd backtick count is the only detectable residue of a span the
        # shell already consumed — a matched pair vanishes without a trace.
        import tools.research_sources as rs

        monkeypatch.setattr(rs, "scratch_log", lambda *_a, **_kw: tmp_path / "s.md")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources.py",
                "scratch-log",
                "2",
                "search-canon",
                "--summary",
                "one ` survived, another was eaten",
            ],
        )

        assert rs._cli() == 0
        assert "unpaired backtick" in capsys.readouterr().out

    def test_scratch_log_quiet_when_backticks_balanced(
        self, tmp_path, monkeypatch, capsys
    ):
        import tools.research_sources as rs

        monkeypatch.setattr(rs, "scratch_log", lambda *_a, **_kw: tmp_path / "s.md")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources.py",
                "scratch-log",
                "2",
                "search-canon",
                "--summary",
                "a `balanced` span is fine",
            ],
        )

        assert rs._cli() == 0
        assert "unpaired backtick" not in capsys.readouterr().out

    def test_self_audit_reads_answers_from_files(self, tmp_path, monkeypatch):
        import tools.research_sources as rs

        captured = {}

        def _fake_audit(**kw):
            captured.update(kw)
            return {"ok": True}

        monkeypatch.setattr(rs, "scratch_self_audit", _fake_audit)
        files = []
        for i in range(2):
            f = tmp_path / f"a{i}.txt"
            f.write_text(f"answer {i} with `code`", encoding="utf-8")
            files.append(str(f))
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources.py",
                "scratch-self-audit",
                "--answer-file",
                files[0],
                "--answer-file",
                files[1],
            ],
        )

        assert rs._cli() == 0
        assert captured["answers"] == [
            "answer 0 with `code`",
            "answer 1 with `code`",
        ]


class TestVaultPathResolution:
    """#95 — every vault-facing command must accept the same path form.

    check-citation-shape resolved its note argument against the CWD alone, so
    the documented vault-relative form (Vicaya/<file>.md) reported "note not
    found" immediately after scratch-set-note had resolved that exact path.
    """

    def test_vault_relative_path_resolves_against_vault_env(
        self, tmp_path, monkeypatch
    ):
        from tools._common import resolve_vault_path

        vault = tmp_path / "vault"
        (vault / "Vicaya").mkdir(parents=True)
        note = vault / "Vicaya" / "note.md"
        note.write_text("# note\n", encoding="utf-8")
        monkeypatch.setenv("VICAYA_VAULT_PATH", str(vault))
        monkeypatch.chdir(tmp_path)

        assert resolve_vault_path("Vicaya/note.md") == note

    def test_absolute_path_is_used_as_given(self, tmp_path, monkeypatch):
        from tools._common import resolve_vault_path

        note = tmp_path / "note.md"
        note.write_text("# note\n", encoding="utf-8")
        monkeypatch.setenv("VICAYA_VAULT_PATH", str(tmp_path / "elsewhere"))

        assert resolve_vault_path(str(note)) == note

    def test_missing_path_returned_unchanged_for_caller_to_report(
        self, tmp_path, monkeypatch
    ):
        from tools._common import resolve_vault_path

        monkeypatch.setenv("VICAYA_VAULT_PATH", str(tmp_path))
        assert resolve_vault_path("Vicaya/absent.md") == Path("Vicaya/absent.md")

    def test_check_citation_shape_accepts_vault_relative_path(
        self, tmp_path, monkeypatch, capsys
    ):
        import tools.research_sources as rs

        vault = tmp_path / "vault"
        (vault / "Vicaya").mkdir(parents=True)
        note = vault / "Vicaya" / "note.md"
        note.write_text("# note\n\nNo citations here.\n", encoding="utf-8")
        monkeypatch.setenv("VICAYA_VAULT_PATH", str(vault))
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources.py", "check-citation-shape", "Vicaya/note.md"],
        )

        assert rs._cli() == 0
        assert "note not found" not in capsys.readouterr().out

    def test_apply_edits_accepts_vault_relative_path(
        self, tmp_path, monkeypatch, capsys
    ):
        import io

        import tools.research_sources as rs

        vault = tmp_path / "vault"
        (vault / "Vicaya").mkdir(parents=True)
        note = vault / "Vicaya" / "note.md"
        note.write_text("alpha beta\n", encoding="utf-8")
        monkeypatch.setenv("VICAYA_VAULT_PATH", str(vault))
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            sys, "stdin", io.StringIO('[{"old": "alpha", "new": "ALPHA"}]')
        )
        monkeypatch.setattr(
            sys, "argv", ["research_sources.py", "apply-edits", "Vicaya/note.md"]
        )

        assert rs._cli() == 0
        assert note.read_text(encoding="utf-8") == "ALPHA beta\n"
        assert "cannot read" not in capsys.readouterr().out

    def test_check_citation_shape_missing_note_hints_at_path_forms(
        self, tmp_path, monkeypatch, capsys
    ):
        import tools.research_sources as rs

        monkeypatch.setenv("VICAYA_VAULT_PATH", str(tmp_path))
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources.py", "check-citation-shape", "Vicaya/absent.md"],
        )

        assert rs._cli() == 2
        out = capsys.readouterr().out
        assert "note not found" in out
        assert "VICAYA_VAULT_PATH" in out


class TestLookupToolsQuietFlag:
    # Regression for issue #91: uniform pinned-prefix call templates append
    # --quiet to every helper call, but the lookup/verify tools' parsers
    # rejected it (argparse exits 2 on an unrecognized argument).

    def test_resolve_citation_accepts_quiet_flag(self, monkeypatch, capsys):
        import tools.research_sources as rs

        monkeypatch.setattr(
            rs, "resolve_citation", MagicMock(return_value={"human": "DN 31"})
        )
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources.py", "resolve-citation", "s0103m_mul", "242", "--quiet"],
        )
        assert rs._cli() == 0
        assert "DN 31" in capsys.readouterr().out

    def test_library_folders_check_accepts_quiet_flag(self, monkeypatch, capsys):
        # Regression for issue #104: #91's audit missed this subcommand, whose
        # parser took no arguments at all, so a uniform prefixed call template
        # still hit an argparse error on it.
        import tools.research_sources as rs

        monkeypatch.setattr(
            rs,
            "_load_library_folders_module",
            lambda: MagicMock(check=MagicMock(return_value={"status": "ok"})),
        )
        monkeypatch.setattr(
            sys, "argv", ["research_sources.py", "library-folders-check", "--quiet"]
        )
        assert rs._cli() == 0
        assert "ok" in capsys.readouterr().out

    def test_read_library_prints_full_passage_and_autologs(
        self, tmp_path, monkeypatch, capsys
    ):
        import tools.research_sources as rs
        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("read-library-log")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setenv("VICAYA_PHASE", "3")
        passage = "x" * 600
        read = MagicMock(return_value={"ok": True, "document_id": 322, "text": passage})
        monkeypatch.setattr(
            rs,
            "_load_library_folders_module",
            lambda: MagicMock(read_document=read),
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources.py",
                "read-library",
                "322",
                "--around",
                "fn 11",
                "--quiet",
            ],
        )

        assert rs._cli() == 0
        assert passage in capsys.readouterr().out
        read.assert_called_once_with(322, around="fn 11", offset=None, chars=4000)
        logged = path.read_text(encoding="utf-8")
        assert "· read-library" in logged
        assert '- args: `322 --around "fn 11" --chars 4000`' in logged

    def test_lookup_book_accepts_quiet_flag(self, monkeypatch, capsys):
        import tools.research_sources as rs

        monkeypatch.setattr(rs, "lookup_book", MagicMock(return_value={"gui": "dn1"}))
        monkeypatch.setattr(
            sys, "argv", ["research_sources.py", "lookup-book", "dn1", "--quiet"]
        )
        assert rs._cli() == 0
        assert "dn1" in capsys.readouterr().out

    def test_verify_citation_accepts_quiet_flag(self, monkeypatch):
        import tools.research_sources as rs

        monkeypatch.setattr(
            rs, "verify_citation", MagicMock(return_value={"exists": True})
        )
        monkeypatch.setattr(
            sys, "argv", ["research_sources.py", "verify-citation", "MN 10", "--quiet"]
        )
        assert rs._cli() == 0

    def test_fetch_transcript_accepts_quiet_flag(self, monkeypatch):
        import tools.research_sources as rs

        monkeypatch.setattr(
            rs, "fetch_youtube_transcript", MagicMock(return_value=None)
        )
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources.py", "fetch-transcript", "vid123", "--quiet"],
        )
        assert rs._cli() == 1  # clean no-transcript exit, not an argparse error


# ---------- sc-parallels / sc-search ----------

from tools.research_sources import DEFAULT_SC_DATA_PATH  # noqa: E402

sc_available = pytest.mark.skipif(
    DEFAULT_SC_DATA_PATH is None or not DEFAULT_SC_DATA_PATH.exists(),
    reason="SuttaCentral offline archive not available (VICAYA_SC_DATA_PATH)",
)


class TestSCParallels:
    def test_returns_empty_when_unconfigured(self, tmp_path):
        from tools.research_sources import sc_parallels

        assert sc_parallels("mn18", sc_root=tmp_path / "nonexistent") == []

    def test_returns_empty_on_empty_citation(self):
        from tools.research_sources import sc_parallels

        assert sc_parallels("") == []

    @sc_available
    def test_mn18_has_expected_parallels(self):
        from tools.research_sources import sc_parallels

        ps = sc_parallels("mn18", include_text=False)
        refs = {p.ref for p in ps}
        # MN18 has known parallels in Chinese (MĀ 115) and the EĀ.
        assert "ma115" in refs
        assert "ea40.10" in refs
        # Query itself should not appear in its own parallels list.
        assert "mn18" not in refs

    def test_expand_range_uid(self):
        from tools.research_sources import _sc_expand_range_uid

        assert _sc_expand_range_uid("sn12.1-2") == ["sn12.1", "sn12.2"]
        assert _sc_expand_range_uid("an1.6-10") == [
            "an1.6",
            "an1.7",
            "an1.8",
            "an1.9",
            "an1.10",
        ]
        # Not ranges: bare uid, hyphenated collection name, inverted range.
        assert _sc_expand_range_uid("sa298") == []
        assert _sc_expand_range_uid("ea-2.1") == []
        assert _sc_expand_range_uid("sn12.5-3") == []

    def test_range_stored_uid_resolves_by_membership(self, tmp_path):
        # Regression for issue #69: parallels.json stores sn12.1-2 as one range
        # uid; a lookup for the member sn12.2 previously returned [].
        import json

        from tools.research_sources import sc_parallels

        rel = tmp_path / "relationship"
        rel.mkdir(parents=True)
        (rel / "parallels.json").write_text(
            json.dumps([{"parallels": ["sn12.1-2", "sa298", "~ea49.5"]}]),
            encoding="utf-8",
        )
        ps = sc_parallels("sn12.2", sc_root=tmp_path, include_text=False)
        refs = {p.ref for p in ps}
        assert refs == {"sa298", "ea49.5"}
        # The range uid carrying the query itself is not one of its parallels.
        assert "sn12.1-2" not in refs
        # A direct lookup of the range uid still works and skips itself.
        ps_range = sc_parallels("sn12.1-2", sc_root=tmp_path, include_text=False)
        assert {p.ref for p in ps_range} == {"sa298", "ea49.5"}

    @pytest.fixture
    def lzh_archive(self, tmp_path):
        import json

        (tmp_path / "relationship").mkdir()
        (tmp_path / "relationship" / "parallels.json").write_text(
            json.dumps(
                [
                    {"parallels": ["sn36.6", "sa470", "t102"]},
                    {"parallels": ["mn17", "ma107-108", "sa9"]},
                ]
            ),
            encoding="utf-8",
        )
        html_dir = tmp_path / "html_text" / "lzh" / "sutta"

        def page(rel: str, uid: str, body: str) -> None:
            path = html_dir / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"<html><body><article id='{uid}'><header><p>Header</p></header>"
                f"{body}</article></body></html>",
                encoding="utf-8",
            )

        page(
            "sa/sa401-500/sa470.html",
            "sa470",
            "<p>如是我聞：</p><p>一時，佛住王舍城迦蘭陀"
            "<a class='ref t' id='t0119c29' href='#t0119c29'>T 0119c29</a>竹園。"
            "<a class='ref t' id='t-juan20' href='#t-juan20'>T -juan20</a></p>"
            "<footer><p>Taishō Tripiṭaka, CBETA credits</p></footer>",
        )
        # Not an Āgama uid: a Taishō text filed under sa-ot.
        page("sa-ot/t102.html", "t102", "<p>五陰譬喻經</p>")
        page("ma/ma107.html", "ma107", "<p>一百七</p>")
        page("ma/ma108.html", "ma108", "<p>一百八</p>")
        page("sa/sa1-100/sa9.html", "sa9", "<p>html version</p>")
        bilara = tmp_path / "sc_bilara_data" / "root" / "lzh" / "sct" / "sutta" / "sa"
        bilara.mkdir(parents=True)
        (bilara / "sa9_root-lzh-sct.json").write_text(
            json.dumps({"sa9:1": "bilara version"}), encoding="utf-8"
        )
        return tmp_path

    def test_html_only_uid_returns_inline_line_markers(self, lzh_archive):
        from tools.research_sources import sc_parallels

        by_ref = {p.ref: p for p in sc_parallels("sn36.6", sc_root=lzh_archive)}
        sa470 = by_ref["sa470"]
        # The fascicle anchor and the English footer are not Chinese text.
        assert sa470.text_lzh == "如是我聞：\n一時，佛住王舍城迦蘭陀[0119c29]竹園。"
        assert "no root text in offline archive" not in sa470.text_gaps
        # Only Āgama uids fall back to html_text; t102 stays a gap.
        assert by_ref["t102"].text_lzh == ""

    def test_bilara_wins_and_range_uid_joins_members(self, lzh_archive):
        from tools.research_sources import sc_parallels

        by_ref = {p.ref: p for p in sc_parallels("mn17", sc_root=lzh_archive)}
        assert by_ref["sa9"].text_lzh == "bilara version"
        assert by_ref["ma107-108"].text_lzh == "一百七\n\n一百八"

    def test_uid_with_no_text_keeps_gap(self, lzh_archive):
        import json

        from tools.research_sources import sc_parallels

        (lzh_archive / "relationship" / "parallels.json").write_text(
            json.dumps([{"parallels": ["sn1.1", "sa999"]}]), encoding="utf-8"
        )
        sa999 = sc_parallels("sn1.1", sc_root=lzh_archive)[0]
        assert sa999.text_lzh == ""
        assert "no root text in offline archive" in sa999.text_gaps

    @sc_available
    def test_sn12_2_returns_parallels_from_real_archive(self):
        from tools.research_sources import sc_parallels

        ps = sc_parallels("sn12.2", include_text=False)
        refs = {p.ref for p in ps}
        assert "sa298" in refs
        assert "sn12.2" not in refs
        assert "sn12.1-2" not in refs

    @sc_available
    def test_text_gaps_flagged_when_missing(self):
        from tools.research_sources import sc_parallels

        ps = sc_parallels("mn17", include_text=True)
        sht = next(p for p in ps if p.ref == "sht-sutta73")
        # No root text for this Sanskrit fragment exists offline — the gap
        # must be reported, not silently rendered as empty text.
        assert not any([sht.text_pali, sht.text_lzh, sht.text_san, sht.text_pra])
        assert "no root text in offline archive" in sht.text_gaps

    @sc_available
    def test_agama_text_read_from_html_when_bilara_lacks_it(self):
        from tools.research_sources import sc_parallels

        # MA115 has no bilara file; its text lives in html_text/lzh.
        ma115 = next(p for p in sc_parallels("mn18") if p.ref == "ma115")
        assert "[" in ma115.text_lzh
        assert "no root text in offline archive" not in ma115.text_gaps


class TestSCSearch:
    def test_returns_empty_when_unconfigured(self, tmp_path):
        from tools.research_sources import sc_search

        assert sc_search("anything", sc_root=tmp_path / "nonexistent") == []

    @sc_available
    def test_pli_search_returns_vault_hits(self):
        from tools.research_sources import sc_search

        hits = sc_search("papañca", lang="pli", limit=3)
        assert isinstance(hits, list)
        for h in hits:
            assert isinstance(h, VaultHit)
            assert h.path.endswith(".json")
            assert "papañca" in h.snippet


class TestScratchDossier:
    """End-to-end of the scratch CLI: init, log, gate refusal, verify, resume."""

    def test_init_creates_file_with_all_phase_sections(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            _SCRATCH_PHASES,
            scratch_init,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-slug")
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "Vicaya dossier — test-slug" in text
        for _, title, _ in _SCRATCH_PHASES:
            assert title in text

    def test_init_with_fields_fills_header_and_writes_phase0_gate(
        self, tmp_path, monkeypatch
    ):
        # Regression for issue #31: agents ran scratch-init, recorded the
        # question fields, then forgot scratch-gate 0 — every later gate
        # refused until gate 0 was backfilled. One-shot init must end that.
        from tools.research_sources import _read_state, scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init(
            "test-oneshot",
            question_original="what about anatta?",
            question_polished="What do the suttas say about anattā?",
            scope_assumptions="mūla only; neutral map; full note",
            ambiguity="clear",
        )
        text = path.read_text(encoding="utf-8")
        assert "**Question original:** what about anatta?" in text
        assert "**Question polished:** What do the suttas say about anattā?" in text
        assert "**Scope assumptions:** mūla only; neutral map; full note" in text
        assert "**Ambiguity status:** clear" in text
        assert "<fill in>" not in text
        assert "### PHASE 0 EXIT GATE" in text
        assert _read_state()["phase"] == "1"
        # Phase 1 gate must now succeed without any backfilling.
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        from tools.research_sources import scratch_log

        scratch_log("1", "search-vault", summary="test hit")
        assert scratch_gate("1")["ok"]

    def test_init_without_fields_keeps_placeholders_and_no_gate(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import _read_state, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("test-bare")
        text = path.read_text(encoding="utf-8")
        assert "**Question polished:** <fill in>" in text
        assert "### PHASE 0 EXIT GATE" not in text
        assert _read_state()["phase"] == "0"

    def test_init_with_partial_fields_fills_header_but_does_not_gate(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import _read_state, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init(
            "test-partial",
            question_polished="What do the suttas say about anattā?",
        )
        text = path.read_text(encoding="utf-8")
        assert "**Question polished:** What do the suttas say about anattā?" in text
        assert "**Scope assumptions:** <fill in>" in text
        assert "### PHASE 0 EXIT GATE" not in text
        assert _read_state()["phase"] == "0"

    def test_init_rejects_invalid_ambiguity(self, tmp_path, monkeypatch):
        import pytest

        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        with pytest.raises(ValueError, match="ambiguity"):
            scratch_init("test-bad-ambiguity", ambiguity="maybe")

    def test_init_with_fields_on_thematic_run_gates_phase0(self, tmp_path, monkeypatch):
        from tools.research_sources import _read_state, scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init(
            "test-oneshot-thematic",
            run_class="thematic",
            question_polished="How did lay devotion develop historically?",
            scope_assumptions="thematic; secondary literature emphasis",
            ambiguity="minor_uncertainty",
        )
        text = path.read_text(encoding="utf-8")
        assert "**Run class:** thematic" in text
        assert "### PHASE 0 EXIT GATE" in text
        assert _read_state()["phase"] == "1"
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        from tools.research_sources import scratch_log

        scratch_log("1", "search-vault", summary="test hit")
        assert scratch_gate("1")["ok"]

    def test_init_on_existing_file_ignores_fields(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("test-existing")
        again = scratch_init(
            "test-existing",
            question_polished="Should be ignored",
            scope_assumptions="ignored",
            ambiguity="clear",
        )
        assert again == path
        text = path.read_text(encoding="utf-8")
        assert "Should be ignored" not in text
        assert "### PHASE 0 EXIT GATE" not in text

    def test_cli_init_on_slug_with_progress_warns(self, tmp_path, monkeypatch, capsys):
        # Issue #60: re-running scratch-init on a slug that already has gates
        # and a note set must not silently reattach without a warning.
        import json

        import tools.research_sources as rs
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init(
            "reused-slug",
            question_polished="q",
            scope_assumptions="s",
            ambiguity="clear",
        )
        scratch_log("1", "search-vault", summary="hit", scratch=path)
        scratch_gate("1", scratch=path)
        note_path = path.parent / "note.md"
        note_path.write_text("# note", encoding="utf-8")
        result = scratch_set_note(str(note_path), scratch=path)
        assert result["ok"] is True

        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources", "scratch-init", "reused-slug"],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        assert "warning" in out
        assert "reused-slug" in out["warning"]
        assert "last gate: 1" in out["warning"]
        assert "note set" in out["warning"]

    def test_cli_init_fresh_slug_has_no_warning(self, tmp_path, monkeypatch, capsys):
        import json

        import tools.research_sources as rs

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources", "scratch-init", "brand-new-slug"],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        assert "warning" not in out

    def test_init_creates_date_prefixed_filename(self, tmp_path, monkeypatch):
        import re as _re

        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("date-prefix-slug")
        assert _re.match(r"\d{4}-\d{2}-\d{2}-date-prefix-slug\.md$", path.name)
        # The filename gets the date; the header keeps the bare slug.
        assert "Vicaya dossier — date-prefix-slug" in path.read_text(encoding="utf-8")

    def test_init_is_idempotent_across_dated_filename(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        first = scratch_init("resume-me")
        again = scratch_init("resume-me")
        assert again == first

    def test_resume_finds_date_prefixed_file_by_bare_slug(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_resume

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("resumable")
        result = scratch_resume(slug="resumable")
        assert result["ok"]
        assert result["path"] == str(path)

    def test_cli_slug_flag_targets_scratch_without_env_or_state(
        self, tmp_path, monkeypatch, capsys
    ):
        # Issue #79: on hosts where the per-process state file doesn't survive
        # between shells (pi), scratch-log/gate/which must be addressable by
        # slug alone, without VICAYA_SCRATCH or the state pointer.
        import json

        import tools.research_sources as rs
        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init(
            "slug-flag-run",
            question_polished="q",
            scope_assumptions="s",
            ambiguity="clear",
        )
        # Simulate a fresh shell: no env, no surviving state.
        monkeypatch.setattr("tools.scratch._read_state", lambda: {})

        monkeypatch.setattr(
            sys,
            "argv",
            [
                "research_sources",
                "scratch-log",
                "1",
                "search-vault",
                "--summary",
                "hit",
                "--slug",
                "slug-flag-run",
            ],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        assert out["path"] == str(path)

        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources", "scratch-gate", "1", "--slug", "slug-flag-run"],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        assert "### PHASE 1 EXIT GATE" in path.read_text(encoding="utf-8")

        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources", "scratch-which", "--slug", "slug-flag-run"],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["path"] == str(path)

    def test_cli_without_slug_fails_when_state_is_gone(self, tmp_path, monkeypatch):
        # Companion to the --slug test: the same fresh-shell condition without
        # the flag must still fail, proving the flag is what makes it work.
        import tools.research_sources as rs
        from tools.research_sources import scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        scratch_init(
            "slug-flag-lost",
            question_polished="q",
            scope_assumptions="s",
            ambiguity="clear",
        )
        monkeypatch.setattr("tools.scratch._read_state", lambda: {})
        monkeypatch.setattr(sys, "argv", ["research_sources", "scratch-gate", "1"])
        assert rs._cli() == 1

    def test_gate_refusal_message_says_what_to_run(self, tmp_path, monkeypatch):
        # Issue #31, second half: the refusal must name the exact command,
        # not just describe the missing gate.
        from tools.research_sources import scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-refusal-message")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        result = scratch_gate("2")
        assert result["ok"] is False
        assert "run scratch-gate 0 first" in result["message"]

    def test_log_appends_entry_under_named_phase(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_log

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-log")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_log(
            "2",
            "search-canon",
            args=["pabhassara", "--limit", "1"],
            summary="2 hits in AN",
            hits=2,
        )
        text = path.read_text(encoding="utf-8")
        assert "search-canon" in text
        assert "pabhassara" in text
        # entry must be inside the phase 2 section, not at end of file
        canon_idx = text.index("## Phase 2 — Canon")
        next_section_idx = text.index("## Phase 2.5")
        assert canon_idx < text.index("search-canon") < next_section_idx

    def test_gate_refuses_when_prior_gate_missing(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-gate-refuse")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        # Try to gate phase 2 without first gating phase 0 or 1.
        result = scratch_gate("2")
        assert result["ok"] is False
        assert result["missing_phase"] == "0"
        assert "expected_evidence" in result
        assert isinstance(result["expected_evidence"], list)
        assert result["expected_evidence"]
        # And it didn't write the phase 2 gate
        assert "PHASE 2 EXIT GATE" not in path.read_text(encoding="utf-8")

    def test_gate_appends_canonical_checklist_in_order(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            _PHASE_INDEX,
            scratch_gate,
            scratch_init,
            scratch_log,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-gate-ok")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for phase in ("0", "1", "2"):
            if phase in ("1", "2"):
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            r = scratch_gate(phase)
            assert r["ok"], r
        text = path.read_text(encoding="utf-8")
        for phase in ("0", "1", "2"):
            assert f"PHASE {phase} EXIT GATE" in text
            for item in _PHASE_INDEX[phase][2]:
                assert item in text

    def test_verify_reports_missing_with_expected_evidence(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init, scratch_verify

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-verify")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        # Skip 1; gate 2 should now refuse. Force-write phase 2 gate is blocked,
        # so verify against an explicit through-phase to surface the gap.
        result = scratch_verify(through="2")
        assert result["ok"] is False
        missing_phases = [m["phase"] for m in result["missing"]]
        assert "1" in missing_phases
        assert "2" in missing_phases
        # Every missing entry must carry the canonical evidence list.
        for m in result["missing"]:
            assert m["expected_evidence"]

    def test_verify_flags_gated_but_empty_phase(self, tmp_path, monkeypatch):
        import datetime

        from tools.research_sources import scratch_gate, scratch_init, scratch_verify
        from tools.scratch import _PHASE_INDEX, _append_under_phase, _gate_marker

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-empty")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        # Simulate a gate written directly (bypassing scratch_gate's content check)
        # — the scenario a crashed sub-agent could produce via direct file access.
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        _, title, evidence = _PHASE_INDEX["1"]
        block = "\n".join(
            [_gate_marker("1"), f"- timestamp: {ts}", f"- title: {title}"]
            + [f"- [ ] {item}" for item in evidence]
        )
        _append_under_phase(path, "1", block)
        result = scratch_verify(through="1")
        assert result["ok"] is False
        assert result["missing"] == []
        issues = {c["phase"]: c["issue"] for c in result["content_issues"]}
        assert issues.get("1") == "empty"

    def test_gate_refuses_when_no_content_logged(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-gate-refuses")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        result = scratch_gate("1")
        assert result["ok"] is False
        assert result["reason"] == "no logged evidence"
        assert "run the searches first" in result["message"]
        assert "### PHASE 1 EXIT GATE" not in path.read_text(encoding="utf-8")

    def test_gate_6_refuses_without_logged_cross_check(self, tmp_path, monkeypatch):
        # Regression for issue #72: Phase 6 was exempt from the content check,
        # so the review step could be silently skipped between synthesis and
        # the vault write.
        from tools.research_sources import scratch_gate, scratch_init, scratch_log

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-gate-6")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5"):
            if phase not in ("0", "5"):
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        result = scratch_gate("6")
        assert result["ok"] is False
        assert result["reason"] == "no logged evidence"
        assert "cross-check" in result["message"]
        scratch_log("6", "cross-check-review", summary="review output integrated")
        assert scratch_gate("6")["ok"]

    def test_verify_passes_when_phase_has_logged_content(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_verify,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-content")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        scratch_log("1", "search-vault", summary="3 vault hits on the term")
        scratch_gate("1")
        result = scratch_verify(through="1")
        assert result["ok"] is True
        assert result["content_issues"] == []

    def test_verify_flags_placeholder_text(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_verify,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-placeholder")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        scratch_log("1", "note", summary="would search for the term here")
        scratch_gate("1")
        result = scratch_verify(through="1")
        assert result["ok"] is False
        issues = {c["phase"]: c["issue"] for c in result["content_issues"]}
        assert issues.get("1") == "placeholder"

    def test_verify_ignores_placeholder_word_inside_inflected_text(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_verify,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-not-placeholder")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        scratch_log(
            "1",
            "search-canon",
            summary='DN15: "would searching still be found" — dependent origination',
        )
        scratch_gate("1")
        result = scratch_verify(through="1")
        assert result["ok"] is True
        assert result["content_issues"] == []

    def test_verify_ignores_placeholder_phrase_in_logged_results_and_quotes(
        self, tmp_path, monkeypatch
    ):
        # Regression for #54: the poisoned-arrow simile (s0203m_mul 63/64, real
        # text) contains "he would search for the arrow with a probe". It sits
        # inside the auto-logged JSON of a search-canon call, and in a quoted
        # block of a hand-written note; neither is a placeholder.
        import json

        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
        )

        simile = (
            "Having cut open the wound's entrance, he would search for the "
            "arrow with a probe."
        )
        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-arrow-simile")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        results = tmp_path / "hits.json"
        results.write_text(
            json.dumps(
                [{"book_code": "s0203m_mul", "paranum": "63", "english": simile}]
            ),
            encoding="utf-8",
        )
        scratch_log("2", "search-canon", results_file=results, hits=1)
        scratch_log("2", "note", summary=f"Quoted for the simile:\n> {simile}")
        from tools.scratch import _phase_body, _phase_content_issue

        body = _phase_body(path.read_text(encoding="utf-8"), "2")
        assert "he would search for the arrow" in body
        assert _phase_content_issue(body) is None

    def test_verify_default_checks_through_4c_not_high_water_mark(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_verify,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-4b-gap")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        for phase in ("1", "2", "2.5", "3", "3b", "4"):
            scratch_log(phase, "search", summary=f"real hit in {phase}")
            scratch_gate(phase)
        # Gates exist through phase 4; 4b/4c were never gated. The old verify
        # stopped at the high-water mark and passed — it must now flag the gap,
        # agreeing with scratch-gate 5 which requires 4b/4c.
        result = scratch_verify()
        assert result["ok"] is False
        missing_phases = {m["phase"] for m in result["missing"]}
        assert "4b" in missing_phases
        assert "4c" in missing_phases

    def test_verify_thematic_does_not_flag_autoskip_phases_missing(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_verify,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-thematic-skip", run_class="thematic")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_gate("0")
        for phase in ("1", "2"):
            scratch_log(phase, "search", summary=f"real hit in {phase}")
            scratch_gate(phase)
        # 2.5/3b are not gated yet, but a thematic run auto-skips them — verify
        # must not report them missing, only the genuinely-skipped phase 3.
        result = scratch_verify(through="3b")
        missing_phases = {m["phase"] for m in result["missing"]}
        assert "2.5" not in missing_phases
        assert "3b" not in missing_phases
        assert "3" in missing_phases

    def test_resume_reports_last_gate_and_next_phase(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_resume,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-resume")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for phase in ("0", "1", "2"):
            if phase in ("1", "2"):
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            scratch_gate(phase)
        result = scratch_resume("test-resume")
        assert result["ok"]
        assert result["last_gate"]["phase"] == "2"
        assert result["next_phase"] == "2.5"

    def test_resume_slug_ignores_stale_active_state(self, tmp_path, monkeypatch):
        from tools.research_sources import _write_state, scratch_init, scratch_resume

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        stale_path = scratch_init("stale-run")
        selected_path = scratch_init("selected-run")
        _write_state(stale_path, "0")

        result = scratch_resume("selected-run")

        assert result["ok"]
        assert result["path"] == str(selected_path)

    def test_resume_updates_active_state_to_selected_scratch(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            _read_state,
            _write_state,
            scratch_gate,
            scratch_init,
            scratch_resume,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        stale_path = scratch_init("stale-active")
        selected_path = scratch_init("selected-active")
        monkeypatch.setenv("VICAYA_SCRATCH", str(selected_path))
        scratch_gate("0")
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        _write_state(stale_path, "0")

        result = scratch_resume("selected-active")

        assert result["ok"]
        assert result["next_phase"] == "1"
        assert _read_state() == {"scratch": str(selected_path), "phase": "1"}

    def test_resume_thematic_run_reattaches_next_worked_phase(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            _read_state,
            scratch_gate,
            scratch_init,
            scratch_resume,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("thematic-resume", run_class="thematic")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        from tools.research_sources import scratch_log

        for phase in ("0", "1", "2"):
            if phase in ("1", "2"):
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]

        result = scratch_resume("thematic-resume")

        assert result["ok"]
        assert result["next_phase"] == "3"
        assert _read_state() == {"scratch": str(path), "phase": "3"}

    def test_phase_7_gate_refuses_when_vault_note_has_rejected(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_self_audit,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-rejected-gate")
        # Point the scratch file at a vault note containing a [REJECTED] tag.
        vault = tmp_path / "fake_note.md"
        vault.write_text(
            "# Note\n\nThe reviewer cited MN999 [REJECTED — not in sutta_info].\n",
            encoding="utf-8",
        )
        text = path.read_text(encoding="utf-8").replace(
            "**Vault note:** <set at Phase 7>",
            f"**Vault note:** {vault}",
        )
        path.write_text(text, encoding="utf-8")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        from tools.research_sources import scratch_log

        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            r = scratch_gate(phase)
            assert r["ok"], (phase, r)
        assert scratch_self_audit(answers=["none"] * 6)["ok"]
        result = scratch_gate("7")
        assert result["ok"] is False
        assert "[REJECTED]" in result["reason"] or "REJECTED" in result["reason"]
        assert result["offending_lines"]

    # Real logged paths: two readable Calibre books and one whose text
    # extraction failed.
    _SATIPATTHANA = (
        "Bodhirasa eBook Library/Bhikkhu Analayo/Satipatthana_ The Direct Path to "
        "Realization (6332)/Satipatthana_ The Direct Path to Realization - Bhikkhu "
        "Analayo.pdf"
    )
    _MANUAL = (
        "Bodhirasa eBook Library/Bhikkhu Bodhi/A Comprehensive Manual of Abhidhamm "
        "(597)/A Comprehensive Manual of Abhid - Bhikkhu Bodhi.pdf"
    )
    _SCAN = (
        "Bodhirasa eBook Library/Mahasi Sayadaw/Brahmavihara Dhamma (638)/"
        "Brahmavihara Dhamma - Mahasi Sayadaw.mobi"
    )
    _SATI_CITE = "Satipaṭṭhāna: The Direct Path to Realization — Bhikkhu Anālayo"
    _MANUAL_CITE = "A Comprehensive Manual of Abhidhamma — Bhikkhu Bodhi"

    @classmethod
    def _library_dossier(cls, *, read_ids=(), extra_hits=()) -> str:
        hits = [
            {
                "document_id": d,
                "title": p.rsplit("/", 1)[-1],
                "relative_path": p,
                "extraction_status": s,
            }
            for d, p, s in (
                (322, cls._SATIPATTHANA, "ok"),
                (935, cls._MANUAL, "ok"),
                (77, cls._SCAN, "empty"),
            )
        ] + list(extra_hits)
        text = (
            "### 2026-11-18T10:00:00 · search-library-folders\n- args: `x`\n"
            f"- results:\n```json\n{json.dumps(hits)}\n```\n"
        )
        for d in read_ids:
            payload = {"ok": True, "document_id": d, "extraction_status": "ok"}
            text += (
                "### 2026-11-18T10:01:00 · read-library\n- args: `%d`\n"
                "- results:\n```json\n%s\n```\n" % (d, json.dumps(payload))
            )
        return text

    @staticmethod
    def _books(entries) -> list:
        return [(e["book"], e["read_library"]) for e in entries]

    def test_unread_library_citations_flags_cited_unread_docs(self):
        from tools.scratch import unread_library_citations

        note = (
            f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n'
            "web_refs:\n  - https://x\n---\nBodhi agrees.[^lib-1]\n\n"
            "[^lib-1]: [[A Comprehensive Manual of Abhidhamma]] — Bhikkhu Bodhi\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert self._books(result["cited_not_read"]) == [
            (self._SATI_CITE, [322]),
            (self._MANUAL_CITE, [935]),
        ]
        assert result["flagged_unread_but_readable"] == []
        assert result["rejected_unread"] == []

    def test_unread_library_citations_clears_after_read_library(self):
        from tools.scratch import unread_library_citations

        note = (
            f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n---\nBodhi.[^lib-1]\n\n'
            f"[^lib-1]: [[A Comprehensive Manual of Abhidhamma]] — Bhikkhu Bodhi\n"
        )

        result = unread_library_citations(
            note, self._library_dossier(read_ids=(322, 935))
        )

        assert result == {
            "cited_not_read": [],
            "flagged_unread_but_readable": [],
            "rejected_unread": [],
        }

    def test_unread_library_citations_reading_one_copy_reads_the_book(self):
        from tools.scratch import unread_library_citations

        copy = {
            "document_id": 4410,
            "title": "Analayo_Satipatthana-The-Direct-Path-to-Realization.pdf",
            "relative_path": "Buddhist (English) eBooks, Journals, Dictionaries, "
            "Encyclopeadias & Articles in English/03. Guides to the Titpitaka & "
            "Other Works/04. Satipatthana/Bhikkhu Analayo/"
            "Analayo_Satipatthana-The-Direct-Path-to-Realization.pdf",
            "extraction_status": "ok",
        }
        note = f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n---\n'

        unread = unread_library_citations(
            note, self._library_dossier(extra_hits=[copy])
        )
        read = unread_library_citations(
            note, self._library_dossier(read_ids=(4410,), extra_hits=[copy])
        )

        assert self._books(unread["cited_not_read"]) == [(self._SATI_CITE, [322, 4410])]
        assert read["cited_not_read"] == []

    def test_unread_library_citations_flags_snippet_only_gap_line(self):
        from tools.scratch import unread_library_citations

        note = (
            "## Critical Gaps\n- Anālayo, *Satipaṭṭhāna: The Direct Path to "
            "Realization*, fn 11 snippet-only; volume unmounted.\n"
        )

        result = unread_library_citations(note, self._library_dossier(read_ids=(322,)))

        assert self._books(result["flagged_unread_but_readable"]) == [
            ("Satipatthana_ The Direct Path to Realization - Bhikkhu Analayo", [322])
        ]

    def test_unread_library_citations_flags_a_footnote_marker_on_a_gap_line(self):
        from tools.scratch import unread_library_citations

        note = (
            "## Critical Gaps\n- The manual's table[^lib-1] was snippet-only.\n\n"
            "[^lib-1]: [[A Comprehensive Manual of Abhidhamma]] — Bhikkhu Bodhi\n"
        )

        result = unread_library_citations(note, self._library_dossier(read_ids=(935,)))

        assert [e["read_library"] for e in result["flagged_unread_but_readable"]] == [
            [935]
        ]

    def test_unread_library_citations_exempts_failed_and_ungathered_docs(self):
        from tools.scratch import unread_library_citations

        note = (
            "Brahmavihara Dhamma — Mahasi Sayadaw is unread; memory cite.[^lib-1]\n\n"
            "[^lib-1]: [[The Ego Tunnel]] — Thomas Metzinger\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert result == {
            "cited_not_read": [],
            "flagged_unread_but_readable": [],
            "rejected_unread": [],
        }

    def test_unread_library_citations_snippet_rejection_needs_one_read(self):
        from tools.scratch import unread_library_citations

        note = (
            "## Sources Investigated, Not Used\n"
            "| Source | Tier | Reason |\n|---|---|---|\n"
            f"| {self._MANUAL_CITE} | T3 | tangential; snippet only |\n"
            f"| {self._SATI_CITE} | T3 | read; off-topic |\n"
            "## Critical Gaps\n- none\n"
        )

        before = unread_library_citations(note, self._library_dossier())
        after = unread_library_citations(note, self._library_dossier(read_ids=(935,)))

        assert self._books(before["rejected_unread"]) == [(self._MANUAL_CITE, [935])]
        assert before["cited_not_read"] == []
        assert before["flagged_unread_but_readable"] == []
        assert after["rejected_unread"] == []

    def test_unread_library_citations_any_snippet_rejection_needs_one_read(self):
        from tools.scratch import unread_library_citations

        # Reworded rejection from the 2026-11-18 brahma run; the same word in
        # the body is not a rejection and stays unflagged.
        note = (
            "The snippet for Anālayo's *Satipaṭṭhāna: The Direct Path to "
            "Realization* led to MN49.\n"
            "## Sources Investigated, Not Used\n"
            f"| {self._MANUAL_CITE} | T3 | Seen only as passing mentions in "
            "snippets |\n"
        )

        result = unread_library_citations(note, self._library_dossier(read_ids=(322,)))

        assert self._books(result["rejected_unread"]) == [(self._MANUAL_CITE, [935])]
        assert result["cited_not_read"] == []
        assert result["flagged_unread_but_readable"] == []

    def test_unread_library_citations_ignores_a_book_named_in_a_rejection_reason(
        self,
    ):
        from tools.scratch import unread_library_citations

        # The row rejects a web essay; the library book is only the reason's
        # point of comparison, so it needs no read.
        note = (
            "## Sources Investigated, Not Used\n"
            "| SuttaCentral essay on MN 10 | T3 | Snippet shows it only repeats "
            "Bodhi's A Comprehensive Manual of Abhidhamma |\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert result["rejected_unread"] == []

    def test_unread_library_citations_ignores_a_one_word_title_in_prose(self):
        from tools.scratch import unread_library_citations

        vism = {
            "document_id": 512,
            "title": "Visuddhimagga - Buddhaghosa.pdf",
            "relative_path": "Bodhirasa eBook Library/Buddhaghosa/Visuddhimagga "
            "(4410)/Visuddhimagga - Buddhaghosa.pdf",
            "extraction_status": "ok",
        }
        prose = "We should not read the Visuddhimagga as a meditation manual.\n"
        gap = "- Buddhaghosa's Visuddhimagga was snippet-only.\n"

        plain = unread_library_citations(
            prose, self._library_dossier(extra_hits=[vism])
        )
        flagged = unread_library_citations(
            gap, self._library_dossier(extra_hits=[vism])
        )

        assert plain["flagged_unread_but_readable"] == []
        assert [e["read_library"] for e in flagged["flagged_unread_but_readable"]] == [
            [512]
        ]

    def test_unread_library_citations_reading_a_copy_under_its_author_reads_it(
        self,
    ):
        from tools.scratch import unread_library_citations

        # The note credits the translator; Calibre credits the author. The
        # Calibre copy was read, so the book was read.
        calibre = {
            "document_id": 600,
            "title": "The Path of Purification - Buddhaghosa.pdf",
            "relative_path": "Bodhirasa eBook Library/Buddhaghosa/The Path of "
            "Purification (55)/The Path of Purification - Buddhaghosa.pdf",
            "cite_as": "The Path of Purification — Buddhaghosa",
            "extraction_status": "ok",
        }
        plain = {
            "document_id": 601,
            "title": "The Path of Purification.pdf",
            "relative_path": "Misc/The Path of Purification.pdf",
            "extraction_status": "ok",
        }
        cite = "The Path of Purification — Bhikkhu Ñāṇamoli"
        note = f'---\nlibrary_refs:\n  - "{cite}"\n---\n'

        read = unread_library_citations(
            note, self._library_dossier(read_ids=(600,), extra_hits=[calibre, plain])
        )
        unread = unread_library_citations(
            note, self._library_dossier(extra_hits=[calibre, plain])
        )

        assert read["cited_not_read"] == []
        assert self._books(unread["cited_not_read"]) == [(cite, [601])]

    def test_unread_library_citations_stops_library_refs_at_frontmatter_end(self):
        from tools.scratch import unread_library_citations

        # library_refs is the last key; the body list after `---` is not refs.
        note = (
            f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n---\n'
            f"- {self._MANUAL_CITE}: a body list item\n"
        )

        result = unread_library_citations(note, self._library_dossier(read_ids=(322,)))

        assert result["cited_not_read"] == []

    def test_unread_library_citations_tolerates_not_used_heading_variants(self):
        from tools.scratch import unread_library_citations

        # Trailing space and CRLF must still mark the table, so its rows are
        # not counted as citations.
        note = (
            "Body.\r\n### Sources Investigated, Not Used \r\n"
            f"| {self._MANUAL_CITE} | T3 | off-topic after reading |\r\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert result["cited_not_read"] == []

    def test_unread_library_citations_checks_same_level_section_after_not_used(
        self,
    ):
        from tools.scratch import unread_library_citations

        # A `###` Not Used section must end at the next `###`, or the section
        # after it escapes the citation check; a deeper heading stays inside.
        note = (
            "### Sources Investigated, Not Used\n"
            f"| {self._MANUAL_CITE} | T3 | off-topic after reading |\n"
            f"#### Sub-table\n| {self._MANUAL_CITE} | T3 | dup |\n"
            "### Findings\nAnālayo argues X.[^lib-1]\n\n"
            f"[^lib-1]: [[{self._SATI_CITE.split(' — ')[0]}]] — Bhikkhu Anālayo\n"
        )

        result = unread_library_citations(note, self._library_dossier())
        tabbed = unread_library_citations(
            note.replace("### Findings", "###\tFindings").replace(
                "### Sources", "###\tSources"
            ),
            self._library_dossier(),
        )

        assert [e["read_library"] for e in result["cited_not_read"]] == [[322]]
        assert [e["read_library"] for e in tabbed["cited_not_read"]] == [[322]]

    def test_unread_library_citations_flags_unmounted_claim_in_not_used_table(
        self,
    ):
        from tools.scratch import unread_library_citations

        # The real 2026-11-18 line that motivated the gate, now naming the book.
        note = (
            "## Sources Investigated, Not Used\n"
            f"| {self._SATI_CITE} | T3 | Index snippets only (volumes "
            "unmounted); see Critical Gaps |\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert [e["read_library"] for e in result["flagged_unread_but_readable"]] == [
            [322]
        ]
        assert result["cited_not_read"] == []

    def test_unread_library_citations_noop_without_library_hits(self):
        from tools.scratch import unread_library_citations

        note = f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n---\nunread.\n'

        result = unread_library_citations(note, "## Phase 3 — Library\n")

        assert result == {
            "cited_not_read": [],
            "flagged_unread_but_readable": [],
            "rejected_unread": [],
        }

    def test_unread_library_citations_finds_a_title_in_the_indexed_text(self, tmp_path):
        # Real case: the file is `prebish-article.pdf`; the title is printed
        # at the start of its text (offset 97 in the real index).
        from tools.library_folders import LibraryFoldersConfig, refresh
        from tools.scratch import unread_library_citations

        root = tmp_path / "library"
        articles = root / "06. Life of the Buddha" / "Articles"
        articles.mkdir(parents=True)
        source = articles / "prebish-article.txt"
        source.write_text(
            "Journal of Global Buddhism\n"
            "The Implications of the New Dating of the Buddha\n"
            "Charles S. Prebish\n\nBody of the article.\n",
            encoding="utf-8",
        )
        index = tmp_path / "index.sqlite"
        refresh(LibraryFoldersConfig(roots=[root], index=index))
        hit = {
            "document_id": 14491,
            "title": "prebish-article.txt",
            "relative_path": "06. Life of the Buddha/Articles/prebish-article.txt",
            "source_path": str(source),
            "extraction_status": "ok",
        }
        cite = "The Implications of the New Dating of the Buddha — Charles S. Prebish"
        note = f'---\nlibrary_refs:\n  - "{cite}"\n---\n'
        dossier = self._library_dossier(extra_hits=[hit])

        found = unread_library_citations(note, dossier, index=index)
        no_index = unread_library_citations(note, dossier, index=tmp_path / "none")

        assert self._books(found["cited_not_read"]) == [(cite, [14491])]
        assert no_index["cited_not_read"] == []

    def test_unread_library_citations_checks_each_book_in_a_grouped_rejection(self):
        from tools.scratch import unread_library_citations

        romanticism = {
            "document_id": 1283,
            "title": "Buddhist Romanticism - Thanissaro Bhikkhu.mobi",
            "relative_path": "Bodhirasa eBook Library/Thanissaro Bhikkhu/Buddhist "
            "Romanticism (1283)/Buddhist Romanticism - Thanissaro Bhikkhu.mobi",
            "extraction_status": "ok",
        }
        tunnel = {
            "document_id": 5758,
            "title": "The Ego Tunnel_ The Science of the Mind an - Thomas "
            "Metzinger.epub",
            "relative_path": "Bodhirasa eBook Library/Thomas Metzinger/The Ego "
            "Tunnel_ The Science of the Mind and the Myth of the Self (5758)/The "
            "Ego Tunnel_ The Science of the Mind an - Thomas Metzinger.epub",
            "extraction_status": "ok",
        }
        note = (
            "## Sources Investigated, Not Used\n"
            "| Buddhist Romanticism — Thanissaro Bhikkhu; The Ego Tunnel — Thomas "
            "Metzinger | T3 | snippets only |\n"
        )

        result = unread_library_citations(
            note,
            self._library_dossier(read_ids=(1283,), extra_hits=[romanticism, tunnel]),
        )

        assert self._books(result["rejected_unread"]) == [
            ("The Ego Tunnel — Thomas Metzinger", [5758])
        ]

    def test_unread_library_citations_reads_library_refs_from_frontmatter_only(self):
        from tools.scratch import unread_library_citations

        note = (
            "---\ntopic: x\n---\n# Note\n\nAn example of the format:\n\n"
            f'library_refs:\n  - "{self._SATI_CITE}"\n'
        )

        result = unread_library_citations(note, self._library_dossier())

        assert result["cited_not_read"] == []

    @staticmethod
    def _real_hit(doc_id, path, status="ok"):
        return {
            "document_id": doc_id,
            "title": path.rsplit("/", 1)[-1],
            "relative_path": path,
            "extraction_status": status,
        }

    def test_unread_library_citations_not_read_as_interpret_spares_a_read_book(self):
        from tools.scratch import unread_library_citations

        hit = self._real_hit(
            1807,
            "Bodhirasa eBook Library/Richard Gombrich/What The Buddha Thought (1807)/What The Buddha Thought - Richard Gombrich.docx",
        )
        prose = (
            "Gombrich's *What the Buddha Thought* does not read anattā as a "
            "denial of the self.\n"
        )
        snippet = "Gombrich's *What the Buddha Thought* was snippet-only.\n"
        dossier = self._library_dossier(read_ids=(1807,), extra_hits=[hit])

        assert (
            unread_library_citations(prose, dossier)["flagged_unread_but_readable"]
            == []
        )
        assert [
            e["read_library"]
            for e in unread_library_citations(snippet, dossier)[
                "flagged_unread_but_readable"
            ]
        ] == [[1807]]

    def test_unread_library_citations_reading_another_translation_does_not_count(
        self,
    ):
        from tools.scratch import unread_library_citations

        hits = [
            self._real_hit(
                4382,
                "Bodhirasa eBook Library/Edwin F. Bryant/The Yoga Sutras of Patanjali (10958)/The Yoga Sutras of Patanjali - Edwin F. Bryant.epub",
            ),
            self._real_hit(
                4383,
                "Bodhirasa eBook Library/Michael Beloved/Yoga Sutras of Patanjali (10957)/Yoga Sutras of Patanjali - Michael Beloved.pdf",
            ),
        ]
        note = (
            '---\nlibrary_refs:\n  - "The Yoga Sutras of Patanjali — Edwin F. '
            'Bryant"\n---\n'
        )

        result = unread_library_citations(
            note, self._library_dossier(read_ids=(4383,), extra_hits=hits)
        )

        assert [e["read_library"] for e in result["cited_not_read"]] == [[4382]]

    def test_unread_library_citations_keeps_reading_refs_after_a_blank_line(self):
        from tools.scratch import unread_library_citations

        note = f'---\nlibrary_refs:\n\n  - "{self._SATI_CITE}"\n---\n'

        result = unread_library_citations(note, self._library_dossier())

        assert [e["read_library"] for e in result["cited_not_read"]] == [[322]]

    def test_unread_library_citations_uses_the_latest_extraction_status(self):
        from tools.scratch import unread_library_citations

        note = f'---\nlibrary_refs:\n  - "{self._SATI_CITE}"\n---\n'
        later = self._real_hit(322, self._SATIPATTHANA)
        dossier = self._library_dossier().replace(
            '"extraction_status": "ok"', '"extraction_status": "empty"', 1
        )
        dossier += (
            "### 2026-11-18T11:00:00 · search-library-folders\n- args: `y`\n"
            f"- results:\n```json\n{json.dumps([later])}\n```\n"
        )

        result = unread_library_citations(note, dossier)

        assert [e["read_library"] for e in result["cited_not_read"]] == [[322]]

    def test_unread_library_citations_ignores_a_fenced_footnote_example(self):
        from tools.scratch import unread_library_citations

        note = (
            "Format example:\n\n```\n[^lib-1]: [[A Comprehensive Manual of "
            "Abhidhamma]] — Bhikkhu Bodhi\n```\n"
        )

        result = unread_library_citations(note, self._library_dossier())

        assert result["cited_not_read"] == []

    def test_unread_library_citations_gives_each_rejected_book_its_own_marker(self):
        from tools.scratch import unread_library_citations

        note = (
            "## Sources Investigated, Not Used\n"
            "| A Comprehensive Manual of Abhidhamma[^lib-1]; Satipaṭṭhāna: The "
            "Direct Path to Realization — Bhikkhu Anālayo | T3 | snippets only; "
            "see also[^lib-1] |\n\n"
            "[^lib-1]: [[A Comprehensive Manual of Abhidhamma]] — Bhikkhu Bodhi\n"
        )

        result = unread_library_citations(note, self._library_dossier(read_ids=(935,)))

        assert [e["read_library"] for e in result["rejected_unread"]] == [[322]]

    @classmethod
    def _studies(cls):
        return [
            cls._real_hit(
                doc_id,
                f"Bodhirasa eBook Library/Ann Author/{name} Studies ({doc_id})/"
                f"{name} Studies - Ann Author.epub",
            )
            for doc_id, name in ((911, "Alpha"), (912, "Beta"), (913, "Gamma"))
        ]

    def test_unread_library_citations_a_flag_blames_only_the_book_in_its_clause(self):
        from tools.scratch import unread_library_citations

        dessein = self._real_hit(
            901,
            "Bodhirasa eBook Library/Bart Dessein/Dessein Book Alpha (901)/"
            "Dessein Book Alpha - Bart Dessein.epub",
        )
        suen = self._real_hit(
            902,
            "Bodhirasa eBook Library/Wai Suen/Suen Book Beta (902)/"
            "Suen Book Beta - Wai Suen.epub",
        )
        note = (
            "Dessein's *Dessein Book Alpha* could not be read in the time "
            "available. Suen's *Suen Book Beta* argues the opposite view.\n"
        )
        dossier = self._library_dossier(read_ids=(902,), extra_hits=[dessein, suen])

        result = unread_library_citations(note, dossier)

        assert [e["read_library"] for e in result["flagged_unread_but_readable"]] == [
            [901]
        ]

    def test_unread_library_citations_a_flag_clause_naming_no_book_blames_the_line(
        self,
    ):
        from tools.scratch import unread_library_citations

        dessein = self._real_hit(
            901,
            "Bodhirasa eBook Library/Bart Dessein/Dessein Book Alpha (901)/"
            "Dessein Book Alpha - Bart Dessein.epub",
        )
        note = "Dessein's *Dessein Book Alpha* was consulted. Snippet only.\n"

        result = unread_library_citations(
            note, self._library_dossier(extra_hits=[dessein])
        )

        assert [e["read_library"] for e in result["flagged_unread_but_readable"]] == [
            [901]
        ]

    def test_unread_library_citations_entry_names_its_line_and_each_document(self):
        from tools.scratch import unread_library_citations

        note = (
            "## Sources Investigated, Not Used\n"
            "| Author, *Alpha Studies*, *Beta Studies*, *Gamma Studies* | T3 | "
            "not read |\n"
        )

        result = unread_library_citations(
            note, self._library_dossier(extra_hits=self._studies())
        )

        (entry,) = result["rejected_unread"]
        assert entry["read_library"] == [911, 912, 913]
        assert [d["title"] for d in entry["documents"]] == [
            "Alpha Studies - Ann Author",
            "Beta Studies - Ann Author",
            "Gamma Studies - Ann Author",
        ]
        assert entry["line"].startswith("Author, *Alpha Studies*")

    def test_phase_7_gate_message_says_what_counts_as_a_read(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_self_audit,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-unread-gate-message")
        note = tmp_path / "fake_note.md"
        note.write_text(
            "## Sources Investigated, Not Used\n"
            "| Satipaṭṭhāna: The Direct Path to Realization — Bhikkhu Anālayo | "
            "T3 | snippets only |\n",
            encoding="utf-8",
        )
        text = path.read_text(encoding="utf-8").replace(
            "**Vault note:** <set at Phase 7>", f"**Vault note:** {note}"
        )
        path.write_text(text + self._library_dossier(), encoding="utf-8")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        assert scratch_self_audit(answers=["none"] * 6)["ok"]

        result = scratch_gate("7")

        assert result["ok"] is False
        assert [e["read_library"] for e in result["rejected_unread"]] == [[322]]
        assert "VICAYA_SCRATCH=data/scratch/<slug>.md" in result["message"]
        assert "another tool" in result["message"]

    def test_unread_library_citations_text_lookup_respects_the_cited_volume(
        self, tmp_path
    ):
        from tools.library_folders import LibraryFoldersConfig, refresh
        from tools.scratch import unread_library_citations

        root = tmp_path / "library"
        folder = (
            root
            / "Bhikkhu Analayo"
            / "A Comparative Study Of The Majjhima Nikaya 1 (344)"
        )
        folder.mkdir(parents=True)
        source = (
            folder / "A Comparative Study Of The Majjhima Nikaya - Bhikkhu Analayo.txt"
        )
        source.write_text(
            "A Comparative Study of the Majjhima-nikaya Volume 1\nBhikkhu Analayo\n",
            encoding="utf-8",
        )
        index = tmp_path / "index.sqlite"
        refresh(LibraryFoldersConfig(roots=[root], index=index))
        hit = self._real_hit(
            344,
            "Bodhirasa eBook Library/Bhikkhu Analayo/A Comparative Study Of The Majjhima Nikaya 1 (344)/A Comparative Study Of The Majjhima Nikaya - Bhikkhu Analayo.pdf",
        )
        hit["source_path"] = str(source)
        note = (
            '---\nlibrary_refs:\n  - "A Comparative Study of the Majjhima-nikāya: '
            'Vol. 2 — Anālayo"\n---\n'
        )

        result = unread_library_citations(
            note, self._library_dossier(extra_hits=[hit]), index=index
        )

        assert result["cited_not_read"] == []

    def test_phase_7_gate_refuses_cited_library_doc_never_read(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_log,
            scratch_self_audit,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-unread-library-gate")
        vault = tmp_path / "note.md"
        vault.write_text(
            "# Note\n\nAnālayo argues.[^lib-1]\n\n"
            f"[^lib-1]: [[{self._SATI_CITE.split(' — ')[0]}]] — Bhikkhu Anālayo\n",
            encoding="utf-8",
        )
        text = path.read_text(encoding="utf-8").replace(
            "**Vault note:** <set at Phase 7>", f"**Vault note:** {vault}"
        )
        path.write_text(text + self._library_dossier(), encoding="utf-8")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"], phase
        assert scratch_self_audit(answers=["none"] * 6)["ok"]

        result = scratch_gate("7")

        assert result["ok"] is False
        assert [e["read_library"] for e in result["cited_not_read"]] == [[322]]
        assert "read-library" in result["message"]

    def test_thematic_run_auto_skips_2_5_and_3b(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            _read_state,
            scratch_gate,
            scratch_init,
            scratch_log,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("test-thematic", run_class="thematic")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for phase in ("0", "1", "2"):
            if phase in ("1", "2"):
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        # Gating phase 3 must succeed without the agent ever touching 2.5,
        # which would otherwise be a missing-prior-gate refusal.
        scratch_log("3", "search-library-folders", summary="library hit")
        assert scratch_gate("3")["ok"]
        text = path.read_text(encoding="utf-8")
        assert "PHASE 2.5 EXIT GATE" in text
        assert "AUTO-SKIPPED (thematic run)" in text
        # Advance skips over the auto-skipped 3b → next worked phase is 4.
        assert _read_state()["phase"] == "4"
        # Gating 4 auto-skips 3b too.
        scratch_log("4", "search-web", summary="web hit")
        assert scratch_gate("4")["ok"]
        assert "PHASE 3b EXIT GATE" in path.read_text(encoding="utf-8")

    def test_sutta_anchored_run_still_requires_2_5(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-anchored")  # default class
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for phase in ("0", "1", "2"):
            scratch_gate(phase)
        # No auto-skip: gating 3 refuses because 2.5 is missing.
        assert scratch_gate("3")["ok"] is False

    def test_state_file_resolves_scratch_without_env(self, tmp_path, monkeypatch):
        from tools.research_sources import _scratch_path, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("test-state")
        # No env set — resolution falls through to the active-state file.
        assert _scratch_path() == path

    def test_state_file_is_keyed_to_run(self, tmp_path, monkeypatch):
        from tools.research_sources import _state_file

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        # The state-pointer filename carries the run key, so it is per-run,
        # not a single global ".active".
        monkeypatch.setattr("tools.scratch._run_key", lambda: "run-A")
        assert _state_file() == tmp_path / ".active-run-A.json"
        monkeypatch.setattr("tools.scratch._run_key", lambda: "run-B")
        assert _state_file() == tmp_path / ".active-run-B.json"

    def test_opencode_session_id_keys_the_run(self, monkeypatch):
        # Regression for #155: under one long-lived `opencode serve`, every
        # session's shell has the same agent process, so the process key gave
        # two parallel runs one state file.
        from tools import scratch

        scratch._run_key.cache_clear()
        monkeypatch.setenv("OPENCODE_SESSION_ID", "ses_AAA")
        assert scratch._run_key() == "ses_AAA"
        scratch._run_key.cache_clear()
        monkeypatch.setenv("OPENCODE_SESSION_ID", "ses_BBB")
        assert scratch._run_key() == "ses_BBB"
        scratch._run_key.cache_clear()
        monkeypatch.delenv("OPENCODE_SESSION_ID")
        assert scratch._run_key() != "ses_BBB"
        scratch._run_key.cache_clear()

    def test_parallel_runs_do_not_hijack_each_others_pointer(
        self, tmp_path, monkeypatch
    ):
        # Regression for the ".active scratch pointer hijack": a second run's
        # scratch-init must not redirect the first run's auto-log target.
        from tools.research_sources import _scratch_path, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)

        # Run A initialises, then run B (different agent process) initialises.
        monkeypatch.setattr("tools.scratch._run_key", lambda: "agent-A")
        path_a = scratch_init("question-a")
        monkeypatch.setattr("tools.scratch._run_key", lambda: "agent-B")
        path_b = scratch_init("question-b")

        # Each run still resolves to its OWN scratch — B did not clobber A.
        monkeypatch.setattr("tools.scratch._run_key", lambda: "agent-A")
        assert _scratch_path() == path_a
        monkeypatch.setattr("tools.scratch._run_key", lambda: "agent-B")
        assert _scratch_path() == path_b

    def test_concurrent_appends_do_not_lose_entries(self, tmp_path, monkeypatch):
        # Regression for the "lost append": a run's subagents auto-log to the
        # same scratch concurrently; every entry must survive the read→write race.
        import threading

        from tools.research_sources import _append_under_phase, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        path = scratch_init("concurrent-append")

        n = 40
        barrier = threading.Barrier(n)

        def worker(i: int) -> None:
            barrier.wait()  # release all writers at once to maximise contention
            _append_under_phase(path, "2", f"### entry-{i:03d}")

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        text = path.read_text(encoding="utf-8")
        for i in range(n):
            assert f"entry-{i:03d}" in text, f"lost append: entry-{i:03d}"

    def test_gate_advances_active_phase_in_state(self, tmp_path, monkeypatch):
        from tools.research_sources import _read_state, scratch_gate, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        scratch_init("test-advance")
        assert _read_state()["phase"] == "0"
        scratch_gate("0")
        assert _read_state()["phase"] == "1"

    def test_autolog_uses_env_scratch_over_active_state(self, tmp_path, monkeypatch):
        from tools.research_sources import _maybe_autolog, _write_state, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        stale_path = scratch_init("autolog-stale")
        selected_path = scratch_init("autolog-selected")
        _write_state(stale_path, "0")
        monkeypatch.setenv("VICAYA_SCRATCH", str(selected_path))
        monkeypatch.setenv("VICAYA_PHASE", "1")

        _maybe_autolog("search-vault", ["dukkha"], [])

        assert "search-vault" in selected_path.read_text(encoding="utf-8")
        assert "search-vault" not in stale_path.read_text(encoding="utf-8")

    def test_autolog_uses_active_state_without_env(self, tmp_path, monkeypatch):
        from tools.research_sources import _maybe_autolog, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        monkeypatch.delenv("VICAYA_PHASE", raising=False)
        path = scratch_init("autolog-active")

        _maybe_autolog("search-vault", ["dukkha"], [])

        assert "search-vault" in path.read_text(encoding="utf-8")

    def test_autolog_flags_unpinned_phase_from_shared_pointer(
        self, tmp_path, monkeypatch
    ):
        """Issue #55: a phase inferred from the shared run pointer (no explicit
        VICAYA_PHASE) can be stale by the time a sibling sub-agent's call lands —
        so unpinned auto-logs must carry a visible marker a spot-check can catch."""
        from tools.research_sources import _maybe_autolog, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.delenv("VICAYA_SCRATCH", raising=False)
        monkeypatch.delenv("VICAYA_PHASE", raising=False)
        path = scratch_init("autolog-unpinned")

        _maybe_autolog("search-vault", ["dukkha"], [])

        assert "phase-source: run-pointer" in path.read_text(encoding="utf-8")

    def test_autolog_pinned_phase_has_no_unpinned_marker(self, tmp_path, monkeypatch):
        from tools.research_sources import _maybe_autolog, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("autolog-pinned")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setenv("VICAYA_PHASE", "1")

        _maybe_autolog("search-vault", ["dukkha"], [])

        assert "phase-source" not in path.read_text(encoding="utf-8")


class TestPhaseAlias:
    """Issue #32: SKILL.md says "Phase 4a" but the phase table stores "4" —
    `scratch-log 4a` died with a raw ValueError traceback."""

    def test_scratch_log_4a_lands_under_phase_4(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_log

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-alias-log")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        scratch_log("4a", "web", args=["https://example.org"], summary="fetched")
        text = path.read_text(encoding="utf-8")
        web_idx = text.index("## Phase 4 — Web")
        next_idx = text.index("## Phase 4b")
        assert web_idx < text.index("https://example.org") < next_idx

    def test_scratch_gate_4a_writes_phase_4_gate(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init, scratch_log

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-alias-gate")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        _cp = ("1", "2", "2.5", "3", "3b")
        for phase in ("0", "1", "2", "2.5", "3", "3b"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        scratch_log("4", "search-web", summary="web hit")
        result = scratch_gate("4a")
        assert result["ok"]
        assert result["phase"] == "4"
        assert "### PHASE 4 EXIT GATE" in path.read_text(encoding="utf-8")

    def test_scratch_verify_accepts_4a(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_verify

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-alias-verify")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        result = scratch_verify(through="4a")
        assert "error" not in result
        assert result["checked_through"] == 7  # phases 0..4 inclusive

    def test_autolog_env_phase_4a_lands_under_phase_4(self, tmp_path, monkeypatch):
        from tools.research_sources import _maybe_autolog, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-alias-autolog")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setenv("VICAYA_PHASE", "4a")
        _maybe_autolog("search-web", ["query"], [])
        text = path.read_text(encoding="utf-8")
        web_idx = text.index("## Phase 4 — Web")
        next_idx = text.index("## Phase 4b")
        assert web_idx < text.index("search-web") < next_idx

    def test_unknown_phase_raises_with_valid_list(self, tmp_path, monkeypatch):
        import pytest

        from tools.research_sources import scratch_init, scratch_log

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("test-alias-unknown")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        with pytest.raises(ValueError, match=r"unknown phase '8'.*4a"):
            scratch_log("8", "web")

    def test_cli_scratch_log_unknown_phase_clean_error(
        self, tmp_path, monkeypatch, capsys
    ):
        import json

        import tools.research_sources as rs

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = rs.scratch_init("test-alias-cli")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setattr(
            sys, "argv", ["research_sources", "scratch-log", "9", "web", "query"]
        )
        assert rs._cli() == 1
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is False
        assert "unknown phase" in out["error"]

    def test_cli_scratch_log_4a_succeeds(self, tmp_path, monkeypatch, capsys):
        import json

        import tools.research_sources as rs

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = rs.scratch_init("test-alias-cli-ok")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setattr(
            sys,
            "argv",
            ["research_sources", "scratch-log", "4a", "web", "https://example.org"],
        )
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        assert "## Phase 4 — Web" in path.read_text(encoding="utf-8")


class TestScratchWhich:
    """scratch-which prints JSON by default like every other subcommand; --raw opts into a bare path string for shell variable assignment."""

    def test_default_prints_json(self, tmp_path, monkeypatch, capsys):
        import json

        import tools.research_sources as rs

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = rs.scratch_init("test-which-json")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setattr(sys, "argv", ["research_sources", "scratch-which"])
        assert rs._cli() == 0
        out = json.loads(capsys.readouterr().out)
        assert out["path"] == str(path)

    def test_raw_prints_bare_path(self, tmp_path, monkeypatch, capsys):
        import tools.research_sources as rs

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = rs.scratch_init("test-which-raw")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.setattr(sys, "argv", ["research_sources", "scratch-which", "--raw"])
        assert rs._cli() == 0
        assert capsys.readouterr().out.strip() == str(path)


class TestScratchSetNote:
    """scratch-set-note records the vault note path the Phase 7 gate scans."""

    def test_sets_vault_note_header(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")

        result = scratch_set_note(str(note))

        assert result["ok"]
        text = path.read_text(encoding="utf-8")
        assert f"**Vault note:** {result['vault_note']}" in text
        assert "<set at Phase 7>" not in text

    def test_gate_7_scans_note_set_via_helper(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_self_audit,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note-gate")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        note = tmp_path / "fake_note.md"
        note.write_text(
            "# Note\n\nThe reviewer cited MN999 [REJECTED — not in sutta_info].\n",
            encoding="utf-8",
        )
        assert scratch_set_note(str(note))["ok"]
        from tools.research_sources import scratch_log

        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        assert scratch_self_audit(answers=["none"] * 6)["ok"]

        result = scratch_gate("7")

        assert result["ok"] is False
        assert result["offending_lines"]

    def test_relative_path_resolves_against_vault(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note-vault")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        vault = tmp_path / "vault"
        (vault / "Vicaya").mkdir(parents=True)
        note = vault / "Vicaya" / "2026-06-11 - topic.md"
        note.write_text("# Note\n", encoding="utf-8")
        monkeypatch.setenv("VICAYA_VAULT_PATH", str(vault))

        result = scratch_set_note("Vicaya/2026-06-11 - topic.md")

        assert result["ok"]
        assert result["vault_note"] == str(note.resolve())

    def test_missing_note_refuses_without_writing(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note-missing")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        monkeypatch.delenv("VICAYA_VAULT_PATH", raising=False)

        result = scratch_set_note(str(tmp_path / "no-such-note.md"))

        assert result["ok"] is False
        assert "not found" in result["message"]
        assert "<set at Phase 7>" in path.read_text(encoding="utf-8")

    def test_pdf_line_inserted_then_replaced(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note-pdf")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")

        pdf = tmp_path / "out.pdf"
        pdf.write_bytes(b"%PDF-1.4")
        assert scratch_set_note(str(note), pdf=str(pdf))["ok"]
        assert scratch_set_note(str(note), pdf="skipped")["ok"]

        text = path.read_text(encoding="utf-8")
        assert text.count("**PDF:**") == 1
        assert "**PDF:** skipped" in text

    def test_inserts_header_when_absent(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("set-note-legacy")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        text = path.read_text(encoding="utf-8")
        text = text.replace("**Vault note:** <set at Phase 7>\n", "")
        path.write_text(text, encoding="utf-8")
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")

        result = scratch_set_note(str(note))

        assert result["ok"]
        new_text = path.read_text(encoding="utf-8")
        assert f"**Vault note:** {result['vault_note']}" in new_text
        assert new_text.index("**Run class:**") < new_text.index("**Vault note:**")


class TestScratchCheckCoverage:
    """scratch-check-coverage flags library hits absent from the final note.

    Regression for issue #64 (re-scoped 2026-07-05): a note comparing 6
    real scratch/note pairs found canon/web coverage is already
    self-curated well via the rejection table, but one library document
    with an on-topic snippet slipped through uncited and unlisted.
    """

    def _log_library_hit(
        self, tmp_path, document_id, title="A Relevant Book.pdf", relative_path=None
    ):
        import json as _json

        from tools.research_sources import scratch_log

        results_file = tmp_path / f"lib-{document_id}.json"
        results_file.write_text(
            _json.dumps(
                [
                    {
                        "document_id": document_id,
                        "title": title,
                        "relative_path": relative_path or f"Library/{title}",
                        "snippet": "... clearly on-topic passage ...",
                    }
                ]
            ),
            encoding="utf-8",
        )
        scratch_log(
            "3",
            "search-library-folders",
            summary="library hit",
            results_file=results_file,
            hits=1,
        )

    def test_flags_uncited_unlisted_library_hit(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-gap")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_library_hit(tmp_path, 2366, "Meditation Centers Directory.pdf")
        note = tmp_path / "note.md"
        note.write_text(
            "# Note\n\nNo mention of that document at all.\n", encoding="utf-8"
        )
        assert scratch_set_note(str(note))["ok"]

        result = scratch_check_coverage()

        assert result["ok"] is False
        assert result["library_hits_gathered"] == 1
        assert result["unaccounted"] == [
            {
                "document_id": 2366,
                "title": "Meditation Centers Directory.pdf",
                "cite_as": "Meditation Centers Directory",
                "relative_path": "Library/Meditation Centers Directory.pdf",
                "snippet": "... clearly on-topic passage ...",
                "queries": 1,
                "best_rank": 1,
            }
        ]

    def test_passes_when_cited_as_footnote(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-cited")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_library_hit(tmp_path, 2365)
        note = tmp_path / "note.md"
        note.write_text(
            "# Note\n\nSome claim.[^lib-1]\n\n[^lib-1]: A Relevant Book.\n",
            encoding="utf-8",
        )
        assert scratch_set_note(str(note))["ok"]

        result = scratch_check_coverage()

        assert result["ok"] is True
        assert result["unaccounted"] == []

    def test_passes_when_logged_in_rejection_table_by_title(
        self, tmp_path, monkeypatch
    ):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-rejected")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_library_hit(tmp_path, 7439)
        note = tmp_path / "note.md"
        note.write_text(
            "# Note\n\n"
            "## Sources Investigated, Not Used\n"
            "| A Relevant Book | T3 Library | Off-topic |\n",
            encoding="utf-8",
        )
        assert scratch_set_note(str(note))["ok"]

        result = scratch_check_coverage()

        assert result["ok"] is True
        assert result["unaccounted"] == []

    def _coverage_for(self, tmp_path, monkeypatch, slug, hits, note_text):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init(slug)
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        for hit in hits:
            self._log_library_hit(tmp_path, **hit)
        note = tmp_path / "note.md"
        note.write_text(note_text, encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]
        return scratch_check_coverage()

    # Real logged paths (Calibre book folders and one other collection).
    _BOOKS = {
        2023: "Bodhirasa eBook Library/Bhikkhu Analayo/Satipatthana Meditation _ A "
        "Practice Guide (13851)/Satipatthana Meditation _ A Practice Guide - "
        "Bhikkhu Analayo.pdf",
        597: "Bodhirasa eBook Library/Bhikkhu Bodhi/A Comprehensive Manual of "
        "Abhidhamm (597)/A Comprehensive Manual of Abhid - Bhikkhu Bodhi.pdf",
        8757: "Bodhirasa eBook Library/Bhikkhu Analayo/Memento Mori_ Recollection of "
        "Death in Early Buddhist Meditation (8757)/Memento Mori_ Recollection of "
        "Death in Ear - Bhikkhu Analayo.pdf",
        1283: "Bodhirasa eBook Library/Thanissaro Bhikkhu/Buddhist Romanticism "
        "(1283)/Buddhist Romanticism - Thanissaro Bhikkhu.mobi",
        5758: "Bodhirasa eBook Library/Thomas Metzinger/The Ego Tunnel_ The Science "
        "of the Mind and the Myth of the Self (5758)/The Ego Tunnel_ The Science of "
        "the Mind an - Thomas Metzinger.epub",
    }

    def _book_hits(self, *ids):
        return [
            {
                "document_id": d,
                "title": self._BOOKS[d].rsplit("/", 1)[-1],
                "relative_path": self._BOOKS[d],
            }
            for d in ids
        ]

    def test_credits_every_way_a_note_names_a_book(self, tmp_path, monkeypatch):
        # Issue #113 listed the forms real notes use; they now name books by
        # title: a library_refs entry, a footnote, a body sentence, a Not Used
        # row, and a row that rejects several books at once.
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-forms",
            self._book_hits(2023, 597, 8757, 1283, 5758),
            '---\nlibrary_refs:\n  - "Satipaṭṭhāna Meditation: A Practice Guide — '
            'Bhikkhu Anālayo"\n---\n# Note\n\n'
            "Claim.[^lib-1]\n\n"
            "Anālayo's *Memento Mori: Recollection of Death in Early Buddhist "
            "Meditation* agrees.\n\n"
            "## Sources Investigated, Not Used\n"
            "| A Comprehensive Manual of Abhidhamma — Bhikkhu Bodhi | T3 | dup |\n"
            "| Reviewed as a set: Buddhist Romanticism — Thanissaro Bhikkhu; The "
            "Ego Tunnel — Thomas Metzinger | T3 | tangential |\n\n"
            "[^lib-1]: [[A Comprehensive Manual of Abhidhamma]] — Bhikkhu Bodhi\n",
        )

        assert result["unaccounted"] == []
        assert result["ok"] is True

    def test_a_folder_word_alone_does_not_name_a_hit(self, tmp_path, monkeypatch):
        # A hit's folder is a category ("Library"); a line that only holds that
        # word must not account for every book in it.
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-folder-word",
            [{"document_id": 7439}],
            "# Note\n\n| Clark, library index | T3 Library | off-topic |\n",
        )

        assert [d["document_id"] for d in result["unaccounted"]] == [7439]

    def test_a_file_named_by_a_code_is_named_by_that_code(self, tmp_path, monkeypatch):
        # 2026-11-15 ethics-as-self-love: "journal PDFs filed by author
        # abbreviation (schm1, baum1, baum2, … dreyfus)".
        root = (
            "Na Uyana eBook Library/Buddhist Books/Journals, Articles etc/"
            "Journal of Buddhist Ethics/"
        )
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-file-code",
            [
                {
                    "document_id": d,
                    "title": f"{n}.pdf",
                    "relative_path": f"{root}{n}.pdf",
                }
                for d, n in ((30258, "baum1"), (30221, "baum2"), (30175, "dreyfus"))
            ],
            "# Note\n\n| ~40 further hits: journal PDFs filed by author abbreviation "
            "(baum1, baum2, dreyfus) | T3 Scholarly | tangential |\n",
        )

        assert result["unaccounted"] == []

    def test_a_row_holding_the_start_of_a_title_names_it(self, tmp_path, monkeypatch):
        # 2026-11-06 teaching-the-dhamma and 2026-11-12 pali-sanskrit rows.
        lib = "Bodhirasa eBook Library/"
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-title-start",
            [
                {
                    "document_id": 6619,
                    "title": "Buddhism in Sinhalese Society 1 - Kitsiri Malalgoda.pdf",
                    "relative_path": f"{lib}Kitsiri Malalgoda/Buddhism in Sinhalese "
                    "Society 1750- (2765)/Buddhism in Sinhalese Society 1 - Kitsiri "
                    "Malalgoda.pdf",
                },
                {
                    "document_id": 1488,
                    "title": "Old Prakrit Characteristics in Tipiaka - Aruna K. Gamage.pdf",
                    "relative_path": f"{lib}Aruna K. Gamage/Old Prakrit Characteristics "
                    "in Tipiaka (8462)/Old Prakrit Characteristics in Tipiaka - Aruna "
                    "K. Gamage.pdf",
                },
            ],
            "# Note\n\n| Malalgoda, *Buddhism in Sinhalese Society* | T3 Scholarly | "
            "Sociological history |\n"
            '| Gamage, "Old Prakrit Characteristics in Tipiṭaka" | T3 Scholarly | '
            "Overlaps Oberlies |\n",
        )

        assert result["unaccounted"] == []

    def test_an_index_number_does_not_account_for_a_book(self, tmp_path, monkeypatch):
        # Numbers change on every rebuild; only the title counts.
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-number",
            self._book_hits(2023),
            "# Note\n\nClaim (Calibre #2023, doc 13851).[^calibre-2023]\n",
        )

        assert [d["document_id"] for d in result["unaccounted"]] == [2023]
        assert result["unaccounted"][0]["cite_as"] == (
            "Satipatthana Meditation _ A Practice Guide - Bhikkhu Analayo"
        )

    def test_lists_citations_that_match_no_gathered_hit(self, tmp_path, monkeypatch):
        # A book cited from memory or carried from an older note.
        result = self._coverage_for(
            tmp_path,
            monkeypatch,
            "coverage-not-gathered",
            self._book_hits(2023),
            '---\nlibrary_refs:\n  - "Satipaṭṭhāna Meditation: A Practice Guide — '
            'Bhikkhu Anālayo"\n  - "Being with Dying — Joan Halifax"\n---\n',
        )

        assert result["ok"] is True
        assert result["cited_not_gathered"] == ["Being with Dying — Joan Halifax"]

    def _log_search(self, tmp_path, query, document_ids, limit="15", duplicate_of=None):
        import json as _json

        from tools.research_sources import scratch_log

        results_file = tmp_path / f"search-{query}-{limit}.json"
        results_file.write_text(
            _json.dumps(
                [
                    {
                        "document_id": d,
                        "title": f"Book {d}.pdf",
                        "relative_path": f"Library/Book {d}.pdf",
                        "snippet": "a passage",
                        "possible_duplicate_of": (duplicate_of or {}).get(d, []),
                    }
                    for d in document_ids
                ]
            ),
            encoding="utf-8",
        )
        scratch_log(
            "3",
            "search-library-folders",
            args=[query, "--limit", limit],
            results_file=results_file,
            hits=len(document_ids),
        )

    def test_orders_unaccounted_by_queries_then_rank(self, tmp_path, monkeypatch):
        # Issue #89: a book several searches return comes before one-off hits,
        # and among one-off hits the higher-ranked comes first.
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-order")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_search(tmp_path, "parami", [101, 202, 303])
        self._log_search(tmp_path, "bodhisatta", [404, 303])
        note = tmp_path / "note.md"
        note.write_text("# Note\n\nNothing cited.\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]

        result = scratch_check_coverage()

        assert [d["document_id"] for d in result["unaccounted"]] == [303, 101, 404, 202]
        assert result["unaccounted"][0]["queries"] == 2
        assert result["unaccounted_count"] == 4

    def test_tail_beyond_the_first_ten_is_compact(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-tail")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_search(tmp_path, "sweep", list(range(1000, 1012)))
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]

        unaccounted = scratch_check_coverage()["unaccounted"]

        assert "snippet" in unaccounted[9]
        assert unaccounted[10] == {"document_id": 1010, "cite_as": "Book 1010"}

    def test_hit_with_a_nested_duplicate_record_is_counted(self, tmp_path, monkeypatch):
        # Review finding: a flat-object regex skipped every hit whose
        # possible_duplicate_of holds objects (22% of documents in real
        # dossiers), and later hits then got a better rank than they earned.
        # Real nested shape from data/scratch/2026-07-04-karuna-vs-christian-compassion.md.
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-nested")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        nested = [
            {
                "source_path": "/home/bodhirasa/MyFiles/2_Resources/Libraries/"
                "Bodhirasa eBook Library/Mahasi Sayadaw/Brahmavihara Dhamma (638)/"
                "Brahmavihara Dhamma - Mahasi Sayadaw.mobi",
                "signals": ["normalized_filename"],
            }
        ]
        self._log_search(tmp_path, "metta", [501, 502], duplicate_of={501: nested})
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]

        result = scratch_check_coverage()

        assert result["library_hits_gathered"] == 2
        assert [(d["document_id"], d["best_rank"]) for d in result["unaccounted"]] == [
            (501, 1),
            (502, 2),
        ]

    def test_same_search_with_another_limit_counts_once(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_check_coverage,
            scratch_init,
            scratch_set_note,
        )

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-flags")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_search(tmp_path, "parami", [101], limit="10")
        self._log_search(tmp_path, "parami", [101], limit="15")
        note = tmp_path / "note.md"
        note.write_text("# Note\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]

        assert scratch_check_coverage()["unaccounted"][0]["queries"] == 1

    def test_checks_a_draft_before_the_vault_note_exists(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_check_coverage, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-draft")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_search(tmp_path, "parami", [101, 202])
        draft = tmp_path / "coverage-draft.phase5-draft.md"
        draft.write_text("Cited.[^lib-1]\n\n[^lib-1]: [[Book 101]]\n", encoding="utf-8")

        result = scratch_check_coverage(note=draft)

        assert [d["document_id"] for d in result["unaccounted"]] == [202]

    def test_refuses_without_vault_note(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_check_coverage, scratch_init

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("coverage-no-note")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        self._log_library_hit(tmp_path, 1)

        result = scratch_check_coverage()

        assert result["ok"] is False
        assert "scratch-set-note" in result["error"]


class TestScratchSelfAudit:
    """scratch-self-audit records the failure checklist the Phase 7 gate requires."""

    def test_no_answers_prints_questions_without_writing(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_self_audit
        from tools.scratch import _SELF_AUDIT_QUESTIONS

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-questions")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))

        result = scratch_self_audit()

        assert result["ok"] is False
        assert result["questions"] == _SELF_AUDIT_QUESTIONS
        assert "### SELF-AUDIT" not in path.read_text(encoding="utf-8")

    def test_wrong_answer_count_refuses(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_self_audit

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-count")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))

        result = scratch_self_audit(answers=["only one"])

        assert result["ok"] is False
        assert "expected" in result["error"]
        assert "### SELF-AUDIT" not in path.read_text(encoding="utf-8")

    def test_blank_answer_refuses(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_self_audit
        from tools.scratch import _SELF_AUDIT_QUESTIONS

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-blank")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        answers = ["checked"] * (len(_SELF_AUDIT_QUESTIONS) - 1) + ["  "]

        result = scratch_self_audit(answers=answers)

        assert result["ok"] is False
        assert "### SELF-AUDIT" not in path.read_text(encoding="utf-8")

    def test_records_block_under_phase_7(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_self_audit
        from tools.scratch import _SELF_AUDIT_QUESTIONS

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-record")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        answers = [f"answer {i}" for i in range(len(_SELF_AUDIT_QUESTIONS))]

        result = scratch_self_audit(answers=answers)

        assert result["ok"]
        text = path.read_text(encoding="utf-8")
        assert "### SELF-AUDIT" in text
        assert text.index("## Phase 7") < text.index("### SELF-AUDIT")
        for q, a in zip(_SELF_AUDIT_QUESTIONS, answers):
            assert f"- Q: {q}" in text
            assert f"  A: {a}" in text

    def test_second_call_does_not_duplicate(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_init, scratch_self_audit
        from tools.scratch import _SELF_AUDIT_QUESTIONS

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-dup")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        n = len(_SELF_AUDIT_QUESTIONS)

        assert scratch_self_audit(answers=["none"] * n)["ok"]
        again = scratch_self_audit(answers=["none"] * n)

        assert again["ok"]
        assert "not duplicated" in again["note"]
        assert path.read_text(encoding="utf-8").count("### SELF-AUDIT") == 1

    def test_gate_7_refuses_without_audit(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_gate, scratch_init, scratch_set_note

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-gate-refuse")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        note = tmp_path / "note.md"
        note.write_text("# Note\n\nClean.\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]
        from tools.research_sources import scratch_log

        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]

        result = scratch_gate("7")

        assert result["ok"] is False
        assert "scratch-self-audit" in result["message"]
        assert "### PHASE 7 EXIT GATE" not in path.read_text(encoding="utf-8")

    def test_gate_7_passes_with_audit_and_clean_note(self, tmp_path, monkeypatch):
        from tools.research_sources import (
            scratch_gate,
            scratch_init,
            scratch_self_audit,
            scratch_set_note,
        )
        from tools.scratch import _SELF_AUDIT_QUESTIONS

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        path = scratch_init("audit-gate-pass")
        monkeypatch.setenv("VICAYA_SCRATCH", str(path))
        note = tmp_path / "note.md"
        note.write_text("# Note\n\nClean.\n", encoding="utf-8")
        assert scratch_set_note(str(note))["ok"]
        from tools.research_sources import scratch_log

        _cp = ("1", "2", "2.5", "3", "3b", "4", "4b", "4c", "6")
        for phase in ("0", "1", "2", "2.5", "3", "3b", "4", "4b", "4c", "5", "6"):
            if phase in _cp:
                scratch_log(phase, "search-canon", summary=f"hit in {phase}")
            assert scratch_gate(phase)["ok"]
        assert scratch_self_audit(answers=["none"] * len(_SELF_AUDIT_QUESTIONS))["ok"]

        result = scratch_gate("7")

        assert result["ok"], result

    def test_uninitialised_scratch_raises(self, tmp_path, monkeypatch):
        from tools.research_sources import scratch_self_audit

        monkeypatch.setattr("tools.scratch._SCRATCH_DIR", tmp_path)
        monkeypatch.setenv("VICAYA_SCRATCH", str(tmp_path / "no-such.md"))

        with pytest.raises(FileNotFoundError):
            scratch_self_audit()


@canon_available
class TestVerifyCitation:
    """verify_citation queries dpd.db sutta_info (existence-only)."""

    def test_real_ref_is_verified(self):
        from tools.research_sources import verify_citation

        r = verify_citation("MN60")
        assert r["exists"]
        assert any(m["sc_code"] == "MN60" for m in r["matches"])

    def test_real_ref_with_space_normalises(self):
        from tools.research_sources import verify_citation

        r = verify_citation("SN 46.42")
        assert r["exists"]
        assert r["normalised"] == ["SN46.42"]

    def test_fabricated_ref_is_rejected(self):
        from tools.research_sources import verify_citation

        r = verify_citation("MN999")
        assert r["exists"] is False
        assert r["matches"] == []

    def test_sn_prefix_yields_two_candidates(self):
        from tools.research_sources import verify_citation

        r = verify_citation("Sn 4.8")
        # Both SN4.8 (Saṃyutta) and SNP4.8 (Suttanipāta) are real
        assert set(r["normalised"]) == {"SN4.8", "SNP4.8"}
        assert len(r["matches"]) >= 1

    def test_resolves_via_dpd_code_or_dpr_code(self):
        # dpd.db carries multiple coding systems. A book-range dpd_code like
        # DN1-13 should resolve. So should dpr_code (Digital Pali Reader),
        # which usually matches sc_code in format.
        from tools.research_sources import verify_citation

        r = verify_citation("DN1-13")
        assert r["exists"], r
        # And the row carries cross-system codes in the match.
        m = r["matches"][0]
        assert "dpd_code" in m
        assert "dpr_code" in m
        assert "bjt_sutta_code" in m

    def test_case_aware_sn_disambiguation(self):
        # Scholarly convention:
        #   `SN` (all caps)       → Saṃyutta only
        #   `Sn` / `sn` / `sN`    → ambiguous (Saṃyutta or Suttanipāta)
        #   `Snp` / `SNP` / `snp` → Suttanipāta only (the `p` disambiguates)
        # Reviewer caught: lowercase `sn 4.8` previously fell through to upper-only
        # via `s.upper()`, missing the ambiguity path. Mixed-case `Sn 4.8` did
        # trigger it. They should behave identically.
        from tools.research_sources import _normalise_citation

        assert _normalise_citation("SN 4.8") == ["SN4.8"]
        assert set(_normalise_citation("Sn 4.8")) == {"SN4.8", "SNP4.8"}
        assert set(_normalise_citation("sn 4.8")) == {"SN4.8", "SNP4.8"}
        assert _normalise_citation("snp 4.8") == ["SNP4.8"]
        assert _normalise_citation("Snp 4.8") == ["SNP4.8"]
        assert _normalise_citation("SNP 4.8") == ["SNP4.8"]

    def test_verse_ref_in_range_stored_book_verifies(self):
        # Dhp is stored as verse-range rows (DHP116-128 etc.), so single
        # verses must verify by numeric containment, not exact match.
        from tools.research_sources import verify_citation

        for ref in ("Dhp 178", "Dhp 128", "Dhp 95"):
            r = verify_citation(ref)
            assert r["verdict"] == "verified", (ref, r)

    def test_range_stored_an_suttas_verify_by_containment(self):
        # AN ones/twos and the AN8 peyyāla block are stored as ranges
        # (AN2.21-31, AN8.117-626): single suttas inside them must verify.
        from tools.research_sources import verify_citation

        for ref in ("AN2.31", "AN8.119", "AN1.600"):
            r = verify_citation(ref)
            assert r["verdict"] == "verified", (ref, r)

    def test_hyphenated_range_verifies_via_endpoints(self):
        # SN56.27 and SN56.28 both exist but "SN56.27-28" is not a key;
        # the range must verify by resolving both endpoints.
        from tools.research_sources import verify_citation

        for ref in ("SN56.27-28", "SN48.9-10", "SN46.14-16"):
            r = verify_citation(ref)
            assert r["verdict"] == "verified", (ref, r)

    def test_fabricated_range_still_rejected(self):
        from tools.research_sources import verify_citation

        r = verify_citation("SN99.1-2")
        assert r["verdict"] == "rejected"
        assert r["exists"] is False

    def test_thag_poem_resolves_via_th_alias(self):
        # dpd_code uses TH1…TH264, not THAG…; "Thag 5" must still verify.
        from tools.research_sources import verify_citation

        r = verify_citation("Thag 5")
        assert r["verdict"] == "verified", r

    def test_global_verse_number_is_unverifiable_not_rejected(self):
        # Snp/Thag global verse numbers have no per-verse row in sutta_info.
        # They must NOT be branded fabrications.
        from tools.research_sources import verify_citation

        for ref in ("Sn 925", "Snp 437", "Thag 591"):
            r = verify_citation(ref)
            assert r["verdict"] == "unverifiable-form", (ref, r)
            assert r["exists"] is False
            assert "verse number" in r["note"]


def test_vinaya_reference_is_unverifiable_not_rejected(tmp_path):
    from tools.research_sources import verify_citation

    db = tmp_path / "dpd.db"
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE sutta_info (sc_code, cst_code, dpd_code, dpr_code, "
            "bjt_sutta_code, sc_eng_sutta, dpd_sutta, cst_file, book_code)"
        )
    for ref in (
        "Pācittiya 35",
        "Pc 35",
        "PC35",
        "Vin III 45",
        "Vinaya 01 §459",
        "Saṅghādisesa 2",
        "Pacittiya 35",
        "Cullavagga 10",
        "Cūḷavagga 10",
        "Bhikkhunī Pācittiya 5",
        "Bhikkhunī-pācittiya 5",
        "Nissaggiyapācittiya 3",
    ):
        r = verify_citation(ref, dpd_db=db)
        assert r["verdict"] == "unverifiable-form", (ref, r)
        assert r["exists"] is False
        assert "looks like a Vinaya reference" in r["note"]
    for ref in ("MN 999", "Pv 999", "Vinita 3", "Bhikkhu 3"):
        assert verify_citation(ref, dpd_db=db)["verdict"] == "rejected", ref


def test_search_sanskrit_survives_a_badly_encoded_line(tmp_path):
    from tools.research_sources import search_sanskrit

    (tmp_path / "a.htm").write_bytes(b"dharma \xa0 one\n" + "dharmaḥ two\n".encode())

    hits = search_sanskrit("dharma", path=tmp_path)

    assert [h.line for h in hits] == [1, 2]
    assert hits[1].snippet == "dharmaḥ two"


@canon_available
class TestAnnotateCitations:
    def test_stamps_each_citation_inline(self):
        from tools.research_sources import annotate_citations

        text = "Compare MN60 with SN46.42 and MN999."
        out = annotate_citations(text)
        assert "MN60 [VERIFIED]" in out
        assert "SN46.42 [VERIFIED]" in out
        assert "MN999 [REJECTED" in out

    def test_no_sutta_name_in_verified_label(self):
        # Per review feedback: existence-only label, no content-level implication.
        from tools.research_sources import annotate_citations

        out = annotate_citations("See MN60.")
        # The label must not embed the English sutta name "Unfailing"
        assert "Unfailing" not in out
        assert "MN60 [VERIFIED]" in out

    def test_verse_number_stamped_unverifiable(self):
        from tools.research_sources import annotate_citations

        out = annotate_citations("Quoting Sn 925 and Dhp 178 here.")
        assert "Sn 925 [UNVERIFIABLE" in out
        assert "Dhp 178 [VERIFIED]" in out


# ---------- search_vault error handling ----------


class TestSearchVaultErrorHandling:
    def _mock_run(self, stdout: str, returncode: int = 0) -> MagicMock:
        m = MagicMock()
        m.stdout = stdout
        m.stderr = ""
        m.returncode = returncode
        return m

    def test_non_json_stdout_raises(self, monkeypatch):
        """CLI exits 0 but prints plaintext → RuntimeError, not silent []."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(
                return_value=self._mock_run(
                    "The CLI is unable to find Obsidian. Please make sure Obsidian is running and try again."
                )
            ),
        )
        with pytest.raises(RuntimeError, match="non-JSON"):
            search_vault("dukkha")

    def test_non_zero_exit_raises(self, monkeypatch):
        """CLI exits non-zero → RuntimeError with the error message."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run("fatal error", returncode=1)),
        )
        with pytest.raises(RuntimeError, match="exited 1"):
            search_vault("dukkha")

    def test_empty_stdout_returns_empty_list(self, monkeypatch):
        """Empty stdout (vault unreachable, no output) → []."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run("")),
        )
        assert search_vault("dukkha") == []

    def test_no_matches_sentinel_returns_empty_list(self, monkeypatch):
        """CLI's literal zero-hit message → [], not a false 'app not running' error."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run("No matches found.")),
        )
        assert search_vault("dukkha") == []

    def test_valid_json_empty_returns_empty_list(self, monkeypatch):
        """Parsed empty JSON list → [] (genuine 0 hits)."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run("[]")),
        )
        assert search_vault("dukkha") == []

    def test_valid_json_hit_returns_vault_hits(self, monkeypatch):
        """Well-formed JSON → VaultHit list."""
        payload = '[{"file": "Vicaya/test.md", "matches": [{"text": "dukkha arises", "line": 3}]}]'
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run(payload)),
        )
        hits = search_vault("dukkha")
        assert len(hits) == 1
        assert hits[0].path == "Vicaya/test.md"
        assert hits[0].snippet == "dukkha arises"
        assert hits[0].line == 3

    def test_update_banner_before_json_still_parses(self, monkeypatch):
        """Issue #68: installer banner prepended to valid JSON → hits, not an error."""
        payload = (
            '[{"file": "Vicaya/test.md", "matches": [{"text": "dukkha", "line": 1}]}]'
        )
        stdout = "Loading updated app package…\nUpdated app package loaded.\n" + payload
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run(stdout)),
        )
        hits = search_vault("dukkha")
        assert len(hits) == 1
        assert hits[0].path == "Vicaya/test.md"

    def test_noise_on_both_sides_of_json_still_parses(self, monkeypatch):
        """Issue #68: banner lines before AND plain text after the JSON → hits."""
        payload = (
            '[{"file": "Vicaya/a.md", "matches": [{"text": "anicca", "line": 2}]}]'
        )
        stdout = "Loading updated app package…\n" + payload + "\nupdated."
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run(stdout)),
        )
        hits = search_vault("anicca")
        assert len(hits) == 1
        assert hits[0].snippet == "anicca"

    def test_banner_before_no_matches_sentinel_returns_empty_list(self, monkeypatch):
        """Issue #68: banner + zero-hit sentinel (no JSON) → [], not an error."""
        stdout = "Loading updated app package…\nNo matches found."
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run(stdout)),
        )
        assert search_vault("dukkha") == []

    def test_pure_garbage_names_banner_not_missing_app(self, monkeypatch):
        """Issue #68: no JSON anywhere → error names the banner cause, not 'app may not be running'."""
        monkeypatch.setattr(
            subprocess,
            "run",
            MagicMock(return_value=self._mock_run("Loading updated app package…")),
        )
        with pytest.raises(RuntimeError, match="non-JSON") as excinfo:
            search_vault("dukkha")
        assert "app may not be running" not in str(excinfo.value)
        assert "banner" in str(excinfo.value)


class TestEnvSubcommand:
    """`env` prints VICAYA_* config as eval-able shell export lines (#37)."""

    def _run_env(self, monkeypatch, capsys):
        import tools.research_sources as rs

        monkeypatch.setattr(sys, "argv", ["research_sources", "env"])
        assert rs._cli() == 0
        return capsys.readouterr().out.splitlines()

    def test_tilde_is_expanded(self, monkeypatch, capsys):
        monkeypatch.setenv("VICAYA_TEST_TILDE", "~/MyFiles/Obsidian")
        lines = self._run_env(monkeypatch, capsys)
        home = str(Path.home())
        assert f"export VICAYA_TEST_TILDE={home}/MyFiles/Obsidian" in lines

    def test_value_with_spaces_survives_shell_eval(self, monkeypatch, capsys):
        import shlex

        monkeypatch.setenv(
            "VICAYA_TEST_SPACES", "~/MyFiles/2_Resources/Early Buddhist Connections"
        )
        lines = self._run_env(monkeypatch, capsys)
        line = next(entry for entry in lines if "VICAYA_TEST_SPACES" in entry)
        words = shlex.split(line)
        assert words[0] == "export"
        assert words[1] == (
            f"VICAYA_TEST_SPACES={Path.home()}/MyFiles/2_Resources/"
            "Early Buddhist Connections"
        )

    def test_non_vicaya_keys_excluded(self, monkeypatch, capsys):
        monkeypatch.setenv("OPENROUTER_TEST_KEY", "secret")
        lines = self._run_env(monkeypatch, capsys)
        assert not any("OPENROUTER_TEST_KEY" in entry for entry in lines)

    def test_output_is_sorted_by_key(self, monkeypatch, capsys):
        lines = self._run_env(monkeypatch, capsys)
        keys = [entry.split("=", 1)[0].removeprefix("export ") for entry in lines]
        assert keys == sorted(keys)

    def test_eval_in_real_bash_sets_variable(self, monkeypatch, capsys):
        """End-to-end: bash eval of the output yields the expanded value."""
        monkeypatch.setenv("VICAYA_TEST_E2E", "~/some dir/with spaces")
        lines = self._run_env(monkeypatch, capsys)
        script = "\n".join(lines) + '\necho "$VICAYA_TEST_E2E"'
        result = subprocess.run(
            ["bash", "-c", script], capture_output=True, text=True, check=True
        )
        assert result.stdout.strip() == f"{Path.home()}/some dir/with spaces"


# ---------- --quiet compact stdout (full data still goes to scratch) ----------


class TestCompactQuietOutput:
    """`_compact` shapes the --quiet stdout view only; it must preserve every
    reference field and truncate only long text, so the scratch dossier (built
    from the untruncated result) is never degraded."""

    def test_short_strings_pass_through_unchanged(self):
        from tools.research_sources import _compact

        assert _compact("short pali line") == "short pali line"

    def test_long_strings_are_truncated_with_marker(self):
        from tools.research_sources import _QUIET_MAXLEN, _compact

        long = "x" * (_QUIET_MAXLEN + 50)
        out = _compact(long)
        assert out.startswith("x" * _QUIET_MAXLEN)
        assert "full text in scratch" in out
        assert len(out) < len(long) + 60

    def test_canon_hit_refs_preserved_text_truncated(self):
        from tools.research_sources import _QUIET_MAXLEN, CanonHit, _compact

        hit = CanonHit(
            book_code="s0505m_mul",
            paranum="261",
            pali="P" * (_QUIET_MAXLEN + 100),
            english="E" * (_QUIET_MAXLEN + 100),
        )
        out = _compact([hit])
        assert isinstance(out, list) and len(out) == 1
        item = out[0]
        # references survive intact for resolve-citation / id-range follow-ups
        assert item["book_code"] == "s0505m_mul"
        assert item["paranum"] == "261"
        # bulky text fields are clipped
        assert "full text in scratch" in item["pali"]
        assert "full text in scratch" in item["english"]

    def test_recurses_nested_dicts_and_lists(self):
        from tools.research_sources import _QUIET_MAXLEN, _compact

        payload = {
            "count": 2,
            "parallels_found": [{"ref": "MA98", "text": "T" * (_QUIET_MAXLEN + 10)}],
            "parallels_missing": ["EA12.1"],
        }
        out = _compact(payload)
        assert out["count"] == 2
        assert out["parallels_missing"] == ["EA12.1"]
        assert out["parallels_found"][0]["ref"] == "MA98"
        assert "full text in scratch" in out["parallels_found"][0]["text"]

    def test_non_string_scalars_unchanged(self):
        from tools.research_sources import _compact

        assert _compact({"line": 5, "resemblance": True, "n": None}) == {
            "line": 5,
            "resemblance": True,
            "n": None,
        }


class TestGetEbcOverview:
    """get_ebc_overview must handle the Sn/SNP ambiguity the same way
    _normalise_citation does: mixed-case "Sn" tries SNP first, all-caps "SN"
    is Saṃyutta only."""

    @pytest.fixture
    def ebc_vault(self, tmp_path):
        vault = tmp_path / "vault"
        snp_dir = vault / "+Suttas" / "Overviews Suttas" / "SNP"
        sn_dir = vault / "+Suttas" / "Overviews Suttas" / "SN"
        snp_dir.mkdir(parents=True)
        sn_dir.mkdir(parents=True)
        (snp_dir / "SNP2.2.md").write_text(
            '---\nsutta_code: "SNP2.2"\nsutta_title: "Ratanasuttaṃ"\n---\n',
            encoding="utf-8",
        )
        (sn_dir / "SN2.2.md").write_text(
            '---\nsutta_code: "SN2.2"\nsutta_title: "Dutiyakassapasuttaṃ"\n---\n',
            encoding="utf-8",
        )
        return vault

    def test_snp_code_returns_suttanipata(self, ebc_vault):
        from tools.research_sources import get_ebc_overview

        result = get_ebc_overview("SNP2.2", vault=ebc_vault)
        assert result is not None
        assert result.code == "SNP2.2"

    def test_sn_all_caps_returns_samyutta(self, ebc_vault):
        from tools.research_sources import get_ebc_overview

        result = get_ebc_overview("SN2.2", vault=ebc_vault)
        assert result is not None
        assert result.code == "SN2.2"

    def test_sn_mixed_case_prefers_suttanipata(self, ebc_vault):
        # Regression: "Sn 2.2" previously normalised to "SN2.2" and returned
        # the Saṃyutta sutta instead of the Suttanipāta one.
        from tools.research_sources import get_ebc_overview

        result = get_ebc_overview("Sn 2.2", vault=ebc_vault)
        assert result is not None
        assert result.code == "SNP2.2"

    def test_sn_mixed_case_falls_back_to_samyutta_when_no_snp(self, tmp_path):
        from tools.research_sources import get_ebc_overview

        vault = tmp_path / "vault"
        sn_dir = vault / "+Suttas" / "Overviews Suttas" / "SN"
        sn_dir.mkdir(parents=True)
        (sn_dir / "SN2.2.md").write_text(
            '---\nsutta_code: "SN2.2"\nsutta_title: "Dutiyakassapasuttaṃ"\n---\n',
            encoding="utf-8",
        )
        result = get_ebc_overview("Sn 2.2", vault=vault)
        assert result is not None
        assert result.code == "SN2.2"


# ---------- OpenAlex scholarly channel ----------

import json as _json  # noqa: E402
import urllib.error  # noqa: E402
from contextlib import contextmanager  # noqa: E402

from tools.research_sources import (  # noqa: E402
    OpenAlexError,
    ScholarHit,
    openalex_terms,
    search_openalex,
)


def _fake_work(work_id: str, title: str, inverted: dict | None = None) -> dict:
    return {
        "id": work_id,
        "display_name": title,
        "publication_year": 2025,
        "authorships": [{"author": {"display_name": "E. Shulman"}}],
        "primary_location": {
            "source": {"display_name": "Mindfulness"},
            "landing_page_url": f"https://example.org/{work_id}",
        },
        "doi": "https://doi.org/10.1007/s12671-025-02597-6",
        "open_access": {"is_oa": True, "oa_url": "https://example.org/pdf"},
        "cited_by_count": 3,
        "abstract_inverted_index": inverted,
    }


class _FakeOpener:
    """Callable opener yielding one canned payload per call, recording URLs.

    A class rather than a function with an attribute so the recorded `calls`
    are visible to the type checker.
    """

    def __init__(self, payloads: list[dict]):
        self._payloads = payloads
        self.calls: list[str] = []

    @contextmanager
    def _response(self, body: str, status: int = 200):
        class _Resp:
            def __init__(self):
                self.status = status

            def read(self):
                return body.encode("utf-8")

        yield _Resp()

    def __call__(self, url, timeout=None):  # noqa: ARG002
        self.calls.append(url)
        payload = self._payloads[min(len(self.calls) - 1, len(self._payloads) - 1)]
        return self._response(_json.dumps(payload))


def _opener_for(payloads: list[dict]) -> _FakeOpener:
    return _FakeOpener(payloads)


def test_openalex_reconstructs_abstract_in_word_order():
    """OpenAlex ships abstracts as {word: [positions]} — order must be restored."""
    inverted = {"brahmavihara": [0], "meditation": [1], "and": [2], "insight": [3]}
    opener = _opener_for(
        [{"results": [_fake_work("W1", "An Ethical Samadhi", inverted)]}]
    )
    hits = search_openalex("brahmavihara", opener=opener)
    assert len(hits) == 1
    assert isinstance(hits[0], ScholarHit)
    assert hits[0].abstract == "brahmavihara meditation and insight"
    assert hits[0].venue == "Mindfulness"
    assert hits[0].is_oa is True


def test_openalex_missing_abstract_is_empty_not_error():
    opener = _opener_for([{"results": [_fake_work("W1", "No abstract", None)]}])
    hits = search_openalex("tevijja", opener=opener)
    assert hits[0].abstract == ""


def test_openalex_queries_title_and_abstract_never_free_text():
    """Free-text search= is bag-of-words and returned ~0% on-topic in the probe."""
    opener = _opener_for([{"results": []}])
    search_openalex("tevijja", opener=opener)
    assert all("title_and_abstract.search" in url for url in opener.calls)
    assert all("&search=" not in url and "?search=" not in url for url in opener.calls)


def test_openalex_omits_mailto_when_unset_rather_than_leaking_an_address(monkeypatch):
    """A hardcoded default would send one person's email from every install."""
    import tools.research_sources as rs

    monkeypatch.setattr(rs, "OPENALEX_MAILTO", "")
    opener = _opener_for([{"results": []}])
    rs.search_openalex("tevijja", opener=opener)
    assert "mailto" not in opener.calls[0]

    monkeypatch.setattr(rs, "OPENALEX_MAILTO", "someone@example.org")
    opener2 = _opener_for([{"results": []}])
    rs.search_openalex("tevijja", opener=opener2)
    assert "mailto=someone%40example.org" in opener2.calls[0]


def test_openalex_folds_diacritics_into_a_second_query():
    """Diacritic and plain spellings return disjoint sets — both must be queried."""
    assert openalex_terms("brahmavihāra") == ["brahmavihāra", "brahmavihara"]
    opener = _opener_for([{"results": []}])
    search_openalex("brahmavihāra", opener=opener)
    assert len(opener.calls) == 2


def test_openalex_plain_query_does_not_duplicate_itself():
    assert openalex_terms("tevijja") == ["tevijja"]


def test_openalex_also_carries_underivable_variants():
    """No transformation derives the Sanskrit cognate from the Pāḷi term."""
    terms = openalex_terms("appamāṇa", also=["apramāṇa", "four immeasurables"])
    assert terms == ["appamāṇa", "appamana", "apramāṇa", "four immeasurables"]


def test_openalex_dedupes_same_work_across_variant_queries():
    """The folded query re-returns the same work; it must appear once."""
    work = _fake_work("W1", "Brahmavihara and Awakening", {"a": [0]})
    opener = _opener_for([{"results": [work]}, {"results": [work]}])
    hits = search_openalex("brahmavihāra", opener=opener)
    assert len(opener.calls) == 2
    assert len(hits) == 1


def test_openalex_non_200_raises_named_error_not_empty_list():
    """A broken query must never read like 'no scholarship found'."""

    @contextmanager
    def _cm():
        class _Resp:
            status = 503

            def read(self):
                return b""

        yield _Resp()

    def opener(url, timeout=None):  # noqa: ARG001
        return _cm()

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("tevijja", opener=opener)
    assert "503" in str(exc.value)


def test_openalex_http_error_raises_named_error():
    def opener(url, timeout=None):  # noqa: ARG001
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)  # type: ignore[arg-type]

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("tevijja", opener=opener)
    assert "429" in str(exc.value)


def test_openalex_timeout_raises_named_error():
    def opener(url, timeout=None):  # noqa: ARG001
        raise TimeoutError("timed out")

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("tevijja", opener=opener)
    assert "timed out" in str(exc.value)


def test_openalex_bad_json_raises_named_error():
    @contextmanager
    def _cm():
        class _Resp:
            status = 200

            def read(self):
                return b"<html>not json</html>"

        yield _Resp()

    def opener(url, timeout=None):  # noqa: ARG001
        return _cm()

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("tevijja", opener=opener)
    assert "unparseable" in str(exc.value)


def test_openalex_limit_never_starves_later_variants():
    """The regression that survived the first fix: querying every variant is
    not enough — if the first spelling's results fill `limit`, a plain
    concatenate-then-slice discards every later spelling, so --also becomes a
    no-op at the default limit. A later variant's work must reach the caller.
    """
    first = [_fake_work(f"W{i}", f"Work {i}", {"x": [0]}) for i in range(25)]
    opener = _opener_for(
        [{"results": first}, {"results": [_fake_work("LATE", "Late")]}]
    )
    hits = search_openalex("brahmavihāra", limit=2, opener=opener)
    assert len(opener.calls) == 2, "both spellings must be queried"
    assert len(hits) == 2
    assert "LATE" in [h.openalex_id for h in hits], (
        "the second spelling's work was discarded by truncation"
    )


def test_openalex_every_variant_is_represented_under_a_tight_limit():
    """Three spellings, limit 3 — one from each, not three from the first."""
    payloads = [
        {"results": [_fake_work(f"A{i}", f"A{i}") for i in range(10)]},
        {"results": [_fake_work(f"B{i}", f"B{i}") for i in range(10)]},
        {"results": [_fake_work(f"C{i}", f"C{i}") for i in range(10)]},
    ]
    opener = _opener_for(payloads)
    hits = search_openalex(
        "brahmavihāra", also=["brahma-vihara"], limit=3, opener=opener
    )
    assert len(opener.calls) == 3
    assert {h.openalex_id for h in hits} == {"A0", "B0", "C0"}


def test_openalex_page_size_follows_limit_so_limit_can_raise_the_cap():
    """A hard 25-per-spelling page size made --limit 100 return 25."""
    opener = _opener_for([{"results": []}])
    search_openalex("tevijja", limit=100, opener=opener)
    assert "per-page=100" in opener.calls[0]


def test_openalex_page_size_is_clamped_to_the_api_maximum():
    opener = _opener_for([{"results": []}])
    search_openalex("tevijja", limit=5000, opener=opener)
    assert "per-page=200" in opener.calls[0]


def test_openalex_records_term_total_so_a_full_page_is_not_mistaken_for_all():
    """Without meta.count a full page reads like the whole literature."""
    opener = _opener_for([{"results": [_fake_work("W1", "X")], "meta": {"count": 64}}])
    hits = search_openalex("brahmavihara", opener=opener)
    assert hits[0].term_total == 64


def test_openalex_strips_filter_grammar_characters_from_terms():
    """A comma in an --also term used to 400 and abort the whole fan-out."""
    assert openalex_terms("Tevijja", also=["Buddhism, early"]) == [
        "Tevijja",
        "Buddhism early",
    ]


def test_openalex_one_failed_variant_does_not_discard_the_others():
    calls: list[str] = []

    @contextmanager
    def _ok():
        class _Resp:
            status = 200

            def read(self):
                return _json.dumps({"results": [_fake_work("W1", "Good")]}).encode()

        yield _Resp()

    @contextmanager
    def _bad():
        class _Resp:
            status = 400

            def read(self):
                return b""

        yield _Resp()

    def opener(url, timeout=None):  # noqa: ARG001
        calls.append(url)
        return _ok() if len(calls) == 1 else _bad()

    hits = search_openalex("brahmavihāra", opener=opener)
    assert len(hits) == 1, "the working spelling's results must survive"


def test_openalex_raises_when_every_variant_fails():
    @contextmanager
    def _bad():
        class _Resp:
            status = 400

            def read(self):
                return b""

        yield _Resp()

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("brahmavihāra", opener=lambda url, timeout=None: _bad())
    assert "every OpenAlex query failed" in str(exc.value)


@pytest.mark.parametrize(
    ("body", "fragment"),
    [
        ("[1, 2, 3]", "expected an object"),
        ('{"meta": {}}', "no 'results' key"),
        ('{"results": {"a": 1}}', "expected a list"),
        ('{"results": "abc"}', "expected a list"),
    ],
)
def test_openalex_valid_json_of_the_wrong_shape_raises_named_error(body, fragment):
    """Valid JSON of the wrong shape previously returned 0 hits silently, or
    raised a bare AttributeError — a broken query wearing an empty result's
    face, which is the one thing the docstring promises cannot happen."""

    @contextmanager
    def _cm():
        class _Resp:
            status = 200

            def read(self):
                return body.encode()

        yield _Resp()

    with pytest.raises(OpenAlexError) as exc:
        search_openalex("tevijja", opener=lambda url, timeout=None: _cm())
    assert fragment in str(exc.value)


def test_openalex_cli_reports_failure_on_both_streams_and_exits_1(monkeypatch, capsys):
    """Callers parse stdout; a stderr-only diagnostic leaves them with nothing
    (issue #87). And an exit-0 empty list here would read as 'no scholarship'.
    """
    import tools.research_sources as rs

    def _boom(*args, **kwargs):
        raise OpenAlexError("OpenAlex returned HTTP 503 for https://example")

    monkeypatch.setattr(rs, "search_openalex", _boom)
    monkeypatch.setattr(sys, "argv", ["research_sources", "search-openalex", "tevijja"])

    assert rs._cli() == 1
    captured = capsys.readouterr()
    assert "503" in captured.err
    assert "503" in _json.loads(captured.out)["error"]


def test_openalex_cli_returns_hits_as_json_on_success(monkeypatch, capsys):
    import tools.research_sources as rs

    hit = ScholarHit(
        openalex_id="W1",
        title="An Ethical Samādhi",
        year=2025,
        authors=["E. Shulman"],
        venue="Mindfulness",
        doi="https://doi.org/10.1007/s12671-025-02597-6",
        url="https://example.org/W1",
        is_oa=True,
        oa_url="https://example.org/pdf",
        cited_by=3,
        abstract="a b c",
        matched_term="brahmavihāra",
        term_total=32,
    )
    monkeypatch.setattr(rs, "search_openalex", lambda *a, **k: [hit])
    monkeypatch.setattr(sys, "argv", ["research_sources", "search-openalex", "x"])

    assert rs._cli() == 0
    payload = _json.loads(capsys.readouterr().out)
    assert payload[0]["doi"].endswith("s12671-025-02597-6")
    assert payload[0]["term_total"] == 32
