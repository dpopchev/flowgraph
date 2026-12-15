"""The criterion of S-0321: fgraph complete takes the answer occurred of an open Risk once a Bug
or a Story is filed during it, and refuses it before.

Run end to end through `run` on the files of a record in a temporary directory, with the
development off. The tests are strict xfails until fgraph complete takes the answer occurred.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph, files_of, runs

pytestmark = pytest.mark.functional

OCCURS = pytest.mark.xfail(strict=True, reason="S-0321: fgraph complete takes occurred")
RISK = ("add", "risk", "The disk may fill", "--trigger", "df shows 95%", "--impact", "writes fail")
BUG = (
    "add", "bug", "The disk filled", "--observed", "writes failed", "--expected", "they pass",
    "--steps", "fill it", "--seen-on", "fgraph 0.60.0", "--filed-during", "R-0001",
)  # fmt: skip
STORY = (
    "add", "story", "Free the disk", "--given", "a", "--when", "b", "--then", "c",
    "--filed-during", "R-0001",
)  # fmt: skip
SPIKE = ("add", "spike", "Why it filled", "--hypothesis", "a log grows", "--filed-during", "R-0001")
UPKEEP = (
    "add", "upkeep", "Rotate the log", "--given", "a", "--when", "b", "--then", "c",
    "--filed-during", "R-0001",
)  # fmt: skip
OTHER_RISK = (*RISK[:2], "It fills again", *RISK[3:], "--filed-during", "R-0001")
OCCURRED = ("complete", "R-0001", "--decision", "it filled", "--answer", "occurred")
REFUSED = (
    "fgraph: error: R-0001 is completed as occurred once a Bug or a Story is filed during it: "
    "none is, file it with --filed-during R-0001"
)


@OCCURS
@pytest.mark.parametrize("filed", [BUG, STORY], ids=["bug", "story"])
def test_a_risk_with_a_bug_or_a_story_filed_during_it_is_listed_as_completed_with_occurred(
    filed: tuple[str, ...], tmp_path: Path
) -> None:
    runs(tmp_path, RISK, filed, OCCURRED)
    document = json.loads(fgraph(("status", "--format", "json"), tmp_path).out)
    buckets = {
        b["name"]: [(i["id"], i.get("answer")) for i in b["items"]] for b in document["buckets"]
    }
    assert (buckets["completed"], [i[0] for i in buckets["backlog"]]) == (
        [("R-0001", "occurred")],
        ["B-0001" if filed is BUG else "S-0001"],
    )


@OCCURS
@pytest.mark.parametrize(
    "filed",
    [(), (SPIKE,), (UPKEEP,), (OTHER_RISK,), (BUG, ("remove", "B-0001", "--reason", "twice"))],
    ids=["none", "a-spike", "an-upkeep", "a-risk", "a-removed-bug"],
)
def test_a_risk_with_no_bug_or_story_filed_during_it_is_refused_and_stays_open(
    filed: tuple[tuple[str, ...], ...], tmp_path: Path
) -> None:
    runs(tmp_path, RISK, *filed)
    before = files_of(tmp_path / ".fgraph")
    outcome = fgraph(OCCURRED, tmp_path)
    last = outcome.err.splitlines()[-1]
    assert (outcome.status, outcome.out, last, files_of(tmp_path / ".fgraph") == before) == (
        2,
        "",
        REFUSED,
        True,
    )


@OCCURS
def test_the_decision_of_an_occurred_risk_is_a_plain_line_with_its_answer(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK, BUG, OCCURRED)
    listed = json.loads(fgraph(("knowledge", "--format", "json"), tmp_path).out)["lines"]
    standing = fgraph(("knowledge", "--mark", "standing"), tmp_path).out
    assert ([(i["ref"], i["mark"], i["text"]) for i in listed], standing) == (
        [("R-0001#1", None, "it filled (answer occurred)")],
        "no standing knowledge lines in the record\n",
    )
