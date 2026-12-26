"""Tests for the `just sync` recipe: every skill is linked, and only its own dead links go."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    shutil.which("just") is None, reason="just not installed"
)


def _script(tmp_path: Path) -> Path:
    """The recipe body, as just hands it to bash."""
    out = subprocess.run(
        ["just", "--dry-run", "sync"],
        cwd=REPO,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    path = tmp_path / "sync.sh"
    path.write_text(out.stdout)
    return path


def _sync(script: Path, cwd: Path, home: Path) -> None:
    """Run the real recipe body against a throwaway home folder."""
    subprocess.run(
        ["bash", str(script)],
        cwd=cwd,
        env={**os.environ, "HOME": str(home)},
        check=True,
        capture_output=True,
        text=True,
    )


def _installed_home(home: Path) -> list[Path]:
    """A home with Claude Code, the shared folder, OpenCode and Pi installed."""
    dirs = [
        home / ".claude" / "skills",
        home / ".agents" / "skills",
        home / ".pi" / "agent" / "skills",
        home / ".config" / "opencode" / "commands",
        home / ".pi" / "agent" / "agents",
    ]
    for d in dirs:
        d.mkdir(parents=True)
    return dirs


def test_links_every_skill_into_each_installed_agent(tmp_path: Path) -> None:
    script = _script(tmp_path)
    home = tmp_path / "home"
    dirs = _installed_home(home)
    skills = sorted(p.parent.name for p in (REPO / "skill").glob("*/SKILL.md"))

    _sync(script, REPO, home)

    for d in dirs[:3]:
        assert sorted(p.name for p in d.iterdir()) == skills


def test_removes_only_its_own_dead_links(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "skill" / "good-skill").mkdir(parents=True)
    (root / "skill" / "good-skill" / "SKILL.md").write_text("name: good-skill\n")
    (root / "skill" / "not-a-skill").mkdir()
    (root / "config" / "opencode" / "commands").mkdir(parents=True)
    (root / "config" / "opencode" / "commands" / "good-skill.md").write_text("stub\n")
    (root / "config" / "pi" / "agents").mkdir(parents=True)
    (root / "config" / "pi" / "agents" / "bot.md").write_text("agent\n")
    script = _script(tmp_path)
    home = tmp_path / "home"
    _installed_home(home)
    skills = home / ".agents" / "skills"
    stubs = home / ".config" / "opencode" / "commands"
    agents = home / ".pi" / "agent" / "agents"
    elsewhere = tmp_path / "elsewhere"
    seeded = [
        (skills, root / "skill", "old", "not-a-skill"),
        (stubs, root / "config" / "opencode" / "commands", "old.md", None),
        (agents, root / "config" / "pi" / "agents", "old.md", None),
    ]

    for d, source, stale, no_skill_md in seeded:
        # A renamed skill, stub or agent still points into the folder the recipe
        # links from, but its target is gone.
        (d / stale).symlink_to(source / stale)
        # A dead link from another tool, a real folder and a plain file.
        (d / "foreign").symlink_to(elsewhere / "gone")
        (d / "real").mkdir()
        (d / "file").write_text("keep")
        if no_skill_md:
            # The folder is still there, but it is no longer a skill.
            (d / no_skill_md).symlink_to(source / no_skill_md)

        _sync(script, root, home)
        _sync(script, root, home)

        assert not os.path.lexists(d / stale)
        assert (d / "real").is_dir()
        assert (d / "file").read_text() == "keep"
        assert os.readlink(d / "foreign") == str(elsewhere / "gone")
        if no_skill_md:
            assert not os.path.lexists(d / no_skill_md)

    assert (skills / "good-skill").is_dir()
    assert (home / ".claude" / "skills" / "good-skill").is_dir()
    assert (home / ".pi" / "agent" / "skills" / "good-skill").is_dir()
    assert (stubs / "good-skill.md").is_file()
    assert (agents / "bot.md").is_file()


def test_prunes_a_dead_link_made_through_another_path_to_the_repo(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    for folder in ("skill", "config/opencode/commands", "config/pi/agents"):
        (repo / folder).mkdir(parents=True)
    (repo / "config" / "pi" / "agents" / "bot.md").write_text("agent\n")
    home = tmp_path / "home"
    skills = _installed_home(home)[0]
    (tmp_path / "alias").symlink_to(repo)
    (skills / "gone").symlink_to(tmp_path / "alias" / "skill" / "gone")

    _sync(_script(tmp_path), repo, home)

    assert not os.path.lexists(skills / "gone")


def _empty_repo(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A repo with no skills, a home, and the Claude skills folder in it."""
    repo = tmp_path / "repo"
    for folder in ("skill", "config/opencode/commands", "config/pi/agents"):
        (repo / folder).mkdir(parents=True)
    (repo / "config" / "pi" / "agents" / "bot.md").write_text("agent\n")
    home = tmp_path / "home"
    return repo, home, _installed_home(home)[0]


def test_keeps_a_working_relative_link(tmp_path: Path) -> None:
    repo, home, skills = _empty_repo(tmp_path)
    (skills / "skill" / "mine").mkdir(parents=True)
    (skills / "skill" / "mine" / "SKILL.md").write_text("x\n")
    (skills / "mine").symlink_to("skill/mine")

    _sync(_script(tmp_path), repo, home)

    assert os.readlink(skills / "mine") == "skill/mine"


def test_keeps_a_dead_link_into_another_repo(tmp_path: Path) -> None:
    repo, home, skills = _empty_repo(tmp_path)
    (tmp_path / "other" / "skill").mkdir(parents=True)
    (skills / "gone").symlink_to(tmp_path / "other" / "skill" / "gone")

    _sync(_script(tmp_path), repo, home)

    assert os.path.islink(skills / "gone")
