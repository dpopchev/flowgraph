"""A release names each Story an earlier release let through that still holds no answer."""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.commit import ReleaseSteps, Said, WorkTree
from flowgraph.development.release import release_trunk
from flowgraph.development.steps import NO_LANDING
from flowgraph.record import make_config
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemDetail, WorkItemId, WorkItemRow, work_item_id_text

pytestmark = pytest.mark.command

TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TAGGED = datetime(2026, 1, 5, tzinfo=UTC)
BEFORE = datetime(2026, 1, 4, tzinfo=UTC)
AFTER = datetime(2026, 1, 6, tzinfo=UTC)
HEAD = "4c2e1d0"
TAG = "fgraph release --yes is run"
LINE = (
    "S-0001 Tag the release was let through by an earlier release with no answer: "
    "keep the answer with fgraph verify S-0001 --yes TEXT or --no TEXT\n"
)


def never(*_: object) -> Never:
    """A read, a write or a git step that a release never asks for."""
    raise AssertionError("a release reads the rows of the work items and the tags alone")


def row(
    item: str, completed: datetime = BEFORE, verified: str = "", title: str = "Tag the release"
) -> WorkItemRow:
    """A work item as its row, completed before the tag and with no answer by default."""
    return WorkItemRow(
        item, title, "completed", created=CREATED, completed=completed, verified=verified
    )


NEW = {"S": [row("S-0002", AFTER, "yes")]}


def store(rows: Mapping[str, Sequence[WorkItemRow]], whens: Mapping[str, str]) -> Store:
    """The store of a record holding the rows; the When of each item is `an action` unless named."""

    def find_work_item_detail(item_id: WorkItemId) -> WorkItemDetail:
        text = work_item_id_text(item_id)
        return WorkItemDetail(text, "Tag", "completed", "", [], when=whens.get(text, "an action"))

    return Store(
        find_work_item_rows=lambda kind: list(rows.get(kind.prefix, ())),
        load_work_item=never,
        find_work_item_detail=find_work_item_detail,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def work_tree(steps: list[object], tags: Sequence[str] = ("v0.1.0",)) -> WorkTree:
    """A work tree on main with the tags, noting each tag it makes."""

    def make_tag(tag: str, message: str, branch: str) -> str:
        steps.append(tag)
        return HEAD

    return WorkTree(
        path=TOP,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: "main",
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        landing=replace(NO_LANDING, upstream=lambda _: ("origin", "refs/heads/main")),
        release=ReleaseSteps(
            find_tags=lambda _: list(tags),
            holds_commit=lambda _, commit: None,
            tagged_at=lambda _: TAGGED,
            make_tag=make_tag,
            push_tag=never,
            commits_since=lambda _: 0,
        ),
    )


def run(
    rows: Mapping[str, Sequence[WorkItemRow]],
    whens: Mapping[str, str],
    *,
    yes: bool,
    tags: Sequence[str] = ("v0.1.0",),
) -> tuple[Said, list[object]]:
    """Release the record; what it said and the tags it made."""
    steps: list[object] = []
    said = release_trunk(
        None, store(rows, whens), RECORD, lambda _: work_tree(steps, tags), make_config(""), yes=yes
    )
    return said, steps


GIVEN = {"S": [row("S-0001"), *NEW["S"]]}
WHENS = {"S-0001": TAG}


def test_the_plan_names_the_story_by_id_title_and_command() -> None:
    said, _ = run(GIVEN, WHENS, yes=False)
    assert LINE in said.out


def test_the_plan_tags_nothing() -> None:
    _, steps = run(GIVEN, WHENS, yes=False)
    assert steps == []


def test_the_run_that_tags_prints_the_same_line() -> None:
    said, _ = run(GIVEN, WHENS, yes=True)
    assert LINE in said.out


def test_the_run_that_tags_is_not_refused_and_tags() -> None:
    said, steps = run(GIVEN, WHENS, yes=True)
    assert (said.status, steps) == (0, ["v0.2.0"])


def test_the_line_of_an_earlier_release_holds_no_is_verified() -> None:
    said, _ = run(GIVEN, WHENS, yes=True)
    assert "is verified" not in said.out


@pytest.mark.parametrize("answer", ["yes", "no"])
def test_a_story_with_an_answer_is_not_named(answer: str) -> None:
    said, _ = run({"S": [row("S-0001", verified=answer), *NEW["S"]]}, WHENS, yes=True)
    assert "S-0001" not in said.out


@pytest.mark.parametrize(
    ("rows", "whens"),
    [
        ({"S": [row("S-0001"), *NEW["S"]]}, {"S-0001": "fgraph release --dry is run"}),
        ({"B": [row("B-0001")], **NEW}, {"B-0001": TAG}),
        ({"U": [row("U-0001")], **NEW}, {"U-0001": TAG}),
        ({"B": [row("B-0001")], **NEW}, {}),
        ({"U": [row("U-0001")], **NEW}, {}),
    ],
    ids=[
        "a-story-of-another-when",
        "a-bug-of-the-release",
        "an-upkeep-of-the-release",
        "a-bug",
        "an-upkeep",
    ],
)
def test_an_item_that_is_not_such_a_story_is_not_named(
    rows: Mapping[str, Sequence[WorkItemRow]], whens: Mapping[str, str]
) -> None:
    said, _ = run(rows, whens, yes=False)
    assert "let through by an earlier release" not in said.out


def test_a_story_completed_since_the_tag_keeps_its_line_of_today_and_gets_no_new_one() -> None:
    said, _ = run({"S": [row("S-0001", AFTER)]}, WHENS, yes=True)
    assert said.out == (
        f"tagged v0.2.0 at {HEAD}\n"
        "S-0001 is verified on the run of v0.2.0: keep the answer with "
        "fgraph verify S-0001 --yes TEXT or --no TEXT\n"
    )


def test_a_record_with_no_tag_names_none() -> None:
    said, _ = run({"S": [row("S-0001")]}, WHENS, yes=False, tags=())
    assert "let through by an earlier release" not in said.out
