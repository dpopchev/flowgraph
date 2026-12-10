"""The criterion of B-0143: the later lines of the steps of a Bug are shown under the first.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_BUG = [
    *("add", "bug", "T", "--observed", "O", "--expected", "E"),
    *("--steps", "first\nsecond", "--seen-on", "fgraph 0.44.0"),
]


def test_show_prints_each_later_line_of_the_steps_under_the_first_value(tmp_path: Path) -> None:
    fgraph(ADD_BUG, tmp_path)
    assert fgraph(["show", "B-0001"], tmp_path).out == (
        "B-0001  T\n"
        "  bucket       backlog\n"
        "  observed     O\n"
        "  expected     E\n"
        "  steps        first\n"
        "               second\n"
        "  seen on      fgraph 0.44.0\n"
        "Tasks (0)\n"
    )
