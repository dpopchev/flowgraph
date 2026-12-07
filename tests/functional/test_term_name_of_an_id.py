"""The criterion of a term name that reads as an id: `fgraph add term f15` is refused at the add.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def last_line(text: str) -> str:
    """The last line of the error output."""
    return text.splitlines()[-1]


@pytest.mark.parametrize(
    ("name", "id_"),
    [("f15", "F-0015"), ("s3", "S-0003"), ("t7", "T-0007"), ("q4", "Q-0004")],
)
def test_a_term_name_that_reads_as_an_id_is_refused(name: str, id_: str, tmp_path: Path) -> None:
    refused = fgraph(["add", "term", name, "--means", "a meaning"], tmp_path)
    assert (refused.status, last_line(refused.err)) == (
        2,
        f"fgraph: error: '{name}' reads as the id {id_}: a term name is no id",
    )


def test_a_term_name_that_reads_as_an_id_is_not_written(tmp_path: Path) -> None:
    fgraph(["add", "term", "f15", "--means", "a meaning"], tmp_path)
    assert not (tmp_path / ".fgraph" / "terms").exists()


def test_a_term_written_before_under_such_a_name_is_read_as_before(tmp_path: Path) -> None:
    terms = tmp_path / ".fgraph" / "terms"
    terms.mkdir(parents=True)
    (terms / "f15.toml").write_text(
        'name = "f15"\nmeaning = "a meaning"\nadded = 2026-01-01T00:00:00Z\n', "utf-8"
    )
    assert fgraph(["terms"], tmp_path) == Outcome(0, "project (1)\n  f15  a meaning\n", "")


@pytest.mark.parametrize("name", ["f0", "x15", "f15a"])
def test_a_term_name_that_spells_no_id_is_added(name: str, tmp_path: Path) -> None:
    assert fgraph(["add", "term", name, "--means", "a meaning"], tmp_path) == Outcome(
        0,
        f"added {name}\n",
        "",
    )
