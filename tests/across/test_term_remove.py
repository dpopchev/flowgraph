"""A term removed by its name: free ones are removed, named ones refused, the first cause told."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_remove import ProcessTermError, TermNamedError, remove_term_item
from flowgraph.development.scope import OutOfScopeError, Scope, within
from flowgraph.item.commands import Written
from flowgraph.knowledge import KnowledgeRow
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store, TermStore
from flowgraph.story import STORY, make_story_id
from flowgraph.term import Term, TermNotFoundError, make_term, relate
from flowgraph.work_item import WorkItemDetail, WorkItemRow

pytestmark = pytest.mark.command

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
WIDGET = make_term("widget", "a word nothing uses", ADDED)
GADGET = make_term("gadget", "a word another names", ADDED)
STORY_TERM = make_term("story", "a work item", ADDED)
ROW = WorkItemRow("S-0001", "a title", "backlog", created=ADDED)
LINE = KnowledgeRow("finding", ADDED, "a thing learned", about=["widget"])


def never(*_: object) -> Never:
    """A read or a write of the record that a removal never asks for."""
    raise AssertionError("a removal reads the terms, the items and the lines, and writes no more")


def store(held: list[Term], removed: list[str], detail: WorkItemDetail | None = None) -> Store:
    """The store of a record holding those terms and at most one Story; it notes a removal."""

    def load(name: str) -> Term:
        for term in held:
            if term.name == name:
                return term
        raise TermNotFoundError(name)

    return Store(
        find_work_item_rows=lambda kind: [ROW] if detail and kind is STORY else [],
        load_work_item=never,
        find_work_item_detail=lambda _: detail or never(),
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        terms=TermStore(load, never, lambda: [t.name for t in held], removed.append),
    )


def story(**kept: object) -> WorkItemDetail:
    """The Story S-0001, about the term widget unless it says otherwise."""
    return replace(WorkItemDetail("S-0001", "a title", "backlog", "", [], about=["widget"]), **kept)


def test_a_term_nothing_names_is_removed_and_the_write_says_so() -> None:
    removed: list[str] = []
    said = remove_term_item("widget", "gone", store([WIDGET], removed))
    assert said == Written("removed widget\n", "chore: remove term widget: gone in the record")


def test_a_term_nothing_names_is_deleted_from_the_store() -> None:
    removed: list[str] = []
    remove_term_item("widget", "gone", store([WIDGET], removed))
    assert removed == ["widget"]


def test_a_term_that_names_others_is_removed() -> None:
    removed: list[str] = []
    remove_term_item(
        "widget", "gone", store([relate(WIDGET, "part-of", "gadget"), GADGET], removed)
    )
    assert removed == ["widget"]


def test_a_term_the_record_holds_none_of_is_not_found() -> None:
    with pytest.raises(TermNotFoundError):
        remove_term_item("widget", "gone", store([], []))


def test_an_item_about_the_term_refuses_the_removal() -> None:
    with pytest.raises(
        TermNamedError, match=re.escape("widget cannot be removed: S-0001 is about it")
    ):
        remove_term_item("widget", "gone", store([WIDGET], [], story()))


def test_a_knowledge_line_about_the_term_refuses_the_removal() -> None:
    held = story(about=[], knowledge=[LINE])
    with pytest.raises(
        TermNamedError,
        match=re.escape("widget cannot be removed: a knowledge line of S-0001 is about it"),
    ):
        remove_term_item("widget", "gone", store([WIDGET], [], held))


def test_a_term_that_is_part_of_it_refuses_the_removal() -> None:
    held = [relate(WIDGET, "part-of", "gadget"), GADGET]
    with pytest.raises(
        TermNamedError, match=re.escape("gadget cannot be removed: widget is part-of it")
    ):
        remove_term_item("gadget", "gone", store(held, []))


def test_a_term_that_is_a_kind_of_it_refuses_the_removal() -> None:
    held = [relate(WIDGET, "is-a", "gadget"), GADGET]
    with pytest.raises(TermNamedError, match=re.escape("gadget cannot be removed: widget is-a it")):
        remove_term_item("gadget", "gone", store(held, []))


def test_a_term_of_the_process_refuses_the_removal() -> None:
    with pytest.raises(
        ProcessTermError, match=re.escape("story cannot be removed: it is a term of the process")
    ):
        remove_term_item("story", "gone", store([STORY_TERM], []))


def test_the_first_cause_alone_is_told() -> None:
    held = story(knowledge=[LINE])
    with pytest.raises(TermNamedError, match=re.escape("S-0001 is about it")):
        remove_term_item("widget", "gone", store([WIDGET], [], held))


@pytest.mark.parametrize("held", [[STORY_TERM], [WIDGET]], ids=["process", "named"])
def test_a_refused_removal_deletes_nothing(held: list[Term]) -> None:
    removed: list[str] = []
    with pytest.raises((TermNamedError, ProcessTermError)):
        remove_term_item(
            held[0].name, "gone", store(held, removed, story(about=["story", "widget"]))
        )
    assert removed == []


BRANCH = "wi/S-0001-a-slug"
OWNER = Scope(BRANCH, make_story_id(1))


def test_a_term_removed_on_the_branch_of_a_work_item_is_refused_naming_its_owner() -> None:
    removed: list[str] = []
    with pytest.raises(
        OutOfScopeError,
        match=rf"^widget is not removed here: the branch {BRANCH} writes S-0001 alone$",
    ):
        within(store([WIDGET], removed), lambda: OWNER, never).terms.delete_term("widget")


def test_a_term_refused_on_a_branch_is_not_deleted() -> None:
    removed: list[str] = []
    with pytest.raises(OutOfScopeError):
        within(store([WIDGET], removed), lambda: OWNER, never).terms.delete_term("widget")
    assert removed == []


def test_a_branch_no_work_item_owns_deletes_a_term() -> None:
    removed: list[str] = []
    within(store([WIDGET], removed), lambda: None, never).terms.delete_term("widget")
    assert removed == ["widget"]
