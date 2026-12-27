"""Publish unsent Vicaya run reports, and nothing else, to origin/main."""

import os
import re
import subprocess
import sys
from pathlib import Path
from rich import print as rprint

project_root = Path(__file__).resolve().parent.parent
REPORT_PATH = re.compile(r"runs/\d{8}-\d{6}\.md")
BACKLOG = ("runs/TODO.md", "runs/DONE.md")
PRIVATE_FIELD = re.compile(r"^question_original:", re.MULTILINE)


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def run_git(args: list[str], repo_path: Path) -> subprocess.CompletedProcess:
    cmd = ["git", "-C", str(repo_path)] + args
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def current_branch(repo_path: Path) -> str:
    """The checked-out branch name, or "HEAD" when detached."""
    return run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo_path).stdout.strip()


def rebase_in_progress(repo_path: Path) -> bool:
    for name in ("rebase-merge", "rebase-apply"):
        git_path = run_git(["rev-parse", "--git-path", name], repo_path).stdout.strip()
        if (repo_path / git_path).exists():
            return True
    return False


def unsent_reports(repo_path: Path) -> tuple[list[str], list[str]]:
    """New or modified reports in runs/, plus a line for each file left out."""
    status = run_git(
        [
            "status",
            "--porcelain",
            "-z",
            "--untracked-files=all",
            "--no-renames",  # else a new report can hide behind a deleted one
            "--",
            "runs",
        ],
        repo_path,
    )
    reports, skipped = [], []
    for entry in status.stdout.split("\0"):
        code, path = entry[:2], entry[3:]
        if not path or not set(code) <= set("?AM "):
            continue  # deletions belong to a triage, not to a run
        if REPORT_PATH.fullmatch(path):
            if PRIVATE_FIELD.search((repo_path / path).read_text(encoding="utf-8")):
                skipped.append(f"{path} (remove its question_original line first)")
            else:
                reports.append(path)
        elif Path(path).parent == Path("runs") and path not in BACKLOG:
            skipped.append(f"{path} (not named YYYYMMDD-HHMMSS.md)")
    return sorted(reports), sorted(skipped)


def unpushed_commits(repo_path: Path) -> list[str]:
    log = run_git(["log", "--format=%h %s", "origin/main..HEAD"], repo_path)
    return log.stdout.splitlines()


def unpushed_files(repo_path: Path) -> list[str]:
    log = run_git(
        ["log", "--name-only", "--no-renames", "--format=", "origin/main..HEAD"],
        repo_path,
    )
    return [line for line in log.stdout.splitlines() if line]


def main() -> None:
    os.environ["VICAYA_SYNC"] = "1"
    load_dotenv(project_root / ".env")

    user = os.environ.get("VICAYA_USER")
    if not user:
        rprint("[red]Error: VICAYA_USER not found in .env[/red]")
        sys.exit(1)

    try:
        if rebase_in_progress(project_root):
            print(
                "Report saved but not published: this checkout has an unfinished "
                "rebase. Finish or abort it, then run this again."
            )
            sys.exit(1)

        branch = current_branch(project_root)
        if branch != "main":
            where = "a detached HEAD" if branch == "HEAD" else branch
            print(
                f"Report saved but not published: this checkout is on {where}. "
                "Switch to main and run this again."
            )
            sys.exit(1)

        rprint("[cyan]Git pull --rebase...[/cyan]", end=" ")
        run_git(["pull", "--rebase", "--autostash", "origin", "main"], project_root)
        rprint("[green]ok[/green]")

        # The pull exits 0 even when putting local edits back conflicts.
        conflicts = run_git(["diff", "--name-only", "--diff-filter=U"], project_root)
        if conflicts.stdout:
            print(
                "Report saved but not published: local edits conflict with the pull. "
                "Fix the conflict markers in these files, then run this again. "
                "The original edits are also in `git stash list`."
            )
            print(conflicts.stdout)
            sys.exit(1)

        reports, skipped = unsent_reports(project_root)
        for line in skipped:
            print(f"Skipped: {line}")

        if reports:
            rprint(f"[cyan]Git add {len(reports)} run report(s)...[/cyan]", end=" ")
            run_git(["add", "--", *reports], project_root)
            rprint("[green]ok[/green]")

            # Naming the paths keeps anything else that is staged out of the commit.
            rprint("[cyan]Git commit...[/cyan]", end=" ")
            run_git(
                ["commit", "-m", f"chore: update runs {user}", "--", *reports],
                project_root,
            )
            rprint("[green]ok[/green]")

        commits = unpushed_commits(project_root)
        if not commits:
            rprint("[yellow]No unsent run reports; nothing to push.[/yellow]")
            return

        if not reports and any(
            not path.startswith("runs/") for path in unpushed_files(project_root)
        ):
            print("Not pushed: no new report, and these commits touch other files:")
            print("\n".join(f"  {commit}" for commit in commits))
            sys.exit(1)

        print("Commits to push:")
        print("\n".join(f"  {commit}" for commit in commits))
        rprint("[cyan]Git push...[/cyan]", end=" ")
        run_git(["push", "origin", "HEAD:refs/heads/main"], project_root)
        rprint("[green]ok[/green]")
        rprint(f"[green]Successfully pushed {len(commits)} commit(s) to main[/green]")
    except subprocess.CalledProcessError as e:
        rprint("[red]failed[/red]")
        print(f"Git command failed: {' '.join(e.cmd)}")
        if e.stdout:
            print(e.stdout)
        if e.stderr:
            print(e.stderr)
        sys.exit(e.returncode)


if __name__ == "__main__":
    main()
