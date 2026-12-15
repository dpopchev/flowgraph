"""The criterion of a Story, a Bug and a Spike in show and brief prints what it printed before."""

import json

import pytest

from flowgraph.brief.document import brief_json
from flowgraph.brief.model import Brief
from flowgraph.status import show_text
from flowgraph.status.show_document import work_item_json
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

STORY = WorkItemDetail("S-0001", "a story", "started", "", [], given="g1\ng2", when="w", then="t")
BUG = WorkItemDetail(
    "B-0001",
    "a bug",
    "started",
    "",
    [],
    observed="o",
    expected="e",
    steps="s1\ns2\ns3",
    seen_on="v1",
)
SPIKE = WorkItemDetail(
    "Q-0001", "a spike", "completed", "", [], hypothesis="h", decision="d", answer="a"
)

NONE: dict[str, str | None] = dict.fromkeys(
    (
        "given",
        "when",
        "then",
        "observed",
        "expected",
        "steps",
        "seen_on",
        "test",
        "hypothesis",
        "decision",
        "answer",
        "trigger",
        "impact",
        "response",
        "invariants",
        "cases",
        "options",
        "measures",
    )
)
STORY_PARTS = {**NONE, "given": "g1\ng2", "when": "w", "then": "t"}
BUG_PARTS = {
    **NONE,
    "observed": "o",
    "expected": "e",
    "steps": "s1\ns2\ns3",
    "seen_on": "v1",
}
SPIKE_PARTS = {**NONE, "hypothesis": "h", "decision": "d", "answer": "a"}

UNDER = " " * 15


def brief_of(detail: WorkItemDetail) -> str:
    return brief_json(Brief(detail, None, None, None, (), ()))


@pytest.mark.parametrize(
    ("detail", "text"),
    [
        (
            STORY,
            "S-0001  a story\n  bucket       in-progress\n"
            f"  given        g1\n{UNDER}g2\n  when         w\n  then         t\nTasks (0)\n",
        ),
        (
            BUG,
            "B-0001  a bug\n  bucket       in-progress\n"
            "  observed     o\n  expected     e\n"
            f"  steps        s1\n{UNDER}s2\n{UNDER}s3\n  seen on      v1\nTasks (0)\n",
        ),
        (
            SPIKE,
            "Q-0001  a spike\n  bucket       completed\n"
            "  hypothesis   h\n  decision     d\n  answer       a\nTasks (0)\n",
        ),
    ],
    ids=["story", "bug", "spike"],
)
def test_the_text_of_show_is_as_before(detail: WorkItemDetail, text: str) -> None:
    assert show_text(detail) == text


@pytest.mark.parametrize(
    ("detail", "parts"),
    [(STORY, STORY_PARTS), (BUG, BUG_PARTS), (SPIKE, SPIKE_PARTS)],
    ids=["story", "bug", "spike"],
)
def test_the_json_of_show_holds_the_ten_parts_as_before(
    detail: WorkItemDetail, parts: dict[str, str | None]
) -> None:
    assert json.loads(work_item_json(detail))["criterion"] == parts


@pytest.mark.parametrize(
    ("detail", "parts"),
    [(STORY, STORY_PARTS), (BUG, BUG_PARTS), (SPIKE, SPIKE_PARTS)],
    ids=["story", "bug", "spike"],
)
def test_the_json_of_the_brief_holds_the_ten_parts_as_before(
    detail: WorkItemDetail, parts: dict[str, str | None]
) -> None:
    assert json.loads(brief_of(detail))["criterion"] == parts
