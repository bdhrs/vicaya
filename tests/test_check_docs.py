"""Tests for scripts/check_docs.py."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scripts import check_docs

ROOT = check_docs.PROJECT_ROOT


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """The real CLI, justfile and settings, with one empty README."""
    for name in ("tools", "scripts"):
        shutil.copytree(ROOT / name, tmp_path / name)
    for name in ("justfile", ".env.example"):
        shutil.copy(ROOT / name, tmp_path / name)
    (tmp_path / "README.md").write_text("", encoding="utf-8")
    return tmp_path


def _problems(repo: Path, text: str) -> list[str]:
    (repo / "README.md").write_text(text, encoding="utf-8")
    return list(check_docs.check(repo))


def test_the_real_docs_are_clean() -> None:
    assert list(check_docs.check(ROOT)) == []


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("x\nset VICAYA_NOPE\n", "README.md:2: no code reads VICAYA_NOPE"),
        ("see `scripts/gone.py`\n", "README.md:1: no such file: scripts/gone.py"),
        ("run `just gone`\n", "README.md:1: no such recipe: just gone"),
        (
            "```bash\ncd x && just gone\n```\n",
            "README.md:2: no such recipe: just gone",
        ),
        (
            "```bash\nuv run tools/research_sources.py search-gone x\n```\n",
            "README.md:2: no such subcommand: search-gone",
        ),
        (
            '```bash\nuv run tools/research_sources.py search-canon "x" \\\n  --gone 2\n```\n',
            "README.md:2: search-canon has no flag --gone",
        ),
        (
            """`search-canon "a|b (c)" --gone`\n""",
            "README.md:1: search-canon has no flag --gone",
        ),
        ("use `search-canon --gone`\n", "README.md:1: search-canon has no flag --gone"),
    ],
)
def test_wrong_names_are_found(repo: Path, text: str, problem: str) -> None:
    assert _problems(repo, text) == [problem]


@pytest.mark.parametrize(
    "text",
    [
        "It is just one of them, `VICAYA_*` or $VICAYA_VAULT_PATH.\n",
        "`tools/<name>.py`, `<dpd-db>/tools/other.py`, `~/x/scripts/other.py`\n",
        "```bash\nuv run tools/research_sources.py search-canon x --limit 5 | sort --unique\n```\n",
        "`git log --oneline`, `just lf-refresh --limit 5`\n",
    ],
)
def test_normal_text_is_not_reported(repo: Path, text: str) -> None:
    assert _problems(repo, text) == []


def test_setting_missing_from_the_example_is_found(repo: Path) -> None:
    example = repo / ".env.example"
    text = example.read_text(encoding="utf-8")
    example.write_text(text.replace("VICAYA_CANON_DB", "X"), encoding="utf-8")
    assert _problems(repo, "") == [
        ".env.example: does not list VICAYA_CANON_DB, which the code reads"
    ]
