"""The criterion of S-0094: a no of fgraph verify files a Bug that amends the completed Story.

On a record with a completed Story, `fgraph verify S-0001 --no` with what the run printed exits
with 0 and names a new Bug in Backlog that amends the Story, its observed the text; the Story stays
Completed, listed as verified, no. Run end to end on a record in a temporary directory, through
the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs
from tests.functional.completed_story import STANDING_ALONE

pytestmark = pytest.mark.functional

TEXT = "status listed no reason"
VERIFY = ["verify", "S-0001", "--no", TEXT]


class TestACompletedStoryVerifiedNo:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of a no on a Story that stands alone, completed."""
        runs(tmp_path, *STANDING_ALONE)
        return fgraph(VERIFY, tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_verify_prints_the_id_of_the_new_bug(self, verified: Outcome) -> None:
        assert "B-0001" in verified.out

    def test_show_of_the_bug_lists_it_in_backlog(self, verified: Outcome, tmp_path: Path) -> None:
        assert "  bucket       backlog\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_story_it_amends(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  amends       S-0001\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_text_as_its_observed(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert f"  observed     {TEXT}\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_when_of_the_story_as_its_steps(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  steps        an action\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_bug_lists_the_commit_of_the_story_as_its_seen_on(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        assert "  seen on      def5678\n" in fgraph(["show", "B-0001"], tmp_path).out

    def test_show_of_the_story_lists_it_completed(self, verified: Outcome, tmp_path: Path) -> None:
        assert "  bucket       completed\n" in fgraph(["show", "S-0001"], tmp_path).out

    def test_show_of_the_story_lists_it_as_verified_no_with_the_text_and_the_day(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path).out
        assert f"  verified     no  2026-01-01 UTC  {TEXT}\n" in shown
