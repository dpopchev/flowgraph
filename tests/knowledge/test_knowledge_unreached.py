"""The unreached lines: the live standing lines of finished items that govern no file, no term."""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.across.knowledge_unreached import pending_items, unreached_entries, unreached_text
from flowgraph.criterion import evidence_written
from flowgraph.feature import FeatureNotFoundError, FeatureState, make_feature
from flowgraph.feature.moves import completed_feature, removed_feature, started_feature
from flowgraph.parent import FeatureId, feature_id_text, make_feature_id
from flowgraph.store.store import STORY, FeatureStore, Store
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.model

NOW = datetime(2026, 1, 1, tzinfo=UTC)
NONE_LINE = "no unreached live standing lines in the record\n"


def entry(
    item: str = "S-0001",
    mark: str = "standing",
    governs: list[str] | None = None,
    about: list[str] | None = None,
    ref: str = "S-0001#1",
) -> KnowledgeEntry:
    """A decision of the item under the ref, with the mark, the files and the terms given."""
    return KnowledgeEntry(
        item,
        "decision",
        NOW,
        "a text",
        about=about or [],
        governs=governs or [],
        mark=mark,
        ref=ref,
    )


def row(number: int, state: str) -> WorkItemRow:
    """The Story S-000N in that state."""
    return WorkItemRow(f"S-{number:04d}", "a title", state, created=NOW)


def feature(number: int) -> FeatureState:
    """The Feature F-000N in Backlog, with no work item."""
    return make_feature(make_feature_id(number), "a title", ["a criterion"], "", NOW)


FEATURES = {
    1: feature(1),
    2: started_feature(feature(2), NOW),
    3: completed_feature(started_feature(feature(3), NOW), NOW, evidence_written("abc1234")),
    4: removed_feature(feature(4), "a reason", NOW),
}
ROWS = [
    row(1, "backlog"),
    row(2, "started"),
    row(3, "blocked"),
    row(4, "completed"),
    row(5, "removed"),
]


def never(*_: object) -> Never:
    """A read or a write of the record that the view never asks for."""
    raise AssertionError("the view reads the rows of the work items and the Features")


def held(feature_id: FeatureId) -> FeatureState:
    """The Feature of the id."""
    found = {feature_id_text(f.id): f for f in FEATURES.values()}.get(feature_id_text(feature_id))
    if found is None:
        raise FeatureNotFoundError(feature_id)
    return found


def pending() -> frozenset[str]:
    """The pending items of a store of five work items and four Features."""
    store = Store(
        find_work_item_rows=lambda kind: ROWS if kind == STORY else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(
            held, never, lambda: [feature_id_text(f.id) for f in FEATURES.values()]
        ),
    )
    return pending_items(store)


def test_a_standing_entry_of_a_completed_item_with_neither_is_kept() -> None:
    assert unreached_entries([entry()], frozenset()) == [entry()]


def test_an_entry_of_a_pending_item_is_left_out() -> None:
    assert unreached_entries([entry()], frozenset({"S-0001"})) == []


def test_an_entry_that_governs_a_file_is_left_out() -> None:
    assert unreached_entries([entry(governs=["src/gate.py"])], frozenset()) == []


def test_an_entry_about_a_term_is_left_out() -> None:
    assert unreached_entries([entry(about=["gate"])], frozenset()) == []


def test_an_entry_with_no_mark_is_left_out() -> None:
    assert unreached_entries([entry(mark="")], frozenset()) == []


def test_an_open_entry_is_left_out() -> None:
    assert unreached_entries([entry(mark="open")], frozenset()) == []


def test_the_order_given_is_kept() -> None:
    second, first = entry(ref="S-0001#2"), entry(ref="S-0001#1")
    assert unreached_entries([second, first], frozenset()) == [second, first]


def test_the_text_of_none_is_the_one_line() -> None:
    assert unreached_text([], None, None) == NONE_LINE


def test_the_text_of_an_entry_names_its_ref() -> None:
    assert "S-0001#1" in unreached_text([entry()], None, None)


def test_a_work_item_in_backlog_is_pending() -> None:
    assert "S-0001" in pending()


def test_a_started_work_item_is_pending() -> None:
    assert "S-0002" in pending()


def test_a_blocked_work_item_is_pending() -> None:
    assert "S-0003" in pending()


def test_a_completed_work_item_is_not_pending() -> None:
    assert "S-0004" not in pending()


def test_a_removed_work_item_is_not_pending() -> None:
    assert "S-0005" not in pending()


def test_a_feature_in_backlog_is_pending() -> None:
    assert "F-0001" in pending()


def test_a_started_feature_is_pending() -> None:
    assert "F-0002" in pending()


def test_a_completed_feature_is_not_pending() -> None:
    assert "F-0003" not in pending()


def test_a_removed_feature_is_not_pending() -> None:
    assert "F-0004" not in pending()
