"""The file of a Feature is named by its id: a file named for another id is refused when read."""

import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.feature import FeatureFileError, make_feature, read_feature, write_feature
from flowgraph.parent import make_feature_id

pytestmark = pytest.mark.edge

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ONE = make_feature_id(1)
FEATURE = make_feature(ONE, "a title", ["a criterion"], "", CREATED)


def test_a_feature_refuses_a_file_named_for_another_id(tmp_path: Path) -> None:
    write_feature(tmp_path, FEATURE)
    shutil.copyfile(tmp_path / "items" / "F-0001.toml", tmp_path / "items" / "F-0002.toml")
    with pytest.raises(
        FeatureFileError, match=r"F-0002\.toml holds no Feature: its id is F-0001, not F-0002$"
    ):
        read_feature(tmp_path, make_feature_id(2))


def test_a_feature_is_read_from_the_file_named_for_its_id(tmp_path: Path) -> None:
    write_feature(tmp_path, FEATURE)
    assert read_feature(tmp_path, ONE) == FEATURE
