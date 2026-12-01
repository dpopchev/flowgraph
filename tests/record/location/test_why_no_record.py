"""The words after `fgraph: error:` for a --dir that holds no record."""

from pathlib import Path

import pytest

from flowgraph.record.location import why_no_record

pytestmark = pytest.mark.view


def test_names_the_directory_given() -> None:
    assert why_no_record(Path("/work/dir")) == (
        "--dir /work/dir holds no record: no config.toml and no items in it"
    )
