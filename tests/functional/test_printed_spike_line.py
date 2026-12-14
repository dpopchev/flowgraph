"""The add line fgraph tracker prints for a counterpart of the kind spike, run in process.

A printed description ends with each of the lines its text lacks, falsified by: and budget:, its
word and nothing after the colon; fgraph add spike refuses that line as printed, and takes a line
whose text holds both. The counterpart is made here; no tracker is reached.
"""

import shlex
from pathlib import Path

import pytest

from flowgraph.tracker.drift import New
from flowgraph.tracker.new_lines import add_line
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

TEXT = "Compare two parsers."
FALSIFIED = "falsified by: a Spike the parser adds with neither line"
BUDGET = "budget: one run of the suite"


def printed(text: str) -> str:
    """The add line fgraph tracker prints for a counterpart of the kind spike with that text."""
    return add_line("spike", New("AB#9", "Settle the probe", "Issue", "fgraph; spike", text))


def description_of(line: str) -> str:
    """The --description argument of the printed line, as the shell reads it."""
    argv = shlex.split(line)
    return argv[argv.index("--description") + 1]


def run_printed(line: str, cwd: Path) -> Outcome:
    """Run the printed line as fgraph add spike would read it, its words after fgraph."""
    argv = shlex.split(line)
    return fgraph(argv[1:], cwd)


class TestAPrintedLineForATextWithNeitherLine:
    @pytest.mark.xfail(strict=True, reason="the printed description lacks its two lines yet")
    def test_the_description_ends_with_the_lines_it_lacks(self) -> None:
        assert description_of(printed(TEXT)).splitlines()[-2:] == ["falsified by:", "budget:"]

    def test_the_line_as_printed_is_refused_with_exit_two(self, tmp_path: Path) -> None:
        assert run_printed(printed(TEXT), tmp_path).status == 2


class TestAPrintedLineForATextWithBothLines:
    def test_the_line_as_printed_is_taken_with_exit_zero(self, tmp_path: Path) -> None:
        assert run_printed(printed(f"{TEXT}\n{FALSIFIED}\n{BUDGET}"), tmp_path).status == 0
