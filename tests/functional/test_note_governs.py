"""The criterion of S-0076: fgraph about a file lists the lines noted with --governs first."""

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
NOTE = ["note", "S-0001", "--decision", "keep it flat", "--governs", "src/model.py"]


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


def test_a_decision_noted_with_governs_exits_with_zero() -> None:
    saved: dict[str, StoryState] = {}
    stored(ADD_STORY, saved)
    assert stored(NOTE, saved).status == 0


def test_about_the_governed_path_lists_the_line_first_with_the_id_of_the_story() -> None:
    saved: dict[str, StoryState] = {}
    stored(ADD_STORY, saved)
    stored(NOTE, saved)
    assert stored(["about", "src/model.py"], saved).out == (
        "Governed by\n  decision  2026-01-01 UTC  S-0001#1  keep it flat\n"
    )
