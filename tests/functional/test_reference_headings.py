"""The criterion of S-0349: each command of fgraph has a heading of its own in docs/reference.md.

The commands are read from the parser, not from a list: every command `fgraph --help` lists, and
the parts of add, config, tracker and record, each stands under the heading `fgraph NAME`, and the
list Find a command at the top of the page links to it.
"""

import re
from collections import Counter
from pathlib import Path

import pytest

from flowgraph.parser import build_command_line
from tests.functional.page_links import headings, links, slug
from tests.functional.test_readme import section

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
LIST = "Find a command"
WITH_PARTS = ("add", "config", "tracker", "record")
LAND_PARTS = ("merge", "gate", "push", "pull-request", "tag")
BULLET = re.compile(r"^ *- \[(fgraph [^\]]+)\]\(#[^)]*\)(.*)$")
PARTS = re.compile(r" \((\[[^\]]+\]\(#[^)]*\)(, )?)+\)")
WORDS_AFTER_NAME = re.compile(r"^ -- \S+( \S+){2,}")


def command_headings() -> list[str]:
    """The heading of each command the parser holds, and of each part of those with parts."""
    paths = build_command_line().commands
    found = [path for path in paths if len(path) == 1]
    found += [path for path in paths if len(path) == 2 and path[0] in WITH_PARTS]
    return ["fgraph " + " ".join(path) for path in sorted(found)]


def reference() -> str:
    """The text of docs/reference.md."""
    return REFERENCE.read_text(encoding="utf-8")


def test_the_parser_holds_commands_to_look_for() -> None:
    assert len(command_headings()) >= 20


@pytest.mark.parametrize("heading", command_headings())
def test_a_command_has_one_heading_with_its_name(heading: str) -> None:
    assert headings(reference()).count(heading) == 1


@pytest.mark.parametrize("heading", command_headings())
def test_the_list_at_the_top_links_to_a_command(heading: str) -> None:
    assert f"#{slug(heading)}" in links(section(reference(), LIST))


def test_no_two_headings_of_the_reference_share_an_anchor() -> None:
    counted = Counter(slug(heading) for heading in headings(reference()))
    assert [anchor for anchor, count in counted.items() if count > 1] == []


def list_lines() -> dict[str, str]:
    """What follows its link on the line of each command of the list Find a command, parts cut."""
    found: dict[str, str] = {}
    for line in section(reference(), LIST).splitlines():
        match = BULLET.match(line)
        if match is not None:
            found[match.group(1)] = PARTS.sub("", match.group(2))
    return found


@pytest.mark.parametrize("heading", [h for h in command_headings() if len(h.split()) == 2])
def test_the_list_says_in_words_what_a_command_is_for(heading: str) -> None:
    assert WORDS_AFTER_NAME.match(list_lines()[heading]) is not None


def opening_sentence(heading: str) -> str:
    """The first sentence under a heading: its paragraph up to the first full stop or colon."""
    lines = reference().splitlines()
    marks = (f"### {heading}", f"#### {heading}")
    start = max(i for i, line in enumerate(lines) if line in marks) + 1
    paragraph: list[str] = []
    for line in lines[start:]:
        if line.strip() == "" and not paragraph:
            continue
        if line.strip() == "" or line.startswith("```"):
            break
        paragraph.append(line.strip())
    return re.split(r"(?<=[.:;]) ", " ".join(paragraph))[0]


WHAT_ITS_COMMAND_TAKES = (
    ("fgraph amend", "--deviation"),
    ("fgraph remove", "a Task"),
    ("fgraph start", "Feature"),
    ("fgraph block", "work item, Task or Feature"),
    ("fgraph unblock", "work item, Task or Feature"),
    ("fgraph add spike", "options compared"),
    ("fgraph relate", "category relation"),
    ("fgraph land", "pull request"),
    ("fgraph land merge", "fast-forward"),
    ("fgraph land pull-request", "approves"),
    ("fgraph land tag", "feature-close"),
)


@pytest.mark.parametrize(("heading", "phrase"), WHAT_ITS_COMMAND_TAKES)
def test_an_opening_sentence_names_what_its_command_takes(heading: str, phrase: str) -> None:
    assert phrase in opening_sentence(heading)


@pytest.mark.parametrize(
    "heading",
    command_headings() + [f"fgraph land {part}" for part in LAND_PARTS],
)
def test_a_section_opens_with_a_sentence_that_names_its_command(heading: str) -> None:
    assert opening_sentence(heading).startswith(f"`{heading}` ")
