"""List old working files in data/scratch and temp; delete them only with --delete.

    uv run scripts/clean_working_files.py            # preview, changes nothing
    uv run scripts/clean_working_files.py --delete

Every .md file in data/scratch is a research dossier and is always kept.
"""

from __future__ import annotations

import argparse
import os
import time
from collections.abc import Iterator
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ("data/scratch", "temp")
DEFAULT_DAYS = 30
MIN_DAYS = 7


def old_files(folder: Path, days: int, keep_md: bool) -> Iterator[tuple[Path, int]]:
    """Every deletable file under `folder` with its size; raises on an unreadable folder."""

    def fail(error: OSError) -> None:
        raise error

    cutoff = time.time() - days * 86400
    for root, dirs, files in os.walk(folder, onerror=fail):
        bare_clone = "HEAD" in files and "objects" in dirs
        if bare_clone or ".git" in dirs or ".git" in files:
            dirs.clear()  # half a git checkout is worse than an old one
            continue
        for name in files:
            path = Path(root, name)
            if name == ".gitkeep" or path.is_symlink():
                continue
            if keep_md and path.suffix.lower() == ".md":
                continue
            info = path.stat()
            # An unpacked or copied file keeps its old mtime; ctime shows when it arrived.
            if max(info.st_mtime, info.st_ctime) < cutoff:
                yield path, info.st_size


def deletable(
    project: Path, label: str, days: int = DEFAULT_DAYS
) -> list[tuple[Path, int]]:
    folder = project / label
    if not folder.is_dir():
        return []
    return sorted(old_files(folder, days, keep_md=label == "data/scratch"))


def remove_empty_parents(path: Path, stop: Path) -> None:
    for parent in path.parents:
        if parent == stop or any(parent.iterdir()):
            return
        parent.rmdir()


def days_type(value: str) -> int:
    days = int(value)
    if days < MIN_DAYS:
        raise argparse.ArgumentTypeError(f"files newer than {MIN_DAYS} days are kept")
    return days


def main(argv: list[str] | None = None, project: Path = PROJECT_ROOT) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--delete", action="store_true", help="delete the listed files")
    parser.add_argument(
        "--days",
        type=days_type,
        default=DEFAULT_DAYS,
        help=f"age in days, at least {MIN_DAYS} (default {DEFAULT_DAYS})",
    )
    args = parser.parse_args(argv)

    count = size = failed = 0
    for label in FOLDERS:
        for path, file_size in deletable(project, label, args.days):
            shown = path.relative_to(project)
            if args.delete:
                try:
                    path.unlink()
                    remove_empty_parents(path, project / label)
                except OSError as error:
                    print(f"error: {shown}: {error}")
                    failed += 1
                    continue
            print(shown)
            count += 1
            size += file_size
    verb = "Deleted" if args.delete else "Would delete"
    print(f"{verb} {count} file(s), {size / 1_000_000:.1f} MB")
    if count and not args.delete:
        print("Nothing was deleted. Add --delete to delete these files.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
