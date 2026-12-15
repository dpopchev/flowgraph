"""The meaning of a term amended in place: the term stays, its relations and its day added too."""

import re
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_amend import amend_term_item, is_term_id
from flowgraph.across.term_remove import ProcessTermError
from flowgraph.criterion import EmptyPartError
from flowgraph.item.commands import Written
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store, TermStore
from flowgraph.term import Term, TermNotFoundError, make_term, relate
from flowgraph.term.process import TermOf
from flowgraph.work_item import NoPartError, NoSuchPartError

pytestmark = pytest.mark.command

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
WIDGET = relate(make_term("widget", "a word", ADDED), "is-a", "gadget")
STORY_TERM = make_term("story", "a work item", ADDED)


def never(*_: object) -> Never:
    """A read or a write of the record that an amend of a term never asks for."""
    raise AssertionError("an amend of a term loads the term and saves it")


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
        terms=TermStore(load, saved.append, lambda: [t.name for t in held], lambda _: None),
    )


def test_the_meaning_is_changed_and_the_write_says_so() -> None:
    said = amend_term_item("widget", "new", (), store([WIDGET], []))
    assert said == Written("amended widget\n", "chore: amend term widget in the record")


def test_the_term_is_saved_with_the_new_meaning_and_all_else_kept() -> None:
    saved: list[Term] = []
    amend_term_item("widget", "new", (), store([WIDGET], saved))
    assert saved == [Term("widget", "new", ADDED, is_a=("gadget",))]


def test_a_term_the_record_holds_none_of_is_not_found() -> None:
    with pytest.raises(TermNotFoundError):
        amend_term_item("widget", "new", (), store([], []))


def test_a_term_of_the_process_has_its_meaning_amended() -> None:
    saved: list[Term] = []
    amend_term_item("story", "new", (), store([STORY_TERM], saved))
    assert saved == [make_term("story", "new", ADDED)]


def test_a_blank_meaning_is_refused() -> None:
    with pytest.raises(EmptyPartError):
        amend_term_item("widget", " ", (), store([WIDGET], []))


def test_no_meaning_is_refused() -> None:
    with pytest.raises(NoPartError, match=re.escape("amend rewrites no part of widget: name one")):
        amend_term_item("widget", None, (), store([WIDGET], []))


def test_an_option_beside_the_meaning_is_refused() -> None:
    with pytest.raises(
        NoSuchPartError,
        match=re.escape("widget has no --title or --about: only --means amends a term"),
    ):
        amend_term_item("widget", "new", ("--title", "--about"), store([WIDGET], []))


def test_a_refused_side_of_a_term_of_the_process_saves_nothing() -> None:
    saved: list[Term] = []
    with pytest.raises(ProcessTermError):
        amend_term_item("story", None, (), store([STORY_TERM], saved), side=TermOf.PROJECT)
    assert saved == []


@pytest.mark.parametrize(
    ("text", "is_term"),
    [("widget", True), ("two-words", True), ("S-0001", False), ("T-1", False), ("f15", False)],
)
def test_a_term_name_is_told_from_an_id(text: str, is_term: bool) -> None:
    assert is_term_id(text) is is_term


def test_a_new_name_renames_the_term_instead_of_amending_its_meaning() -> None:
    held = [WIDGET, make_term("thing", "a thing", ADDED)]
    said = amend_term_item("widget", None, ("--name",), store(held, []), "gadget")
    assert said == Written(
        "renamed widget to gadget\n", "chore: rename term widget to gadget in the record"
    )


def test_a_meaning_beside_a_new_name_is_refused() -> None:
    with pytest.raises(NoSuchPartError, match="--means"):
        amend_term_item("widget", "new", ("--name",), store([WIDGET], []), "gadget")
