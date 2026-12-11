"""The external name of a Feature: kept in its file, read into its detail, kept by every move."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_commit
from flowgraph.feature import (
    FeatureFileError,
    FeatureState,
    blocked_feature,
    completed_feature,
    feature_detail,
    make_feature,
    read_feature,
    removed_feature,
    started_feature,
    unblocked_feature,
    write_feature,
)
from flowgraph.parent import make_feature_id

pytestmark = pytest.mark.edge

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 8, 0, 0, tzinfo=UTC)
ONE = make_feature_id(1)
NAMED = replace(make_feature(ONE, "a title", ["a criterion"], "", CREATED), external_name="AB#6")
STARTED = started_feature(NAMED, ON)
STUCK = blocked_feature(STARTED, "no key", "developer", ON)
DONE = completed_feature(STARTED, ON, make_commit("abc1234"))
GONE = removed_feature(NAMED, "not needed", ON)
FILE = Path("items") / "F-0001.toml"


@pytest.mark.parametrize(
    "feature",
    [NAMED, STARTED, STUCK, DONE, GONE],
    ids=["backlog", "started", "blocked", "completed", "removed"],
)
def test_a_feature_in_any_state_keeps_its_external_name_in_its_file(
    tmp_path: Path, feature: FeatureState
) -> None:
    write_feature(tmp_path, feature)
    assert read_feature(tmp_path, ONE).external_name == "AB#6"


def test_unblocking_keeps_the_external_name() -> None:
    assert unblocked_feature(STUCK).external_name == "AB#6"


def test_the_detail_of_a_feature_holds_its_external_name() -> None:
    assert feature_detail(STARTED).external_name == "AB#6"


def test_the_file_holds_the_external_name_after_the_id(tmp_path: Path) -> None:
    write_feature(tmp_path, NAMED)
    lines = (tmp_path / FILE).read_text("utf-8").splitlines()
    assert lines[1] == 'external_name = "AB#6"'


def test_a_file_with_a_blank_external_name_is_refused(tmp_path: Path) -> None:
    write_feature(tmp_path, NAMED)
    path = tmp_path / FILE
    path.write_text(path.read_text("utf-8").replace('"AB#6"', '" "'), "utf-8")
    with pytest.raises(FeatureFileError, match="external_name"):
        read_feature(tmp_path, ONE)
