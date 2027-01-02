"""The guides of docs/guides/ run as written: one test for each file, with no list to keep (S-0348).

The sh blocks of a guide run in order in ONE shell, in an empty directory, on a real git repository
the page makes. Each command exits with the status its page says -- 0, or N when its last line is
`(exit N)`, a refusal -- and prints the lines written under it, its error output among them
(U-0131). A guide is run by one test, not by a fixture, so that a run of the suite with several
workers runs it once.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.page_commands import (
    HANG_GUARD,
    Command,
    blocks,
    commands,
    script,
    shown,
    split,
)
from tests.functional.test_quickstart import environment

pytestmark = pytest.mark.functional

GUIDES = sorted((Path(__file__).parents[2] / "docs" / "guides").glob("*.md"))
FENCE = "```"
ABOVE = ["The problem", "When to use it", "When not to use it"]
REFUSAL = re.compile(r"\(exit (\d{1,3})\)")


def titles(page: str) -> list[str]:
    """The titles of the level two headings of the page that stand outside a fence."""
    found: list[str] = []
    fenced = False
    for line in page.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            found.append(line[3:].strip())
    return found


def expected(command: Command) -> tuple[int, tuple[str, ...]]:
    """The status the page says the command exits with, and the lines it prints before that line.

    A last line `(exit N)`, N from 1 to 255, is a refusal: its status is N, and it is no output.
    """
    found = REFUSAL.fullmatch(command.printed[-1]) if command.printed else None
    if found is not None and 1 <= int(found.group(1)) <= 255:
        return int(found.group(1)), command.printed[:-1]
    return 0, command.printed


def failures(ran: list[tuple[Command, Outcome]]) -> list[str]:
    """One message for each command that exited with another status or printed less than said."""
    found: list[str] = []
    for command, outcome in ran:
        status, printed = expected(command)
        if outcome.status != status or not shown(printed, outcome.out.splitlines()):
            found.append(
                f"command: {command.line}\n  exit: {outcome.status}\n"
                f"  the page says exit: {status}\n"
                f"  printed: {outcome.out.splitlines()}\n  the page says: {list(printed)}"
            )
    return found


def run(page: str, base: Path, environ: dict[str, str]) -> list[tuple[Command, Outcome]]:
    """Each sh command of the page with its outcome, run in order in one shell in a folder.

    The error output is joined to the standard output, so its lines sit among the others in order.
    """
    held = [c for b in blocks(page) if b.fence == "sh" for c in commands(b.lines)]
    done = subprocess.run(
        ["sh", "-c", script(held)],
        cwd=base,
        env=environ,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=HANG_GUARD,
    )
    outcomes = [Outcome(status, out, "") for status, out in split(done.stdout)]
    return list(zip(held, outcomes, strict=False))


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_each_command_of_a_guide_exits_as_its_page_says_and_prints_the_lines_under_it(
    guide: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    if shutil.which("fgraph", path=str(Path(sys.executable).parent)) is None:
        pytest.exit("no fgraph console script beside sys.executable: run uv sync", returncode=2)
    page = guide.read_text(encoding="utf-8")
    base = tmp_path_factory.mktemp("guide")
    ran = run(page, base, environment(tmp_path_factory.mktemp("environment")))
    held = [c for b in blocks(page) if b.fence == "sh" for c in commands(b.lines)]
    problems = failures(ran)
    if len(ran) != len(held):
        problems.append(f"the shell ran {len(ran)} of {len(held)} commands")
    assert problems == [], f"{guide.name}:\n" + "\n".join(problems)


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_a_guide_says_its_problem_and_its_use_before_its_first_command(guide: Path) -> None:
    above = titles(guide.read_text(encoding="utf-8").split(f"{FENCE}sh", 1)[0])
    assert [t for t in ABOVE if t in above] == ABOVE


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_a_guide_is_plain_ascii(guide: Path) -> None:
    assert guide.read_text(encoding="utf-8").isascii()
