"""The criterion of S-0176: fgraph about --through lists what a work item waits for.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so the answer reads the depends on of the record alone.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run
from tests.functional.completed_story import STANDING_ALONE

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FIRST = ["add", "story", "the first title", *CRITERION]
SECOND = ["add", "story", "the second title", *CRITERION, "--depends-on", "S-0001"]
THIRD = ["add", "story", "the third title", *CRITERION, "--depends-on", "S-0002"]
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
XFAIL = pytest.mark.xfail(
    strict=True,
    reason="S-0176: fgraph about lists no work item a work item waits for through depends on",
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            open_git=lambda _: None,
            now=lambda: NOW,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


@pytest.fixture
def chain(tmp_path: Path) -> Path:
    """A record where S-0003 depends on S-0002, which depends on S-0001, none completed."""
    for argv in (FIRST, SECOND, THIRD):
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def last_error_line(outcome: Outcome) -> str:
    """The last line the run wrote to its error output."""
    return outcome.err.strip().splitlines()[-1]


@XFAIL
def test_the_text_lists_each_work_item_waited_for_with_its_via(chain: Path) -> None:
    expected = (
        "S-0003  the third title\n"
        "  waits for (2)\n"
        "    S-0002  backlog  the second title  (via S-0003)\n"
        "    S-0001  backlog  the first title  (via S-0002)\n"
    )
    assert fgraph(["about", "S-0003", "--through"], chain).out == expected


@XFAIL
def test_the_json_lists_each_work_item_waited_for(chain: Path) -> None:
    document = json.loads(fgraph(["about", "S-0003", "--through", "--format", "json"], chain).out)
    assert document["waits_for"] == [
        {"bucket": "backlog", "id": "S-0002", "title": "the second title", "via": "S-0003"},
        {"bucket": "backlog", "id": "S-0001", "title": "the first title", "via": "S-0002"},
    ]


@XFAIL
def test_the_json_holds_four_keys(chain: Path) -> None:
    document = json.loads(fgraph(["about", "S-0003", "--through", "--format", "json"], chain).out)
    assert sorted(document) == ["id", "kind", "title", "waits_for"]


@XFAIL
def test_a_work_item_that_depends_on_none_waits_for_nothing(chain: Path) -> None:
    out = fgraph(["about", "S-0001", "--through"], chain).out
    assert out == "S-0001  the first title\n  waits for nothing\n"


@XFAIL
def test_a_completed_work_item_is_neither_listed_nor_followed(tmp_path: Path) -> None:
    out = runs(tmp_path, *STANDING_ALONE, SECOND, THIRD, ["about", "S-0003", "--through"]).out
    assert out == (
        "S-0003  the third title\n"
        "  waits for (1)\n"
        "    S-0002  backlog  the second title  (via S-0003)\n"
    )


@XFAIL
def test_a_feature_is_refused_in_one_line(tmp_path: Path) -> None:
    outcome = runs(tmp_path, FEATURE, ["about", "F-0001", "--through"])
    assert (outcome.status, last_error_line(outcome)) == (
        2,
        "fgraph: error: --through is answered for a work item: F-0001 is not one",
    )


@XFAIL
def test_a_format_that_is_not_text_or_json_is_refused(chain: Path) -> None:
    outcome = fgraph(["about", "S-0003", "--through", "--format", "xml"], chain)
    assert (outcome.status, last_error_line(outcome)) == (
        2,
        "fgraph: error: --format 'xml' is not text or json, the two formats of about",
    )


def test_about_without_through_still_lists_the_links(chain: Path) -> None:
    out = fgraph(["about", "S-0003"], chain).out
    assert out == (
        "S-0003  the third title\n  depends on (1)\n    S-0002  backlog  the second title\n"
    )
