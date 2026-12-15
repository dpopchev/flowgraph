"""The criterion of writing a Task: once added to a Story, `fgraph show` lists it inside it."""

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
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]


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


class TestATaskAddedToAStoryInBacklog:
    @pytest.fixture
    def added(self) -> tuple[Outcome, Outcome]:
        """The outcome of adding a Task to the one Story of a record, then of showing the Story."""
        saved: dict[str, StoryState] = {}
        stored(ADD_STORY, saved)
        return stored(ADD_TASK, saved), stored(["show", "S-0001"], saved)

    def test_add_exits_with_zero(self, added: tuple[Outcome, Outcome]) -> None:
        assert added[0].status == 0

    def test_add_names_the_task_and_its_story(self, added: tuple[Outcome, Outcome]) -> None:
        assert added[0].out == "added T-0001 to S-0001\n"

    def test_show_lists_the_task_inside_the_story(self, added: tuple[Outcome, Outcome]) -> None:
        assert added[1].out == (
            "S-0001  a title\n"
            "  bucket       backlog\n"
            "  given        a state\n"
            "  when         an action\n"
            "  then         another\n"
            "Tasks (1)\n"
            "  T-0001  a task title\n"
            "    expected output  an output\n"
        )


def test_show_lists_the_descriptions_of_a_story_and_its_task() -> None:
    saved: dict[str, StoryState] = {}
    stored([*ADD_STORY, "--description", "why"], saved)
    stored([*ADD_TASK, "--description", "how"], saved)
    assert stored(["show", "S-0001"], saved).out == (
        "S-0001  a title\n"
        "  bucket       backlog\n"
        "  description  why\n"
        "  given        a state\n"
        "  when         an action\n"
        "  then         another\n"
        "Tasks (1)\n"
        "  T-0001  a task title\n"
        "    expected output  an output\n"
        "    description      how\n"
    )


def changed(argv: Sequence[str], old: str, new: str) -> list[str]:
    """The arguments with one word replaced."""
    return [new if word == old else word for word in argv]


class TestATaskAddedToAStoryTheRecordDoesNotHold:
    @pytest.fixture
    def outcome(self) -> Outcome:
        saved: dict[str, StoryState] = {}
        stored(ADD_STORY, saved)
        return stored(changed(ADD_TASK, "S-0001", "S-0002"), saved)

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_story(self, outcome: Outcome) -> None:
        assert outcome.err.endswith("fgraph: error: no Story S-0002 in the record\n")


class TestATaskAddedToAParentThatIsNoStory:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored(changed(ADD_TASK, "S-0001", "X-0001"), {})

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_parent(self, outcome: Outcome) -> None:
        assert outcome.err.endswith(
            "fgraph: error: 'X-0001' is no Story, Upkeep, Bug, Spike or Risk id\n"
        )


class TestATaskAddedWithABlankOutput:
    @pytest.fixture
    def outcome(self) -> Outcome:
        saved: dict[str, StoryState] = {}
        stored(ADD_STORY, saved)
        return stored(changed(ADD_TASK, "an output", " "), saved)

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_blank_part(self, outcome: Outcome) -> None:
        assert outcome.err.endswith("fgraph: error: output is empty\n")


class TestAStoryShownThatTheRecordDoesNotHold:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored(["show", "S-0002"], {})

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_story(self, outcome: Outcome) -> None:
        assert outcome.err.endswith("fgraph: error: no Story S-0002 in the record\n")


class TestATaskShownThatTheRecordDoesNotHold:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored(["show", "T-0001"], {})

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_id(self, outcome: Outcome) -> None:
        assert outcome.err.endswith("fgraph: error: no Task T-0001 in the record\n")
