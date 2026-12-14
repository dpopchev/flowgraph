"""A term put on a side: its file says the side, the 22 names of the process are put on none."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_amend import amend_term_item, put_term_side
from flowgraph.across.term_remove import ProcessTermError
from flowgraph.across.term_rename import rename_term_item
from flowgraph.item.commands import Written
from flowgraph.store.queue import make_queue
from flowgraph.store.store import FeatureStore, Store, TermStore
from flowgraph.term import Term, TermError, TermNotFoundError, make_term
from flowgraph.term.process import TermOf

pytestmark = pytest.mark.command

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
SPRINT = make_term("sprint", "a stretch of work", ADDED)
ON_PROCESS = replace(SPRINT, side=TermOf.PROCESS)
GATE = make_term("gate", "a check", ADDED)


def never(*_: object) -> Never:
    """A read or a write of the record that a move of a side never asks for."""
    raise AssertionError("a move of a side loads the term and saves it")


def store(held: list[Term], saved: list[Term]) -> Store:
    """The store of a record holding those terms; it notes the terms saved."""

    def load(name: str) -> Term:
        for term in held:
            if term.name == name:
                return term
        raise TermNotFoundError(name)

    return Store(
        find_work_item_rows=lambda _: [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(never, never, lambda: []),
        terms=TermStore(load, saved.append, lambda: [t.name for t in held], lambda _: None),
    )


def test_a_term_put_on_the_process_is_saved_with_that_side_and_the_write_says_so() -> None:
    saved: list[Term] = []
    said = put_term_side("sprint", TermOf.PROCESS, store([SPRINT], saved))
    assert (said, saved) == (
        Written(
            "put sprint on the side of the process\n",
            "chore: put term sprint on the side of the process in the record",
        ),
        [ON_PROCESS],
    )


def test_a_term_put_back_on_the_project_is_saved_with_that_side() -> None:
    saved: list[Term] = []
    said = put_term_side("sprint", TermOf.PROJECT, store([ON_PROCESS], saved))
    assert (said.out, saved) == ("put sprint on the side of the project\n", [SPRINT])


def test_the_amend_of_a_term_given_a_side_puts_it() -> None:
    saved: list[Term] = []
    amend_term_item("sprint", None, (), store([SPRINT], saved), side=TermOf.PROCESS)
    assert saved == [ON_PROCESS]


@pytest.mark.parametrize("side", [TermOf.PROJECT, TermOf.PROCESS])
def test_one_of_the_22_names_is_refused_on_either_side_and_nothing_is_saved(side: TermOf) -> None:
    saved: list[Term] = []
    with pytest.raises(
        ProcessTermError,
        match=re.escape("gate cannot be put on a side: it is a term of the process"),
    ):
        put_term_side("gate", side, store([GATE], saved))
    assert saved == []


@pytest.mark.parametrize(
    ("held", "side", "said"),
    [
        (ON_PROCESS, TermOf.PROCESS, "sprint is of the process already"),
        (SPRINT, TermOf.PROJECT, "sprint is of the project already"),
    ],
)
def test_a_term_on_the_side_given_already_is_refused_and_nothing_is_saved(
    held: Term, side: TermOf, said: str
) -> None:
    saved: list[Term] = []
    with pytest.raises(TermError, match=re.escape(said)):
        put_term_side("sprint", side, store([held], saved))
    assert saved == []


def test_a_term_the_record_holds_none_of_is_refused() -> None:
    with pytest.raises(TermNotFoundError):
        put_term_side("sprint", TermOf.PROCESS, store([], []))


def test_a_renamed_term_keeps_its_side() -> None:
    saved: list[Term] = []
    rename_term_item("sprint", "cycle", (), store([ON_PROCESS], saved))
    assert [(term.name, term.side) for term in saved] == [("cycle", TermOf.PROCESS)]
