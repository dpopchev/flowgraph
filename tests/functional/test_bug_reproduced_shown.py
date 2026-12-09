"""The criterion of S-0248: a Bug filed with its steps and what it was seen on shows both lines.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_BUG = [
    *("add", "bug", "T", "--observed", "O", "--expected", "E"),
    *("--steps", "fgraph init; fgraph show X-1", "--seen-on", "fgraph 0.37.0"),
]


def test_show_prints_the_lines_steps_and_seen_on_beside_observed_and_expected(
    tmp_path: Path,
) -> None:
    fgraph(ADD_BUG, tmp_path)
    assert fgraph(["show", "B-0001"], tmp_path).out == (
        "B-0001  T\n"
        "  bucket       backlog\n"
        "  observed     O\n"
        "  expected     E\n"
        "  steps        fgraph init; fgraph show X-1\n"
        "  seen on      fgraph 0.37.0\n"
        "Tasks (0)\n"
    )
