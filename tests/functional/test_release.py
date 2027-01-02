"""The criterion of a release: `fgraph release` makes the next v* tag on the head of main.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). A tag is annotated when it holds a message.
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


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def land(repo: FakeGit, add: Sequence[str]) -> None:
    """Add one work item and a Task, start, work and land it, then keep the yes of its closing."""
    checkout = repo.checkout
    item = fgraph(add, checkout, repo).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = fgraph([*add_task, "--check", "make test"], checkout, repo).out.split()[1]
    started = fgraph(["start", item], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", task], worktree, repo)
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do the work of {item}")
    fgraph(["complete", task, "--commit", done], worktree, repo)
    fgraph(["land", item, "--message", f"feat: land {item}"], checkout, repo)
    fgraph(["verify", item, "--yes", "it holds"], checkout, repo)


def version_tags(repo: FakeGit) -> list[str]:
    """The v* tags of the repository, by name."""
    return sorted(name for name in repo.tags if name.startswith("v"))


@pytest.fixture
def tagged(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on and is tagged v0.1.0."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    repo.tag("v0.1.0", "main", "release v0.1.0")
    return repo


class TestAReleaseWithAStoryCompletedSinceTheLastTag:
    @pytest.fixture
    def released(self, tagged: FakeGit) -> Outcome:
        land(tagged, ADD_STORY)
        return fgraph(["release", "--yes"], tagged.checkout, tagged)

    def test_release_exits_with_zero(self, released: Outcome) -> None:
        assert released.status == 0

    def test_release_prints_the_next_minor_and_the_commit_it_tags(
        self, released: Outcome, tagged: FakeGit
    ) -> None:
        assert released.out == f"tagged v0.2.0 at {tagged.heads['main'][:7]}\n"

    def test_the_tag_is_annotated(self, released: Outcome, tagged: FakeGit) -> None:
        assert tagged.tags["v0.2.0"].message != ""

    def test_the_tag_is_on_the_head_of_main(self, released: Outcome, tagged: FakeGit) -> None:
        assert tagged.tags["v0.2.0"].sha == tagged.heads["main"]


def test_a_release_with_an_upkeep_alone_completed_since_tags_the_next_patch(
    tagged: FakeGit,
) -> None:
    land(tagged, ADD_UPKEEP)
    released = fgraph(["release", "--yes"], tagged.checkout, tagged)
    assert (released.status, version_tags(tagged)) == (0, ["v0.1.0", "v0.1.1"])


def test_a_release_with_nothing_completed_since_exits_with_two_and_tags_nothing(
    tagged: FakeGit,
) -> None:
    refused = fgraph(["release", "--yes"], tagged.checkout, tagged)
    assert (refused.status, version_tags(tagged)) == (2, ["v0.1.0"])


class TestACommitAfterTheTagWithNothingCompleted:
    @pytest.fixture
    def committed(self, tagged: FakeGit) -> FakeGit:
        """The tagged repository with one commit on main after the tag and nothing completed."""
        tagged.commit_all(tagged.checkout, "docs: a commit on main after the tag")
        return tagged

    def test_patch_tags_the_next_patch_on_the_head_of_main(self, committed: FakeGit) -> None:
        released = fgraph(["release", "--patch"], committed.checkout, committed)
        expected = (0, f"tagged v0.1.1 at {committed.heads['main'][:7]}\n")
        assert (released.status, released.out) == expected

    def test_version_tags_the_version_above_the_last_tag(self, committed: FakeGit) -> None:
        released = fgraph(["release", "--version", "v0.2.0"], committed.checkout, committed)
        assert (released.status, version_tags(committed)) == (0, ["v0.1.0", "v0.2.0"])

    @pytest.mark.parametrize("flags", [[], ["--yes"], ["--minor"]], ids=["plain", "yes", "minor"])
    def test_the_plain_call_yes_and_minor_keep_the_refusal_and_tag_nothing(
        self, committed: FakeGit, flags: list[str]
    ) -> None:
        refused = fgraph(["release", *flags], committed.checkout, committed)
        named = "nothing is completed since v0.1.0" in refused.err
        assert (refused.status, named, version_tags(committed)) == (2, True, ["v0.1.0"])

    @pytest.mark.parametrize(
        "flags",
        [["--patch"], ["--version", "v0.2.0"], ["--yes"], []],
        ids=["patch", "version", "yes", "plain"],
    )
    def test_with_no_commit_since_the_tag_every_flag_is_refused_and_tags_nothing(
        self, tagged: FakeGit, flags: list[str]
    ) -> None:
        refused = fgraph(["release", *flags], tagged.checkout, tagged)
        assert (refused.status, version_tags(tagged)) == (2, ["v0.1.0"])


ALREADY_RELEASED = "main is already released as v0.1.0: nothing is completed since"


@pytest.mark.parametrize(
    "flags",
    [[], ["--yes"], ["--minor"], ["--patch"], ["--version", "v0.2.0"]],
    ids=["plain", "yes", "minor", "patch", "version"],
)
def test_already_released_cli_every_flag_is_refused_naming_the_tag_and_tags_nothing(
    tagged: FakeGit, flags: list[str]
) -> None:
    refused = fgraph(["release", *flags], tagged.checkout, tagged)
    assert (refused.status, ALREADY_RELEASED in refused.err, version_tags(tagged)) == (
        2,
        True,
        ["v0.1.0"],
    )


def test_already_released_cli_a_commit_since_the_tag_keeps_the_line_of_nothing_completed(
    tagged: FakeGit,
) -> None:
    tagged.commit_all(tagged.checkout, "docs: a commit on main after the tag")
    refused = fgraph(["release", "--yes"], tagged.checkout, tagged)
    line = "nothing is completed since v0.1.0: no release -- complete a work item first"
    assert (refused.status, line in refused.err, ALREADY_RELEASED in refused.err) == (
        2,
        True,
        False,
    )


class TestAVersionBelowTheLastTag:
    @pytest.fixture
    def refused(self, tagged: FakeGit) -> Outcome:
        """The tagged repository, one Story completed since, and a release asked for below it."""
        land(tagged, ADD_STORY)
        return fgraph(["release", "--version", "v0.0.5"], tagged.checkout, tagged)

    def test_it_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_it_names_the_version_and_the_last_tag(self, refused: Outcome) -> None:
        assert "v0.0.5 is below v0.1.0, the last tag" in refused.err

    def test_no_tag_is_made(self, refused: Outcome, tagged: FakeGit) -> None:
        assert version_tags(tagged) == ["v0.1.0"]
