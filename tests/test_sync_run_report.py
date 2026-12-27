"""Tests for publishing run reports: only reports, only to origin/main."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts import sync_run_report

TODAY = datetime.now(timezone.utc).strftime("%Y%m%d")
NEW = f"runs/{TODAY}-010101.md"
OLD = "runs/20250101-000000.md"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def _init_identity(repo: Path) -> None:
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A clone level with a bare remote that holds one report, TODO.md and code."""
    remote = tmp_path / "remote.git"
    remote.mkdir()
    _git(remote, "init", "--bare", "--initial-branch=main")
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", str(remote), str(clone))
    _init_identity(clone)
    _git(clone, "switch", "-C", "main")
    (clone / "runs").mkdir()
    (clone / OLD).write_text("old report\n", encoding="utf-8")
    (clone / "runs/TODO.md").write_text("todo\n", encoding="utf-8")
    (clone / "code.py").write_text("x = 1\n", encoding="utf-8")
    _git(clone, "add", ".")
    _git(clone, "commit", "-m", "seed")
    _git(clone, "push", "-u", "origin", "main")

    monkeypatch.setattr(sync_run_report, "project_root", clone)
    monkeypatch.setenv("VICAYA_USER", "tester")
    monkeypatch.setenv("VICAYA_SYNC", "1")  # main() sets it; restore it afterwards
    return clone


def _write(repo: Path, path: str, text: str = "report\n") -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text, encoding="utf-8")


def _remote_refs(repo: Path) -> str:
    return _git(repo, "ls-remote", "origin")


def _remote_files(repo: Path) -> set[str]:
    _git(repo, "fetch", "origin")
    return set(_git(repo, "ls-tree", "-r", "--name-only", "origin/main").splitlines())


def _advance_remote(repo: Path, path: str = "elsewhere.md") -> None:
    other = repo.parent / "other"
    _git(
        repo.parent,
        "clone",
        _git(repo, "remote", "get-url", "origin").strip(),
        str(other),
    )
    _init_identity(other)
    _write(other, path)
    _git(other, "add", ".")
    _git(other, "commit", "-m", "elsewhere")
    _git(other, "push", "origin", "main")


def _fail_push_once(repo: Path) -> None:
    """Run the script while a hook rejects the push, then remove the hook."""
    hook = repo / ".git/hooks/pre-push"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()
    assert exc.value.code
    hook.unlink()


def test_new_report_reaches_main(repo: Path) -> None:
    _write(repo, NEW)

    sync_run_report.main()

    assert NEW in _remote_files(repo)


@pytest.mark.parametrize("switch", [["-c", "feature"], ["--detach"]])
def test_refuses_when_not_on_main(repo: Path, capsys, switch: list[str]) -> None:
    _git(repo, "switch", *switch)
    _write(repo, NEW)
    before = _remote_refs(repo)
    head = _git(repo, "rev-parse", "HEAD")

    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()

    assert exc.value.code
    out = " ".join(capsys.readouterr().out.split())
    assert "Report saved but not published" in out
    assert (repo / NEW).exists()
    assert _git(repo, "rev-parse", "HEAD") == head
    assert _remote_refs(repo) == before


def test_includes_report_from_an_earlier_day(repo: Path) -> None:
    _write(repo, "runs/20250202-020202.md")

    sync_run_report.main()

    assert "runs/20250202-020202.md" in _remote_files(repo)


@pytest.mark.parametrize("remote_moved", [False, True])
def test_other_staged_work_is_not_published(repo: Path, remote_moved: bool) -> None:
    """Covers a half-finished triage (deleted report) and another session's code."""
    if remote_moved:
        _advance_remote(repo)
    _git(repo, "rm", OLD)
    _write(repo, "code.py", "x = 2\n")
    _write(repo, "secret.py", "y = 1\n")
    _git(repo, "add", "code.py", "secret.py")
    _write(repo, NEW)

    sync_run_report.main()

    files = _remote_files(repo)
    assert NEW in files
    assert OLD in files
    assert "secret.py" not in files
    assert _git(repo, "show", "origin/main:code.py") == "x = 1\n"
    assert not (repo / OLD).exists()
    assert (repo / "code.py").read_text(encoding="utf-8") == "x = 2\n"
    assert (repo / "secret.py").exists()


def test_todo_and_processed_are_not_published(repo: Path, capsys) -> None:
    _write(repo, "runs/TODO.md", "changed\n")
    _write(repo, "runs/DONE.md", "done\n")
    _write(repo, "runs/processed/20250303-030303.md")
    _write(repo, NEW)

    sync_run_report.main()

    assert "DONE.md" not in capsys.readouterr().out
    files = _remote_files(repo)
    assert NEW in files
    assert "runs/DONE.md" not in files
    assert "runs/processed/20250303-030303.md" not in files
    assert _git(repo, "show", "origin/main:runs/TODO.md") == "todo\n"


def test_failed_push_is_retried_without_a_new_report(repo: Path, capsys) -> None:
    _write(repo, NEW)
    _fail_push_once(repo)
    failed_output = capsys.readouterr().out

    sync_run_report.main()

    assert NEW in _remote_files(repo)
    assert "git git" not in failed_output


def test_retry_stops_if_a_waiting_commit_touches_other_files(
    repo: Path, capsys
) -> None:
    _write(repo, NEW)
    _fail_push_once(repo)
    _write(repo, "code.py", "x = 3\n")
    _git(repo, "commit", "-am", "unfinished code")
    before = _remote_refs(repo)

    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()

    assert exc.value.code
    assert "unfinished code" in capsys.readouterr().out
    assert _remote_refs(repo) == before


def test_report_paired_with_a_deletion_as_a_rename_is_published(repo: Path) -> None:
    """Reports share a template, so git can see delete + add as one rename."""
    _git(repo, "rm", OLD)
    _write(repo, NEW, "old report\n")
    _git(repo, "add", NEW)
    assert _git(repo, "status", "--porcelain").startswith("R")

    sync_run_report.main()

    assert {NEW, OLD} <= _remote_files(repo)


def test_retry_stops_if_a_waiting_commit_moves_a_file_into_runs(repo: Path) -> None:
    _git(repo, "mv", "code.py", "runs/code.py")
    _git(repo, "commit", "-m", "move code")
    before = _remote_refs(repo)

    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()

    assert exc.value.code
    assert _remote_refs(repo) == before


def test_stops_when_local_edits_conflict_with_the_pull(repo: Path, capsys) -> None:
    _advance_remote(repo, "code.py")
    _write(repo, "code.py", "x = 2\n")
    _write(repo, NEW)
    before = _remote_refs(repo)

    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()

    assert exc.value.code
    out = capsys.readouterr().out
    assert "code.py" in out
    assert "git stash" in out
    assert (repo / NEW).exists()
    assert _remote_refs(repo) == before


def test_unfinished_rebase_is_named(repo: Path, capsys) -> None:
    _advance_remote(repo, "code.py")
    _write(repo, "code.py", "x = 2\n")
    _git(repo, "commit", "-am", "conflicting")
    _write(repo, NEW)
    with pytest.raises(SystemExit):
        sync_run_report.main()
    capsys.readouterr()

    with pytest.raises(SystemExit) as exc:
        sync_run_report.main()

    assert exc.value.code
    out = capsys.readouterr().out
    assert "unfinished rebase" in out
    assert "Switch to main" not in out


def test_other_waiting_commits_go_out_with_a_new_report(repo: Path, capsys) -> None:
    _write(repo, "code.py", "x = 4\n")
    _git(repo, "commit", "-am", "finished code")
    _write(repo, NEW)

    sync_run_report.main()

    assert NEW in _remote_files(repo)
    assert _git(repo, "show", "origin/main:code.py") == "x = 4\n"
    assert "finished code" in capsys.readouterr().out


def test_odd_names_and_verbatim_questions_are_skipped_and_named(
    repo: Path, capsys
) -> None:
    private = "runs/20250404-040404.md"
    _write(repo, "runs/notes.md")
    _write(repo, private, "---\nquestion_original: my own words\n---\n")
    _write(repo, NEW)

    sync_run_report.main()

    files = _remote_files(repo)
    assert NEW in files
    assert "runs/notes.md" not in files
    assert private not in files
    out = capsys.readouterr().out
    assert "runs/notes.md" in out
    assert private in out


def test_report_in_a_wholly_untracked_folder_is_found(repo: Path) -> None:
    _git(repo, "rm", "-r", "runs")
    _git(repo, "commit", "-m", "no runs folder")
    _git(repo, "push", "origin", "main")
    _write(repo, NEW)

    sync_run_report.main()

    assert NEW in _remote_files(repo)
