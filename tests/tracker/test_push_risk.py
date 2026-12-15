"""The criterion of S-0324, plan and push: a Risk has a counterpart of the type and the tag the
keys tracker.type-risk and tracker.tag-risk name, and a second push writes nothing."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Counterpart, ExternalName
from tests.tracker.pushed import run
from tests.tracker.risk_pushed import recorded

pytestmark = pytest.mark.command

# The tests that fail until a Risk has a counterpart; the Task that gives it takes the mark off.
COUNTERPART = pytest.mark.xfail(strict=True, reason="S-0324: a Risk has no counterpart yet")
# Mark of the test that fails until the verbs of the tracker no longer warn of the Risks left out.
WARNS = pytest.mark.xfail(strict=True, reason="S-0324: the verbs of the tracker still warn")
PLAN = ["tracker", "plan"]
PUSH = ["tracker", "push"]
AREA = ("Proj", "Proj\\Sprint 1")


@COUNTERPART
def test_the_plan_gives_the_risk_the_type_and_the_tag_of_its_keys(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    plan = run(PLAN, tmp_path, tracker)
    assert (
        plan.status,
        plan.err,
        "R-0001\tIssue\tTo Do\trisk\tProj\tProj\\Sprint 1\n" in plan.out,
    ) == (
        0,
        "",
        True,
    )


@COUNTERPART
def test_a_risk_with_no_type_refuses_the_plan_naming_the_key(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, keys="")
    plan = run(PLAN, tmp_path, tracker)
    assert (plan.status, "tracker.type-risk" in plan.err, plan.out) == (2, True, "")


@COUNTERPART
def test_a_risk_with_no_tag_prints_a_dash_and_is_not_refused(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, keys='"type-risk" = "Issue"\n')
    plan = run(PLAN, tmp_path, tracker)
    assert (plan.status, "R-0001\tIssue\tTo Do\t-\t" in plan.out) == (0, True)


@COUNTERPART
def test_the_push_creates_the_counterpart_of_each_risk_with_its_type_tag_title_and_text(
    tmp_path: Path,
) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    made = {each.title: each for each in tracker.created}
    assert made["The push is refused"] == Counterpart(
        "The push is refused", "Issue", "To Do", "risk", *AREA, ExternalName("AB#1"), "a free text"
    )
    assert made["A standalone event"].parent is None


@COUNTERPART
def test_the_push_names_each_risk_in_its_file(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    pushed = run(PUSH, tmp_path, tracker)
    shown = run(["show", "R-0001"], tmp_path, tracker).out
    assert ("R-0001\tAB#3\n" in pushed.out, "external name AB#3" in shown) == (True, True)


@COUNTERPART
def test_a_second_push_creates_nothing_steps_nothing_and_writes_no_file(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    files = {
        path: path.read_bytes() for path in (tmp_path / ".fgraph").rglob("*") if path.is_file()
    }
    made, stepped = len(tracker.created), len(tracker.stepped)
    again = run(PUSH, tmp_path, tracker)
    after = {
        path: path.read_bytes() for path in (tmp_path / ".fgraph").rglob("*") if path.is_file()
    }
    assert (again.status, again.out, again.err) == (0, "", "")
    assert (len(tracker.created), len(tracker.stepped), after) == (made, stepped, files)


@COUNTERPART
def test_what_a_risk_depends_on_and_what_was_filed_during_it_make_no_link(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    made = {each.title: each for each in tracker.created}
    assert (made["A bug"].parent, made["A story"].parent) == (None, ExternalName("AB#1"))
    assert made["The push is refused"].parent == ExternalName("AB#1")


@WARNS
@pytest.mark.parametrize("action", ["plan", "push", "drift", "pull"])
def test_a_verb_of_the_tracker_no_longer_warns_that_it_leaves_the_risks_out(
    tmp_path: Path, action: str
) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    said = run(["tracker", action], tmp_path, tracker)
    assert (said.status, "not implemented yet" in said.err) == (0, False)
