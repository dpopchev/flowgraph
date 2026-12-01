"""The line of one question of make bench: its median in milliseconds against the bound."""

import pytest

from tests.bench.questions import timed_line

pytestmark = pytest.mark.view


def test_the_median_of_three_runs_is_given_in_milliseconds() -> None:
    line, _ = timed_line("touched", [0.001, 0.002, 0.030], 600_000.0)
    assert "median 2.0 ms" in line


def test_a_median_below_the_bound_holds() -> None:
    _, holds = timed_line("touched", [0.001, 0.002, 0.003], 5.0)
    assert holds


def test_a_median_above_the_bound_does_not_hold() -> None:
    _, holds = timed_line("touched", [0.010, 0.020, 0.030], 5.0)
    assert not holds


def test_a_median_equal_to_the_bound_holds() -> None:
    _, holds = timed_line("touched", [0.005, 0.005, 0.005], 5.0)
    assert holds


def test_the_line_names_the_count_of_runs() -> None:
    line, _ = timed_line("touched", [0.001, 0.002, 0.030], 600_000.0)
    assert "of 3 runs" in line
