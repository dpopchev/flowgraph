"""The release with delivery.bump set: the bump before the tag and the push of main, with fakes."""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development import GitError
from flowgraph.development.commit import ReleaseSteps, Said, WorkTree
from flowgraph.development.release import ReleaseError, release_trunk
from flowgraph.development.steps import NO_LANDING
from flowgraph.record import Config, make_config
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.command

BUMPED = make_config('[delivery]\nbump = "printf {version} > VERSION"\n')
BUMPED_PUSHED = make_config('[delivery]\nbump = "printf {version} > VERSION"\npush = true\n')
UNSET = make_config("")
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TAGGED = datetime(2026, 1, 5, tzinfo=UTC)
AFTER = datetime(2026, 1, 6, tzinfo=UTC)
HEAD = "4c2e1d0"
BUMP_SHA = "b0b0b0b"


def never(*_: object) -> Never:
    """A read, a write or a git step that a release never asks for."""
    raise AssertionError("a release reads the rows of the work items and the tags alone")


def story() -> WorkItemRow:
    """A Story completed after the tag, verified."""
    return WorkItemRow(
        "S-0001",
        "a title",
        "completed",
        commit="c0000a1",
        created=CREATED,
        completed=AFTER,
        verified="yes",
    )


def store() -> Store:
    """The store of a record holding the one Story."""
    return Store(
        find_work_item_rows=lambda kind: [story()] if kind.prefix == "S" else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


@dataclass
class World:
    """A work tree on main and a runner that note, in one list, what is done to them."""

    changed: Sequence[str] = ("VERSION",)
    status: int = 0
    steps: list[tuple[str, ...]] = field(default_factory=list)

    def run(self, command: str, directory: Path) -> int:
        self.steps.append(("run", command, str(directory)))
        return self.status

    def listed(self) -> list[str]:
        return list(self.changed) if any(step[0] == "run" for step in self.steps) else []

    def commit(self, files: Sequence[Path], message: str) -> str:
        self.steps.append(("commit", message))
        return BUMP_SHA

    def push_main(self, branch: str) -> str:
        self.steps.append(("push-main", branch))
        return "origin"

    def tag(self, tag: str, message: str, branch: str) -> str:
        self.steps.append(("tag", tag))
        return BUMP_SHA

    def push_tag(self, branch: str, tag: str) -> str:
        self.steps.append(("push-tag", tag))
        return "origin"

    def tree(self) -> WorkTree:
        return WorkTree(
            path=TOP,
            commit_files=self.commit,
            add_worktree=never,
            current_branch=lambda: "main",
            find_branches=never,
            find_worktree=never,
            find_worktrees=never,
            uncommitted_files=self.listed,
            landing=replace(
                NO_LANDING,
                push=self.push_main,
                upstream=lambda _: ("origin", "refs/heads/main"),
                ahead=lambda _: [],
            ),
            release=ReleaseSteps(
                find_tags=lambda _: ["v0.1.0"],
                holds_commit=lambda *_: False,
                tagged_at=lambda _: TAGGED,
                make_tag=self.tag,
                push_tag=self.push_tag,
            ),
        )

    def released(self, config: Config, runs: bool = True) -> Said:
        tree = self.tree()
        if runs:
            return release_trunk(
                None, store(), RECORD, lambda _: tree, config, yes=True, run_step=self.run
            )
        return release_trunk(None, store(), RECORD, lambda _: tree, config, yes=True)

    def kinds(self) -> list[str]:
        return [step[0] for step in self.steps]


def test_the_runner_got_the_command_with_the_computed_version() -> None:
    world = World()
    world.released(BUMPED)
    assert world.steps[0] == ("run", "printf 0.2.0 > VERSION", str(TOP))


def test_the_tag_is_made_after_the_commit() -> None:
    world = World()
    world.released(BUMPED)
    assert world.kinds() == ["run", "commit", "tag"]


def test_the_lines_of_the_bump_come_first() -> None:
    assert World().released(BUMPED).out == (
        f"bumped to 0.2.0 at {BUMP_SHA}\ntagged v0.2.0 at {BUMP_SHA}\n"
    )


def test_a_failing_command_makes_no_tag() -> None:
    world = World(status=3)
    with pytest.raises(ReleaseError):
        world.released(BUMPED)
    assert "tag" not in world.kinds()


def test_a_failing_command_is_a_refusal_naming_the_key() -> None:
    with pytest.raises(ReleaseError, match=r"^delivery\.bump = .* exited with status 3"):
        World(status=3).released(BUMPED)


def test_the_bump_unset_runs_no_command() -> None:
    world = World()
    world.released(UNSET, runs=False)
    assert world.kinds() == ["tag"]


def test_the_bump_unset_leaves_the_lines_of_a_release() -> None:
    assert World().released(UNSET, runs=False).out == f"tagged v0.2.0 at {BUMP_SHA}\n"


def test_main_is_pushed_before_the_tag_under_the_push() -> None:
    world = World()
    world.released(BUMPED_PUSHED)
    assert world.kinds() == ["run", "commit", "push-main", "tag", "push-tag"]


def test_the_push_of_main_is_said() -> None:
    assert "pushed main to origin\n" in World().released(BUMPED_PUSHED).out


def test_main_is_not_pushed_when_the_bump_changed_nothing() -> None:
    world = World(changed=())
    world.released(BUMPED_PUSHED)
    assert world.kinds() == ["run", "tag", "push-tag"]


def test_a_bump_that_changed_nothing_tags_the_head_and_says_so() -> None:
    assert World(changed=()).released(BUMPED).out == (
        f"delivery.bump changed no file\ntagged v0.2.0 at {BUMP_SHA}\n"
    )


def test_a_push_of_main_git_refuses_makes_no_tag() -> None:
    world = World()

    def refuse(branch: str) -> str:
        raise GitError("git failed: refused")

    tree = world.tree()
    tree = replace(tree, landing=replace(tree.landing, push=refuse))
    said = release_trunk(
        None, store(), RECORD, lambda _: tree, BUMPED_PUSHED, yes=True, run_step=world.run
    )
    assert "main is not pushed, v0.2.0 is not made" in said.warning
    assert "tag" not in world.kinds()
