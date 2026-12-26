"""Tests for the read-only health check: every check warns on a bad case and passes a clean one."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from scripts import install_hooks, repo_health, sync_note_pdfs
from scripts.repo_health import Result

FISH = shutil.which("fish")


def _assert_pasteable(fix: str) -> None:
    """A fix is one /skill name or one shell command, never prose."""
    if fix.startswith("/"):
        assert re.fullmatch(r"/vicaya[a-z-]*", fix), fix
        return
    words = shlex.split(fix)
    assert words[0] in {"git", "uv", "just", "ls", "mkdir", "grep", "cat"}, fix
    assert not {"then", "see", "and", "in"} & set(words), fix
    assert "(" not in fix and ")" not in fix, fix
    if FISH:
        subprocess.run([FISH, "--no-config", "--no-execute", "-c", fix], check=True)


@pytest.fixture(autouse=True)
def _every_fix_is_pasteable(monkeypatch: pytest.MonkeyPatch) -> None:
    real = repo_health._warn

    def checked(name: str, detail: str, fix: str) -> Result:
        _assert_pasteable(fix)
        return real(name, detail, fix)

    monkeypatch.setattr(repo_health, "_warn", checked)


def _git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    )
    return out.stdout


def _identity(repo: Path) -> None:
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")


def _commit(repo: Path, name: str, text: str = "x\n") -> None:
    (repo / name).write_text(text, encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-m", name)


def _repo_with_remote(root: Path, repo: Path) -> None:
    """A clone on `main` of a new, empty bare remote."""
    remote = root / f"{repo.name}-remote.git"
    _git(root, "init", "--bare", "--initial-branch=main", str(remote))
    _git(root, "clone", str(remote), str(repo))
    _identity(repo)
    _git(repo, "symbolic-ref", "HEAD", "refs/heads/main")


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    """A clone on `main`, level with a bare remote."""
    repo = tmp_path / "clone"
    _repo_with_remote(tmp_path, repo)
    _commit(repo, "a.md")
    _git(repo, "push", "origin", "main")
    return repo


@pytest.fixture
def lock():
    """Make paths unreadable for one test, and restore them afterwards."""
    if os.geteuid() == 0:
        pytest.skip("root reads everything")
    locked: list[tuple[Path, int]] = []

    def _lock(path: Path) -> None:
        locked.append((path, path.stat().st_mode))
        path.chmod(0)

    yield _lock
    for path, mode in locked:
        path.chmod(mode)


def _advance_remote(tmp_path: Path) -> None:
    other = tmp_path / "other"
    _git(tmp_path, "clone", str(tmp_path / "clone-remote.git"), str(other))
    _identity(other)
    _commit(other, "b.md")
    _git(other, "push", "origin", "main")


def _by_name(results: list[Result]) -> dict[str, Result]:
    return {r.name: r for r in results}


def test_branch_clean(clone: Path) -> None:
    assert repo_health.check_branch("p", clone).ok


def test_branch_other(clone: Path) -> None:
    _git(clone, "switch", "-c", "side")
    result = repo_health.check_branch("p", clone)
    assert not result.ok
    assert "side" in result.detail


def test_branch_detached(clone: Path) -> None:
    _git(clone, "switch", "--detach")
    assert "detached" in repo_health.check_branch("p", clone).detail


def test_remote_level(clone: Path) -> None:
    assert repo_health.check_remote("p", clone).ok


def test_remote_ahead(clone: Path) -> None:
    _commit(clone, "c.md")
    result = repo_health.check_remote("p", clone)
    assert not result.ok
    assert result.detail.startswith("1 ahead")


def test_remote_behind_unknown(clone: Path, tmp_path: Path) -> None:
    _advance_remote(tmp_path)
    before = _git(clone, "rev-parse", "origin/main")
    result = repo_health.check_remote("p", clone)
    assert not result.ok
    assert "unknown number" in result.detail
    assert result.fix == "uv run scripts/sync_repos.py"
    assert _git(clone, "rev-parse", "origin/main") == before  # no fetch


def test_remote_behind_known(clone: Path, tmp_path: Path) -> None:
    _advance_remote(tmp_path)
    _git(clone, "fetch")
    result = repo_health.check_remote("p", clone)
    assert not result.ok
    assert result.detail.startswith("1 behind and 0 ahead")


def test_remote_diverged(clone: Path, tmp_path: Path) -> None:
    _advance_remote(tmp_path)
    _commit(clone, "c.md")
    _git(clone, "fetch")
    there = _git(clone, "rev-parse", "origin/main").strip()[:12]
    result = repo_health.check_remote("p", clone)
    assert result.detail == "1 behind and 1 ahead of origin"
    repo = shlex.quote(str(clone))
    assert result.fix == f"git -C {repo} log --oneline --left-right main...{there}"


def test_remote_off_main_offers_the_switch(clone: Path, tmp_path: Path) -> None:
    _advance_remote(tmp_path)
    _git(clone, "switch", "--detach")
    result = repo_health.check_remote("p", clone)
    assert result.fix == f"git -C {shlex.quote(str(clone))} switch main"


def test_remote_named_in_branch_config(clone: Path) -> None:
    _git(clone, "remote", "rename", "origin", "upstream")
    assert repo_health.check_remote("p", clone).detail == "level with upstream"


def test_remote_unreadable_is_not_checked(clone: Path, tmp_path: Path) -> None:
    _git(clone, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    result = _by_name(repo_health.check_repo("p", clone))["p remote"]
    assert not result.ok
    assert "not checked" in result.detail


def test_remote_timeout_is_not_checked(
    clone: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(clone, "config", "remote.origin.uploadpack", "sleep 5;")
    monkeypatch.setattr(repo_health, "REMOTE_TIMEOUT", 0.5)
    start = time.monotonic()
    result = _by_name(repo_health.check_repo("p", clone))["p remote"]
    assert time.monotonic() - start < 4
    assert result.detail == "not checked (TimeoutExpired)"


def test_timeout_leaves_no_child_and_no_prompt(
    clone: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = tmp_path / "seen"
    pack = f'echo "$$ $GIT_TERMINAL_PROMPT" > {seen}; sleep 5;'
    _git(clone, "config", "remote.origin.uploadpack", pack)
    monkeypatch.delenv("GIT_TERMINAL_PROMPT", raising=False)
    monkeypatch.setattr(repo_health, "REMOTE_TIMEOUT", 0.5)
    with pytest.raises(subprocess.TimeoutExpired):
        repo_health._ls_remote(clone, "origin")
    pid, prompt = seen.read_text().split()
    assert prompt == "0"
    for _ in range(20):
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    pytest.fail("the remote helper is still running")


def test_dirty_clean(clone: Path) -> None:
    assert repo_health.check_dirty("p", clone).ok


def test_dirty_untracked(clone: Path) -> None:
    (clone / "new.md").write_text("x", encoding="utf-8")
    result = repo_health.check_dirty("p", clone)
    assert not result.ok
    assert result.detail.startswith("1 ")
    assert "new.md" not in result.line()


def test_dirty_ignores_the_hide_untracked_setting(clone: Path) -> None:
    _git(clone, "config", "status.showUntrackedFiles", "no")
    (clone / "new.md").write_text("x", encoding="utf-8")
    assert not repo_health.check_dirty("p", clone).ok


def test_dirty_check_does_not_rewrite_the_index(clone: Path) -> None:
    os.utime(clone / "a.md", (1, 1))  # a plain `git status` would refresh this
    before = (clone / ".git" / "index").read_bytes()
    assert repo_health.check_dirty("p", clone).ok
    assert (clone / ".git" / "index").read_bytes() == before


def test_unfinished_clean(clone: Path) -> None:
    assert repo_health.check_unfinished("p", clone).ok


@pytest.mark.parametrize(
    "marker, state",
    [("MERGE_HEAD", "merge"), ("REVERT_HEAD", "revert"), ("BISECT_LOG", "bisect")],
)
def test_unfinished(clone: Path, marker: str, state: str) -> None:
    head = _git(clone, "rev-parse", "HEAD")
    (clone / ".git" / marker).write_text(head, encoding="utf-8")
    result = repo_health.check_unfinished("p", clone)
    assert result.detail == f"unfinished {state}"


def test_stashes_none(clone: Path) -> None:
    assert repo_health.check_stashes("p", clone).ok


def test_stashes_counted_with_autostash(clone: Path) -> None:
    (clone / "a.md").write_text("one\n", encoding="utf-8")
    _git(clone, "stash", "push", "-m", "secret title")
    (clone / "a.md").write_text("two\n", encoding="utf-8")
    commit = _git(clone, "stash", "create").strip()
    _git(clone, "stash", "store", "-m", "autostash", commit)
    result = repo_health.check_stashes("p", clone)
    assert not result.ok
    assert result.detail.startswith("2, oldest 2")
    assert result.detail.endswith("autostash: stash@{0}")
    assert "secret" not in result.line()


def test_oldest_stash_is_not_just_first_or_last(
    clone: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for month in ("03", "01", "02"):
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"2026-{month}-15T12:00:00")
        (clone / "a.md").write_text(month, encoding="utf-8")
        _git(clone, "stash", "push")
    result = repo_health.check_stashes("p", clone)
    assert result.detail == "3, oldest 2026-01-15"


def _hook(folder: Path, text: str, mode: int = 0o755) -> Path:
    hook = folder / "pre-push"
    hook.write_text(text, encoding="utf-8")
    hook.chmod(mode)
    return hook


def test_hook_installed(clone: Path) -> None:
    _hook(clone / ".git" / "hooks", install_hooks.HOOK_PROJECT)
    assert repo_health.check_hook("p", clone).ok


def test_hook_missing(clone: Path) -> None:
    result = repo_health.check_hook("p", clone)
    assert result.detail == "missing"
    assert result.fix == "uv run scripts/install_hooks.py"


@pytest.mark.parametrize(
    "text, mode, detail",
    [
        ("#!/bin/sh\nexit 0\n", 0o755, "another hook is there"),
        (install_hooks.HOOK_NOTES, 0o644, "not executable"),
    ],
)
def test_hook_that_does_not_guard_is_shown_not_overwritten(
    clone: Path, text: str, mode: int, detail: str
) -> None:
    hook = _hook(clone / ".git" / "hooks", text, mode)
    result = repo_health.check_hook("p", clone)
    assert not result.ok
    assert result.detail == detail
    assert result.fix == f"cat {shlex.quote(str(hook))}"


def test_hook_elsewhere_is_named_and_installer_not_offered(clone: Path) -> None:
    _hook(clone / ".git" / "hooks", install_hooks.HOOK_PROJECT)  # git ignores it
    _git(clone, "config", "core.hooksPath", "myhooks")
    result = repo_health.check_hook("p", clone)
    assert not result.ok
    assert "not this repo's .git/hooks" in result.detail
    assert "install_hooks" not in result.fix
    (clone / "myhooks").mkdir()
    _hook(clone / "myhooks", install_hooks.HOOK_PROJECT)
    assert repo_health.check_hook("p", clone).ok


def test_conflicts_clean(clone: Path) -> None:
    # A setext underline and a mid-line marker are not conflicts.
    _commit(clone, "c.md", "Title\n=======\ntext <<<<<<< not one\n")
    assert repo_health.check_conflicts("v", clone).ok


@pytest.mark.parametrize("tracked", [True, False])
def test_conflicts_found(clone: Path, tracked: bool) -> None:
    text = "<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> other\n"
    if tracked:
        _commit(clone, "Private Title.md", text)
    else:
        (clone / "Private Title.md").write_text(text, encoding="utf-8")
    result = repo_health.check_conflicts("v", clone)
    assert not result.ok
    assert result.detail.startswith("1 file")
    assert "Private" not in result.line()


def test_unreadable_untracked_folder_is_not_checked(clone: Path, lock) -> None:
    (clone / "hidden").mkdir()
    (clone / "hidden" / "n.md").write_text("x", encoding="utf-8")
    lock(clone / "hidden")
    results = _by_name(repo_health.check_repo("v", clone, conflicts=True))
    for name in ("v files", "v conflict markers"):
        assert results[name].detail.startswith("not checked")
        assert "hidden" not in results[name].detail


def test_unreadable_tracked_note_is_not_checked(clone: Path, lock) -> None:
    lock(clone / "a.md")
    results = _by_name(repo_health.check_repo("v", clone, conflicts=True))
    assert results["v conflict markers"].detail == "not checked (PermissionError)"


def test_repo_missing_is_not_checked(tmp_path: Path) -> None:
    results = repo_health.check_repo("v", tmp_path / "nowhere")
    assert [r.ok for r in results] == [False]
    assert "not checked" in results[0].detail


def test_folder_inside_a_repo_is_not_checked(clone: Path) -> None:
    (clone / "sub").mkdir()
    results = repo_health.check_repo("v", clone / "sub")
    assert [r.name for r in results] == ["v git"]


def test_git_error_is_not_checked(clone: Path) -> None:
    (clone / ".git" / "index").write_bytes(b"broken")
    result = _by_name(repo_health.check_repo("p", clone))["p files"]
    assert not result.ok
    assert result.detail == "not checked (CalledProcessError)"


def _reports(folder: Path, count: int) -> Path:
    folder.mkdir()
    for i in range(count):
        (folder / f"20260101-0000{i:02d}.md").write_text("x", encoding="utf-8")
    return folder


def test_reports_below_limit(tmp_path: Path) -> None:
    runs = _reports(tmp_path / "runs", 9)
    (runs / "TODO.md").write_text("x", encoding="utf-8")
    (runs / "archive").mkdir()
    (runs / "archive" / "20260101-000099.md").write_text("x", encoding="utf-8")
    assert repo_health.check_reports(runs).ok


def test_reports_at_limit(tmp_path: Path) -> None:
    result = repo_health.check_reports(_reports(tmp_path / "runs", 10))
    assert not result.ok
    assert result.fix == "/vicaya-improve"


def test_reports_folder_missing(tmp_path: Path) -> None:
    assert not repo_health.check_reports(tmp_path / "runs").ok


def _note(vault: Path) -> Path:
    notes = vault / "Vicaya"
    notes.mkdir(parents=True)
    note = notes / "2026-01-01 - private.md"
    note.write_text("x", encoding="utf-8")
    return note


def test_pdfs_complete(tmp_path: Path) -> None:
    _note(tmp_path)
    pdf = tmp_path / "Vicaya" / "PDF" / "2026-01-01 - private.pdf"
    pdf.parent.mkdir()
    pdf.write_bytes(b"%PDF")
    assert repo_health.check_pdfs(tmp_path).ok


def test_pdfs_missing(tmp_path: Path) -> None:
    _note(tmp_path)
    result = repo_health.check_pdfs(tmp_path)
    assert result.detail == "1 missing, 0 orphan(s)"
    assert "private" not in result.line()
    assert sync_note_pdfs.audit(tmp_path / "Vicaya").missing  # nothing was fixed


def test_pdf_orphan(tmp_path: Path) -> None:
    pdf = tmp_path / "Vicaya" / "PDF" / "private.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF")
    result = repo_health.check_pdfs(tmp_path)
    assert result.detail == "0 missing, 1 orphan(s)"


def test_pdfs_no_vault_folder(tmp_path: Path) -> None:
    assert "not checked" in repo_health.check_pdfs(tmp_path).detail


def _indexed(vault: Path, listed: bool) -> None:
    note = _note(vault)
    link = f"- [[{note.stem}]]\n" if listed else ""
    for name in ("catalog-by-topics.md", "summary-vicaya.md"):
        (vault / "Vicaya" / name).write_text(link, encoding="utf-8")


def test_indexes_complete(tmp_path: Path) -> None:
    _indexed(tmp_path, listed=True)
    assert repo_health.check_indexes(tmp_path).ok


def test_indexes_incomplete(tmp_path: Path) -> None:
    _indexed(tmp_path, listed=False)
    result = repo_health.check_indexes(tmp_path)
    assert not result.ok
    assert "private" not in result.line()


def test_indexes_missing_file_is_not_checked(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    vault = tmp_path / "vault"
    (vault / "Vicaya").mkdir(parents=True)  # no index files
    results = _by_name(repo_health.collect(project, vault, tmp_path))
    assert results["vault indexes"].detail == "not checked (FileNotFoundError)"


@pytest.mark.parametrize("kind", ["folder", "note"])
def test_unreadable_vault_is_not_checked(tmp_path: Path, lock, kind: str) -> None:
    vault = tmp_path / "vault"
    _indexed(vault, listed=True)
    sub = vault / "Vicaya" / "sub"
    sub.mkdir()
    (sub / "private.md").write_text("x", encoding="utf-8")
    lock(sub if kind == "folder" else sub / "private.md")
    results = _by_name(repo_health.collect(tmp_path, vault, tmp_path))
    for name in ("note PDFs", "vault indexes"):
        assert results[name].detail == "not checked (PermissionError)"


def test_dangling_links_and_dot_folders_do_not_block(tmp_path: Path, lock) -> None:
    # Neither holds note text, so the vault still counts as readable.
    vault = tmp_path / "vault"
    vault.mkdir()
    notes = vault / "Vicaya"
    _repo_with_remote(vault, notes)
    for name in ("catalog-by-topics.md", "summary-vicaya.md"):
        _commit(notes, name, "")
    for folder in (".obsidian", ".trash"):
        (notes / folder).mkdir()
    (notes / ".obsidian" / "gone.md").symlink_to(tmp_path / "nowhere")
    (notes / "gone.md").symlink_to(notes / "nowhere")
    assert repo_health.check_conflicts("v", notes).ok
    (notes / ".trash" / "old.md").write_text("x", encoding="utf-8")
    lock(notes / ".trash")
    results = _by_name(repo_health.collect(tmp_path, vault, tmp_path))
    for name in ("note PDFs", "vault indexes"):
        assert "not checked" not in results[name].detail


def test_no_vault_path_is_not_checked(tmp_path: Path) -> None:
    results = _by_name(repo_health.collect(tmp_path, None, tmp_path))
    for name in ("vault git", "note PDFs", "vault indexes"):
        assert not results[name].ok
        assert "not checked" in results[name].detail


def _link(
    home: Path, target: Path, name: str = "s", folder: str = ".claude/skills"
) -> None:
    (home / folder).mkdir(parents=True, exist_ok=True)
    (home / folder / name).symlink_to(target)


def _skill(root: Path, name: str = "s") -> Path:
    (root / name).mkdir(parents=True)
    (root / name / "SKILL.md").write_text("x", encoding="utf-8")
    return root / name


def test_links_good(tmp_path: Path) -> None:
    skill = tmp_path / "skill"
    _link(tmp_path / "home", _skill(skill))
    assert repo_health.check_skill_links(tmp_path / "home", skill).ok


def test_links_removed_skill(tmp_path: Path) -> None:
    skill = tmp_path / "skill"
    skill.mkdir()
    _link(tmp_path / "home", skill / "gone", name="gone")
    result = repo_health.check_skill_links(tmp_path / "home", skill)
    assert result.detail == "1 broken"
    assert result.fix == "just sync"


def test_links_in_a_later_folder(tmp_path: Path) -> None:
    home, skill = tmp_path / "home", tmp_path / "skill"
    _link(home, _skill(skill))
    _link(home, tmp_path / "old" / "s", folder=".cline/skills")
    assert repo_health.check_skill_links(home, skill).detail == "1 broken"


def test_links_repo_moved(tmp_path: Path) -> None:
    skill = tmp_path / "new" / "skill"
    _skill(skill)
    _link(tmp_path / "home", tmp_path / "old" / "skill" / "s")
    assert not repo_health.check_skill_links(tmp_path / "home", skill).ok


def test_links_removed_skill_through_symlinked_repo_path(tmp_path: Path) -> None:
    skill = tmp_path / "repo" / "skill"
    skill.mkdir(parents=True)
    (tmp_path / "alias").symlink_to(tmp_path / "repo")
    _link(tmp_path / "home", tmp_path / "alias" / "skill" / "gone", name="gone")
    assert not repo_health.check_skill_links(tmp_path / "home", skill).ok


@pytest.mark.parametrize("target", ["other-tool/gone", "skill/gone"])
def test_links_sync_cannot_clear_are_ignored(tmp_path: Path, target: str) -> None:
    # Another tool's link, and a hand-made alias `just sync` leaves alone.
    skill = tmp_path / "skill"
    skill.mkdir()
    _link(tmp_path / "home", tmp_path / target, name="alias")
    assert repo_health.check_skill_links(tmp_path / "home", skill).ok


def test_links_no_folder_is_not_checked(tmp_path: Path) -> None:
    assert not repo_health.check_skill_links(tmp_path, tmp_path / "skill").ok


def test_skill_dirs_match_justfile() -> None:
    text = (repo_health.PROJECT_ROOT / "justfile").read_text(encoding="utf-8")
    block = text.split("skills_dirs=(")[1].split("\n    )")[0]
    assert re.findall(r'"\$HOME/([^"]+)"', block) == list(repo_health.SKILL_DIRS)


def test_old_files_reported_not_warned(tmp_path: Path) -> None:
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")
    old = tmp_path / "old.txt"
    old.write_text("x", encoding="utf-8")
    then = time.time() - 40 * 86400
    os.utime(old, (then, then))
    (tmp_path / "new.txt").write_text("x", encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(old)  # not counted
    result = repo_health.check_old_files("temp", tmp_path)
    assert result.ok
    assert result.detail == "2 file(s), 0.0 MB, 1 older than 30 days"


def test_old_files_folder_missing(tmp_path: Path) -> None:
    assert not repo_health.check_old_files("temp", tmp_path / "temp").ok


def test_unreadable_scratch_is_not_checked(tmp_path: Path, lock) -> None:
    sub = tmp_path / "temp" / "sub"
    sub.mkdir(parents=True)
    (sub / "x").write_text("x", encoding="utf-8")
    lock(sub)
    results = _by_name(repo_health.collect(tmp_path, None, tmp_path))
    assert results["temp files"].detail == "not checked (PermissionError)"


def test_whole_run_from_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    project, vault, home = tmp_path / "project", tmp_path / "vault", tmp_path / "home"
    vault.mkdir()
    notes = vault / "Vicaya"
    _repo_with_remote(tmp_path, project)
    _repo_with_remote(tmp_path, notes)
    _skill(project / "skill")
    ignored = ".env\nruns/\ndata/\ntemp/\n"
    (project / ".gitignore").write_text(ignored, encoding="utf-8")
    _git(project, "add", ".")
    _git(project, "commit", "-m", "seed")
    _commit(notes, "catalog-by-topics.md", "")
    _commit(notes, "summary-vicaya.md", "")
    for repo in (project, notes):
        _git(repo, "push", "origin", "main")
    # One problem per area.
    (project / ".gitignore").write_text(ignored + "#\n", encoding="utf-8")
    _git(project, "stash", "push")
    (notes / "private.md").write_text("<<<<<<< HEAD\n", encoding="utf-8")
    _reports(project / "runs", 10)
    (project / "data" / "scratch").mkdir(parents=True)
    (project / "temp").mkdir()
    _link(home, tmp_path / "old" / "s")
    (project / ".env").write_text(f"VICAYA_VAULT_PATH={vault}\n", encoding="utf-8")
    monkeypatch.setattr(repo_health, "PROJECT_ROOT", project)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VICAYA_VAULT_PATH", "")  # restored after the test
    monkeypatch.delenv("VICAYA_VAULT_PATH")

    assert repo_health.main() == 1

    lines = capsys.readouterr().out.splitlines()
    status = {line[5:].split(": ")[0]: line[:4].strip() for line in lines}
    git = ["branch", "remote", "files", "rebase/merge", "stashes", "pre-push hook"]
    assert list(status) == [
        *(f"project {n}" for n in git),
        *(f"vault {n}" for n in git),
        "vault conflict markers",
        "run reports",
        "note PDFs",
        "vault indexes",
        "skill links",
        "data/scratch files",
        "temp files",
    ]
    assert {name for name, state in status.items() if state == "warn"} == {
        "project stashes",
        "project pre-push hook",
        "vault files",
        "vault pre-push hook",
        "vault conflict markers",
        "run reports",
        "note PDFs",
        "vault indexes",
        "skill links",
    }


@pytest.mark.parametrize("ok, code", [(True, 0), (False, 1)])
def test_exit_code(
    ok: bool, code: int, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(repo_health.sync_repos, "load_dotenv", lambda path: None)
    monkeypatch.setattr(
        repo_health, "collect", lambda *a: [Result("n", ok, "d", "fix it")]
    )
    assert repo_health.main() == code
    assert ("fix: fix it" in capsys.readouterr().out) is not ok
