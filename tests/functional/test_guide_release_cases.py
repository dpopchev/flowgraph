"""The guide on what a release refuses, and its exception, agrees with what fgraph release does.

The sentence of docs/guides/teams-and-releases.md says a release refuses the Story, Bug or Upkeep
with no answer of fgraph verify, and that the exception is a Story whose When is the release
command: let through by the release that tags it, then named on a line of its own, without holding
the release. Each case is run through `run` on the fake of the port of git, fake_git.py.
"""

import re
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_verified import fgraph, land, tags

pytestmark = pytest.mark.functional

GUIDE = Path(__file__).parents[2] / "docs" / "guides" / "teams-and-releases.md"
SENTENCE = re.compile(r"A release counts the work that has an answer.*?`fgraph verify`\.")
RELEASE_WHEN = "fgraph release --version v0.1.0 runs"
LINE = (
    "S-0001 Tag the release was let through by an earlier release with no answer: "
    "keep the answer with fgraph verify S-0001 --yes TEXT or --no TEXT\n"
)


def guide() -> str:
    """The sentence of the guide on what a release refuses, its line breaks as spaces."""
    text = " ".join(GUIDE.read_text(encoding="utf-8").split())
    match = SENTENCE.search(text)
    return match.group(0) if match else ""


def story(when: str) -> list[str]:
    """The argv that adds a Story of that When, its Then one state."""
    return [
        "add",
        "story",
        "Tag the release",
        "--given",
        "a record",
        "--when",
        when,
        "--then",
        "it",
    ]


@pytest.fixture
def untagged(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on, no tag, nothing completed."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


@pytest.fixture
def refused(untagged: FakeGit) -> Outcome:
    """A Story with a When that is no release, landed with no answer, then released with --yes."""
    land(untagged, story("fgraph order runs"))
    return fgraph(["release", "--yes"], untagged.checkout, untagged)


@pytest.fixture
def let_through(untagged: FakeGit) -> Outcome:
    """A Story whose When is the release let through by --version v0.1.0, then a Story verified."""
    land(untagged, story(RELEASE_WHEN))
    fgraph(["release", "--version", "v0.1.0"], untagged.checkout, untagged)
    land(untagged, story("fgraph order runs"))
    fgraph(["verify", "S-0002", "--yes", "it holds"], untagged.checkout, untagged)
    return fgraph(["release"], untagged.checkout, untagged)


def test_the_guide_refuses_a_story_with_no_answer_as_the_program_does(refused: Outcome) -> None:
    assert (
        refused.status,
        "not verified" in refused.err,
        "refuses the work that has none" in guide(),
    ) == (2, True, True)


def test_the_guide_names_the_let_through_story_as_the_plan_prints_it(let_through: Outcome) -> None:
    assert (let_through.status, LINE in let_through.out, "on a line of its own" in guide()) == (
        0,
        True,
        True,
    )


def test_the_let_through_story_does_not_hold_the_run_that_tags(
    untagged: FakeGit, let_through: Outcome
) -> None:
    run = fgraph(["release", "--yes"], untagged.checkout, untagged)
    assert (run.status, tags(untagged), "without holding the release" in guide()) == (
        0,
        ["v0.1.0", "v0.2.0"],
        True,
    )
