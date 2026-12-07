"""The criterion of the prefix of a Story id: `fgraph status` lists a Story added as `S-0001`.

One letter, as the id of every other kind. Run end to end on a record in a temporary directory,
through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "a story title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
STORY_FILE = Path(".fgraph") / "items" / "S-0001.toml"


class TestAStoryAddedToARecordWithNoItems:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(ADD_STORY, tmp_path)

    def test_add_names_the_story_by_its_s_id(self, added: Outcome) -> None:
        assert added.out == "added S-0001\n"

    def test_status_lists_it_as_s_0001_under_backlog(self, added: Outcome, tmp_path: Path) -> None:
        assert fgraph(["status"], tmp_path).out == (
            "Backlog (1)\n  S-0001  []  a story title\nIn Progress (0)\nCompleted (0)\n"
        )

    def test_the_story_is_kept_in_the_file_of_its_s_id(
        self, added: Outcome, tmp_path: Path
    ) -> None:
        assert (tmp_path / STORY_FILE).is_file()
