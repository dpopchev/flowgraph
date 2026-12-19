"""The refusals of a guide: a command whose last line is (exit N) passes on that status (U-0131).

Each page is written in its test, with plain shell commands that start no fgraph process, so this
module joins no list of tests/conftest.py.
"""

from pathlib import Path

import pytest

from tests.functional.test_guides import failures, run
from tests.functional.test_quickstart import environment

pytestmark = pytest.mark.functional


def page(*lines: str) -> str:
    """A guide of one sh block holding the lines."""
    return "```sh\n" + "\n".join(lines) + "\n```\n"


def problems(base: Path, *lines: str) -> list[str]:
    """The failures of the page's commands, run in base."""
    return failures(run(page(*lines), base, environment(base.parent)))


def test_a_refused_command_with_its_line_passes(tmp_path: Path) -> None:
    assert problems(tmp_path, "sh -c 'echo nope >&2; exit 2'", "# nope", "# (exit 2)") == []


def test_the_same_command_exiting_0_fails(tmp_path: Path) -> None:
    assert len(problems(tmp_path, "sh -c 'echo nope >&2; exit 0'", "# nope", "# (exit 2)")) == 1


def test_a_refused_command_exiting_3_fails_when_the_page_says_2(tmp_path: Path) -> None:
    assert len(problems(tmp_path, "sh -c 'echo nope >&2; exit 3'", "# nope", "# (exit 2)")) == 1


def test_a_line_the_page_prints_that_the_error_output_lacks_fails(tmp_path: Path) -> None:
    assert len(problems(tmp_path, "sh -c 'echo nope >&2; exit 2'", "# gone", "# (exit 2)")) == 1


def test_an_error_line_among_the_standard_output_lines_in_order_passes(tmp_path: Path) -> None:
    lines = ("# a", "# nope", "# b", "# (exit 2)")
    assert problems(tmp_path, "sh -c 'echo a; echo nope >&2; echo b; exit 2'", *lines) == []


def test_an_error_line_out_of_order_fails(tmp_path: Path) -> None:
    lines = ("# b", "# nope", "# (exit 2)")
    assert len(problems(tmp_path, "sh -c 'echo a; echo nope >&2; echo b; exit 2'", *lines)) == 1


def test_a_command_with_no_status_line_fails_on_exit_2(tmp_path: Path) -> None:
    problem = problems(tmp_path, "sh -c 'echo nope >&2; exit 2'", "# nope")
    assert "the page says exit: 0" in problem[0]


def test_the_failure_names_the_status_the_page_says(tmp_path: Path) -> None:
    assert "the page says exit: 2" in problems(tmp_path, "sh -c 'exit 3'", "# (exit 2)")[0]
