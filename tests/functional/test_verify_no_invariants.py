"""A no of fgraph verify on a Story stated in invariants: kept, with the Bug it files.

On a record with a completed Story stated in invariants, `fgraph verify S-0001 --no` exits 0,
prints the answer then the Bug it files, and keeps the answer no. Run end to end on a record in a
temporary directory.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs
from tests.functional.completed_story import ADD_TASK, COMPLETIONS, Argv

pytestmark = pytest.mark.functional

TEXT = "status listed no reason"
ADD_STORY = [
    "add",
    "story",
    "a title",
    *("--given", "a state", "--when", "an action"),
    *("--invariant", "one invariant", "--invariant", "another invariant"),
]
STANDING_ALONE: tuple[Argv, ...] = (ADD_STORY, ADD_TASK, ["start", "S-0001"], *COMPLETIONS)


class TestACompletedStoryStatedInInvariantsVerifiedNo:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of a no on a Story stated in invariants that stands alone, completed."""
        runs(tmp_path, *STANDING_ALONE)
        return fgraph(["verify", "S-0001", "--no", TEXT], tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_verify_prints_the_answer_then_the_bug_it_files(self, verified: Outcome) -> None:
        assert verified.out == "verified S-0001 no\nadded B-0001 amending S-0001\n"

    def test_show_of_the_story_lists_it_as_verified_no(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path).out
        assert f"  verified     no  2026-01-01 UTC  {TEXT}\n" in shown

    def test_the_bug_filed_is_shown_in_backlog(self, verified: Outcome, tmp_path: Path) -> None:
        assert "  bucket       backlog\n" in fgraph(["show", "B-0001"], tmp_path).out
