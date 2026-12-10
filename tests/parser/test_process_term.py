"""The warning of an add of a term of the process: one line, none for a term of the project."""

import pytest

from flowgraph.parser.process_term import process_term_warning

pytestmark = pytest.mark.model

ADDED = "added gate\n"
LINE = (
    "fgraph: warning: gate is a term of the process: it cannot be removed, renamed or amended, "
    "so the meaning given with --means stays\n"
)


def test_an_add_of_a_term_of_the_process_warns() -> None:
    assert process_term_warning("term", "gate", ADDED) == LINE


def test_an_add_of_a_term_of_the_project_does_not_warn() -> None:
    assert process_term_warning("term", "lane", "added lane\n") == ""


def test_an_add_of_a_work_item_does_not_warn() -> None:
    assert process_term_warning("story", "gate", "added S-0002\n") == ""


def test_an_out_with_no_added_line_does_not_warn() -> None:
    assert process_term_warning("term", "gate", "") == ""
