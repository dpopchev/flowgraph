"""The bump of a release: its command with the version, its commit and its refusals, with fakes."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.bump import (
    Bumped,
    BumpError,
    Committed,
    Skipped,
    Unchanged,
    bump_command,
    bump_message,
    bump_release,
    no_step,
)
from flowgraph.development.commit import WorkTree
from flowgraph.development.no_steps import keeps_sha
from flowgraph.record import NOT_BUMPED, BumpedBy

pytestmark = pytest.mark.command

TOP = Path("/src/project")
BUMP = BumpedBy("printf {version} > VERSION")
SHA = "9f8e7d6"


def never(*_: object) -> Never:
    """A step that a bump never takes."""
    raise AssertionError("a bump commits and lists files alone")


@dataclass
class Fake:
    """A work tree and a runner that note what they are given.

    The tree lists `before` until the command ran, `after` once it did.
    """

    before: Sequence[str] = ()
    after: Sequence[str] = ("VERSION",)
    status: int = 0
    shorten: Callable[[str], str] = keeps_sha
    ran: list[tuple[str, Path]] = field(default_factory=list)
    commits: list[tuple[list[Path], str]] = field(default_factory=list)

    def run(self, command: str, directory: Path) -> int:
        self.ran.append((command, directory))
        return self.status

    def listed(self) -> list[str]:
        return list(self.after if self.ran else self.before)

    def commit(self, files: Sequence[Path], message: str) -> str:
        self.commits.append((list(files), message))
        return SHA

    def tree(self) -> WorkTree:
        return WorkTree(
            path=TOP,
            commit_files=self.commit,
            short_sha=self.shorten,
            add_worktree=never,
            current_branch=lambda: "main",
            find_branches=never,
            find_worktree=never,
            find_worktrees=never,
            uncommitted_files=self.listed,
        )

    def bumped(self, bump: object = BUMP) -> Bumped:
        return bump_release(bump, self.tree(), "v0.2.0", self.run)  # type: ignore[arg-type]


def test_the_command_has_the_version_without_its_v_in_place_of_the_placeholder() -> None:
    assert bump_command("printf {version} > VERSION", "v0.2.0") == "printf 0.2.0 > VERSION"


def test_the_braces_of_a_shell_line_are_left_alone() -> None:
    assert bump_command("echo ${HOME} {version}", "0.2.0") == "echo ${HOME} 0.2.0"


def test_the_message_names_the_version() -> None:
    assert bump_message("v0.2.0") == "chore(release): bump the version to 0.2.0"


def test_the_runner_got_the_command_with_the_version() -> None:
    fake = Fake()
    fake.bumped()
    assert fake.ran[0][0] == "printf 0.2.0 > VERSION"


def test_the_command_runs_at_the_top_of_the_work_tree() -> None:
    fake = Fake()
    fake.bumped()
    assert fake.ran[0][1] == TOP


def test_the_files_it_changed_are_committed_alone_with_the_message() -> None:
    fake = Fake(after=("VERSION", "uv.lock"))
    fake.bumped()
    assert fake.commits == [
        ([Path("VERSION"), Path("uv.lock")], "chore(release): bump the version to 0.2.0")
    ]


def test_the_commit_is_returned_with_its_version_and_its_sha() -> None:
    assert Fake().bumped() == Committed("0.2.0", SHA, SHA)


def test_the_commit_is_returned_with_the_short_sha_the_tree_gives() -> None:
    assert Fake(shorten=lambda sha: sha[:4]).bumped() == Committed("0.2.0", "9f8e", SHA)


def test_nothing_is_committed_when_the_command_changed_nothing() -> None:
    fake = Fake(after=())
    fake.bumped()
    assert fake.commits == []


def test_a_command_that_changed_nothing_is_returned_as_unchanged() -> None:
    assert Fake(after=()).bumped() == Unchanged()


def test_a_failing_command_raises_naming_the_key_the_command_and_its_status() -> None:
    with pytest.raises(BumpError) as error:
        Fake(status=3).bumped()
    assert str(error.value) == (
        'delivery.bump = "printf {version} > VERSION" exited with status 3;'
        " the files it changed stay: VERSION"
    )


def test_a_failing_command_commits_nothing() -> None:
    fake = Fake(status=3)
    with pytest.raises(BumpError):
        fake.bumped()
    assert fake.commits == []


def test_a_dirty_tree_raises_naming_the_files() -> None:
    with pytest.raises(BumpError) as error:
        Fake(before=("a.py", "b.py")).bumped()
    assert str(error.value) == (
        "delivery.bump runs on a clean tree: commit or take back a.py, b.py"
    )


def test_a_dirty_tree_runs_no_command() -> None:
    fake = Fake(before=("a.py",))
    with pytest.raises(BumpError):
        fake.bumped()
    assert fake.ran == []


def test_no_bump_is_returned_as_skipped() -> None:
    assert Fake().bumped(NOT_BUMPED) == Skipped()


def test_no_bump_runs_no_command() -> None:
    fake = Fake()
    fake.bumped(NOT_BUMPED)
    assert fake.ran == []


def test_no_step_is_a_runner_that_is_never_called() -> None:
    with pytest.raises(AssertionError):
        no_step("true", TOP)
