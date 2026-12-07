"""The criterion of S-0070: a term added with its meaning is listed and shown by its name.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

MEANING = "a check every deliverable passes before it lands"


class TestATermAddedToARecordWithNoTerms:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(["add", "term", "gate", "--means", MEANING], tmp_path)

    def test_add_exits_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_terms_lists_it_with_its_meaning(self, added: Outcome, tmp_path: Path) -> None:
        assert fgraph(["terms"], tmp_path).out == f"process (1)\n  gate  {MEANING}\n"

    def test_show_of_its_name_prints_its_meaning(self, added: Outcome, tmp_path: Path) -> None:
        assert MEANING in fgraph(["show", "gate"], tmp_path).out
