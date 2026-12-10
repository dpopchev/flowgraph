"""The criterion of a Bug filed with the id of a failing test and what it was seen on."""

import pytest

from flowgraph.criterion import EmptyPartError, Failing, FailingTestError, make_failing

pytestmark = pytest.mark.model


def test_a_failing_holds_its_four_parts() -> None:
    held = make_failing("it fails", "it works", "tests/x.py::test_y", "fgraph 0.37.0")
    assert held == Failing("it fails", "it works", "tests/x.py::test_y", "fgraph 0.37.0")


def test_a_name_with_a_blank_is_taken() -> None:
    assert make_failing("a", "b", "tests/x.py::test_y[a b]", "v1").test == "tests/x.py::test_y[a b]"


@pytest.mark.parametrize(
    ("observed", "expected", "test", "seen_on", "part"),
    [
        (" ", "b", "t.py::n", "v", "observed"),
        ("a", "", "t.py::n", "v", "expected"),
        ("a", "b", " ", "v", "test"),
        ("a", "b", "t.py::n", "\n", "seen_on"),
    ],
)
def test_a_failing_with_a_blank_part_is_refused_naming_it(
    observed: str, expected: str, test: str, seen_on: str, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_failing(observed, expected, test, seen_on)


@pytest.mark.parametrize(
    "test",
    ["a.py::x\nb.py::y", "tests/x.py", "tests/x.py::", "tests/x.py::  ", "::name", "a b.py::n"],
)
def test_a_malformed_id_is_refused_with_its_form(test: str) -> None:
    with pytest.raises(FailingTestError, match=r"^a test is PATH::NAME on one line, not '"):
        make_failing("a", "b", test, "v1")
