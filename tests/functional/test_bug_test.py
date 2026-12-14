"""The criterion of S-0260: a Bug filed with the id of a failing test shows it where steps go."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

BASE = [*("add", "bug", "T", "--observed", "O", "--expected", "E", "--seen-on", "0.58.0")]


def test_the_add_prints_the_id_and_show_prints_the_test(tmp_path: Path) -> None:
    added = fgraph([*BASE, "--test", "tests/x.py::test_y"], tmp_path)
    assert (added.status, added.out, fgraph(["show", "B-0001"], tmp_path).out) == (
        0,
        "added B-0001\n",
        "B-0001  T\n"
        "  bucket       backlog\n"
        "  observed     O\n"
        "  expected     E\n"
        "  test         tests/x.py::test_y\n"
        "  seen on      0.58.0\n"
        "Tasks (0)\n",
    )


def test_a_malformed_id_exits_2_in_one_line(tmp_path: Path) -> None:
    refused = fgraph([*BASE, "--test", "tests/x.py"], tmp_path)
    assert (refused.status, refused.err.splitlines()[-1], "Traceback" in refused.err) == (
        2,
        "fgraph: error: a test is PATH::NAME on one line, not 'tests/x.py'",
        False,
    )
