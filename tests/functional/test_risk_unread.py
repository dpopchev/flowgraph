"""What each command that does not yet read a Risk says of one, beside the criterion of S-0317.

Run end to end through `run` on the files of a record in a temporary directory.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, files_of, runs

pytestmark = pytest.mark.functional

RISK = ("add", "risk", "It is refused", "--trigger", "t", "--impact", "i")
STORY = ("add", "story", "A story", "--given", "a", "--when", "b", "--then", "c", "--about", "lane")
TERM = ("add", "term", "lane", "--means", "a path of work")
FEATURE = ("add", "feature", "A feature", "--criterion", "it holds")
LEFT_OUT = "[WARN] not implemented yet: fgraph {} of a Risk: R-0001 is left out\n"


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a term, a Feature, a Story and a Risk about and under them."""
    under = ("--parent", "F-0001", "--about", "lane", "--filed-during", "S-0001")
    runs(tmp_path, TERM, FEATURE, STORY, (*RISK, *under))
    return tmp_path


def refusal(argv: Sequence[str], cwd: Path) -> tuple[int, str, str, bool]:
    """The exit status of a run, its output, the last line of its error output, and whether the
    record is as it was."""
    before = files_of(cwd / ".fgraph")
    refused = fgraph(argv, cwd)
    unchanged = files_of(cwd / ".fgraph") == before
    return refused.status, refused.out, refused.err.splitlines()[-1], unchanged


@pytest.mark.parametrize(
    ("argv", "command"),
    [
        (("amend", "S-0001", "--depends-on", "R-0001"), "amend --depends-on"),
        (("remove", "S-0001", "--superseded-by", "R-0001"), "remove --superseded-by"),
        (
            ("remove", "S-0001", "--reason", "r", "--superseded-by", "R-0001"),
            "remove --superseded-by",
        ),
        ((*STORY, "--amends", "R-0001"), "add story --amends"),
        ((*STORY, "--depends-on", "S-0001", "--depends-on", "R-0001"), "add story --depends-on"),
        ((*STORY, "--filed-during", "r1"), "add story --filed-during"),
        ((*RISK, "--filed-during", "R-0001"), "add risk --filed-during"),
        (("note", "R-0001", "--progress", "a step"), "note --progress"),
        (("start", "r-1"), "start"),
    ],
    ids=[
        "amend-depends-on",
        "remove-superseded-by",
        "remove-with-a-reason",
        "amends",
        "second-depends-on",
        "filed-during-spelled-r1",
        "risk-filed-during-a-risk",
        "progress",
        "start-spelled-r-1",
    ],
)
def test_a_command_that_would_change_a_risk_or_name_it_is_refused(
    argv: Sequence[str], command: str, held: Path
) -> None:
    said = f"fgraph {command} does not take a Risk yet: nothing is done with R-0001"
    assert refusal(argv, held) == (2, "", f"fgraph: error: {said}", True)


def test_the_remove_of_a_feature_a_risk_is_under_is_refused(held: Path) -> None:
    said = "fgraph remove does not take a Risk yet: F-0001 is kept, R-0001 is under it"
    assert refusal(("remove", "F-0001", "--reason", "r"), held) == (
        2,
        "",
        f"fgraph: error: {said}",
        True,
    )


def test_a_feature_no_risk_is_under_is_removed(held: Path) -> None:
    removed = runs(held, FEATURE, ("remove", "F-0002", "--reason", "r"))
    assert removed == Outcome(0, "removed F-0002\n", "")


@pytest.mark.parametrize("argv", [("start",), ("about",), ("note", "--finding", "a fact")])
def test_a_risk_the_record_holds_none_of_is_refused(argv: Sequence[str], held: Path) -> None:
    command, *rest = argv
    refused = refusal((command, "R-0009", *rest), held)
    assert refused == (2, "", "fgraph: error: no Risk R-0009 in the record", True)


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ("verify", "R-0001", "--yes", "seen"),
            "'R-0001' is no work item id: fgraph verify takes a completed Story, Bug or Upkeep",
        ),
        (
            ("reorder", "R-0001", "--before", "S-0001"),
            "'R-0001' is no Story, Upkeep, Bug, Spike or Feature id",
        ),
        (
            ("reorder", "S-0001", "--before", "R-0001"),
            "'R-0001' is no Story, Upkeep, Bug, Spike or Feature id",
        ),
    ],
    ids=["verify", "reorder", "reorder-before"],
)
def test_a_command_that_never_takes_a_risk_keeps_its_refusal(
    argv: Sequence[str], said: str, held: Path
) -> None:
    assert refusal(argv, held) == (2, "", f"fgraph: error: {said}", True)


@pytest.mark.parametrize(
    "argv",
    [
        ("show", "F-0001"),
        ("show", "S-0001"),
        ("about", "F-0001"),
        ("about", "S-0001"),
        ("about", "lane", "--through"),
    ],
    ids=" ".join,
)
def test_what_lists_the_items_beside_a_risk_warns_that_it_is_left_out(
    argv: Sequence[str], held: Path
) -> None:
    listed = fgraph(argv, held)
    assert (listed.status, "R-0001" in listed.out, listed.err) == (
        0,
        False,
        LEFT_OUT.format(argv[0]),
    )


@pytest.mark.parametrize(
    "argv",
    [("show", "R-0001"), ("show", "lane"), ("about", "lane"), ("about", "S-0001", "--through")],
    ids=" ".join,
)
def test_a_view_that_leaves_no_risk_out_does_not_warn(argv: Sequence[str], held: Path) -> None:
    viewed = fgraph(argv, held)
    assert (viewed.status, viewed.err) == (0, "")


def test_the_json_of_a_show_is_followed_by_the_warning_on_the_error_output(held: Path) -> None:
    shown = fgraph(("show", "F-0001", "--format", "json"), held)
    assert (json.loads(shown.out)["id"], shown.err) == ("F-0001", LEFT_OUT.format("show"))


def test_the_plan_of_the_tracker_lists_the_story_and_warns_of_the_risk(tmp_path: Path) -> None:
    states = [(f"tracker.state-{name}", name) for name in ("backlog", "in-progress", "completed")]
    keys = [
        ("tracker.name", "azure-devops"),
        ("tracker.type-story", "Issue"),
        ("tracker.tag-story", "story"),
        ("tracker.state-removed", "removed"),
        ("tracker.area", "Proj"),
        ("tracker.iteration", "Sprint 1"),
        *states,
    ]
    sets = [("config", "set", key, value) for key, value in keys]
    planned = runs(tmp_path, TERM, STORY, RISK, *sets, ("tracker", "plan"), load_config=read_config)
    assert (planned.status, "S-0001" in planned.out, "R-0001" in planned.out, planned.err) == (
        0,
        True,
        False,
        LEFT_OUT.format("tracker"),
    )


def test_the_goal_of_a_feature_is_printed_and_warns_of_the_risk_under_it(tmp_path: Path) -> None:
    task = ("add", "task", "Write it", "--parent", "S-0001", "--output", "x", "--check", "false")
    under = ("--parent", "F-0001")
    line = runs(
        tmp_path,
        TERM,
        FEATURE,
        ("config", "set", "development.enabled", "true"),
        ("config", "set", "development.driver", "agent"),
        (*STORY, *under, "--complexity", "low"),
        task,
        (*RISK, *under),
        ("goal", "F-0001"),
        load_config=read_config,
    )
    assert (line.status, line.out[:21], line.err) == (
        0,
        "/goal Develop F-0001 ",
        LEFT_OUT.format("goal"),
    )


def test_two_risks_left_out_are_named_in_one_line(held: Path) -> None:
    runs(held, RISK)
    assert fgraph(("status",), held).err == (
        "[WARN] not implemented yet: fgraph status of a Risk: R-0001, R-0002 are left out\n"
    )


def test_a_watch_warns_once_after_its_frames(held: Path) -> None:
    watched = fgraph(("watch", "--count", "2"), held)
    assert (watched.status, watched.err) == (0, LEFT_OUT.format("watch"))


def test_a_file_of_a_risk_that_holds_none_is_refused_before_a_listing(held: Path) -> None:
    path = held / ".fgraph" / "items" / "R-0001.toml"
    path.write_text(path.read_text("utf-8").replace('impact = "i"\n', ""), "utf-8")
    refused = fgraph(("status",), held)
    assert (refused.status, refused.out, "R-0001.toml holds no Risk" in refused.err) == (
        2,
        "",
        True,
    )


def test_a_record_with_no_risk_warns_of_none(tmp_path: Path) -> None:
    runs(tmp_path, TERM, STORY)
    names = ("status", "context", "graph", "shortfall")
    assert [fgraph((name,), tmp_path).err for name in names] == [""] * 4
