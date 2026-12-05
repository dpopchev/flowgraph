"""The warning of an add given no term: one line for each of the five kinds, none for the rest."""

import pytest

from flowgraph.parser.untagged import untagged_warning

pytestmark = pytest.mark.model

ADDED = "added S-0002\n"
LINE = "fgraph: warning: S-0002 is about no term: tag it with fgraph amend S-0002 --about TERM\n"


@pytest.mark.parametrize("kind", ["story", "upkeep", "bug", "spike", "feature"])
def test_an_add_of_a_work_item_given_no_term_warns(kind: str) -> None:
    assert untagged_warning(kind, None, ADDED) == LINE


@pytest.mark.parametrize("kind", ["story", "upkeep", "bug", "spike", "feature"])
def test_an_add_given_an_empty_term_list_warns(kind: str) -> None:
    assert untagged_warning(kind, [], ADDED) == LINE


@pytest.mark.parametrize("kind", ["story", "upkeep", "bug", "spike", "feature"])
def test_an_add_given_a_term_does_not_warn(kind: str) -> None:
    assert untagged_warning(kind, ["gate"], ADDED) == ""


@pytest.mark.parametrize("kind", ["task", "term"])
def test_an_add_of_a_task_or_a_term_does_not_warn(kind: str) -> None:
    assert untagged_warning(kind, None, ADDED) == ""


def test_an_out_with_no_added_line_does_not_warn() -> None:
    assert untagged_warning("story", None, "") == ""
