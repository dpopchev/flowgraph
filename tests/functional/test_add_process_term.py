"""The criterion of B-0136: an add of a term of the process is taken and warned once on stderr.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

MEANING = "a check every deliverable passes before it lands"
WARNING = (
    "fgraph: warning: gate is a term of the process: it cannot be removed, renamed or amended, "
    "so the meaning given with --means stays\n"
)


class TestAProcessTermAddedToARecord:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(["add", "term", "gate", "--means", MEANING], tmp_path)

    def test_add_exits_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_add_says_it_is_added(self, added: Outcome) -> None:
        assert added.out == "added gate\n"

    def test_add_warns_once_on_stderr(self, added: Outcome) -> None:
        assert added.err == WARNING


def test_an_add_of_a_term_of_the_project_writes_nothing_on_stderr(tmp_path: Path) -> None:
    added = fgraph(
        ["add", "term", "lane", "--means", "one work item in its own worktree"], tmp_path
    )
    assert added.err == ""
