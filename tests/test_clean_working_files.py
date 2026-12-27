"""Tests for scripts/clean_working_files.py."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from scripts import clean_working_files as clean


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Files made here have a fresh ctime that no call can set, so age them by moving the clock.
    for name in (
        "data/scratch/.gitkeep",
        "data/scratch/old-dossier.md",
        "data/scratch/old-shared/quotes.md",
        "data/scratch/old-shared/hits.json",
        "temp/old-notes.md",
        "temp/old/page.html",
        "temp/clone/.git/HEAD",
        "temp/clone/code.py",
        "temp/mirror/HEAD",
        "temp/mirror/objects/pack/a.pack",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    monkeypatch.setattr(clean.time, "time", lambda: _REAL_TIME() + 40 * 86400)
    return tmp_path


_REAL_TIME = time.time
_EXPECTED = {
    "data/scratch/old-shared/hits.json",
    "temp/old-notes.md",
    "temp/old/page.html",
}


def _files(project: Path) -> set[str]:
    return {str(p.relative_to(project)) for p in project.rglob("*") if p.is_file()}


def test_preview_lists_but_deletes_nothing(project: Path, capsys) -> None:
    before = _files(project)
    assert clean.main([], project) == 0
    assert _files(project) == before
    lines = capsys.readouterr().out.splitlines()
    assert set(lines[:3]) == _EXPECTED
    assert lines[3] == "Would delete 3 file(s), 0.0 MB"


def test_delete_removes_only_the_listed_files(project: Path) -> None:
    before = _files(project)
    assert clean.main(["--delete"], project) == 0
    assert before - _files(project) == _EXPECTED
    assert not (project / "temp/old").exists()
    assert (project / "data/scratch/old-shared").is_dir()


def test_files_under_the_age_are_kept(project: Path, capsys) -> None:
    assert clean.main(["--delete", "--days", "41"], project) == 0
    assert "Deleted 0 file(s)" in capsys.readouterr().out


def test_unpacked_file_with_an_old_mtime_counts_as_new(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(clean.time, "time", _REAL_TIME)
    long_ago = _REAL_TIME() - 400 * 86400
    os.utime(project / "temp/old/page.html", (long_ago, long_ago))
    assert clean.deletable(project, "temp") == []


def test_age_below_a_week_is_refused(project: Path) -> None:
    with pytest.raises(SystemExit):
        clean.main(["--delete", "--days", "6"], project)
    assert _EXPECTED <= _files(project)


def test_missing_folders_are_fine(tmp_path: Path, capsys) -> None:
    assert clean.main(["--delete"], tmp_path) == 0
    assert "Deleted 0 file(s)" in capsys.readouterr().out


@pytest.mark.parametrize(("age", "listed"), [(29, 0), (31, 3)])
def test_default_age_is_thirty_days(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys, age: int, listed: int
) -> None:
    monkeypatch.setattr(clean.time, "time", lambda: _REAL_TIME() + age * 86400)
    clean.main([], project)
    assert f"Would delete {listed} file(s)" in capsys.readouterr().out


def test_failed_delete_is_reported(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    def refuse(self: Path) -> None:
        raise PermissionError("no")

    monkeypatch.setattr(Path, "unlink", refuse)
    assert clean.main(["--delete"], project) == 1
    assert "error: temp/old/page.html: no" in capsys.readouterr().out
