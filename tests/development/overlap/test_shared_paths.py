"""Every file two started work items name is held, whatever its folder, unless it is shared.

The rows are plain data; a file is shared when it starts with a path of `development.shared_paths`.
"""

from datetime import UTC, datetime

import pytest

from flowgraph.development.overlap import shared_files
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.command

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
SHARED = ("README.md", "docs/")


def row(item: str, state: str, output: str) -> WorkItemRow:
    """A work item of that state with one Task whose expected output is that text."""
    task = TaskRow("T-0001", "a task title", output, "", "backlog")
    return WorkItemRow(item, "a title", state, created=CREATED, tasks=[task])


def meeting(text: str, shared: tuple[str, ...] = SHARED) -> list[tuple[str, str]]:
    """The files S-0002 shares with a started S-0001 when both Tasks say that text."""
    other, mine = row("S-0001", "started", text), row("S-0002", "backlog", text)
    return shared_files([other, mine], mine, shared)


@pytest.mark.parametrize(
    "file", ["scripts/a.sh", "lib/x/y.rb", "Cargo.toml", "setup.cfg", "tools/run"]
)
def test_a_file_of_any_folder_or_name_with_an_extension_is_shared_by_two_items(file: str) -> None:
    assert meeting(f"changed: {file}") == [(file, "S-0001")]


@pytest.mark.parametrize("file", ["README.md", "docs/domain-model.md", "docs/a/b.md"])
def test_a_file_under_a_shared_path_is_held_by_none(file: str) -> None:
    assert meeting(f"changed: {file}") == []


def test_a_folder_given_as_shared_frees_the_files_under_it() -> None:
    assert meeting("changed: scripts/a.sh", ("README.md", "scripts/")) == []


def test_a_file_outside_the_shared_paths_is_still_held_when_others_are_shared() -> None:
    assert meeting("changed: src/a.py", ("README.md", "scripts/")) == [("src/a.py", "S-0001")]


@pytest.mark.parametrize("word", ["https://example.com/a", "scripts/", "make", "title"])
def test_a_word_that_is_no_file_is_held_by_none(word: str) -> None:
    assert meeting(f"changed: {word}") == []
