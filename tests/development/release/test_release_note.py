"""The install a release ran, kept as releases/TAG.toml and committed after the tag."""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development import GitError
from flowgraph.development.commit import ReleaseSteps, WorkTree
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
NOTE = RECORD / "releases" / "v0.2.0.toml"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TAGGED = datetime(2026, 1, 5, tzinfo=UTC)
AFTER = datetime(2026, 1, 6, tzinfo=UTC)
HEAD = "4c2e1d0"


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


@dataclass
class World:
    """A work tree on main, a runner and a release store, noting what is done to them."""

    status: int = 0
    refuse_push: bool = False
    steps: list[tuple[str, ...]] = field(default_factory=list)

    def run(self, command: str, directory: Path) -> int:
        self.steps.append(("install", command))
        return self.status

    def save_install(self, tag: str, command: str) -> None:
        self.steps.append(("save-install", tag, command))

    def commit(self, files: Sequence[Path], message: str) -> str:
        self.steps.append(("commit", message, *(str(file) for file in files)))
        return HEAD

    def push_main(self, branch: str) -> str:
        if self.refuse_push:
            raise GitError("git push: rejected")
        self.steps.append(("push-main", branch))
        return "origin"

    def store(self) -> Store:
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
            releases=ReleaseStore(never, self.save_install),
        )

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
                make_tag=lambda *_: HEAD,
                push_tag=lambda *_: "origin",
            ),
        )

    def released(self, config: Config) -> None:
        tree = self.tree()
        release_trunk(
            None, self.store(), RECORD, lambda _: tree, config, yes=True, run_step=self.run
        )


def test_a_passed_install_is_saved_under_the_tag() -> None:
    world = World()
    world.released(INSTALLED)
    assert ("save-install", "v0.2.0", "make install") in world.steps


def test_a_passed_install_commits_its_file_as_a_note() -> None:
    world = World()
    world.released(INSTALLED)
    assert ("commit", "fgraph: note the install of v0.2.0", ".fgraph/releases/v0.2.0.toml") in (
        world.steps
    )


def test_a_passed_install_pushes_main_under_the_push() -> None:
    world = World()
    world.released(INSTALLED_PUSHED)
    assert world.steps[-1] == ("push-main", "main")


def test_a_passed_install_without_the_push_pushes_nothing() -> None:
    world = World()
    world.released(INSTALLED)
    assert ("push-main", "main") not in world.steps


def test_a_failing_install_writes_nothing() -> None:
    world = World(status=3)
    world.released(INSTALLED)
    assert [step[0] for step in world.steps] == ["install"]


def test_an_unset_install_writes_nothing() -> None:
    world = World()
    world.released(UNSET)
    assert world.steps == []


def test_a_refused_push_raises_saying_the_note_is_committed() -> None:
    with pytest.raises(GitError, match=r"note of v0\.2\.0 is committed, main is not pushed"):
        World(refuse_push=True).released(INSTALLED_PUSHED)
