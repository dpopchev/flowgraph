"""The file of a Spike stated as a comparison: its criterion table holds options and measures."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import NO_COMMIT, make_comparison, make_decision
from flowgraph.spike import make_spike, make_spike_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemFileError,
    append_task,
    completed_work_item,
    read_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    write_work_item,
)

ONE = make_spike_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
TASK = make_task(make_task_id(1), "a task title", "an output", "", CREATED)
COMPARISON = make_spike(
    ONE, "a title", make_comparison(["one way", "another way"], ["its cost"]), "", CREATED
)
BEGUN = with_started_task(
    started_work_item(append_task(COMPARISON, TASK), CREATED), make_task_id(1), CREATED
)
CHOSEN = completed_work_item(
    with_completed_task(BEGUN, make_task_id(1), CREATED, NO_COMMIT),
    CREATED,
    NO_COMMIT,
    make_decision("take one way", "one way"),
)
FILE = Path("items") / "Q-0001.toml"

pytestmark = pytest.mark.edge


def _criterion_of(tmp_path: Path) -> object:
    """The criterion table of the file of Q-0001 as its primitives."""
    return tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"]


def _rewritten(tmp_path: Path, old: str, new: str) -> None:
    """Rewrite the text of the file of Q-0001, the old text replaced by the new."""
    path = tmp_path / FILE
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new), "utf-8")


def test_a_comparison_is_written_as_its_options_and_measures(tmp_path: Path) -> None:
    write_work_item(tmp_path, COMPARISON)
    assert _criterion_of(tmp_path) == {
        "options": ["one way", "another way"],
        "measures": ["its cost"],
    }


def test_a_spike_stated_as_a_comparison_reads_back_equal(tmp_path: Path) -> None:
    write_work_item(tmp_path, COMPARISON)
    assert read_work_item(tmp_path, ONE) == COMPARISON


def test_a_chosen_comparison_is_written_with_its_decision_and_answer(tmp_path: Path) -> None:
    write_work_item(tmp_path, CHOSEN)
    assert _criterion_of(tmp_path) == {
        "options": ["one way", "another way"],
        "measures": ["its cost"],
        "decision": "take one way",
        "answer": "one way",
    }


def test_a_completed_spike_of_options_reads_back_equal(tmp_path: Path) -> None:
    write_work_item(tmp_path, CHOSEN)
    assert read_work_item(tmp_path, ONE) == CHOSEN


def test_a_file_with_both_a_hypothesis_and_options_is_refused_naming_the_file(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, COMPARISON)
    _rewritten(tmp_path, "[criterion]\n", '[criterion]\nhypothesis = "is it so?"\n')
    with pytest.raises(WorkItemFileError, match=r"Q-0001\.toml holds no Spike"):
        read_work_item(tmp_path, ONE)


def test_a_file_of_one_option_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, COMPARISON)
    _rewritten(tmp_path, '"one way",', "")
    with pytest.raises(
        WorkItemFileError,
        match=r"Q-0001\.toml holds no Spike: a comparison takes 2 options or more, not 1$",
    ):
        read_work_item(tmp_path, ONE)
