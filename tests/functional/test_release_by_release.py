"""The criterion of a release of a Story whose criterion is the release (S-0333).

A Story completed since the last v* tag whose When opens with the command that tags -- `fgraph
release` with --yes, --patch, --minor or --version X, whatever words follow, or `fgraph release`
alone, with or without `runs` -- is let through with no answer of `fgraph verify`: the release tags,
then says that the Story is verified on its run and the command that keeps the answer, and writes
none. A Bug, an Upkeep and a Story whose When opens otherwise are held as before. Run end to end
through `run` on the fake of the port of git, tests/functional/fake_git.py.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.test_release_verified import (
    ADD_BUG,
    NOT_VERIFIED,
    Outcome,
    fgraph,
    land,
    last_line,
    release,
    tags,
)

pytestmark = pytest.mark.functional

RELEASE_WHEN = "fgraph release --version v0.1.0 runs"
LINE = (
    "S-0001 is verified on the run of v0.1.0: keep the answer with "
    "fgraph verify S-0001 --yes TEXT or --no TEXT\n"
)
LET_THROUGH = pytest.mark.xfail(strict=True, reason="S-0333")


def story(when: str) -> list[str]:
    """The argv that adds a Story of that When, its Then one state."""
    return ["add", "story", "Tag the release", "--given", "a record", "--when", when]


def in_invariants(when: str) -> list[str]:
    """The argv that adds a Story of that When, its Then two invariants."""
    return [*story(when), "--invariant", "it tags", "--invariant", "it says"]


def with_then(when: str) -> list[str]:
    """The argv that adds a Story of that When, its Then one state."""
    return [*story(when), "--then", "it is tagged"]


def released(repo: FakeGit, add: Sequence[str], *flags: str) -> Outcome:
    """Land the item `add` adds and run fgraph release with the flags in the checkout."""
    land(repo, add)
    return fgraph(["release", *flags], repo.checkout, repo)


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
def let_through(untagged: FakeGit) -> Outcome:
    """The release --version v0.1.0 of a Story whose When is the release, not verified."""
    return released(untagged, with_then(RELEASE_WHEN), "--version", "v0.1.0")


class TestAReleaseOfAStoryWhoseWhenIsTheRelease:
    @LET_THROUGH
    def test_the_tag_is_made_with_exit_zero(self, let_through: Outcome, untagged: FakeGit) -> None:
        assert (let_through.status, tags(untagged)) == (0, ["v0.1.0"])

    @LET_THROUGH
    def test_the_line_of_the_story_is_printed(self, let_through: Outcome) -> None:
        assert LINE in let_through.out

    @LET_THROUGH
    def test_no_answer_is_written(self, let_through: Outcome, untagged: FakeGit) -> None:
        kept = fgraph(["verify", "S-0001", "--yes", "it holds"], untagged.checkout, untagged)
        assert (let_through.status, kept.status, kept.out) == (0, 0, "verified S-0001 yes\n")


@LET_THROUGH
def test_the_when_with_runs_on_main_after_it_is_let_through(untagged: FakeGit) -> None:
    outcome = released(untagged, with_then("fgraph release --version v0.1.0 runs on main"), "--yes")
    assert (outcome.status, tags(untagged), LINE in outcome.out) == (0, ["v0.1.0"], True)


@LET_THROUGH
def test_the_when_fgraph_release_yes_runs_is_let_through(untagged: FakeGit) -> None:
    outcome = released(untagged, with_then("fgraph release --yes runs"), "--yes")
    assert (outcome.status, tags(untagged), LINE in outcome.out) == (0, ["v0.1.0"], True)


@LET_THROUGH
def test_a_story_in_the_form_of_invariants_is_let_through(untagged: FakeGit) -> None:
    outcome = released(untagged, in_invariants(RELEASE_WHEN), "--yes")
    assert (outcome.status, tags(untagged), LINE in outcome.out) == (0, ["v0.1.0"], True)


@LET_THROUGH
def test_the_plan_is_printed_for_such_a_story_with_no_line(untagged: FakeGit) -> None:
    outcome = released(untagged, with_then(RELEASE_WHEN))
    assert (outcome.status, tags(untagged), "is verified" in outcome.out) == (0, [], False)


class TestAReleaseHeldAsBefore:
    @LET_THROUGH
    def test_another_story_is_named_without_the_story_of_the_release(
        self, untagged: FakeGit
    ) -> None:
        land(untagged, with_then(RELEASE_WHEN))
        land(untagged, with_then("an action"))
        refused = release(untagged)
        assert (refused.status, tags(untagged), last_line(refused)) == (
            2,
            [],
            NOT_VERIFIED.format("S-0002", ""),
        )

    @LET_THROUGH
    def test_a_bug_is_named_without_the_story_of_the_release(self, untagged: FakeGit) -> None:
        land(untagged, with_then(RELEASE_WHEN))
        land(untagged, ADD_BUG)
        refused = release(untagged)
        assert (refused.status, tags(untagged), last_line(refused)) == (
            2,
            [],
            NOT_VERIFIED.format("B-0001", ""),
        )

    def test_a_story_whose_when_is_fgraph_release_help_is_held(self, untagged: FakeGit) -> None:
        refused = released(untagged, with_then("fgraph release --help runs"), "--yes")
        assert (refused.status, tags(untagged), last_line(refused)) == (
            2,
            [],
            NOT_VERIFIED.format("S-0001", ""),
        )

    def test_a_story_the_developer_runs_the_release_in_is_held(self, untagged: FakeGit) -> None:
        refused = released(
            untagged, with_then("the developer runs fgraph release on main"), "--yes"
        )
        assert (refused.status, tags(untagged), last_line(refused)) == (
            2,
            [],
            NOT_VERIFIED.format("S-0001", ""),
        )

    def test_an_upkeep_with_the_when_of_the_release_is_held(self, untagged: FakeGit) -> None:
        upkeep = ["add", "upkeep", "Keep the release", "--given", "a record"]
        refused = released(
            untagged, [*upkeep, "--when", RELEASE_WHEN, "--then", "it holds"], "--yes"
        )
        assert (refused.status, tags(untagged), last_line(refused)) == (
            2,
            [],
            NOT_VERIFIED.format("U-0001", ""),
        )
