"""The criterion of a Bug filed with its steps and what it was seen on."""

import pytest

from flowgraph.bug import BUG
from flowgraph.criterion import (
    Defect,
    EmptyPartError,
    Failing,
    Reproduced,
    criterion_parts,
    make_defect,
    make_reproduced,
    run_line,
    settled_criterion,
)

pytestmark = pytest.mark.model


def test_a_reproduced_holds_its_four_parts_in_order() -> None:
    held = criterion_parts(make_reproduced("it fails", "it works", "run it", "fgraph 0.37.0"))
    assert held == {
        "observed": "it fails",
        "expected": "it works",
        "steps": "run it",
        "seen_on": "fgraph 0.37.0",
    }


@pytest.mark.parametrize(
    ("steps", "seen_on", "part"), [(" ", "a version", "steps"), ("run it", "\n", "seen_on")]
)
def test_a_reproduced_with_a_blank_part_is_refused_naming_it(
    steps: str, seen_on: str, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_reproduced("it fails", "it works", steps, seen_on)


def test_a_reproduced_is_run_as_its_expected() -> None:
    assert run_line(make_reproduced("it fails", "it works", "run it", "v1")) == "run: it works\n"


def test_a_reproduced_stays_as_it_is_when_settled() -> None:
    criterion = make_reproduced("it fails", "it works", "run it", "v1")
    assert settled_criterion(criterion, None, "B-0001") == criterion


def test_a_reproduced_is_no_defect() -> None:
    assert not isinstance(make_reproduced("a", "b", "c", "d"), Defect)


def test_a_bug_takes_a_defect_a_reproduced_and_a_failing() -> None:
    assert BUG.takes == (Defect, Reproduced, Failing)


def test_a_defect_is_unchanged() -> None:
    assert criterion_parts(make_defect("a", "b")) == {"observed": "a", "expected": "b"}
