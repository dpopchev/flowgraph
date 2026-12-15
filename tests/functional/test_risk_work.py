"""The criterion of S-0326: fgraph amend, note and remove take a Risk, run on a temporary record."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, files_of, runs

pytestmark = pytest.mark.functional

RISK = ("add", "risk", "The push of main is refused", "--trigger", "land exits 1")
TERM = ("add", "term", "lane", "--means", "a path of work")
FEATURE = ("add", "feature", "A feature", "--criterion", "it holds")
STORY = ("add", "story", "A story", "--given", "a", "--when", "b", "--then", "c", "--about", "lane")
SHOWN = ("show", "R-0001")


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a term, a Feature, a Story and a Risk under the Feature."""
    risk = (*RISK, "--impact", "main lags", "--parent", "F-0001", "--about", "lane")
    runs(tmp_path, TERM, FEATURE, STORY, risk)
    return tmp_path


def error_of(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def test_amend_rewrites_the_title_the_parts_the_complexity_and_the_terms(held: Path) -> None:
    parts = ("--trigger", "land exits 2", "--impact", "the push lags", "--response", "read it")
    text = ("--title", "The push is refused", "--description", "a note", "--complexity", "low")
    runs(held, ("add", "term", "gate", "--means", "a check"))
    amended = fgraph(("amend", "R-0001", *text, *parts, "--about", "gate"), held)
    shown = fgraph(SHOWN, held)
    assert (amended, shown.out) == (
        Outcome(0, "amended R-0001\n", ""),
        "R-0001  The push is refused\n"
        "  bucket       backlog\n"
        "  parent       F-0001\n"
        "  description  a note\n"
        "  about        gate\n"
        "  complexity   low\n"
        "  trigger      land exits 2\n"
        "  impact       the push lags\n"
        "  response     read it\n"
        "Tasks (0)\n",
    )


@pytest.mark.parametrize(
    ("option", "said"),
    [("--trigger", "trigger is empty"), ("--impact", "impact is empty")],
    ids=["trigger", "impact"],
)
def test_amend_of_a_risk_with_a_blank_part_is_refused_and_writes_nothing(
    option: str, said: str, held: Path
) -> None:
    before = files_of(held / ".fgraph")
    refused = fgraph(("amend", "R-0001", option, " "), held)
    assert (error_of(refused), refused.out, files_of(held / ".fgraph")) == (
        (2, f"fgraph: error: {said}"),
        "",
        before,
    )


def test_amend_of_a_risk_with_a_blank_response_clears_it(held: Path) -> None:
    runs(held, ("amend", "R-0001", "--response", "read it"))
    cleared = fgraph(("amend", "R-0001", "--response", ""), held)
    assert (cleared.status, "response" in fgraph(SHOWN, held).out) == (0, False)


@pytest.mark.parametrize(
    ("option", "said"),
    [
        (("--given", "g"), "R-0001 has no given, when or then: it states a trigger and an impact"),
        (("--hypothesis", "h"), "R-0001 has no hypothesis, options or measures: it states"),
        (("--steps", "s"), "R-0001 has no observed, expected, steps or seen_on: it states"),
        (("--realizes", "1"), "R-0001 has no realizes: a Risk realizes no criterion"),
    ],
    ids=["given", "hypothesis", "steps", "realizes"],
)
def test_amend_of_a_risk_given_a_part_of_another_kind_is_refused(
    option: Sequence[str], said: str, held: Path
) -> None:
    before = files_of(held / ".fgraph")
    refused = fgraph(("amend", "R-0001", *option), held)
    assert (refused.status, said in refused.err, files_of(held / ".fgraph")) == (2, True, before)


def test_amend_of_a_story_given_a_trigger_is_refused(held: Path) -> None:
    refused = fgraph(("amend", "S-0001", "--trigger", "t"), held)
    assert (refused.status, "S-0001 has no trigger, impact or response" in refused.err) == (2, True)


def test_amend_depends_on_names_the_story_a_risk_waits_for_and_none_frees_it(held: Path) -> None:
    waits = fgraph(("amend", "R-0001", "--depends-on", "S-0001"), held)
    shown = "  depends on   S-0001 (backlog)\n" in fgraph(SHOWN, held).out
    freed = fgraph(("amend", "R-0001", "--depends-on", "none"), held)
    assert (waits.status, shown, freed.status, "depends on" in fgraph(SHOWN, held).out) == (
        0,
        True,
        0,
        False,
    )


def test_add_risk_depends_on_names_the_story_it_waits_for_and_show_prints_it(held: Path) -> None:
    added = fgraph((*RISK, "--impact", "i", "--about", "lane", "--depends-on", "S-0001"), held)
    shown = fgraph(("show", "R-0002"), held)
    assert (added, "  depends on   S-0001 (backlog)\n" in shown.out) == (
        Outcome(0, "added R-0002\n", ""),
        True,
    )


@pytest.mark.parametrize("named", ["R-0001", "F-0001", "S-0009"], ids=["risk", "feature", "absent"])
def test_a_risk_depends_on_no_risk_no_feature_and_no_item_the_record_lacks(
    named: str, held: Path
) -> None:
    before = files_of(held / ".fgraph")
    amended = fgraph(("amend", "R-0001", "--depends-on", named), held)
    added = fgraph((*RISK, "--impact", "i", "--depends-on", named), held)
    assert (amended.status, added.status, files_of(held / ".fgraph")) == (2, 2, before)


def test_add_risk_about_no_term_warns_as_the_other_kinds_do(tmp_path: Path) -> None:
    added = fgraph((*RISK, "--impact", "i"), tmp_path)
    assert added == Outcome(
        0,
        "added R-0001\n",
        "fgraph: warning: R-0001 is about no term: tag it with fgraph amend R-0001 --about TERM\n",
    )


@pytest.mark.parametrize("kind", ["finding", "decision", "deviation"])
def test_note_adds_a_line_to_a_risk_and_show_prints_it(kind: str, held: Path) -> None:
    noted = fgraph(("note", "R-0001", f"--{kind}", "a fact"), held)
    line = f"Knowledge (1)\n  {kind}  2026-01-01 UTC  R-0001#1  a fact\n"
    assert (noted.out, fgraph(SHOWN, held).out.endswith(line)) == ("noted R-0001\n", True)


def test_note_of_a_progress_line_on_a_risk_is_taken(held: Path) -> None:
    noted = fgraph(("note", "R-0001", "--progress", "a step"), held)
    assert (noted.status, noted.out, noted.err) == (0, "noted R-0001\n", "")


def test_knowledge_warns_of_the_risk_whose_line_it_leaves_out(held: Path) -> None:
    runs(held, ("note", "R-0001", "--finding", "a fact"))
    listed = fgraph(("knowledge",), held)
    assert (listed.status, listed.err) == (
        0,
        "[WARN] not implemented yet: fgraph knowledge of a Risk: R-0001 is left out\n",
    )


def test_place_and_show_of_a_line_of_a_risk_say_it_is_not_read_yet(held: Path) -> None:
    runs(held, ("note", "R-0001", "--finding", "a fact"))
    placed = fgraph(("place", "R-0001#1", "--side", "project"), held)
    shown = fgraph(("show", "R-0001#1"), held)
    nothing = "nothing is done with R-0001#1"
    assert (error_of(placed), (shown.status, shown.out, shown.err)) == (
        (2, f"fgraph: error: fgraph place does not take a Risk yet: {nothing}"),
        (0, "", f"[WARN] not implemented yet: fgraph show of a line of a Risk: {nothing}\n"),
    )


def test_remove_with_a_reason_removes_a_risk_and_a_second_remove_or_edit_is_refused(
    held: Path,
) -> None:
    removed = fgraph(("remove", "R-0001", "--reason", "filed twice"), held)
    shown = fgraph(SHOWN, held)
    before = files_of(held / ".fgraph")
    again = fgraph(("remove", "R-0001", "--reason", "again"), held)
    edited = fgraph(("amend", "R-0001", "--title", "A new title"), held)
    reason = "  bucket       removed\n  parent       F-0001\n  reason       filed twice\n"
    said = (2, "fgraph: error: R-0001 is removed already")
    assert (removed.out, reason in shown.out, error_of(again), error_of(edited)) == (
        "removed R-0001\n",
        True,
        said,
        said,
    )
    assert files_of(held / ".fgraph") == before


def test_remove_of_a_risk_with_no_reason_or_a_successor_is_refused(held: Path) -> None:
    before = files_of(held / ".fgraph")
    blank = fgraph(("remove", "R-0001", "--reason", " "), held)
    superseded = fgraph(("remove", "R-0001", "--superseded-by", "S-0001"), held)
    assert (error_of(blank), error_of(superseded), files_of(held / ".fgraph")) == (
        (2, "fgraph: error: reason is empty"),
        (2, "fgraph: error: R-0001 is a Risk: it is removed with --reason alone"),
        before,
    )


def test_remove_of_a_feature_removes_each_open_risk_under_it(held: Path) -> None:
    runs(held, (*RISK, "--impact", "i", "--parent", "F-0001", "--about", "lane"))
    runs(held, (*RISK, "--impact", "i", "--about", "lane"))
    runs(held, ("remove", "R-0002", "--reason", "gone before"))
    removed = fgraph(("remove", "F-0001", "--reason", "the feature goes"), held)
    shown = [fgraph(("show", f"R-000{n}"), held).out for n in (1, 2, 3)]
    assert (removed.out, "  bucket       backlog\n" in shown[2]) == ("removed F-0001\n", True)
    assert ("the feature goes" in shown[0], "gone before" in shown[1]) == (True, True)


def test_remove_of_a_started_feature_is_refused_and_its_risk_stays(held: Path) -> None:
    task = ("add", "task", "A task", "--parent", "S-0001", "--output", "out")
    runs(
        held,
        ("amend", "S-0001", "--parent", "F-0001", "--realizes", "1"),
        task,
        ("start", "F-0001"),
    )
    before = files_of(held / ".fgraph")
    refused = fgraph(("remove", "F-0001", "--reason", "the feature goes"), held)
    assert (error_of(refused), files_of(held / ".fgraph")) == (
        (2, "fgraph: error: F-0001 cannot be removed: S-0001 is started already"),
        before,
    )


CLOSE = ("complete", "R-0001", "--answer", "resolved", "--decision", "the cause is gone")
ADD_RISK_UNDER = (*RISK, "--impact", "i", "--parent", "F-0001", "--about", "lane")
ADD_STORY_UNDER = (
    "add", "story", "A second story", "--given", "a", "--when", "b", "--then", "c",
    "--parent", "F-0001", "--about", "lane",
)  # fmt: skip
TASK = ("add", "task", "Purge the cache", "--parent", "R-0001", "--output", "a purged cache")


def test_remove_of_a_feature_keeps_a_closed_risk_under_it_as_completed(held: Path) -> None:
    removed = runs(held, CLOSE, ("remove", "F-0001", "--reason", "the feature goes"))
    assert (removed.status, removed.out) == (0, "removed F-0001\n")


def test_remove_of_a_feature_keeps_a_closed_risk_its_answer_and_decision(held: Path) -> None:
    removed = runs(held, CLOSE, ("remove", "F-0001", "--reason", "the feature goes"))
    shown = fgraph(SHOWN, held).out
    kept = ("  answer       resolved\n" in shown, "the cause is gone" in shown)
    assert (removed.status, kept) == (0, (True, True))


def test_remove_of_a_feature_beside_a_closed_risk_removes_its_open_items(held: Path) -> None:
    removed = runs(
        held, CLOSE, ADD_RISK_UNDER, ADD_STORY_UNDER, ("remove", "F-0001", "--reason", "gone")
    )
    assert (removed.status, removed.out) == (0, "removed F-0001\n")


def test_remove_of_a_feature_beside_a_closed_risk_removes_its_open_risk(held: Path) -> None:
    runs(held, CLOSE, ADD_RISK_UNDER, ("remove", "F-0001", "--reason", "gone"))
    assert "  bucket       removed\n" in fgraph(("show", "R-0002"), held).out


def test_remove_of_a_feature_beside_a_closed_risk_removes_its_open_story(held: Path) -> None:
    runs(held, CLOSE, ADD_STORY_UNDER, ("remove", "F-0001", "--reason", "gone"))
    assert "  bucket       removed\n" in fgraph(("show", "S-0002"), held).out


@pytest.mark.parametrize(
    ("moves", "error"),
    [
        ([TASK, ("start", "R-0001")], "F-0001 cannot be removed: R-0001 is started already"),
        (
            [TASK, ("start", "R-0001"), ("block", "R-0001", "--reason", "r", "--waiting-on", "w")],
            "F-0001 cannot be removed: R-0001 is blocked",
        ),
    ],
    ids=["a-started-risk", "a-blocked-risk"],
)
def test_remove_of_a_feature_refuses_a_started_or_blocked_risk_under_it(
    moves: list[tuple[str, ...]], error: str, held: Path
) -> None:
    runs(held, *moves)
    before = files_of(held / ".fgraph")
    refused = fgraph(("remove", "F-0001", "--reason", "the feature goes"), held)
    refusal = (2, f"fgraph: error: {error}")
    assert (error_of(refused), files_of(held / ".fgraph")) == (refusal, before)
