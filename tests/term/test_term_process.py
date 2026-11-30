"""The terms of the process: the 22 names and the side of a name."""

import pytest

from flowgraph.term import is_term_name
from flowgraph.term.process import PROCESS, TermOf, term_of

pytestmark = pytest.mark.model


def test_the_set_holds_22_names() -> None:
    assert len(PROCESS) == 22


def test_gate_is_of_the_process() -> None:
    assert term_of("gate") is TermOf.PROCESS


def test_churn_is_of_the_project() -> None:
    assert term_of("churn") is TermOf.PROJECT


@pytest.mark.parametrize("name", sorted(PROCESS))
def test_every_name_of_the_set_is_a_term_name(name: str) -> None:
    assert is_term_name(name)


def test_a_name_that_only_starts_as_one_is_of_the_project() -> None:
    assert term_of("gate-keeper") is TermOf.PROJECT
