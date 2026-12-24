"""B-0266: the check of the start of a work item under a key fgraph.record that is absolute."""

from argparse import Namespace
from pathlib import Path

import pytest

from flowgraph.development.record_relative import (
    RecordAbsoluteError,
    check_record_relative,
    no_value,
)
from flowgraph.record import make_config

pytestmark = pytest.mark.model

ON = make_config("[development]\nenabled = true\n")
OFF = make_config("[development]\nenabled = false\n")
HERE = Path("here")


def start(item: str | None) -> Namespace:
    """The arguments of a start of that id."""
    return Namespace(command="start", id=item)


def test_a_work_item_under_an_absolute_value_is_refused() -> None:
    with pytest.raises(RecordAbsoluteError):
        check_record_relative(start("S-0001"), ON, HERE, lambda directory: "/a/record")


def test_a_feature_under_an_absolute_value_is_refused() -> None:
    with pytest.raises(RecordAbsoluteError):
        check_record_relative(start("F-0001"), ON, HERE, lambda directory: "/a/record")


def test_the_refusal_names_the_id_and_the_value() -> None:
    with pytest.raises(RecordAbsoluteError, match=r"^S-0001 cannot start: .* names /a/record, an"):
        check_record_relative(start("S-0001"), ON, HERE, lambda directory: "/a/record")


def test_a_relative_value_passes() -> None:
    assert check_record_relative(start("S-0001"), ON, HERE, lambda directory: "record") is None


def test_no_value_passes() -> None:
    assert check_record_relative(start("S-0001"), ON, HERE, no_value) is None


def test_the_development_off_passes() -> None:
    assert check_record_relative(start("S-0001"), OFF, HERE, lambda d: "/a/record") is None


def test_a_task_passes() -> None:
    assert check_record_relative(start("T-0001"), ON, HERE, lambda d: "/a/record") is None


def test_another_command_passes() -> None:
    other = Namespace(command="status", id=None)
    assert check_record_relative(other, ON, HERE, lambda d: "/a/record") is None


def test_a_start_with_no_id_under_an_absolute_value_is_refused() -> None:
    with pytest.raises(RecordAbsoluteError, match=r"^the first line of the Backlog cannot start"):
        check_record_relative(start(None), ON, HERE, lambda d: "/a/record")
