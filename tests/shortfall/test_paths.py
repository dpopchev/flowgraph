"""The governed paths that no longer exist: the finds of the pure part, and the disk and tree."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.development.work_tree import WorkTree
from flowgraph.shortfall.disk import on_disk, tree_root
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.shortfall.paths import paths_gone

NOTED = datetime(2026, 12, 1, tzinfo=UTC)


def entry(ref: str, governs: list[str]) -> KnowledgeEntry:
    """A standing decision of the item S-0001 under that ref, governing the paths given."""
    return KnowledgeEntry("S-0001", "decision", NOTED, "a rule", [], governs, "standing", ref)


def holds_none(path: str) -> bool:
    """A disk on which no path exists."""
    return False


def holds_all(path: str) -> bool:
    """A disk on which every path exists."""
    return True


def never(*_: object) -> Never:
    """A step of git that the tree of the record never asks for."""
    raise AssertionError("the tree of the record asks git for a step it needs none of")


@pytest.mark.view
def test_a_governed_path_the_disk_lacks_is_a_finding_by_its_ref() -> None:
    assert paths_gone([entry("S-0001#1", ["src/gone.py"])], holds_none) == [
        Finding("S-0001#1", None, "src/gone.py")
    ]


@pytest.mark.view
def test_a_governed_path_the_disk_holds_is_no_finding() -> None:
    assert paths_gone([entry("S-0001#1", ["src/gate.py"])], holds_all) == []


@pytest.mark.view
def test_a_path_named_twice_in_one_line_is_found_once() -> None:
    found = paths_gone([entry("S-0001#1", ["src/gone.py", "src/gone.py"])], holds_none)
    assert found == [Finding("S-0001#1", None, "src/gone.py")]


@pytest.mark.view
def test_a_trailing_slash_is_ignored_when_the_path_is_asked_of_the_disk() -> None:
    assert paths_gone([entry("S-0001#1", ["docs/"])], lambda path: path == "docs") == []


@pytest.mark.view
def test_the_findings_keep_the_order_of_the_entries_given() -> None:
    entries = [entry("S-0002#1", ["b.py"]), entry("S-0001#1", ["a.py"])]
    assert [each.subject for each in paths_gone(entries, holds_none)] == ["S-0002#1", "S-0001#1"]


@pytest.mark.view
def test_the_kind_is_named_by_its_word() -> None:
    assert str(Kind.STANDING_LINE_PATH_GONE) == "standing-line-path-gone"


@pytest.mark.edge
def test_on_disk_holds_a_file_of_the_root(tmp_path: Path) -> None:
    (tmp_path / "gate.py").write_text("x\n", encoding="utf-8")
    assert on_disk(tmp_path)("gate.py") is True


@pytest.mark.edge
def test_on_disk_holds_a_folder_of_the_root(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    assert on_disk(tmp_path)("docs") is True


@pytest.mark.edge
def test_on_disk_lacks_a_path_the_root_does_not_hold(tmp_path: Path) -> None:
    assert on_disk(tmp_path)("gone.py") is False


@pytest.mark.edge
def test_the_tree_root_outside_a_work_tree_is_the_parent_of_the_record(tmp_path: Path) -> None:
    assert tree_root(tmp_path / ".fgraph", lambda directory: None) == tmp_path


@pytest.mark.edge
def test_the_tree_root_inside_a_work_tree_is_its_top(tmp_path: Path) -> None:
    top = WorkTree(
        path=tmp_path,
        commit_files=never,
        add_worktree=never,
        current_branch=never,
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
    )
    assert tree_root(tmp_path / ".fgraph", lambda directory: top) == tmp_path
