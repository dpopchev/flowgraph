"""The words after `fgraph: error:` for a --dir that holds no record."""

from pathlib import Path

import pytest

from flowgraph.record.location import why_no_record

pytestmark = pytest.mark.view


def test_names_the_directory_given() -> None:
    assert why_no_record(Path("/work/dir"), lambda path: False) == (
        "--dir /work/dir holds no record: no config.toml and no items in it"
    )


def test_names_the_record_folder_inside_when_there_is_one() -> None:
    assert why_no_record(Path("/work/dir"), lambda path: path == Path("/work/dir/.fgraph")) == (
        "--dir /work/dir holds no record: no config.toml and no items in it"
        "; its record is /work/dir/.fgraph"
    )
