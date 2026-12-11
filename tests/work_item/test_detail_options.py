"""The detail of a work item holds the options and measures of a Spike stated as a comparison,
the same from the projection and from the file."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_comparison, make_hypothesis
from flowgraph.spike import make_spike, make_spike_id
from flowgraph.work_item import (
    WorkItemState,
    read_work_item_detail,
    work_item_detail,
    write_work_item,
)

ONE = make_spike_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
COMPARISON = make_spike(
    ONE, "a title", make_comparison(["one way", "another way"], ["its cost"]), "", CREATED
)
QUESTION = make_spike(ONE, "a title", make_hypothesis("is it so?"), "", CREATED)


@pytest.mark.view
def test_the_detail_of_a_spike_of_options_holds_its_options() -> None:
    assert work_item_detail(COMPARISON).options == ["one way", "another way"]


@pytest.mark.view
def test_the_detail_of_a_spike_of_options_holds_its_measures() -> None:
    assert work_item_detail(COMPARISON).measures == ["its cost"]


@pytest.mark.view
def test_the_detail_of_a_spike_of_a_question_holds_no_options() -> None:
    assert work_item_detail(QUESTION).options is None


@pytest.mark.view
def test_the_detail_of_a_spike_of_a_question_holds_no_measures() -> None:
    assert work_item_detail(QUESTION).measures is None


@pytest.mark.edge
@pytest.mark.parametrize("item", [COMPARISON, QUESTION], ids=["comparison", "question"])
def test_the_detail_read_from_the_file_is_the_detail_projected(
    tmp_path: Path, item: WorkItemState
) -> None:
    write_work_item(tmp_path, item)
    assert read_work_item_detail(tmp_path, ONE) == work_item_detail(item)
