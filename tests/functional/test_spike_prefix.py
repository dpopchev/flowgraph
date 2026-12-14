"""The criterion of the prefix of a Spike id: `fgraph status` lists a Spike added as `Q-0001`.

Q stands for question. Run end to end on a record in a temporary directory, through the file
adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_SPIKE = [
    *("add", "spike", "a spike title"),
    *("--hypothesis", "Can one file per item hold the record?"),
    *("--description", "falsified by: the check fails\nbudget: one run"),
]
SPIKE_FILE = Path(".fgraph") / "items" / "Q-0001.toml"


class TestASpikeAddedToARecordWithNoItems:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(ADD_SPIKE, tmp_path)

    def test_add_names_the_spike_by_its_q_id(self, added: Outcome) -> None:
        assert added.out == "added Q-0001\n"

    def test_status_lists_it_as_q_0001_under_backlog(self, added: Outcome, tmp_path: Path) -> None:
        assert fgraph(["status"], tmp_path).out == (
            "Backlog (1)\n  Q-0001  []  a spike title\nIn Progress (0)\nCompleted (0)\n"
        )

    def test_the_spike_is_kept_in_the_file_of_its_q_id(
        self, added: Outcome, tmp_path: Path
    ) -> None:
        assert (tmp_path / SPIKE_FILE).is_file()
