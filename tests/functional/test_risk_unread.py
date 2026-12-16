"""What each command that does not yet read a Risk says of one, beside the criterion of S-0317.

Run end to end through `run` on the files of a record in a temporary directory.
"""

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
            ("reorder", "R-0001", "--before", "S-0001"),
            "'R-0001' is no Story, Upkeep, Bug, Spike or Feature id",
        ),
        (
            ("reorder", "S-0001", "--before", "R-0001"),
            "'R-0001' is no Story, Upkeep, Bug, Spike or Feature id",
        ),
    ],
    ids=["reorder", "reorder-before"],
)
def test_a_command_that_never_takes_a_risk_keeps_its_refusal(
    argv: Sequence[str], said: str, held: Path
) -> None:
    assert refusal(argv, held) == (2, "", f"fgraph: error: {said}", True)


@pytest.mark.parametrize(
    "argv",
    [("show", "R-0001"), ("show", "lane"), ("about", "lane"), ("about", "S-0001", "--through")],
    ids=" ".join,
)
def test_a_view_that_leaves_no_risk_out_does_not_warn(argv: Sequence[str], held: Path) -> None:
    viewed = fgraph(argv, held)
    assert (viewed.status, viewed.err) == (0, "")


def test_the_plan_of_the_tracker_lists_the_story_and_the_risk_and_warns_of_none(
    tmp_path: Path,
) -> None:
    states = [(f"tracker.state-{name}", name) for name in ("backlog", "in-progress", "completed")]
    keys = [
        ("tracker.name", "azure-devops"),
        ("tracker.type-story", "Issue"),
        ("tracker.tag-story", "story"),
        ("tracker.type-risk", "Issue"),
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
        True,
        "",
    )


def test_a_watch_warns_of_no_risk_after_its_frames(held: Path) -> None:
    watched = fgraph(("watch", "--count", "2"), held)
    assert (watched.status, watched.err) == (0, "")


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
