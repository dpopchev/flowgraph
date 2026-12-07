"""The criterion of a work item that amends a completed one: each shows the other.

On a record with a completed Story, `fgraph add story` with `--amends` and the id of the completed
Story exits with 0; `fgraph show` of the new Story lists the Story it amends, and `fgraph show`
of the completed Story lists the new one as amending it. Run end to end on a record in a
temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import runs
from tests.functional.completed_story import ADD_STORY
from tests.functional.completed_story import STANDING_ALONE as COMPLETED_STORY

pytestmark = pytest.mark.functional

AMEND = [*ADD_STORY, "--amends", "S-0001"]


def test_add_story_amending_the_completed_story_exits_with_zero(tmp_path: Path) -> None:
    assert runs(tmp_path, *COMPLETED_STORY, AMEND).status == 0


def test_show_of_the_new_story_lists_the_story_it_amends(tmp_path: Path) -> None:
    shown = runs(tmp_path, *COMPLETED_STORY, AMEND, ["show", "S-0002"]).out
    assert "  amends       S-0001\n" in shown


def test_show_of_the_completed_story_lists_the_new_one_as_amending_it(tmp_path: Path) -> None:
    shown = runs(tmp_path, *COMPLETED_STORY, AMEND, ["show", "S-0001"]).out
    assert "  amended by   S-0002\n" in shown
