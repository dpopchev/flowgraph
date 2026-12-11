"""The criterion of S-0256: a no of fgraph verify on a Story stated in invariants files its Bug.

On a record with a completed Story stated in invariants, `fgraph verify S-0001 --no TEXT` exits 0,
prints the answer and the Bug it files, and no warning. The Bug amends the Story, observes the
text, expects the invariants one per line in their order and takes the When as its steps, seen on
the commit the Story landed at. Run end to end on a record in a temporary directory.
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
VERIFY = ["verify", "S-0001", "--no", TEXT]


class TestANoOnAStoryStatedInInvariants:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of a no on a Story stated in invariants that stands alone, completed."""
        runs(tmp_path, *STANDING_ALONE)
        return fgraph(VERIFY, tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_verify_prints_the_answer_then_the_bug_it_files(self, verified: Outcome) -> None:
        assert verified.out == "verified S-0001 no\nadded B-0001 amending S-0001\n"

    def test_show_of_the_bug_lists_the_text_as_its_observed(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert f"  observed     {TEXT}\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_invariants_one_per_line_as_its_expected(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        expected = "  expected     one invariant\n               another invariant\n"
        assert expected in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_when_of_the_story_as_its_steps(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  steps        an action\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_commit_of_the_story_as_its_seen_on(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  seen on      def5678\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_story_it_amends(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  amends       S-0001\n" in fgraph(["show", "B-0001"], tmp_path).out
