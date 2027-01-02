"""The criterion of S-0409: `fgraph amend --external-name` replaces or takes back the external name
of a work item or a Feature, in every state.

Run end to end on a record in a temporary directory with a fake tracker; the items of the setup
are added before the tracker is named, so each may hold a name the tracker does not take.
"""

import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import files_of, runs
from tests.tracker.pushed import MAPPING, FakeTracker, run, token_line

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
WRONG = "Some title"
NAMED = ("--external-name", WRONG)
STORY = ["add", "story", "A story", *CRITERION]
FEATURE = ["add", "feature", "A feature", "--criterion", "a criterion"]
UNDER = [*STORY, "--parent", "F-0001"]
TASK = ["add", "task", "A task", "--parent", "S-0001", "--output", "a file"]
DONE = (
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
    ["complete", "S-0001", "--commit", "abc1234"],
)
BLOCK = ["block", "S-0001", "--reason", "waits", "--waiting-on", "developer"]
PUSH = ["tracker", "push"]
DEVIATED = ("--deviation", "its counterpart is another one")

# The id of the item holding the wrong name, the moves that give it its state, and what its
# amend needs beside the name.
STATES: dict[str, tuple[str, tuple[list[str], ...], tuple[str, ...]]] = {
    "backlog": ("S-0001", ([*STORY, *NAMED],), ()),
    "started": ("S-0001", ([*STORY, *NAMED], TASK, ["start", "S-0001"]), DEVIATED),
    "blocked": ("S-0001", ([*STORY, *NAMED], TASK, ["start", "S-0001"], BLOCK), DEVIATED),
    "completed": ("S-0001", ([*STORY, *NAMED], TASK, ["start", "S-0001"], *DONE), ()),
    "removed": ("S-0001", ([*STORY, *NAMED], ["remove", "S-0001", "--reason", "no"]), ()),
    "feature-backlog": ("F-0001", ([*FEATURE, *NAMED],), ()),
    "feature-started": ("F-0001", ([*FEATURE, *NAMED], UNDER, TASK, ["start", "F-0001"]), DEVIATED),
    "feature-completed": (
        "F-0001",
        ([*FEATURE, *NAMED], UNDER, TASK, ["start", "F-0001"], *DONE),
        (),
    ),
    "feature-removed": ("F-0001", ([*FEATURE, *NAMED], ["remove", "F-0001", "--reason", "no"]), ()),
}


def tracked(cwd: Path) -> None:
    """Name the tracker in the configuration of the record, once its items are added."""
    (cwd / ".fgraph" / "config.toml").write_text(MAPPING + token_line(cwd), encoding="utf-8")


def held(cwd: Path, item: str) -> dict[str, Any]:
    """What the file of the item of that id in the record holds."""
    return tomllib.loads((cwd / ".fgraph" / "items" / f"{item}.toml").read_text("utf-8"))


class TestAStoryInBacklogWhoseNameIsTakenBack:
    @pytest.fixture
    def tracker(self, tmp_path: Path) -> FakeTracker:
        runs(tmp_path, [*STORY, "--external-name", "AB#9"])
        tracked(tmp_path)
        return FakeTracker()

    @pytest.fixture
    def amended(self, tracker: FakeTracker, tmp_path: Path) -> str:
        return run(["amend", "S-0001", "--external-name", "none"], tmp_path, tracker).out

    def test_amend_prints_amended_and_the_id(self, amended: str) -> None:
        assert amended == "amended S-0001\n"

    def test_show_lists_no_external_name(
        self, amended: str, tracker: FakeTracker, tmp_path: Path
    ) -> None:
        assert "external name" not in run(["show", "S-0001"], tmp_path, tracker).out

    def test_the_next_push_creates_a_counterpart_and_prints_the_new_name(
        self, amended: str, tracker: FakeTracker, tmp_path: Path
    ) -> None:
        assert "S-0001\tAB#1\n" in run(PUSH, tmp_path, tracker).out


class TestAStoryGivenAName:
    @pytest.fixture
    def tracker(self, tmp_path: Path) -> FakeTracker:
        runs(tmp_path, [*STORY, "--external-name", "AB#9"], [*STORY, "--external-name", "AB#8"])
        tracked(tmp_path)
        return FakeTracker()

    def test_show_reads_the_name(self, tracker: FakeTracker, tmp_path: Path) -> None:
        run(["amend", "S-0001", "--external-name", "AB#123"], tmp_path, tracker)
        assert "external name AB#123" in run(["show", "S-0001"], tmp_path, tracker).out

    def test_the_name_it_holds_is_taken(self, tracker: FakeTracker, tmp_path: Path) -> None:
        outcome = run(["amend", "s-1", "--external-name", "AB#9"], tmp_path, tracker)
        assert (outcome.status, outcome.out) == (0, "amended S-0001\n")

    @pytest.mark.parametrize(
        ("name", "line"),
        [
            (
                WRONG,
                f'fgraph: error: external name "{WRONG}" is no counterpart of azure-devops, which '
                "takes AB# and a number",
            ),
            ("AB#8", "fgraph: error: AB#8 is already the external name of S-0002"),
            (" ", "fgraph: error: an external name is never blank: ' '"),
        ],
        ids=["no-counterpart", "held", "blank"],
    )
    def test_a_refused_name_writes_nothing(
        self, name: str, line: str, tracker: FakeTracker, tmp_path: Path
    ) -> None:
        before = files_of(tmp_path / ".fgraph")
        outcome = run(["amend", "S-0001", "--external-name", name], tmp_path, tracker)
        after = files_of(tmp_path / ".fgraph")
        assert (outcome.status, outcome.err.splitlines()[-1], after) == (2, line, before)


@pytest.mark.parametrize("state", STATES)
def test_a_push_refused_for_a_wrong_name_passes_after_the_amend(state: str, tmp_path: Path) -> None:
    item, moves, beside = STATES[state]
    runs(tmp_path, *moves)
    tracked(tmp_path)
    tracker = FakeTracker()
    refused = run(PUSH, tmp_path, tracker).status
    amended = run(["amend", item, "--external-name", "AB#5", *beside], tmp_path, tracker).out
    assert (refused, amended, run(PUSH, tmp_path, tracker).status) == (2, f"amended {item}\n", 0)


@pytest.mark.parametrize("state", STATES)
def test_every_state_takes_the_name_back(state: str, tmp_path: Path) -> None:
    item, moves, beside = STATES[state]
    runs(tmp_path, *moves)
    run(["amend", item, "--external-name", "none", *beside], tmp_path, FakeTracker())
    assert "external_name" not in held(tmp_path, item)


@pytest.mark.parametrize(
    ("state", "beside"),
    [
        ("completed", ("--title", "another")),
        ("completed", DEVIATED),
        ("removed", ("--about", "widget")),
        ("removed", DEVIATED),
        ("feature-completed", ("--title", "another")),
        ("feature-removed", ("--title", "another")),
    ],
)
def test_another_part_beside_the_name_of_an_ended_item_writes_nothing(
    state: str, beside: tuple[str, str], tmp_path: Path
) -> None:
    item, moves, _ = STATES[state]
    runs(tmp_path, ["add", "term", "widget", "--means", "a part"], *moves)
    before = files_of(tmp_path / ".fgraph")
    outcome = run(["amend", item, "--external-name", "AB#5", *beside], tmp_path, FakeTracker())
    assert (outcome.status, files_of(tmp_path / ".fgraph")) == (2, before)


def test_a_completed_story_takes_its_name_beside_a_term(tmp_path: Path) -> None:
    _, moves, _ = STATES["completed"]
    runs(tmp_path, ["add", "term", "widget", "--means", "a part"], *moves)
    parts = ("--external-name", "AB#5", "--about", "widget")
    run(["amend", "S-0001", *parts], tmp_path, FakeTracker())
    item = held(tmp_path, "S-0001")
    assert (item["external_name"], item["about"]) == ("AB#5", ["widget"])


def test_a_term_takes_no_external_name(tmp_path: Path) -> None:
    runs(tmp_path, ["add", "term", "widget", "--means", "a part"])
    outcome = run(["amend", "widget", "--external-name", "AB#5"], tmp_path, FakeTracker())
    assert "widget has no --external-name" in outcome.err
