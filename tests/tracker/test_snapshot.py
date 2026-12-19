"""The snapshot: the outside items in progress a pull read, with the time of the read, kept in
local/outside.toml beside the record; written beside it, read again, then put in place by one
replace, so a reader never meets the file empty or cut."""

import os
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest
import tomli_w

from flowgraph.record.config import ConfigError
from flowgraph.snapshot import OutsideItem, Snapshot, snapshot_table
from flowgraph.tracker.snapshot_file import read_snapshot, write_snapshot

pytestmark = pytest.mark.edge

AT = datetime(2026, 12, 19, 9, 30, tzinfo=UTC)
ITEM = OutsideItem("AB#7", "Impediment", "Doing", "Outside work", "Ada")
HELD = Snapshot(AT, (ITEM,))
EMPTY_TEXT = tomli_w.dumps(snapshot_table(Snapshot(AT, ())))


def record_of(tmp_path: Path) -> Path:
    """The `.fgraph` directory of tmp_path, the record the snapshot sits beside."""
    return tmp_path / ".fgraph"


def file_of(tmp_path: Path) -> Path:
    """The file local/outside.toml beside the record of tmp_path."""
    return tmp_path / "local" / "outside.toml"


def beside_of(tmp_path: Path) -> Path:
    """The file beside local/outside.toml, the one the new content is written to first."""
    return tmp_path / "local" / "outside.toml.tmp"


def refused(source: str, target: str) -> None:
    """A replace that the system refuses."""
    raise OSError("refused")


def test_a_snapshot_written_is_the_snapshot_read(tmp_path: Path) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    assert read_snapshot(record_of(tmp_path)) == HELD


def test_an_empty_snapshot_keeps_its_time(tmp_path: Path) -> None:
    write_snapshot(record_of(tmp_path), Snapshot(AT, ()))
    assert read_snapshot(record_of(tmp_path)) == Snapshot(AT, ())


def test_no_file_is_no_snapshot(tmp_path: Path) -> None:
    assert read_snapshot(record_of(tmp_path)) is None


def test_the_file_is_toml_of_the_time_and_the_five_fields_of_each_item(tmp_path: Path) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    held = tomllib.loads(file_of(tmp_path).read_text(encoding="utf-8"))
    assert held == {
        "seen": AT,
        "items": [
            {
                "name": "AB#7",
                "type": "Impediment",
                "state": "Doing",
                "title": "Outside work",
                "changed_by": "Ada",
            }
        ],
    }


def test_a_file_that_is_no_toml_raises_naming_it(tmp_path: Path) -> None:
    file_of(tmp_path).parent.mkdir()
    file_of(tmp_path).write_text("not = = toml")
    with pytest.raises(ConfigError, match=r"outside\.toml"):
        read_snapshot(record_of(tmp_path))


def test_a_file_with_no_time_raises_naming_it(tmp_path: Path) -> None:
    file_of(tmp_path).parent.mkdir()
    file_of(tmp_path).write_text('[[items]]\nname = "AB#7"\n')
    with pytest.raises(ConfigError, match=r"outside\.toml"):
        read_snapshot(record_of(tmp_path))


def test_a_reader_at_the_replace_gets_the_earlier_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    seen: list[Snapshot | None] = []
    replace = os.replace

    def reader_then_replace(source: str, target: str) -> None:
        seen.append(read_snapshot(record_of(tmp_path)))
        replace(source, target)

    monkeypatch.setattr(os, "replace", reader_then_replace)
    write_snapshot(record_of(tmp_path), Snapshot(AT, ()))
    assert seen == [HELD]


def test_a_write_that_fails_leaves_the_earlier_file_byte_for_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    before = file_of(tmp_path).read_bytes()
    monkeypatch.setattr(os, "replace", refused)
    with pytest.raises(ConfigError, match=r"outside\.toml"):
        write_snapshot(record_of(tmp_path), Snapshot(AT, ()))
    assert file_of(tmp_path).read_bytes() == before


def test_a_write_that_fails_leaves_no_file_beside_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    monkeypatch.setattr(os, "replace", refused)
    with pytest.raises(ConfigError):
        write_snapshot(record_of(tmp_path), Snapshot(AT, ()))
    assert not beside_of(tmp_path).exists()


def test_a_write_beside_that_fails_leaves_the_earlier_file_and_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    before = file_of(tmp_path).read_bytes()

    def refused_write(self: Path, *args: object, **kwargs: object) -> int:
        raise OSError("refused")

    monkeypatch.setattr(Path, "write_text", refused_write)
    with pytest.raises(ConfigError, match=r"outside\.toml"):
        write_snapshot(record_of(tmp_path), Snapshot(AT, ()))
    assert file_of(tmp_path).read_bytes() == before


def test_a_write_the_reread_refuses_leaves_the_earlier_file_byte_for_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    before = file_of(tmp_path).read_bytes()
    monkeypatch.setattr(tomli_w, "dumps", lambda table: EMPTY_TEXT)
    with pytest.raises(ConfigError, match=r"outside\.toml"):
        write_snapshot(record_of(tmp_path), Snapshot(AT, (ITEM, ITEM)))
    assert file_of(tmp_path).read_bytes() == before


def test_a_write_the_reread_refuses_leaves_no_file_beside_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_snapshot(record_of(tmp_path), HELD)
    monkeypatch.setattr(tomli_w, "dumps", lambda table: EMPTY_TEXT)
    with pytest.raises(ConfigError):
        write_snapshot(record_of(tmp_path), Snapshot(AT, (ITEM, ITEM)))
    assert not beside_of(tmp_path).exists()


def test_a_first_write_the_reread_refuses_leaves_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tomli_w, "dumps", lambda table: EMPTY_TEXT)
    with pytest.raises(ConfigError):
        write_snapshot(record_of(tmp_path), HELD)
    assert not file_of(tmp_path).exists()
