"""The refusal of B-0254: a held Risk file whose answer is none of the four is refused naming them.

Run end to end through `run` on the files of a record in a temporary directory, the steps of the
Bug given as they are: a Risk completed as resolved, its answer then written as done by hand.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

RISK = (
    "add",
    "risk",
    "A parcel is late",
    "--trigger",
    "a parcel is late",
    "--impact",
    "the customer waits",
    "--response",
    "ship it again",
)
CLOSE = ("complete", "R-0001", "--answer", "resolved", "--decision", "it shipped")
SPIKE = (
    "add",
    "spike",
    "Is the parcel route stable",
    "--hypothesis",
    "if the route is fixed, then no parcel is late",
    "--description",
    "falsified by: a late parcel on the fixed route\nbudget: one run",
)
SPIKE_DONE = """id = "Q-0001"
state = "completed"
title = "Is the parcel route stable"
description = "falsified by: a late parcel on the fixed route\\nbudget: one run"
created = 2026-12-23 00:10:58+00:00
completed = 2026-12-23 00:12:00+00:00

[criterion]
hypothesis = "if the route is fixed, then no parcel is late"
decision = "it is stable"
answer = "maybe"
"""


def test_a_held_risk_whose_answer_is_none_of_the_four_is_refused_naming_the_four(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK, CLOSE)
    path = tmp_path / ".fgraph" / "items" / "R-0001.toml"
    path.write_text(path.read_text("utf-8").replace('answer = "resolved"', 'answer = "done"'))
    shown = fgraph(("show", "R-0001"), tmp_path)
    assert (shown.status, shown.out, shown.err.splitlines()[-1]) == (
        2,
        "",
        f"fgraph: error: {path} holds no Risk: "
        "the answer done is none of resolved, mitigated, accepted or occurred",
    )


def test_a_completed_spike_whose_answer_is_neither_yes_nor_no_is_refused_naming_yes_and_no(
    tmp_path: Path,
) -> None:
    runs(tmp_path, SPIKE)
    (tmp_path / ".fgraph" / "items" / "Q-0001.toml").write_text(SPIKE_DONE, "utf-8")
    shown = fgraph(("show", "Q-0001"), tmp_path)
    assert (shown.status, shown.out) == (2, "")
    assert shown.err.splitlines()[-1].endswith("the answer maybe is none of yes or no")
