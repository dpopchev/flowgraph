"""The example of an asked drift in docs/guides/teams-and-releases.md prints what the page shows.

The block of the page is fenced bash, so a test of the guides does not run it against a tracker;
here its commands run in process on the fake git and the fake tracker of tests/tracker/pushed.py,
and what they print is compared with the lines the page writes under each. No socket is opened.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.page_commands import Command, blocks, commands
from tests.tracker.pushed import AT, CRITERION, MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.command

GUIDE = Path(__file__).parents[2] / "docs" / "guides" / "teams-and-releases.md"
TITLE = "Raise the drinks the menu shows from none to one"
EDITED = "Raise the drinks the menu shows from none to two"
WHEN = "2026-12-11T10:00:00Z"
PULL = "fgraph tracker pull"


def page_commands() -> list[Command]:
    """The commands of the block of the page that holds the pull of the example."""
    for block in blocks(GUIDE.read_text(encoding="utf-8")):
        found = commands(block.lines)
        if block.fence == "bash" and any(c.line.endswith("--keep") for c in found):
            return found
    return []


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def pushed(tmp_path: Path) -> FakeGit:
    """A record with one Story, pushed to the fake tracker as AB#1, the resolution left at ask."""
    repo = FakeGit(tmp_path / "project")
    run(["add", "story", TITLE, *CRITERION], repo, FakeTracker())
    text = MAPPING + token_line(repo.checkout)
    (repo.checkout / ".fgraph" / "config.toml").write_text(text, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: map the tracker")
    run(["tracker", "push"], repo, FakeTracker())
    return repo


@pytest.fixture
def lines(tmp_path: Path) -> list[str]:
    """What each command of the block prints on the fake, each as lines with tabs kept."""
    repo = pushed(tmp_path)
    edited = Seen(
        ExternalName("AB#1"), "Issue", EDITED, "", "To Do", "", "Proj", "a teammate", WHEN
    )
    tracker = FakeTracker(seen=(edited,))
    printed: list[str] = []
    for each in page_commands():
        argv = each.line.split()[1:]
        printed.append(run(argv, repo, tracker).out)
    return printed


def test_the_page_holds_two_commands_the_pull_and_its_answer_with_keep() -> None:
    assert [c.line for c in page_commands()] == [PULL, f"{PULL} S-0001 --keep"]


def test_the_pull_prints_the_block_the_page_shows(lines: list[str]) -> None:
    assert lines[0].splitlines() == list(page_commands()[0].printed)


def test_the_answer_prints_the_line_the_page_shows(lines: list[str]) -> None:
    assert lines[1].splitlines() == list(page_commands()[1].printed)
