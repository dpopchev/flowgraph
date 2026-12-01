"""The sign a directory holds a record: a config.toml or an items directory."""

from pathlib import Path

import pytest

from flowgraph.record.store import open_files

pytestmark = pytest.mark.edge


def test_an_empty_directory_holds_none(tmp_path: Path) -> None:
    assert open_files(tmp_path).holds_record() is False


def test_a_config_is_a_record(tmp_path: Path) -> None:
    (tmp_path / "config.toml").write_text("[development]\nenabled = false\n")
    assert open_files(tmp_path).holds_record() is True


def test_an_items_directory_is_a_record(tmp_path: Path) -> None:
    (tmp_path / "items").mkdir()
    assert open_files(tmp_path).holds_record() is True
