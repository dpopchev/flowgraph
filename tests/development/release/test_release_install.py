"""The release with delivery.install set: the install runs last, after the tag and its push."""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.commit import ReleaseSteps, Said, WorkTree
from flowgraph.development.release import release_trunk
from flowgraph.development.steps import NO_LANDING
from flowgraph.record import Config, make_config
from flowgraph.store.release_store import ReleaseStore
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.command

INSTALLED = make_config('[delivery]\ninstall = "make install"\n')
INSTALLED_PUSHED = make_config('[delivery]\ninstall = "make install"\npush = true\n')
UNSET = make_config("")
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TAGGED = datetime(2026, 1, 5, tzinfo=UTC)
AFTER = datetime(2026, 1, 6, tzinfo=UTC)
HEAD = "4c2e1d0"
NOTE = RECORD / "releases" / "v0.2.0.toml"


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


def store(releases: ReleaseStore) -> Store:
    """The store of a record holding the one Story, and the releases it is given."""
    return Store(
        find_work_item_rows=lambda kind: [story()] if kind.prefix == "S" else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=lambda: [NOTE],
        restore_files=never,
        releases=releases,
    )


@dataclass
class World:
    """A work tree on main and a runner that note, in one list, what is done to them."""

    status: int = 0
    steps: list[tuple[str, ...]] = field(default_factory=list)

    def run(self, command: str, directory: Path) -> int:
        self.steps.append(("install", command, str(directory)))
        return self.status

    def tag(self, tag: str, message: str, branch: str) -> str:
        self.steps.append(("tag", tag))
        return HEAD

    def push_tag(self, branch: str, tag: str) -> str:
        self.steps.append(("push-tag", tag))
        return "origin"

    def save_install(self, tag: str, command: str) -> None:
        self.steps.append(("save-install", tag, command))

    def commit(self, files: Sequence[Path], message: str) -> str:
        self.steps.append(("commit", message))
        return HEAD

    def push_main(self, branch: str) -> str:
        self.steps.append(("push-main", branch))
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

    def released(self, config: Config) -> Said:
        tree = self.tree()
        return release_trunk(
            None,
            store(ReleaseStore(never, self.save_install)),
            RECORD,
            lambda _: tree,
            config,
            yes=True,
            run_step=self.run,
        )

    def kinds(self) -> list[str]:
        return [step[0] for step in self.steps]


def test_the_install_runs_after_the_tag_is_made() -> None:
    world = World()
    world.released(INSTALLED)
    assert world.kinds() == ["tag", "install", "save-install", "commit"]


def test_the_install_runs_at_the_top_with_its_command() -> None:
    world = World()
    world.released(INSTALLED)
    assert world.steps[1] == ("install", "make install", str(TOP))


def test_the_line_of_the_install_is_the_last() -> None:
    assert World().released(INSTALLED).out == (
        f"tagged v0.2.0 at {HEAD}\ninstalled: make install passed\n"
    )


def test_the_install_runs_after_the_push_of_the_tag_under_the_push() -> None:
    world = World()
    world.released(INSTALLED_PUSHED)
    assert world.kinds() == [
        "tag",
        "push-tag",
        "install",
        "save-install",
        "commit",
        "push-main",
    ]


def test_a_failing_install_leaves_the_tag_and_its_lines() -> None:
    assert World(status=3).released(INSTALLED).out == f"tagged v0.2.0 at {HEAD}\n"


def test_a_failing_install_ends_with_the_status_2() -> None:
    assert World(status=3).released(INSTALLED).status == 2


def test_a_failing_install_warns_that_the_tag_stands() -> None:
    assert World(status=3).released(INSTALLED).warning == (
        'fgraph: error: delivery.install = "make install" exited with status 3 -- the tag stands\n'
    )


def test_the_key_unset_runs_nothing() -> None:
    world = World()
    world.released(UNSET)
    assert world.kinds() == ["tag"]


def test_the_key_unset_leaves_the_lines_of_a_release() -> None:
    assert World().released(UNSET).out == f"tagged v0.2.0 at {HEAD}\n"
