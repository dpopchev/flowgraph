"""A Feature is loaded as main holds it from the worktree of a work item, and as it is on main."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.worktrees import across_worktrees
from flowgraph.feature import FeatureState, LoadFeature, make_feature
from flowgraph.parent import make_feature_id
from flowgraph.store.store import FeatureStore, Store

pytestmark = pytest.mark.view

HOME = Path("/src/project")
OTHER = Path("/src/project.worktrees/S-0001-a-slug")
BRANCH = "wi/S-0001-a-slug"
ONE = make_feature_id(1)
ON = datetime(2026, 1, 1, tzinfo=UTC)
AT_HOME = make_feature(ONE, "Invoices are paid", ["card", "receipts"], "", ON)
IN_OTHER = make_feature(ONE, "Invoices are paid", ["invoices", "card", "receipts"], "", ON)
FEATURES = {HOME / ".fgraph": AT_HOME, OTHER / ".fgraph": IN_OTHER}


def never(*_: object) -> Never:
    """A read or a write of the record, or a step of git, that loading a Feature never asks."""
    raise AssertionError("a Feature is loaded from a record and the work tree of main found")


def store(record: Path) -> Store:
    """The store of the record at that path, which holds the Feature of FEATURES for it."""
    return Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(lambda _: FEATURES[record], never, never),
    )


def work_tree(on: str = BRANCH, home: Path | None = HOME) -> WorkTree:
    """The work tree at OTHER, on that branch, with main checked out at home when home is set."""
    return WorkTree(
        path=OTHER,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: on,
        find_branches=never,
        find_worktree=lambda branch: home if branch == MAIN else None,
        find_worktrees=never,
    )


def main_feature(on: str = BRANCH, home: Path | None = HOME) -> FeatureState:
    """The Feature F-0001 as load_main_feature of the store composed at OTHER loads it."""
    record = OTHER / ".fgraph"
    shared = across_worktrees(store(record), record, lambda _: work_tree(on, home), store)
    load: LoadFeature | None = shared.load_main_feature
    if load is None:
        raise AssertionError("a store composed across the worktrees has its load_main_feature")
    return load(ONE)


def test_from_the_worktree_of_a_work_item_the_feature_is_the_one_main_holds() -> None:
    assert main_feature() == AT_HOME


def test_on_main_the_feature_is_the_one_the_record_holds() -> None:
    assert main_feature(on=MAIN) == IN_OTHER


def test_with_no_work_tree_on_main_the_feature_is_the_one_the_record_holds() -> None:
    assert main_feature(home=None) == IN_OTHER


def test_a_store_that_was_not_composed_has_no_load_of_main() -> None:
    assert replace(store(HOME / ".fgraph")).load_main_feature is None
