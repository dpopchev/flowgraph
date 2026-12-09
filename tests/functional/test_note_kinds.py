"""The criterion of S-0063: a decision and a deviation noted are listed under Knowledge by show."""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import Store
from flowgraph.store.queue import make_queue
from flowgraph.story import (
    StoryId,
    StoryNotFoundError,
    StoryState,
    story_detail,
    story_id_text,
    story_row,
)
from flowgraph.task import task_id_text
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CWD = Path("/work")
NOW = datetime(2026, 1, 1, tzinfo=UTC)
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
NOTES = [
    ["note", "S-0001", "--decision", "keep one store"],
    ["note", "S-0001", "--deviation", "the second task was dropped"],
]


def stored(argv: Sequence[str], saved: dict[str, StoryState]) -> Outcome:
    """Run the command in CWD on a record whose stories are the ones saved so far, by id."""

    def held(story_id: StoryId) -> StoryState:
        if story_id_text(story_id) not in saved:
            raise StoryNotFoundError(story_id)
        return saved[story_id_text(story_id)]

    return fgraph(
        argv,
        CWD,
        record=False,
        is_dir=lambda path: path == CWD / ".fgraph",
        open_store=lambda _: Store(
            find_work_item_rows=lambda kind: [
                story_row(story) for story in saved.values() if story.id.kind == kind
            ],
            load_work_item=held,
            find_work_item_detail=lambda story_id: story_detail(held(story_id)),
            find_task_ids=lambda: [
                task_id_text(task.id) for story in saved.values() for task in story.tasks
            ],
            save_work_item=lambda story: saved.__setitem__(story_id_text(story.id), story),
            load_queue=lambda: make_queue([]),
            save_queue=lambda _: None,
            find_changed_files=lambda: [],
            restore_files=lambda: None,
        ),
    )


def test_a_decision_and_a_deviation_noted_on_a_story_each_exit_with_zero() -> None:
    saved: dict[str, StoryState] = {}
    stored(ADD_STORY, saved)
    assert [stored(note, saved).status for note in NOTES] == [0, 0]


def test_a_decision_and_a_deviation_noted_on_a_story_are_listed_under_knowledge_by_show() -> None:
    saved: dict[str, StoryState] = {}
    stored(ADD_STORY, saved)
    for note in NOTES:
        stored(note, saved)
    assert stored(["show", "S-0001"], saved).out.endswith(
        "Tasks (0)\nKnowledge (2)\n"
        "  decision  2026-01-01 UTC  S-0001#1  keep one store\n"
        "  deviation  2026-01-01 UTC  S-0001#2  the second task was dropped\n"
    )
