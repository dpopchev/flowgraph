"""The notes waiting in local/inbox beside the record: their file names, sorted."""

from pathlib import Path

import pytest

from flowgraph.store.inbox import read_inbox
from flowgraph.store.store import open_files

pytestmark = pytest.mark.edge


def record_of(tmp_path: Path) -> Path:
    """The `.fgraph` directory of tmp_path, the record the inbox sits beside."""
    return tmp_path / ".fgraph"


def inbox_of(tmp_path: Path) -> Path:
    """The folder local/inbox beside the record of tmp_path, made."""
    folder = tmp_path / "local" / "inbox"
    folder.mkdir(parents=True)
    return folder


def test_the_notes_are_the_file_names_sorted(tmp_path: Path) -> None:
    folder = inbox_of(tmp_path)
    (folder / "b.md").write_text("b")
    (folder / "a.md").write_text("a")
    assert read_inbox(record_of(tmp_path)) == ["a.md", "b.md"]


def test_no_local_inbox_gives_no_note(tmp_path: Path) -> None:
    assert read_inbox(record_of(tmp_path)) == []


def test_an_empty_local_inbox_gives_no_note(tmp_path: Path) -> None:
    inbox_of(tmp_path)
    assert read_inbox(record_of(tmp_path)) == []


def test_a_file_starting_with_a_dot_is_no_note(tmp_path: Path) -> None:
    (inbox_of(tmp_path) / ".keep").write_text("")
    assert read_inbox(record_of(tmp_path)) == []


def test_a_sub_directory_is_no_note(tmp_path: Path) -> None:
    (inbox_of(tmp_path) / "archive").mkdir()
    assert read_inbox(record_of(tmp_path)) == []


def test_the_store_of_the_record_gives_the_same_notes(tmp_path: Path) -> None:
    (inbox_of(tmp_path) / "a.md").write_text("a")
    record = record_of(tmp_path)
    assert open_files(record).find_inbox() == read_inbox(record)
