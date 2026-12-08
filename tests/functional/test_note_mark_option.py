"""The criterion of the option --mark of note: it sets the mark of the line, the one way."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
NOTE = ["note", "S-0001", "--decision", "keep one store"]


@pytest.fixture
def story(tmp_path: Path) -> Path:
    assert fgraph(ADD_STORY, tmp_path).status == 0
    return tmp_path


def test_a_note_with_mark_standing_is_kept_with_the_mark_standing(story: Path) -> None:
    fgraph([*NOTE, "--mark", "standing"], story)
    assert fgraph(["knowledge"], story).out.endswith("  keep one store  (standing)\n")


def test_a_note_with_a_word_that_is_no_mark_is_refused_by_the_domain(story: Path) -> None:
    outcome = fgraph([*NOTE, "--mark", "done"], story)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: 'done' is no mark: standing or open"],
    )


@pytest.mark.parametrize("option", ["--standing", "--open"])
def test_a_note_with_a_removed_option_is_refused(story: Path, option: str) -> None:
    assert fgraph([*NOTE, option], story).status == 2
