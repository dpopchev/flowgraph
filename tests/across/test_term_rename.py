"""A term renamed: it and everything about it follow to the new name, or nothing is written."""

import re
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_item import TermExistsError
from flowgraph.across.term_remove import ProcessTermError
from flowgraph.across.term_rename import TermAboutStartedError, rename_term_item
from flowgraph.criterion import make_scenario
from flowgraph.feature import (
    FeatureState,
    blocked_feature,
    make_feature,
    started_feature,
)
from flowgraph.item.commands import Written
from flowgraph.knowledge import DECISION, KnowledgeLine
from flowgraph.parent import make_feature_id
from flowgraph.store.queue import make_queue
from flowgraph.store.store import FeatureStore, Store, TermStore
from flowgraph.story import STORY
from flowgraph.task import make_task, make_task_id
from flowgraph.term import Term, TermError, TermNotFoundError, make_term, relate
from flowgraph.work_item import (
    NoSuchPartError,
    WorkItemRow,
    WorkItemState,
    append_task,
    blocked_work_item,
    make_work_item,
    make_work_item_id,
    started_work_item,
)

pytestmark = pytest.mark.command

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
WIDGET = relate(relate(make_term("widget", "a word", ADDED), "is-a", "thing"), "part-of", "whole")
KIND = relate(make_term("kind", "a kind of widget", ADDED), "is-a", "widget")
PART = relate(make_term("part", "a part of widget", ADDED), "part-of", "widget")
THING = make_term("thing", "a thing", ADDED)
STORY_TERM = make_term("story", "a work item", ADDED)
LINE = KnowledgeLine(DECISION, "a thing decided", ADDED, about=("widget", "thing"))
SCENARIO = make_scenario("a state", "an action", "another state")
ITEM_ID = make_work_item_id(STORY, 1)
TASK = make_task(make_task_id(1), "a task title", "an output", "how", ADDED)
FEATURE_ID = make_feature_id(1)


def backlog(about: tuple[str, ...] = ("widget", "thing")) -> WorkItemState:
    """The Story S-0001 in Backlog with a Task, about those terms, one of its lines about widget."""
    made = make_work_item(ITEM_ID, "a title", SCENARIO, "", ADDED, about=about)
    return replace(append_task(made, TASK), knowledge=(LINE,))


def feature(about: tuple[str, ...] = ("widget",)) -> FeatureState:
    """The Feature F-0001 in Backlog, about those terms."""
    return make_feature(FEATURE_ID, "a title", ["a criterion"], "", ADDED, about)


@dataclass
class Held:
    """A record in memory: its terms, its work items and its Features, and what was written."""

    terms: list[Term]
    items: list[WorkItemState] = field(default_factory=list[WorkItemState])
    features: list[FeatureState] = field(default_factory=list[FeatureState])
    writes: list[str] = field(default_factory=list[str])

    def store(self) -> Store:
        """The store of the record, noting each write."""

        def load(name: str) -> Term:
            for term in self.terms:
                if term.name == name:
                    return term
            raise TermNotFoundError(name)

        def save_term(term: Term) -> None:
            self.writes.append(f"save {term.name}")
            self.terms = [each for each in self.terms if each.name != term.name] + [term]

        def delete(name: str) -> None:
            self.writes.append(f"delete {name}")
            self.terms = [each for each in self.terms if each.name != name]

        def save_item(item: WorkItemState) -> None:
            self.writes.append("save item")
            self.items = [item]

        def save_feature(saved: FeatureState) -> None:
            self.writes.append("save feature")
            self.features = [saved]

        def never(*_: object) -> Never:
            raise AssertionError("a rename reads and writes terms, items and Features alone")

        return Store(
            find_work_item_rows=lambda kind: [
                WorkItemRow("S-0001", "a title", "backlog", created=ADDED)
                for _ in self.items
                if kind is STORY
            ],
            load_work_item=lambda _: self.items[0],
            find_work_item_detail=never,
            find_task_ids=never,
            save_work_item=save_item,
            load_queue=lambda: make_queue([]),
            save_queue=never,
            find_changed_files=never,
            restore_files=never,
            features=FeatureStore(
                lambda _: self.features[0],
                save_feature,
                lambda: [f"F-{1:04d}" for _ in self.features],
            ),
            terms=TermStore(load, save_term, lambda: [t.name for t in self.terms], delete),
        )


def record(**kept: object) -> Held:
    """A record of widget, thing and its relations, an item and a Feature about widget."""
    held = Held([WIDGET, THING, KIND, PART], [backlog()], [feature()])
    return replace(held, **kept)


def renamed(held: Held, new: str = "gadget") -> Held:
    """The record after widget is renamed to new."""
    rename_term_item("widget", new, (), held.store())
    return held


def test_the_write_says_the_rename_and_its_message() -> None:
    said = rename_term_item("widget", "gadget", (), record().store())
    assert said == Written(
        "renamed widget to gadget\n", "chore: rename term widget to gadget in the record"
    )


def test_the_new_term_holds_the_meaning_day_and_relations_of_the_old() -> None:
    held = renamed(record())
    assert [t for t in held.terms if t.name == "gadget"] == [
        Term("gadget", "a word", ADDED, is_a=("thing",), part_of=("whole",))
    ]


def test_the_old_term_is_deleted() -> None:
    assert "widget" not in [t.name for t in renamed(record()).terms]


def test_a_kind_of_the_term_follows() -> None:
    held = renamed(record())
    assert [t.is_a for t in held.terms if t.name == "kind"] == [("gadget",)]


def test_a_part_of_the_term_follows() -> None:
    held = renamed(record())
    assert [t.part_of for t in held.terms if t.name == "part"] == [("gadget",)]


def test_an_item_about_the_term_follows_in_order() -> None:
    assert renamed(record()).items[0].about == ("gadget", "thing")


def test_a_knowledge_line_about_the_term_follows() -> None:
    assert renamed(record()).items[0].knowledge[0].about == ("gadget", "thing")


def test_a_feature_about_the_term_follows() -> None:
    assert renamed(record()).features[0].about == ("gadget",)


def test_a_term_the_record_holds_none_of_is_not_found() -> None:
    with pytest.raises(TermNotFoundError):
        rename_term_item("nothing", "gadget", (), record().store())


def test_an_option_beside_the_name_is_refused() -> None:
    with pytest.raises(NoSuchPartError, match="--means"):
        rename_term_item("widget", "gadget", ("--means",), record().store())


@pytest.mark.parametrize(("old", "new"), [("story", "gadget"), ("widget", "story")])
def test_a_term_of_the_process_old_or_new_is_refused(old: str, new: str) -> None:
    with pytest.raises(ProcessTermError, match=re.escape("it is a term of the process")):
        rename_term_item(old, new, (), Held([WIDGET, STORY_TERM]).store())


def test_a_name_the_record_holds_is_refused() -> None:
    with pytest.raises(TermExistsError):
        rename_term_item("widget", "thing", (), record().store())


@pytest.mark.parametrize("new", ["Gadget", "S-0001", "f15"])
def test_a_name_that_is_no_term_name_is_refused(new: str) -> None:
    with pytest.raises(TermError):
        rename_term_item("widget", new, (), record().store())


def started_item() -> WorkItemState:
    """The Story S-0001 started, about widget."""
    return started_work_item(backlog(), ADDED)


@pytest.mark.parametrize(
    "held",
    [
        record(items=[started_item()]),
        record(items=[blocked_work_item(started_item(), "why", "who", ADDED)]),
        record(features=[started_feature(feature(), ADDED)]),
        record(features=[blocked_feature(started_feature(feature(), ADDED), "why", "who", ADDED)]),
        record(items=[replace(started_item(), about=())]),
    ],
    ids=["item", "blocked item", "feature", "blocked feature", "line only"],
)
def test_a_started_item_about_the_term_refuses_the_rename_writing_nothing(held: Held) -> None:
    with pytest.raises(
        TermAboutStartedError, match=r"^widget cannot be renamed: \S+ is started and names it$"
    ):
        rename_term_item("widget", "gadget", (), held.store())
    assert held.writes == []


@pytest.mark.parametrize("new", ["thing", "story", "Gadget"])
def test_a_refused_rename_writes_nothing(new: str) -> None:
    held = record()
    with pytest.raises((TermExistsError, ProcessTermError, TermError)):
        rename_term_item("widget", new, (), held.store())
    assert held.writes == []
