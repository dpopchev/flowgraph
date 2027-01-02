"""The criterion of S-0328: the usage of README.md, run in order in an empty directory.

The sh blocks of its section Usage run in ONE shell, so a cd holds, on a real git repository made in
a temporary directory. A block fenced bash needs Claude Code or Azure DevOps and is not run: the
sentence above it says so.
"""

import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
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

README = Path(__file__).parents[2] / "README.md"
SECTIONS = ["Installation", "Features", "Usage", "Documentation", "Contributing", "License"]
NEEDS = ("Claude Code", "Azure DevOps")
PILLARS = [
    "Plan and deliver",
    "Knowledge and decisions",
    "Vocabulary and business model",
    "In sync with the code",
    "Working with AI agents",
    "Teams and releases",
]
PILLAR = re.compile(r"^- \[([^\]]+)\]\(([^)\s]+)\): (\S.*)$")
FENCE = "```"
REPOSITORY = tomllib.loads((README.parent / "pyproject.toml").read_text())["project"]["urls"][
    "Repository"
]
# What fgraph tracker plan and fgraph tracker push refuse to run without, read from the refusals of
# a record of one Story and one Upkeep (docs/reference.md, tracker.*): the tracker, the type of each
# kind, the state of each bucket, the organization and project, the area and iteration, the token.
TRACKER_KEYS = [
    "tracker.name",
    "tracker.organization",
    "tracker.project",
    "tracker.type-feature",
    "tracker.type-story",
    "tracker.type-bug",
    "tracker.type-spike",
    "tracker.type-upkeep",
    "tracker.type-risk",
    "tracker.state-backlog",
    "tracker.state-in-progress",
    "tracker.state-completed",
    "tracker.state-removed",
    "tracker.area",
    "tracker.iteration",
    "tracker.token-file",
]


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


def subsections(text: str) -> list[str]:
    """The titles of the level three headings of the text outside a fence."""
    found: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and line.startswith("### "):
            found.append(line[4:].strip())
    return found


def lead(text: str) -> str:
    """The text before the first level three heading."""
    return text.split("\n### ", 1)[0]


def azure_keys(text: str) -> list[str]:
    """The keys the bash block of the Azure DevOps example sets with fgraph config set."""
    keys: list[str] = []
    for block in blocks(text):
        for line in block.lines:
            words = line.split()
            if block.fence == "bash" and words[:3] == ["fgraph", "config", "set"]:
                keys.append(words[3])
    return keys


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
        timeout=HANG_GUARD,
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
    assert len([t for t in subsections(ran.usage) if not t.startswith("With ")]) == 6


def test_claude_code_is_a_section_of_the_usage(ran: Ran) -> None:
    assert "With Claude Code" in subsections(ran.usage)


def test_azure_devops_is_a_section_of_the_usage(ran: Ran) -> None:
    assert "With Azure DevOps" in subsections(ran.usage)


def test_installation_starts_with_the_clone_of_the_repository(ran: Ran) -> None:
    clone = f"git clone {REPOSITORY}"
    assert clone in section(ran.text, "Installation")


@pytest.mark.parametrize("kind", ["Feature", "Story", "Upkeep", "Bug", "Spike", "Risk"])
def test_the_usage_names_each_kind_of_item(ran: Ran, kind: str) -> None:
    assert kind in lead(ran.usage)


@pytest.mark.parametrize("key", TRACKER_KEYS)
def test_the_azure_example_sets_each_key_the_tracker_needs(ran: Ran, key: str) -> None:
    assert key in azure_keys(ran.usage)


def test_the_sections_are_in_order(ran: Ran) -> None:
    assert headings(ran.text) == SECTIONS


def test_the_title_and_its_first_sentence_are_kept(ran: Ran) -> None:
    assert ran.text.startswith("# flowgraph\n\nflowgraph keeps the record of a project's work.")


def test_each_example_not_run_says_what_it_needs(ran: Ran) -> None:
    above = sentences_above(ran.usage, "bash")
    assert [x for x in above if not any(n in x for n in NEEDS)] == []


def test_the_usage_holds_two_examples_not_run(ran: Ran) -> None:
    assert len(sentences_above(ran.usage, "bash")) == 2


def test_the_readme_is_plain_ascii(ran: Ran) -> None:
    assert ran.text.isascii()


def pillars(text: str) -> list[tuple[str, str]]:
    """The label and the line of each pillar of the section Features, one line each."""
    lines = [line for line in section(text, "Features").splitlines() if line.startswith("- ")]
    found = [PILLAR.match(line) for line in lines]
    return [(m.group(1), m.group(0)) for m in found if m is not None]


def test_the_features_stand_before_the_usage(ran: Ran) -> None:
    assert headings(ran.text).index("Features") + 1 == headings(ran.text).index("Usage")


def test_the_features_name_the_six_pillars_in_order(ran: Ran) -> None:
    assert [label for label, _ in pillars(ran.text)] == PILLARS


def test_each_pillar_is_one_bullet_of_one_line_with_a_link(ran: Ran) -> None:
    bullets = [line for line in section(ran.text, "Features").splitlines() if line.startswith("- ")]
    assert len(bullets) == len(pillars(ran.text))


def test_the_vocabulary_pillar_links_to_its_guide(ran: Ran) -> None:
    assert "(docs/guides/vocabulary-and-business-model.md)" in dict(pillars(ran.text))[PILLARS[2]]


def test_the_status_line_stays_under_the_introduction(ran: Ran) -> None:
    assert (
        "\nStatus: alpha; commands and file formats may still change.\n\n## Installation"
        in ran.text
    )
