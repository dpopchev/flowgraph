"""The warning of an add of a Task whose title opens with a verb that names no change."""

import pytest

from flowgraph.parser.title_verb import title_verb_warning

pytestmark = pytest.mark.model

ADDED = "added T-0001 to S-0001\n"
LINE = (
    "fgraph: warning: T-0001: the title opens with {verb}, which names no change: "
    "write the verb of the change in its place, as Add or Change\n"
)


@pytest.mark.parametrize("verb", ["Handle", "Update", "Work on"])
def test_a_title_opening_with_a_verb_naming_no_change_gets_the_line_naming_it(verb: str) -> None:
    title = f"{verb} the reader of the record"
    assert title_verb_warning("task", title, ADDED) == LINE.format(verb=verb)


def test_the_arrow_of_a_title_does_not_change_the_warning() -> None:
    title = "Update the reader -> the reader is current"
    assert title_verb_warning("task", title, ADDED) == LINE.format(verb="Update")


@pytest.mark.parametrize(
    "title",
    [
        "Updates the reader of the record",
        "Workshop notes of the record",
        "Add the reader of the record",
        "Handled the reader of the record",
    ],
)
def test_a_title_opening_with_another_word_gets_no_line(title: str) -> None:
    assert title_verb_warning("task", title, ADDED) == ""


def test_another_kind_gets_no_line() -> None:
    assert title_verb_warning("story", "Update the reader", ADDED) == ""


def test_an_output_with_no_added_line_gets_no_line() -> None:
    assert title_verb_warning("task", "Update the reader", "") == ""
