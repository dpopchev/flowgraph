"""The criterion of the plan of a release: a plain `fgraph release` prints the version and stops.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). --yes, --patch and --minor tag; --version keeps its meaning.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_UPKEEP = ["add", "upkeep", "Keep the Stories fgraph lists", *CRITERION]
PLAN = "tag with --yes, --patch, --minor or --version"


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


class TestAPlainReleaseWithAStoryCompletedSince:
    @pytest.fixture
    def planned(self, tagged: FakeGit) -> Outcome:
        land(tagged, ADD_STORY)
        return fgraph(["release"], tagged.checkout, tagged)

    def test_it_prints_the_version_and_why_and_the_flags_that_tag(self, planned: Outcome) -> None:
        assert planned.out == f"next v0.2.0 (minor: S-0001 is a Story); {PLAN}\n"

    def test_it_exits_with_zero(self, planned: Outcome) -> None:
        assert planned.status == 0

    def test_it_tags_nothing(self, planned: Outcome, tagged: FakeGit) -> None:
        assert version_tags(tagged) == ["v0.1.0"]


def test_a_plain_release_of_an_upkeep_alone_says_the_patch_and_its_item(tagged: FakeGit) -> None:
    land(tagged, ADD_UPKEEP)
    planned = fgraph(["release"], tagged.checkout, tagged)
    assert planned.out == f"next v0.1.1 (patch: U-0001 is an Upkeep); {PLAN}\n"


def test_yes_tags_the_computed_version(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    released = fgraph(["release", "--yes"], tagged.checkout, tagged)
    assert (released.status, version_tags(tagged)) == (0, ["v0.1.0", "v0.2.0"])


def test_patch_tags_the_patch_though_a_story_completed(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    fgraph(["release", "--patch"], tagged.checkout, tagged)
    assert version_tags(tagged) == ["v0.1.0", "v0.1.1"]


def test_minor_tags_the_minor_though_an_upkeep_alone_completed(tagged: FakeGit) -> None:
    land(tagged, ADD_UPKEEP)
    fgraph(["release", "--minor"], tagged.checkout, tagged)
    assert version_tags(tagged) == ["v0.1.0", "v0.2.0"]


def test_version_tags_the_version_named(tagged: FakeGit) -> None:
    land(tagged, ADD_STORY)
    fgraph(["release", "--version", "v1.0.0"], tagged.checkout, tagged)
    assert version_tags(tagged) == ["v0.1.0", "v1.0.0"]


@pytest.mark.parametrize(
    "flags", [("--yes", "--patch"), ("--patch", "--minor"), ("--yes", "--version", "v1.0.0")]
)
def test_the_flags_that_tag_exclude_each_other(tagged: FakeGit, flags: tuple[str, ...]) -> None:
    land(tagged, ADD_STORY)
    refused = fgraph(["release", *flags], tagged.checkout, tagged)
    assert (refused.status, version_tags(tagged)) == (2, ["v0.1.0"])


def test_a_plain_release_with_nothing_completed_since_exits_with_two(tagged: FakeGit) -> None:
    refused = fgraph(["release"], tagged.checkout, tagged)
    assert (refused.status, version_tags(tagged)) == (2, ["v0.1.0"])
