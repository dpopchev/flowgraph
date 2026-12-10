"""The fourth question of make bench: fgraph graph, in step with the names it is timed under."""

from pathlib import Path

import pytest

from tests.bench.questions import NAMES
from tests.bench.synthetic import synthetic_record

pytestmark = pytest.mark.view


def test_the_fourth_question_is_graph_alone(tmp_path: Path) -> None:
    assert synthetic_record(tmp_path, files=50).graph == ("graph",)


def test_the_fifth_question_is_the_term_at_the_head_of_the_chain(tmp_path: Path) -> None:
    assert synthetic_record(tmp_path, files=50).term == ("about", "term01", "--through")


def test_five_names_are_in_step_with_the_five_questions() -> None:
    assert NAMES == ("waits for", "touched", "rules", "graph", "term")
