"""A no of fgraph verify on a Story stated in rules: kept, with the warning that no Bug is filed.

On a record with a completed Story stated in rules, `fgraph verify S-0001 --no` exits 0, prints
the answer then the warning, keeps the answer no and files no Bug, until S-0255 says how the Bug
of a no states a Then stated in rules. Run end to end on a record in a temporary directory.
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
    *("--rule", "one rule", "--rule", "another rule"),
]
STANDING_ALONE: tuple[Argv, ...] = (ADD_STORY, ADD_TASK, ["start", "S-0001"], *COMPLETIONS)
WARNING = (
    "[WARN] not implemented yet: the Bug a no at fgraph verify files for a Then stated in rules\n"
)


class TestACompletedStoryStatedInRulesVerifiedNo:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of a no on a Story stated in rules that stands alone, completed."""
        runs(tmp_path, *STANDING_ALONE)
        return fgraph(["verify", "S-0001", "--no", TEXT], tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_verify_prints_the_answer_then_the_warning(self, verified: Outcome) -> None:
        assert verified.out == f"verified S-0001 no\n{WARNING}"

    def test_show_of_the_story_lists_it_as_verified_no(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path).out
        assert f"  verified     no  2026-01-01 UTC  {TEXT}\n" in shown

    def test_no_bug_is_filed(self, verified: Outcome, tmp_path: Path) -> None:
        assert fgraph(["show", "B-0001"], tmp_path).status == 2
