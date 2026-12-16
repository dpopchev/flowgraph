"""The criterion of S-0328: the usage of README.md, run in order in an empty directory.

The sh blocks of its section Usage run in ONE shell, so a cd holds, on a real git repository made in
a temporary directory. A block fenced bash needs Claude Code or Azure DevOps and is not run: the
sentence above it says so.
"""

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.page_commands import Command, blocks, commands, script, shown, split
from tests.functional.test_quickstart import environment

pytestmark = pytest.mark.functional

README = Path(__file__).parents[2] / "README.md"
SECTIONS = ["Installation", "Usage", "Documentation", "Contributing", "License"]
NEEDS = ("Claude Code", "Azure DevOps")
FENCE = "```"


@dataclass(frozen=True)
class Ran:
    """The README, its section Usage and what each command of it did in an empty directory."""

    text: str
    usage: str
    ran: list[tuple[Command, Outcome]]


def headings(text: str) -> list[str]:
    """The titles of the sections of the text, the level two headings outside a fence."""
    found: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            found.append(line[3:].strip())
    return found


def section(text: str, title: str) -> str:
    """The lines of the section of that title, up to the next level two heading."""
    held: list[str] = []
    inside = False
    fenced = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            inside = line[3:].strip() == title
        elif inside:
            held.append(line)
    return "\n".join(held)


def sentences_above(text: str, fence: str) -> list[str]:
    """For each block of that fence word, the paragraph of text above it, as one line."""
    found: list[str] = []
    held: list[str] = []
    inside = False
    ended = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            if not inside and line[len(FENCE) :].strip() == fence:
                found.append(" ".join(held))
            inside = not inside
            ended = True
        elif not inside and line.strip():
            held = [] if ended else held
            ended = False
            held.append(line)
        elif not inside:
            ended = True
    return found


@pytest.fixture(scope="module")
def ran(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    path = tmp_path_factory.mktemp("readme")
    environ = environment(tmp_path_factory.mktemp("environment"))
    if shutil.which("fgraph", path=str(Path(sys.executable).parent)) is None:
        pytest.exit("no fgraph console script beside sys.executable: run uv sync", returncode=2)
    text = README.read_text()
    usage = section(text, "Usage")
    found = [c for b in blocks(usage) if b.fence == "sh" for c in commands(b.lines)]
    done = subprocess.run(
        ["sh", "-c", script(found)],
        cwd=path,
        env=environ,
        capture_output=True,
        text=True,
        timeout=120,
    )
    outcomes = [Outcome(status, out, "") for status, out in split(done.stdout)]
    return Ran(text, usage, list(zip(found, outcomes, strict=False)))


def test_the_usage_holds_commands(ran: Ran) -> None:
    assert len(ran.ran) >= 20


def test_the_commands_each_exit_0(ran: Ran) -> None:
    assert [o.status for _, o in ran.ran if o.status != 0] == []


def test_every_command_prints_the_lines_written_under_it(ran: Ran) -> None:
    assert [c.line for c, o in ran.ran if not shown(c.printed, o.out.splitlines())] == []


def test_the_usage_shows_six_features(ran: Ran) -> None:
    assert len([x for x in ran.usage.splitlines() if x.startswith("### ")]) == 6


def test_the_sections_are_in_order(ran: Ran) -> None:
    assert headings(ran.text) == SECTIONS


def test_the_title_and_its_first_sentence_are_kept(ran: Ran) -> None:
    assert ran.text.startswith("# flowgraph\n\nflowgraph keeps the record of a project's work.")


def test_each_example_not_run_says_what_it_needs(ran: Ran) -> None:
    above = sentences_above(ran.usage, "bash")
    assert [x for x in above if not any(n in x for n in NEEDS)] == [] and len(above) == 2


def test_the_readme_is_plain_ascii(ran: Ran) -> None:
    assert ran.text.isascii()
