"""Whether the brief of the started Task names a path: the view fgraph scope answers with."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.brief.path_scope import PathScopeError, path_scope
from flowgraph.bug import BUG
from flowgraph.development.commit import Said, WorkTree
from flowgraph.item.commands import Store
from flowgraph.story import STORY
from flowgraph.task import TaskRow
from flowgraph.work_item import Kind, WorkItemRow

pytestmark = pytest.mark.view

HOME = Path("/src/project")
RECORD = HOME / ".fgraph"
OTHER = Path("/src/project.worktrees/S-0001-a-slug")
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
NAMING = TaskRow("T-0001", "a title", "changed: src/named.py", "", "started")
BACKLOG = TaskRow("T-0002", "src/other.py", "an output", "", "backlog")
IN = Said("")


def out(path: str, why: str) -> Said:
    """What a path out of the brief says: its line on the error output and the status 1."""
    return Said("", f"fgraph: {path} is out of the brief: {why}\n", 1)


def never(*_: object) -> Never:
    """A read of the record, or a step of git, that the view never asks for."""
    raise AssertionError("the view reads the rows of the record and the work trees of git")


def item(*tasks: TaskRow, kind: str = "started") -> WorkItemRow:
    """The work item S-0001 in that state, holding the Tasks."""
    return WorkItemRow("S-0001", "a title", kind, created=CREATED, tasks=list(tasks))


def store(*rows: WorkItemRow, kind: Kind = STORY) -> Store:
    """A store whose rows of that kind are those and of every other kind none."""
    unread = Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )
    return replace(unread, find_work_item_rows=lambda found: list(rows) if found == kind else [])


def tree(
    path: Path, branch: str, ignored: tuple[str, ...] = (), trees: tuple[Path, ...] = ()
) -> WorkTree:
    """The work tree at the path, on that branch, listing those worktrees and ignoring those."""
    return WorkTree(
        path=path,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: branch,
        find_branches=never,
        find_worktree=never,
        find_worktrees=lambda: list(trees),
        ignores=lambda found: str(found.relative_to(path)).startswith(ignored),
    )


def scoped(
    path: str,
    rows: tuple[WorkItemRow, ...],
    *,
    cwd: Path = HOME,
    branches: bool = True,
    ignored: tuple[str, ...] = ("\0",),
    only_home: bool = False,
) -> Said:
    """What path_scope answers for the path, over a main checkout and the worktree of S-0001."""
    trees = (HOME,) if only_home else (HOME, OTHER)
    places = {
        RECORD: tree(HOME, "main", trees=trees),
        HOME: tree(HOME, "main", ignored, trees),
        OTHER: tree(OTHER, "wi/S-0001-a-slug", ignored, trees),
    }
    return path_scope(path, cwd, store(*rows), RECORD, places.__getitem__, branches)


def test_a_path_the_started_task_names_is_in() -> None:
    assert scoped(f"{OTHER}/src/named.py", (item(NAMING),)) == IN


def test_a_path_the_started_task_does_not_name_is_out_naming_the_task_and_the_item() -> None:
    expected = out(f"{OTHER}/other.txt", "T-0001 of S-0001 does not name it")
    assert scoped(f"{OTHER}/other.txt", (item(NAMING),)) == expected


def test_a_task_that_is_not_started_names_nothing() -> None:
    expected = out(f"{OTHER}/src/other.py", "S-0001 has no started Task")
    assert scoped(f"{OTHER}/src/other.py", (item(BACKLOG),)) == expected


def test_a_work_item_with_no_row_has_no_started_task() -> None:
    expected = out(f"{OTHER}/src/named.py", "S-0001 has no started Task")
    assert scoped(f"{OTHER}/src/named.py", ()) == expected


def test_the_row_of_a_work_item_of_another_kind_is_found() -> None:
    rows = store(item(NAMING), kind=BUG)
    places = {RECORD: tree(HOME, "main", trees=(OTHER,)), OTHER: tree(OTHER, "wi/S-0001-a-slug")}
    said = path_scope(f"{OTHER}/src/named.py", HOME, rows, RECORD, places.__getitem__, True)
    assert said == IN


def test_a_path_under_a_directory_the_task_names_with_a_trailing_slash_is_in() -> None:
    task = TaskRow("T-0001", "a title", "created: the tests under tests/unit/", "", "started")
    assert scoped(f"{OTHER}/tests/unit/a/test_x.py", (item(task),)) == IN


def test_a_relative_path_is_read_from_the_directory_asked_in() -> None:
    assert scoped("src/named.py", (item(NAMING),), cwd=OTHER) == IN


def test_a_path_in_the_checkout_of_main_is_out_when_a_started_work_item_has_a_branch() -> None:
    expected = out("src/named.py", "it is in the worktree of no started work item")
    assert scoped("src/named.py", (item(NAMING),)) == expected


def test_a_path_in_the_checkout_of_main_is_in_when_the_started_task_names_it_without_branches() -> (
    None
):
    said = scoped("src/named.py", (item(NAMING),), branches=False, only_home=True)
    assert said == IN


def test_a_path_no_started_task_names_is_out_without_branches() -> None:
    expected = out("other.txt", "no started Task names it")
    assert scoped("other.txt", (item(NAMING),), branches=False, only_home=True) == expected


def test_without_a_started_task_every_path_is_out_without_branches() -> None:
    expected = out("src/named.py", "no started Task names it")
    assert scoped("src/named.py", (item(BACKLOG),), branches=False, only_home=True) == expected


def test_a_path_in_no_work_tree_is_out() -> None:
    expected = out("/tmp/outside.txt", "it is in no work tree of the repository")
    assert scoped("/tmp/outside.txt", (item(NAMING),)) == expected


def test_a_path_git_ignores_is_in_whatever_the_brief() -> None:
    assert scoped(f"{OTHER}/local/notes.txt", (item(NAMING),), ignored=("local/",)) == IN


def test_a_path_of_the_record_is_answered_as_any_other() -> None:
    expected = out(f"{OTHER}/.fgraph/config.toml", "T-0001 of S-0001 does not name it")
    assert scoped(f"{OTHER}/.fgraph/config.toml", (item(NAMING),)) == expected


def test_a_record_outside_a_git_work_tree_is_refused() -> None:
    with pytest.raises(PathScopeError, match="the record is not inside a git work tree"):
        path_scope("a.txt", HOME, store(), RECORD, lambda _: None, True)


def test_a_path_in_the_work_tree_of_a_bare_repository_is_judged_there() -> None:
    bare = tree(HOME, "wi/S-0001-a-slug")
    places = {RECORD: bare, HOME: bare}
    rows = store(item(NAMING))
    named = path_scope(f"{HOME}/src/named.py", HOME, rows, RECORD, places.__getitem__, True)
    other = path_scope(f"{HOME}/other.txt", HOME, rows, RECORD, places.__getitem__, True)
    assert named == IN
    assert other == out(f"{HOME}/other.txt", "T-0001 of S-0001 does not name it")
