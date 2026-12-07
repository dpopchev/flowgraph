"""The criterion of S-0093: fgraph verify keeps the yes of the closing of a completed Story.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs
from tests.functional.completed_story import ADD_STORY, ADD_TASK, STANDING_ALONE

pytestmark = pytest.mark.functional

TEXT = "make check: all checks passed"
VERIFY = ["verify", "S-0001", "--yes", TEXT]
STORY_FILE = Path(".fgraph") / "items" / "S-0001.toml"


class TestACompletedStoryVerified:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of the verify of a Story that stands alone, completed."""
        runs(tmp_path, *STANDING_ALONE)
        return fgraph(VERIFY, tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_show_lists_it_as_verified_yes_with_the_text_and_the_day(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path).out
        assert f"  verified     yes  2026-01-01 UTC  {TEXT}\n" in shown


class TestAStoryNotCompletedVerified:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Outcome:
        """The outcome of the verify of a Story in Backlog."""
        runs(tmp_path, ADD_STORY, ADD_TASK)
        return fgraph(VERIFY, tmp_path)

    def test_verify_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_verify_writes_nothing(self, refused: Outcome, tmp_path: Path) -> None:
        assert "verified" not in (tmp_path / STORY_FILE).read_text(encoding="utf-8")
