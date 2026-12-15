"""The criterion of S-0318: fgraph status and fgraph context list the open Risks in a block.

Run end to end through `run` on the files of a record in a temporary directory, the commands
of a record one second apart so the order filed and the order removed are told.
"""

import json
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, fgraph_on_fake, runs, runs_ticking
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

TERM = ("add", "term", "lane", "--means", "a path of work")
FEATURE = ("add", "feature", "A feature", "--criterion", "it holds")


def story(title: str, *more: str) -> tuple[str, ...]:
    """The add of a Story about the term, with what more is given."""
    return (
        "add",
        "story",
        title,
        "--given",
        "a",
        "--when",
        "b",
        "--then",
        "c",
        "--about",
        "lane",
        *more,
    )


def risk(title: str, *more: str) -> tuple[str, ...]:
    """The add of a Risk about the term, with what more is given."""
    return ("add", "risk", title, "--trigger", "t", "--impact", "i", "--about", "lane", *more)


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A record with a Story, a Risk of high complexity, a Story, a Risk, and a Risk removed."""
    runs_ticking(
        tmp_path,
        TERM,
        story("Story one"),
        risk("Risk one may happen", "--complexity", "high"),
        story("Story two"),
        risk("Risk two may happen"),
        risk("Risk three may happen"),
        ("remove", "R-0003", "--reason", "it cannot happen"),
    )
    return tmp_path


BLOCK = "Risks (2)\n  R-0001  Risk one may happen\n  R-0002  Risk two may happen\n"
BACKLOG = "Backlog (2)\n  S-0001  []  Story one\n  ... 1 more\n  1 can start\n  next S-0001\n"
REST = "In Progress (0)\nCompleted (0)\n"
REMOVED = "Removed (1)\n  R-0003  Risk three may happen\n  it cannot happen\n"


def test_status_prints_the_open_risks_by_id_and_title_above_the_backlog_as_filed(
    held: Path,
) -> None:
    assert fgraph(("status",), held) == Outcome(0, BLOCK + BACKLOG + REST + REMOVED, "")


def test_context_prints_the_same_block_above_the_backlog(held: Path) -> None:
    context = fgraph(("context",), held)
    assert (context.status, context.out.startswith(BLOCK + BACKLOG), context.err) == (0, True, "")


def test_a_risk_is_not_counted_in_the_backlog_nor_named_next_to_start(tmp_path: Path) -> None:
    runs_ticking(tmp_path, TERM, risk("Risk one may happen", "--complexity", "high"))
    listed = fgraph(("status",), tmp_path)
    started = fgraph(("start",), tmp_path)
    assert (listed.out, listed.err, started.status, "R-0001" in started.out) == (
        "Risks (1)\n  R-0001  Risk one may happen\nBacklog (0)\nIn Progress (0)\nCompleted (0)\n",
        "",
        2,
        False,
    )


def test_a_risk_before_a_story_leaves_the_story_the_next_to_start(tmp_path: Path) -> None:
    runs_ticking(
        tmp_path, TERM, risk("Risk one may happen", "--complexity", "high"), story("A story")
    )
    document = json.loads(fgraph(("status", "--format", "json"), tmp_path).out)
    assert (document["next_to_start"], document["can_start"], document["buckets"][0]["count"]) == (
        "S-0001",
        ["S-0001"],
        1,
    )


def test_the_json_holds_the_open_risks_under_a_key_of_their_own(held: Path) -> None:
    document = json.loads(fgraph(("status", "--format", "json"), held).out)
    risks = document["risks"]
    buckets = {
        bucket["name"]: [item["id"] for item in bucket["items"]]
        for bucket in document["buckets"]
        if bucket["name"] != "removed"
    }
    assert (
        sorted(document),
        [(r["id"], r["kind"], r["title"], r["state"]) for r in risks],
        buckets,
    ) == (
        ["buckets", "can_start", "next_to_start", "ready_for_review", "risks"],
        [
            ("R-0001", "risk", "Risk one may happen", "backlog"),
            ("R-0002", "risk", "Risk two may happen", "backlog"),
        ],
        {
            "backlog": ["S-0001", "S-0002"],
            "in-progress": [],
            "completed": [],
        },
    )


def test_the_short_json_holds_the_open_risks_whole_and_with_no_tasks(held: Path) -> None:
    short = json.loads(fgraph(("status", "--format", "json", "--short"), held).out)
    assert ([r["id"] for r in short["risks"]], "tasks" in short["risks"][0]) == (
        ["R-0001", "R-0002"],
        False,
    )


def test_with_no_open_risk_no_block_is_printed(tmp_path: Path) -> None:
    runs_ticking(tmp_path, TERM, story("Story one"))
    listed = fgraph(("status",), tmp_path)
    assert ("Risks" in listed.out, listed.err) == (False, "")


def test_with_no_open_risk_the_json_key_is_an_empty_list(tmp_path: Path) -> None:
    runs_ticking(tmp_path, TERM, story("Story one"))
    document = json.loads(fgraph(("status", "--format", "json"), tmp_path).out)
    assert document["risks"] == []


def test_a_risk_holding_a_task_is_not_counted_nor_named_next_nor_started(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    runs_ticking(checkout, TERM, risk("Risk one may happen", "--complexity", "high"))
    path = checkout / ".fgraph" / "items" / "R-0001.toml"
    path.write_text(
        path.read_text(encoding="utf-8")
        + '\n[[tasks]]\nid = "T-0001"\nstate = "backlog"\ntitle = "Handle it"\n'
        + 'description = "d"\ncheck = "true"\nexpected_output = "o"\n'
        + "created = 2026-01-01T00:00:00+00:00\n",
        encoding="utf-8",
    )
    runs_ticking(checkout, story("Story one"), story("Story two"))
    listed = fgraph(("status",), checkout)
    started = fgraph_on_fake(("start",), checkout, repo)
    assert (listed.out, listed.err, started.err) == (
        "Risks (1)\n  R-0001  Risk one may happen\n" + BACKLOG + REST,
        "",
        "usage: fgraph [-h] [-d PATH] [--version] COMMAND ...\n"
        "fgraph: error: S-0001 has no Task to start with\n",
    )


def test_a_removed_risk_is_listed_under_removed_with_its_reason_and_is_not_open(held: Path) -> None:
    listed = fgraph(("status",), held).out
    document = json.loads(fgraph(("status", "--format", "json"), held).out)
    removed = document["buckets"][3]
    assert (REMOVED in listed, BLOCK.count("R-0003"), removed["count"]) == (True, 0, 1)
    assert (removed["items"][0]["kind"], removed["items"][0]["reason"]) == (
        "risk",
        "it cannot happen",
    )
    assert "R-0003" not in [r["id"] for r in document["risks"]]


def test_a_removed_risk_is_one_item_of_the_removed_cut_and_listed_after_a_story_of_its_time(
    tmp_path: Path,
) -> None:
    runs(
        tmp_path, TERM, story("Story one"), risk("Risk one may happen"), risk("Risk two may happen")
    )
    runs(
        tmp_path, ("remove", "R-0001", "--reason", "gone"), ("remove", "S-0001", "--reason", "gone")
    )
    runs(tmp_path, ("remove", "R-0002", "--reason", "gone"))
    (tmp_path / ".fgraph" / "config.toml").write_text("[status]\nremoved = 2\n", encoding="utf-8")
    listed = fgraph(("status",), tmp_path, load_config=read_config).out
    assert listed.splitlines()[-6:] == [
        "Removed (3)",
        "  S-0001  Story one",
        "  gone",
        "  R-0001  Risk one may happen",
        "  gone",
        "  ... 1 more",
    ]


def test_a_risk_under_a_feature_is_in_the_block_and_the_feature_still_warns_in_show(
    tmp_path: Path,
) -> None:
    runs_ticking(tmp_path, TERM, FEATURE, risk("Risk one may happen", "--parent", "F-0001"))
    listed = fgraph(("status",), tmp_path)
    shown = fgraph(("show", "F-0001"), tmp_path)
    assert (
        listed.out.startswith("Risks (1)\n  R-0001  Risk one may happen\n"),
        "R-0001" in shown.out,
    ) == (
        True,
        False,
    )
    assert shown.err == "[WARN] not implemented yet: fgraph show of a Risk: R-0001 is left out\n"


def test_status_with_times_all_and_the_board_print_the_block(held: Path) -> None:
    times = fgraph(("status", "--times"), held).out
    every = fgraph(("status", "--all"), held).out
    board = fgraph(("status", "--board"), held).out
    assert (times.startswith(BLOCK), every.startswith(BLOCK), board.startswith(BLOCK)) == (
        True,
        True,
        True,
    )
    assert "R-0003" not in board


def test_watch_keeps_its_warning_and_lists_no_risk_in_its_frame(held: Path) -> None:
    watched = fgraph(("watch", "--count", "1"), held)
    assert ("R-0001" in watched.out, "R-0003" in watched.out, watched.err) == (
        False,
        False,
        "[WARN] not implemented yet: fgraph watch of a Risk: R-0001, R-0002, R-0003 are left out\n",
    )
