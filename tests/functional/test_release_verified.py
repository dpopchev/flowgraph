"""The criterion of a release of verified work: `fgraph release` asks an answer of each work item.

A Story, a Bug or an Upkeep completed since the last v* tag that holds no answer of `fgraph
verify` refuses the release, exit 2 and no tag; a Spike is never asked. Run end to end through
`run` on the fake of the port of git, tests/functional/fake_git.py; no git process is started
(F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_UPKEEP = ["add", "upkeep", "Keep the Stories fgraph lists", *CRITERION]
ADD_BUG = [
    "add",
    "bug",
    "a bug title",
    "--observed",
    "it fails",
    "--expected",
    "it works",
    "--steps",
    "fgraph init",
    "--seen-on",
    "fgraph 0.37.0",
]
ADD_SPIKE = [
    "add",
    "spike",
    "a spike title",
    "--hypothesis",
    "Can one file hold it?",
    "--description",
    "falsified by: x\nbudget: one run",
]
TAG_AT_CLOSE = '[development]\nenabled = true\n[delivery]\ntag = "close"\n'
CLOSING_SPIKE = ("--decision", "a decision", "--answer", "yes")
NOT_VERIFIED = "fgraph: error: {} not verified{}: no release -- run fgraph verify on each first"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def succeeded(outcome: Outcome) -> Outcome:
    """The outcome, once it exited 0; its error output is the failure message otherwise."""
    assert outcome.status == 0, outcome.err
    return outcome


def land(repo: FakeGit, add: Sequence[str], *closing: str) -> None:
    """Add one work item and a Task, start, work and land it, and ask no answer of verify."""
    checkout = repo.checkout
    item = succeeded(fgraph(add, checkout, repo)).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = succeeded(
        fgraph(
            [*add_task, *([] if item.startswith("Q-") else ["--check", "make test"])],
            checkout,
            repo,
        )
    ).out.split()[1]
    started = succeeded(fgraph(["start", item], checkout, repo)).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    succeeded(fgraph(["start", task], worktree, repo))
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    commit = repo.commit_all(worktree, f"feat: do the work of {item}")
    succeeded(fgraph(["complete", task, "--commit", commit], worktree, repo))
    succeeded(fgraph(["land", item, "--message", f"feat: land {item}", *closing], checkout, repo))


def tags(repo: FakeGit) -> list[str]:
    """The v* tags of the repository, by name."""
    return sorted(name for name in repo.tags if name.startswith("v"))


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
def tagged(untagged: FakeGit) -> FakeGit:
    """The repository whose main is tagged v0.1.0, nothing completed."""
    untagged.tag("v0.1.0", "main", "release v0.1.0")
    return untagged


def release(repo: FakeGit) -> Outcome:
    """The outcome of fgraph release in the checkout."""
    return fgraph(["release", "--yes"], repo.checkout, repo)


def last_line(outcome: Outcome) -> str:
    """The last line of the error output of a run, empty when it has none."""
    return outcome.err.splitlines()[-1] if outcome.err else ""


class TestAReleaseWhileAStoryCompletedSinceTheLastTagIsNotVerified:
    @pytest.fixture
    def refused(self, tagged: FakeGit) -> Outcome:
        land(tagged, ADD_STORY)
        return release(tagged)

    def test_the_release_exits_with_two_naming_the_story(self, refused: Outcome) -> None:
        assert (refused.status, last_line(refused)) == (
            2,
            NOT_VERIFIED.format("S-0001", " since v0.1.0"),
        )

    def test_no_tag_is_made(self, refused: Outcome, tagged: FakeGit) -> None:
        assert (refused.status, tags(tagged)) == (2, ["v0.1.0"])

    def test_the_release_run_again_after_the_answer_tags_the_next_minor(
        self, refused: Outcome, tagged: FakeGit
    ) -> None:
        succeeded(fgraph(["verify", "S-0001", "--yes", "it holds"], tagged.checkout, tagged))
        again = release(tagged)
        assert (again.status, tags(tagged)) == (0, ["v0.1.0", "v0.2.0"])


def test_a_bug_completed_since_the_last_tag_is_asked_as_a_story_is(tagged: FakeGit) -> None:
    land(tagged, ADD_BUG)
    refused = release(tagged)
    assert (refused.status, last_line(refused)) == (
        2,
        NOT_VERIFIED.format("B-0001", " since v0.1.0"),
    )


def test_a_story_and_an_upkeep_are_both_named_on_the_one_line(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    land(tagged, ADD_UPKEEP)
    refused = release(tagged)
    assert (refused.status, last_line(refused)) == (
        2,
        NOT_VERIFIED.format("S-0001, U-0001", " since v0.1.0"),
    )


def test_with_no_tag_the_line_reads_without_since(untagged: FakeGit) -> None:
    land(untagged, ADD_STORY)
    refused = release(untagged)
    assert (refused.status, last_line(refused)) == (2, NOT_VERIFIED.format("S-0001", ""))


def test_a_no_is_an_answer_and_the_release_tags(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    succeeded(fgraph(["verify", "S-0001", "--no", "it fails"], tagged.checkout, tagged))
    released = release(tagged)
    assert (released.status, tags(tagged)) == (0, ["v0.1.0", "v0.2.0"])


def test_a_spike_closes_on_its_own_answer_and_the_release_tags(tagged: FakeGit) -> None:
    land(tagged, ADD_SPIKE, *CLOSING_SPIKE)
    released = release(tagged)
    assert (released.status, tags(tagged)) == (0, ["v0.1.0", "v0.1.1"])


def test_the_tag_a_landing_makes_asks_for_no_answer(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    config = tagged.checkout / ".fgraph" / "config.toml"
    config.write_text(TAG_AT_CLOSE, encoding="utf-8")
    tagged.commit_all(tagged.checkout, "chore: tag at the landing", ".fgraph/config.toml")
    land(tagged, ADD_UPKEEP)
    assert tags(tagged) == ["v0.1.0", "v0.2.0"]
