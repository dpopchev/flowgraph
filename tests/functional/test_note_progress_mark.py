"""The criterion of B-0033: a progress line given --mark is refused, not marked.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
RECORD = (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"])


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose started S-0001 holds the started T-0001."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


@pytest.mark.parametrize(
    ("item", "mark"),
    [("S-0001", "standing"), ("S-0001", "open"), ("T-0001", "standing")],
    ids=["item-standing", "item-open", "task-standing"],
)
def test_a_progress_line_given_a_mark_is_refused_naming_its_option(
    record: Path, item: str, mark: str
) -> None:
    outcome = fgraph(["note", item, "--progress", "a text", "--mark", mark], record)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: a progress line takes no --mark: it is no knowledge line"],
    )


def test_a_progress_line_given_a_mark_leaves_the_file_of_the_work_item_as_it_was(
    record: Path,
) -> None:
    path = record / ".fgraph" / "items" / "S-0001.toml"
    before = path.read_text()
    fgraph(["note", "S-0001", "--progress", "a text", "--mark", "standing"], record)
    assert path.read_text() == before


def test_a_finding_given_a_mark_is_kept_with_its_mark(record: Path) -> None:
    outcome = runs(
        record, ["note", "S-0001", "--finding", "x", "--mark", "standing"], ["show", "S-0001"]
    )
    assert "  finding  2026-01-01 UTC  S-0001#1  x  (standing)\n" in outcome.out
