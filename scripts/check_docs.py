"""Find paths, commands and settings in the docs that the code does not have.

    uv run scripts/check_docs.py

It cannot tell whether a sentence is true, only whether the thing it names exists.
It does not check runs/ paths, folders, or the flags of other scripts.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS = (
    "README.md",
    "AGENTS.md",
    ".env.example",
    "kamma/project.md",
    "kamma/tech.md",
    "kamma/workflow.md",
    "skill/*/*.md",
    "config/**/*.md",
    "data/youtube_channels.md",
)
CLI = "tools/research_sources.py"
# Set for one command at a time, so they do not belong in .env.example.
PER_CALL_ENV = {"VICAYA_PHASE", "VICAYA_SCRATCH", "VICAYA_SYNC"}
# Made at run time, or a file of the dpd-db repo.
NOT_IN_REPO = {"data/research-queue.md", "tools/pali_text_files.py"}

ENV_NAME = re.compile(r"\bVICAYA_[A-Z0-9_]*[A-Z0-9]\b(?!_?\*)")
REPO_PATH = re.compile(
    r"(?<![\w/.~>}$*-])(?:scripts|tools|skill|config|kamma|tests|data|\.github)"
    r"/[\w./-]+\.(?:py|md|csv|json|ya?ml|html)\b(?![<*{])"
)
RECIPE = re.compile(r"^(\w[\w-]*)[^:=\n]*:(?!=)", re.MULTILINE)
CODE = re.compile(r"^ *```.*?^ *```|`[^`\n]+`", re.MULTILINE | re.DOTALL)
JUST = re.compile(r"(?:^|[`;&|])\s*just +([a-z][\w-]*)", re.MULTILINE)
COMMAND = re.compile(
    r"(?:research_sources\.py +|^`)([a-z][a-z0-9-]*)(?![\w.*<-])"
    r"((?:\"[^\"\n]*\"|'[^'\n]*'|[^`|;&)\n])*)",
    re.MULTILINE,
)
FLAG = re.compile(r"(?<!\S)--[a-z][a-z-]*")


def cli_flags(source: str) -> dict[str, set[str]]:
    """Every subcommand of the helper CLI with its flags, read without running it."""
    parsers: dict[str, str] = {}
    flags: dict[str, set[str]] = {}
    shared = {"--help"}
    nodes = sorted(
        (
            n
            for n in ast.walk(ast.parse(source))
            if isinstance(n, ast.Assign | ast.Call)
        ),
        key=lambda n: (n.lineno, isinstance(n, ast.Call)),
    )
    for node in nodes:
        call = node.value if isinstance(node, ast.Assign) else node
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        owner = call.func.value
        owner_name = owner.id if isinstance(owner, ast.Name) else ""
        texts = [
            a.value
            for a in call.args
            if isinstance(a, ast.Constant) and isinstance(a.value, str)
        ]
        if call.func.attr == "add_parser" and texts:
            flags.setdefault(texts[0], set())
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                parsers[node.targets[0].id] = texts[0]
        elif call.func.attr == "add_mutually_exclusive_group":
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                parsers[node.targets[0].id] = parsers.get(owner_name, "")
        elif call.func.attr == "add_argument":
            # A parser reached through a loop variable has no name here, so its
            # flags count for every subcommand.
            target = flags.get(parsers.get(owner_name, ""), shared)
            target.update(t for t in texts if t.startswith("--"))
    return {name: own | shared for name, own in flags.items()}


def check(root: Path) -> Iterator[str]:
    code = "\n".join(
        path.read_text(encoding="utf-8")
        for folder in ("tools", "scripts")
        for path in sorted((root / folder).glob("*.py"))
        if path.name != Path(__file__).name
    )
    code_env = set(ENV_NAME.findall(code))
    commands = cli_flags((root / CLI).read_text(encoding="utf-8"))
    recipes = set(RECIPE.findall((root / "justfile").read_text(encoding="utf-8")))

    for doc in sorted({p for pattern in DOCS for p in root.glob(pattern)}):
        text = doc.read_text(encoding="utf-8")
        # Join continued lines without moving any offset.
        text_joined = text.replace("\\\n", "  ")
        found: list[tuple[int, str]] = []
        for match in ENV_NAME.finditer(text):
            if match[0] not in code_env:
                found.append((match.start(), f"no code reads {match[0]}"))
        for match in REPO_PATH.finditer(text):
            if match[0] not in NOT_IN_REPO and not (root / match[0]).exists():
                found.append((match.start(), f"no such file: {match[0]}"))
        for span in CODE.finditer(text_joined):
            for match in JUST.finditer(span[0]):
                if match[1] not in recipes:
                    at = span.start() + match.start(1)
                    found.append((at, f"no such recipe: just {match[1]}"))
            for match in COMMAND.finditer(span[0]):
                name, rest = match[1], match[2]
                at = span.start() + match.start(1)
                if name in commands:
                    for flag in FLAG.findall(rest):
                        if flag not in commands[name]:
                            found.append((at, f"{name} has no flag {flag}"))
                elif match[0].startswith("research_sources.py"):
                    found.append((at, f"no such subcommand: {name}"))
        for offset, problem in sorted(found):
            line = text.count("\n", 0, offset) + 1
            yield f"{doc.relative_to(root)}:{line}: {problem}"

    example = set(ENV_NAME.findall((root / ".env.example").read_text(encoding="utf-8")))
    for name in sorted(code_env - example - PER_CALL_ENV):
        yield f".env.example: does not list {name}, which the code reads"


def main(root: Path = PROJECT_ROOT) -> int:
    problems = list(check(root))
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s) in the docs")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
