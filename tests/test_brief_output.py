"""The --brief view of the search helpers: one line per hit, centred on the match."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import tools.research_sources as rs
from tools.research_sources import CanonHit, VaultHit


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture):
    monkeypatch.setenv("VICAYA_SCRATCH", "/dev/null/none")

    def run(*argv: str) -> str:
        monkeypatch.setattr(sys, "argv", ["research_sources.py", *argv])
        assert rs._cli() == 0
        return capsys.readouterr().out

    return run


def _canon(monkeypatch: pytest.MonkeyPatch, *hits: CanonHit) -> None:
    monkeypatch.setattr(rs, "search_canon", lambda *a, **k: list(hits))


def test_a_match_late_in_the_paragraph_is_shown(cli, monkeypatch) -> None:
    late = "x" * 500 + " anulomapaṭilomaṃ samāpajjiṃ " + "y" * 500
    _canon(monkeypatch, CanonHit("s0404m2_mul", "41", late, "english"))

    brief = cli("search-canon", "anulomapaṭiloma", "--brief")
    assert "  41: …" in brief
    assert "anulomapaṭilomaṃ samāpajjiṃ" in brief
    assert len(brief) < 350
    # --quiet clips from the start, which is why --brief exists.
    assert "anulomapaṭiloma" not in cli("search-canon", "anulomapaṭiloma", "--quiet")


def test_match_is_found_despite_case_and_niggahita_spelling(cli, monkeypatch) -> None:
    _canon(monkeypatch, CanonHit("s0201m_mul", "1", "z" * 200 + " Evaṃ me", ""))

    out = cli("search-canon", "evaṁ", "--brief")
    assert "Evaṃ me" in out
    assert "match not shown" not in out


def test_english_match_shows_the_english(cli, monkeypatch) -> None:
    _canon(monkeypatch, CanonHit("s0201m_mul", "1", "dukkhaṃ", "all suffering ends"))

    out = cli("search-canon", "suffering", "--lang", "english", "--brief")
    assert "  1: all suffering ends" in out


def test_an_english_search_shows_english_even_if_the_pali_matches(
    cli, monkeypatch
) -> None:
    _canon(monkeypatch, CanonHit("s0201m_mul", "1", "buddho", "the Buddha said"))

    out = cli("search-canon", "buddh", "--lang", "english", "--brief")
    assert "  1: the Buddha said" in out
    # With both languages searched, a Pāḷi match is still the one shown.
    assert "  1: buddho" in cli("search-canon", "buddh", "--lang", "any", "--brief")


def test_every_canon_hit_is_kept_and_grouped_by_book(cli, monkeypatch) -> None:
    hits = [CanonHit("s0201m_mul", str(n), "dukkha", "") for n in range(9)]
    _canon(monkeypatch, *hits, CanonHit("s0301m_mul", "7", "dukkha dukkha", ""))

    lines = cli("search-canon", "dukkha", "--brief").splitlines()
    assert lines[0] == 'search-canon "dukkha": 10 hits in 2 sources'
    assert lines.count("s0201m_mul") == 1
    assert sum(line.startswith("  ") for line in lines) == 10
    assert lines[-1] == "  7: dukkha dukkha (×2)"


def test_reaching_the_limit_is_reported(cli, monkeypatch) -> None:
    _canon(monkeypatch, *[CanonHit("s0201m_mul", "1", "dukkha", "")] * 3)

    assert "there may be more" in cli(
        "search-canon", "dukkha", "--limit", "3", "--brief"
    )
    assert "there may be more" not in cli(
        "search-canon", "dukkha", "--limit", "4", "--brief"
    )


def test_no_hits_is_said_plainly(cli, monkeypatch) -> None:
    _canon(monkeypatch)

    out = cli("search-canon", "dukkha", "--brief")
    assert out == 'search-canon "dukkha": 0 hits in 0 sources\n'


def test_vault_lines_are_capped_per_note_and_the_rest_counted(cli, monkeypatch) -> None:
    hits = [VaultHit("Vicaya/a.md", "jhana", n) for n in range(1, 6)]
    hits.append(VaultHit("Vicaya/b.md", "deep absorption", 2))
    monkeypatch.setattr(rs, "search_vault", lambda *a, **k: hits)

    lines = cli("search-vault", "jhana", "--brief").splitlines()
    assert lines[1:] == [
        "Vicaya/a.md",
        "  1: jhana",
        "  2: jhana",
        "  3: jhana",
        "  +2 more",
        "Vicaya/b.md",
        "  2: [match not shown] deep absorption",
    ]


def test_vault_match_ignores_diacritics_as_obsidian_does(cli, monkeypatch) -> None:
    hit = VaultHit("Vicaya/a.md", "ā" * 200 + " the first Jhāna is", 4)
    monkeypatch.setattr(rs, "search_vault", lambda *a, **k: [hit])

    out = cli("search-vault", "jhana", "--brief")
    assert "the first Jhāna is" in out
    assert "match not shown" not in out


def test_a_quoted_vault_phrase_is_matched_without_its_quotes(cli, monkeypatch) -> None:
    hit = VaultHit("Vicaya/a.md", "x" * 200 + " in reverse order", 4)
    monkeypatch.setattr(rs, "search_vault", lambda *a, **k: [hit])

    out = cli("search-vault", '"reverse order"', "--brief")
    assert out.endswith("in reverse order\n")
    assert "match not shown" not in out


def test_sanskrit_match_beyond_the_snippet_cut_is_shown(
    cli, monkeypatch, tmp_path: Path
) -> None:
    line = "k" * 400 + ' anuloma<span class="b">pratiloma</span> anulomapratilomaṃ'
    (tmp_path / "sa_text.htm").write_text(line + "\n", encoding="utf-8")
    monkeypatch.setattr(rs, "DEFAULT_GRETIL_PATH", tmp_path)

    out = cli("search-sanskrit", "anulomapratiloma", "--brief")
    assert "sa_text\n  1: …" in out
    assert "anulomapratilomaṃ (×2)" in out
    # The JSON view keeps its old snippet, cut from the start of the line.
    old = json.loads(cli("search-sanskrit", "anulomapratiloma"))[0]["snippet"]
    assert old == "k" * 297 + "..."


def test_chinese_gives_totals_per_text_before_the_hits(cli, monkeypatch) -> None:
    result = {
        "query": "順逆",
        "total_hits": 5,
        "total_texts": 2,
        "by_text": [{"id": "T0220", "title": "大般若", "count": 4}],
        "hits": [
            {
                "id": "T0026",
                "title": "中阿含經",
                "vol": "T01",
                "line": "0582b02",
                "snippet": "八解脫順逆",
            }
        ],
    }
    monkeypatch.setattr(rs, "search_chinese", lambda *a, **k: result)

    assert cli("search-chinese", "順逆", "--brief").splitlines() == [
        'search-chinese "順逆": 1 hits in 1 sources',
        "All matches: 5 in 2 texts: T0220 大般若 4",
        "(only the top 1 texts are named)",
        "T0026 中阿含經",
        "  T01 0582b02: 八解脫順逆",
    ]


def test_brief_still_hands_the_full_result_to_the_dossier(cli, monkeypatch) -> None:
    logged: list[object] = []
    monkeypatch.setattr(rs, "_maybe_autolog", lambda cmd, argv, res: logged.append(res))
    hit = CanonHit("s0201m_mul", "1", "z" * 900 + " dukkha", "")
    _canon(monkeypatch, hit)

    cli("search-canon", "dukkha", "--brief")
    assert logged == [[hit]]
