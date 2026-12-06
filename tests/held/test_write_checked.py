"""The write of a file of the record: a text UTF-8 cannot encode is refused before any file."""

import re
import tomllib
from pathlib import Path

import pytest

from flowgraph.held import UnwritableTextError, write_checked

pytestmark = pytest.mark.edge

BAD = "a t\udcfftle"
MISMATCH = AssertionError("no mismatch here")


def reads_back(beside: Path) -> bool:
    """Whether the written file reads back as the primitives meant."""
    return tomllib.loads(beside.read_text(encoding="utf-8")) == {"title": "café"}


def refusal(path: Path) -> str:
    """The message the refusal of a text UTF-8 cannot encode is raised with, for the path."""
    return re.escape(f"{path}: {BAD!a} cannot be written as UTF-8")


def test_unwritable_text_is_refused_naming_the_file_and_the_text(tmp_path: Path) -> None:
    """A text UTF-8 cannot encode raises UnwritableTextError naming the file and the text."""
    path = tmp_path / "S-0001.toml"
    with pytest.raises(UnwritableTextError, match=f"{refusal(path)}$"):
        write_checked(path, {"title": BAD}, lambda beside: True, MISMATCH)


def test_refused_text_makes_no_file(tmp_path: Path) -> None:
    """No file is left beside the path, not even a .tmp file."""
    path = tmp_path / "S-0001.toml"
    with pytest.raises(UnwritableTextError):
        write_checked(path, {"title": BAD}, lambda beside: True, MISMATCH)
    assert list(tmp_path.iterdir()) == []


def test_refused_text_leaves_the_file_as_it_was(tmp_path: Path) -> None:
    """The file at the path keeps the content it had before the refused write."""
    path = tmp_path / "S-0001.toml"
    path.write_text("kept\n", encoding="utf-8")
    with pytest.raises(UnwritableTextError):
        write_checked(path, {"title": BAD}, lambda beside: True, MISMATCH)
    assert path.read_text(encoding="utf-8") == "kept\n"


def test_nested_unwritable_text_is_named(tmp_path: Path) -> None:
    """A text in a list of tables is named the same way as a top-level one."""
    path = tmp_path / "S-0001.toml"
    with pytest.raises(UnwritableTextError, match=f"{refusal(path)}$"):
        write_checked(path, {"tasks": [{"title": BAD}]}, lambda beside: True, MISMATCH)


def test_utf8_text_is_written(tmp_path: Path) -> None:
    """A title UTF-8 encodes is written, and the file reads back as that title."""
    path = tmp_path / "S-0001.toml"
    write_checked(path, {"title": "café"}, reads_back, MISMATCH)
    assert tomllib.loads(path.read_text(encoding="utf-8")) == {"title": "café"}
