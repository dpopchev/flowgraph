"""The criterion of B-0037: a progress line given --supersedes is refused, not kept.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
ADD_LINE = ["note", "S-0001", "--finding", "an earlier line"]
RECORD = (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"], ADD_LINE)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose started S-0001 holds the started T-0001 and an earlier line, S-0001#1."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


@pytest.mark.parametrize("item", ["S-0001", "T-0001"], ids=["item", "task"])
def test_a_progress_line_given_supersedes_is_refused_naming_the_option(
    record: Path, item: str
) -> None:
    outcome = fgraph(["note", item, "--progress", "a text", "--supersedes", "S-0001#1"], record)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: a progress line takes no --supersedes: it is no knowledge line"],
    )


def test_a_progress_line_given_supersedes_leaves_the_file_of_the_work_item_as_it_was(
    record: Path,
) -> None:
    path = record / ".fgraph" / "items" / "S-0001.toml"
    before = path.read_text()
    fgraph(["note", "S-0001", "--progress", "a text", "--supersedes", "S-0001#1"], record)
    assert path.read_text() == before


def test_a_finding_given_supersedes_is_kept(record: Path) -> None:
    argv = ["note", "S-0001", "--finding", "a later line", "--supersedes", "S-0001#1"]
    assert fgraph(argv, record).status == 0
