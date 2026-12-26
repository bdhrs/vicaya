"""Read-only health check of the vicaya repo, the notes repo and their generated files."""

from __future__ import annotations

import os
import re
import shlex
import signal
import subprocess
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from scripts import check_vault_indexes, sync_note_pdfs, sync_repos

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BRANCH = "main"
REMOTE_TIMEOUT = 10
REPORT_LIMIT = 10
OLD_DAYS = 30
REPORT_NAME = re.compile(r"\d{8}-\d{6}\.md")
CONFLICT_PATTERN = "^<<<<<<< |^>>>>>>> "
HOOK_GUARD = "vicaya.allowpush"
# The same folders as the `sync` recipe in justfile, relative to the home folder.
SKILL_DIRS = (
    ".claude/skills",
    ".agents/skills",
    ".pi/agent/skills",
    ".codex/skills",
    ".kilocode/skills",
    ".qwen/skills",
    ".cline/skills",
)


@dataclass
class Result:
    name: str
    ok: bool
    detail: str
    fix: str = ""

    def line(self) -> str:
        status = "ok  " if self.ok else "warn"
        tail = f" | fix: {self.fix}" if not self.ok and self.fix else ""
        return f"{status} {self.name}: {self.detail}{tail}"


def _ok(name: str, detail: str) -> Result:
    return Result(name, True, detail)


def _warn(name: str, detail: str, fix: str) -> Result:
    return Result(name, False, detail, fix)


def _guarded(name: str, fix: str, check: Callable[[], Result]) -> Result:
    """Run a check; one that cannot run warns, and never passes."""
    try:
        return check()
    except Exception as exc:  # noqa: BLE001 - any failure means "not checked"
        # Only the type: a message can carry a note title or a private path.
        return _warn(name, f"not checked ({type(exc).__name__})", fix)


def _cmd(repo: Path, args: str) -> str:
    return f"git -C {shlex.quote(str(repo))} {args}"


def _git(repo: Path, *args: str) -> str:
    """Stdout of a git command in `repo`; raises if git fails."""
    result = sync_repos.git(repo, "--no-optional-locks", *args)
    result.check_returncode()
    return result.stdout


def _git_complete(repo: Path, *args: str, codes: tuple[int, ...] = (0,)) -> str:
    """Like `_git`, but a warning on stderr means git skipped something."""
    result = sync_repos.git(repo, "--no-optional-locks", *args)
    if result.returncode not in codes:
        result.check_returncode()
    if result.stderr.strip():
        raise OSError("git could not read everything")
    return result.stdout


def _walk(folder: Path, hidden: bool = True) -> Iterator[tuple[Path, list[str]]]:
    """Every folder under `folder` with its files; raises on one it cannot list."""

    def fail(error: OSError) -> None:
        raise error

    for root, dirs, files in os.walk(folder, onerror=fail):
        dirs[:] = [d for d in dirs if d != ".git" and (hidden or d[0] != ".")]
        yield Path(root), files


def _assert_readable(folder: Path) -> None:
    """Raise unless every folder and note can be read; scanners skip them silently."""
    # Dot-folders and dangling links hold no note text.
    for root, files in _walk(folder, hidden=False):
        for name in files:
            if name.endswith(".md"):
                try:
                    with open(root / name, "rb"):
                        pass
                except FileNotFoundError:
                    if not (root / name).is_symlink():
                        raise


def _current_branch(repo: Path) -> str:
    """The checked-out branch, or an empty string for a detached HEAD."""
    head = sync_repos.git(repo, "symbolic-ref", "--short", "-q", "HEAD")
    if head.returncode not in (0, 1):
        head.check_returncode()
    return head.stdout.strip()


def check_branch(label: str, repo: Path) -> Result:
    name = f"{label} branch"
    branch = _current_branch(repo)
    if branch == BRANCH:
        return _ok(name, branch)
    detail = f"on {branch}" if branch else "detached HEAD"
    return _warn(name, f"{detail}, expected {BRANCH}", _cmd(repo, f"switch {BRANCH}"))


def _ls_remote(repo: Path, remote: str) -> str:
    """The remote's hash for BRANCH; raises if the remote cannot be read in time."""
    args = ["git", "-C", str(repo), "ls-remote", remote, f"refs/heads/{BRANCH}"]
    # Its own session: no terminal to prompt on, and a timeout can kill ssh too.
    with subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    ) as proc:
        try:
            out, err = proc.communicate(timeout=REMOTE_TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            raise
    if proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, args, out, err)
    return out.split()[0] if out.split() else ""


def check_remote(label: str, repo: Path) -> Result:
    name = f"{label} remote"
    config = sync_repos.git(repo, "config", "--get", f"branch.{BRANCH}.remote")
    remote = config.stdout.strip() or "origin"
    there = _ls_remote(repo, remote)
    if not there:
        return _warn(
            name,
            f"not checked ({remote} has no {BRANCH})",
            _cmd(repo, "remote -v"),
        )
    here = _git(repo, "rev-parse", f"refs/heads/{BRANCH}").strip()
    if here == there:
        return _ok(name, f"level with {remote}")
    known = sync_repos.git(repo, "cat-file", "-e", f"{there}^{{commit}}")
    if known.returncode != 0:
        detail = f"behind {remote} by an unknown number of commits"
        fix = "uv run scripts/sync_repos.py"
    else:
        counts = _git(repo, "rev-list", "--left-right", "--count", f"{here}...{there}")
        ahead, behind = (int(n) for n in counts.split())
        look = _cmd(repo, f"log --oneline --left-right {BRANCH}...{there[:12]}")
        if not behind:
            detail, fix = f"{ahead} ahead of {remote} (not pushed)", look
        else:
            detail = f"{behind} behind and {ahead} ahead of {remote}"
            fix = look if ahead else "uv run scripts/sync_repos.py"
    # A pull moves the checked-out branch, so it would leave `main` as it is.
    if _current_branch(repo) != BRANCH:
        fix = _cmd(repo, f"switch {BRANCH}")
    return _warn(name, detail, fix)


def check_dirty(label: str, repo: Path) -> Result:
    name = f"{label} files"
    out = _git_complete(repo, "status", "--porcelain", "--untracked-files=normal")
    count = len(out.splitlines())
    if not count:
        return _ok(name, "no uncommitted changes")
    return _warn(name, f"{count} uncommitted path(s)", _cmd(repo, "status"))


def check_unfinished(label: str, repo: Path) -> Result:
    name = f"{label} rebase/merge"
    git_dir = Path(_git(repo, "rev-parse", "--absolute-git-dir").strip())
    state = sync_repos._blocking_state(git_dir)
    for marker, other in (("REVERT_HEAD", "revert"), ("BISECT_LOG", "bisect")):
        if state is None and (git_dir / marker).exists():
            state = other
    if state is None:
        return _ok(name, "none in progress")
    return _warn(name, f"unfinished {state}", _cmd(repo, "status"))


def check_stashes(label: str, repo: Path) -> Result:
    name = f"{label} stashes"
    lines = _git(repo, "stash", "list", "--format=%cs%x09%gs").splitlines()
    if not lines:
        return _ok(name, "none")
    entries = [line.partition("\t") for line in lines]
    detail = f"{len(entries)}, oldest {min(date for date, _, _ in entries)}"
    auto = [f"stash@{{{i}}}" for i, e in enumerate(entries) if "autostash" in e[2]]
    if auto:
        detail += f", autostash: {', '.join(auto)}"
    return _warn(name, detail, _cmd(repo, "stash list"))


def check_hook(label: str, repo: Path) -> Result:
    name = f"{label} pre-push hook"
    hook = repo / _git(repo, "rev-parse", "--git-path", "hooks/pre-push").strip()
    # The installer only writes here; elsewhere means hooksPath or a worktree.
    default = hook.parent.resolve() == (repo / ".git" / "hooks").resolve()
    where = "" if default else " (hooks folder is not this repo's .git/hooks)"
    if hook.is_file():
        guarded = HOOK_GUARD in hook.read_text(encoding="utf-8", errors="replace")
        if guarded and os.access(hook, os.X_OK):
            return _ok(name, f"installed{where}")
        detail = "not executable" if guarded else "another hook is there"
        return _warn(name, detail + where, f"cat {shlex.quote(str(hook))}")
    fix = "uv run scripts/install_hooks.py"
    if not default:
        fix = _cmd(repo, "rev-parse --git-path hooks/pre-push")
    return _warn(name, f"missing{where}", fix)


def check_conflicts(label: str, repo: Path) -> Result:
    name = f"{label} conflict markers"
    _assert_readable(repo)
    rest = ["--untracked", "-E", CONFLICT_PATTERN, "--", "*.md"]
    found = _git_complete(repo, "grep", "-z", "-l", *rest, codes=(0, 1))
    count = len([f for f in found.split("\0") if f])
    if not count:
        return _ok(name, "none")
    look = _cmd(repo, f"grep -n {shlex.join(rest)}")
    return _warn(name, f"{count} file(s) with markers", look)


def check_repo(label: str, repo: Path, conflicts: bool = False) -> list[Result]:
    """All git checks for one repo, or one warning if it is not a repo."""
    fix = f"ls {shlex.quote(str(repo))}"
    try:
        top = _git(repo, "rev-parse", "--show-toplevel").strip()
        if Path(top).resolve() != repo.resolve():
            raise ValueError("not the top of a repo")
    except Exception as exc:  # noqa: BLE001
        return [_warn(f"{label} git", f"not checked ({type(exc).__name__})", fix)]
    checks = [
        ("branch", check_branch),
        ("remote", check_remote),
        ("files", check_dirty),
        ("rebase/merge", check_unfinished),
        ("stashes", check_stashes),
        ("pre-push hook", check_hook),
    ]
    if conflicts:
        checks.append(("conflict markers", check_conflicts))
    return [
        _guarded(f"{label} {title}", _cmd(repo, "status"), lambda f=f: f(label, repo))
        for title, f in checks
    ]


def check_reports(runs: Path) -> Result:
    name = "run reports"
    if not runs.is_dir():
        return _warn(
            name,
            "not checked (no runs folder)",
            f"mkdir -p {shlex.quote(str(runs))}",
        )
    count = sum(
        1 for p in runs.iterdir() if p.is_file() and REPORT_NAME.fullmatch(p.name)
    )
    if count < REPORT_LIMIT:
        return _ok(name, f"{count} waiting")
    return _warn(name, f"{count} waiting", "/vicaya-improve")


def check_pdfs(vault: Path) -> Result:
    name = "note PDFs"
    notes_root = vault / "Vicaya"
    if not notes_root.is_dir():
        return _warn(name, "not checked (no Vicaya folder in the vault)", "/vicaya-pdf")
    _assert_readable(notes_root)
    result = sync_note_pdfs.audit(notes_root)
    if result.clean:
        return _ok(name, "every note has one PDF")
    detail = f"{len(result.missing)} missing, {len(result.orphans)} orphan(s)"
    return _warn(name, detail, "/vicaya-pdf")


def check_indexes(vault: Path) -> Result:
    name = "vault indexes"
    _assert_readable(vault / "Vicaya")
    findings = check_vault_indexes.check(vault, None)
    if not findings:
        return _ok(name, "complete")
    fix = "uv run scripts/check_vault_indexes.py"
    return _warn(name, f"{len(findings)} finding(s)", fix)


def check_skill_links(home: Path, skill_root: Path) -> Result:
    """Broken links that `just sync` replaces or prunes."""
    name = "skill links"
    folders = [home / d for d in SKILL_DIRS if (home / d).is_dir()]
    if not folders:
        return _warn(name, "not checked (no skill folder found)", "just sync")
    skills = {p.parent.name for p in skill_root.glob("*/SKILL.md")}
    broken = 0
    for folder in folders:
        for link in folder.iterdir():
            if not link.is_symlink() or link.exists():
                continue
            target = folder / os.readlink(link)
            removed = (
                target.name == link.name
                and target.parent.resolve() == skill_root.resolve()
            )
            broken += link.name in skills or removed
    if broken:
        return _warn(name, f"{broken} broken", "just sync")
    return _ok(name, "none broken")


def check_old_files(label: str, folder: Path) -> Result:
    """Report size and age. There is no cleanup script, so age never warns."""
    name = f"{label} files"
    if not folder.is_dir():
        return _warn(
            name,
            "not checked (folder missing)",
            f"mkdir -p {shlex.quote(str(folder))}",
        )
    cutoff = time.time() - OLD_DAYS * 86400
    count = size = old = 0
    for root, files in _walk(folder):
        for path in (root / f for f in files if f != ".gitkeep"):
            if path.is_symlink():
                continue
            info = path.stat()
            count += 1
            size += info.st_size
            old += info.st_mtime < cutoff
    detail = (
        f"{count} file(s), {size / 1_000_000:.1f} MB, {old} older than {OLD_DAYS} days"
    )
    return _ok(name, detail)


def collect(project: Path, vault: Path | None, home: Path) -> list[Result]:
    results = check_repo("project", project)
    env_fix = "grep -n VICAYA_VAULT_PATH .env.example"
    if vault is None:
        for name in ("vault git", "note PDFs", "vault indexes"):
            results.append(
                _warn(
                    name,
                    "not checked (VICAYA_VAULT_PATH not set; set it in .env)",
                    env_fix,
                )
            )
    else:
        results += check_repo("vault", vault / "Vicaya", conflicts=True)

    files: list[tuple[str, str, Callable[[], Result]]] = [
        ("run reports", "/vicaya-improve", lambda: check_reports(project / "runs")),
    ]
    if vault is not None:
        files += [
            ("note PDFs", "/vicaya-pdf", lambda: check_pdfs(vault)),
            (
                "vault indexes",
                "uv run scripts/check_vault_indexes.py",
                lambda: check_indexes(vault),
            ),
        ]
    files += [
        (
            "skill links",
            "just sync",
            lambda: check_skill_links(home, project / "skill"),
        ),
        (
            "data/scratch files",
            "ls data/scratch",
            lambda: check_old_files("data/scratch", project / "data" / "scratch"),
        ),
        ("temp files", "ls temp", lambda: check_old_files("temp", project / "temp")),
    ]
    results += [_guarded(name, fix, check) for name, fix, check in files]
    return results


def main() -> int:
    sync_repos.load_dotenv(PROJECT_ROOT / ".env")
    raw = os.environ.get("VICAYA_VAULT_PATH", "").strip()
    vault = Path(os.path.expanduser(raw)) if raw else None
    results = collect(PROJECT_ROOT, vault, Path.home())
    for result in results:
        print(result.line())
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
