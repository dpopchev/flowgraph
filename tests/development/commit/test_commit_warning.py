"""The warning of a write of a record git ignores by a rule that does not name it (B-0043).

Run with fakes: a work tree that names the rule git ignores the record by.
"""

from dataclasses import replace
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development import GitError
from flowgraph.development.commit import Said, WorkTree, commit_written
from flowgraph.development.ignore_git import IgnoreRule
from flowgraph.item.commands import Store, ToBranch, Written
from flowgraph.record import Config, make_config
from flowgraph.story import make_story_id
from flowgraph.work_item.slug import make_slug

pytestmark = pytest.mark.command

ON = make_config("[development]\nenabled = true\n")
UNCOMMITTED = make_config("[git]\ncommit = false\n")
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
ADDED = Written("added S-0001\n", "chore: add S-0001 in the record")
STARTED = Written(
    "started S-0001\n",
    "chore: start S-0001 in the record",
    ToBranch(make_story_id(1), make_slug("a-slug")),
)
BRANCHED = "branch wi/S-0001-a-slug in /src/project.worktrees/S-0001-a-slug\n"
ACCIDENT = IgnoreRule(".gitignore", 1, "*")
NAMED = IgnoreRule(".gitignore", 1, ".fgraph")
WARNING = (
    f"fgraph: warning: nothing committed: {RECORD}"
    " is ignored by git by the rule * of .gitignore:1\n"
)


def never(*_: object) -> Never:
    """A read or a write of the record that the commit of a write never asks for."""
    raise AssertionError("a write that commits nothing asks for no file and no commit")


def store() -> Store:
    """The store of a record whose last write changed no file."""
    return Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=list,
        restore_files=lambda: None,
    )


def ignored_by(rule: IgnoreRule | None, reads: list[Path] | None = None) -> WorkTree:
    """A work tree at TOP that ignores the record by the rule, noting each path it reads."""

    def read(path: Path) -> IgnoreRule | None:
        if reads is not None:
            reads.append(path)
        return rule

    def add_worktree(branch: str, path: Path, commit: str) -> None:
        return None

    return WorkTree(
        path=TOP,
        commit_files=never,
        add_worktree=add_worktree,
        current_branch=never,
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        ignores=lambda path: True,
        ignore_rule=read,
    )


def said(written: Written, work_tree: WorkTree, config: Config = ON) -> Said:
    """What commit_written says of the write in that work tree."""
    return commit_written(written, store(), RECORD, lambda _: work_tree, config)


def test_a_rule_that_does_not_name_the_record_says_the_line_and_the_warning() -> None:
    assert said(ADDED, ignored_by(ACCIDENT)) == Said(ADDED.out, WARNING)


def test_a_rule_that_names_the_record_says_no_warning() -> None:
    assert said(ADDED, ignored_by(NAMED)) == Said(ADDED.out)


def test_no_rule_says_no_warning() -> None:
    assert said(ADDED, ignored_by(None)) == Said(ADDED.out)


def test_the_commits_off_say_no_warning() -> None:
    assert said(ADDED, ignored_by(ACCIDENT), UNCOMMITTED) == Said(ADDED.out)


def test_the_commits_off_read_no_rule() -> None:
    reads: list[Path] = []
    said(ADDED, ignored_by(ACCIDENT, reads), UNCOMMITTED)
    assert reads == []


def test_a_start_says_its_branch_line_and_the_warning() -> None:
    assert said(STARTED, ignored_by(ACCIDENT)) == Said(STARTED.out + BRANCHED, WARNING)


def test_a_start_whose_worktree_git_refuses_still_raises() -> None:
    def refuse(branch: str, path: Path, commit: str) -> None:
        raise GitError("refused")

    work_tree = replace(ignored_by(ACCIDENT), add_worktree=refuse)
    with pytest.raises(GitError):
        said(STARTED, work_tree)


def test_the_rule_is_read_for_the_record() -> None:
    reads: list[Path] = []
    said(ADDED, ignored_by(ACCIDENT, reads))
    assert reads == [RECORD]
