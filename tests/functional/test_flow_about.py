"""The criterion of S-0295: `fgraph flow --about TERM` reads the movement of one term.

Run end to end on the fake of the port of git, tests/functional/fake_git.py, at a fixed clock NOW,
a week being 7 x 24 hours ending there. The term `shipment` has two Stories completed about it,
`S-0001` a day before NOW (this week) with a commit dated two days before, `S-0002` nine days
before NOW (1 week ago) with a commit dated ten days before; each changed one file. A commit of
no item changed the file of `S-0001` again, dated sixteen days before (2 weeks ago). So the
completed hold 1, 1, 0 and the commits 1, 1, 1 in three weeks. A Bug about the term is in the
Backlog (with no Task, so it cannot start) and one is started; a Story about it waits in the
Backlog and can start; a Story about
the term `other` is completed, its commit dated this week, and counts in none.
"""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 3, 1, tzinfo=UTC)
DAY = timedelta(days=1)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ABOUT = ("--about", "shipment")
BUG = ("--observed", "it prints a traceback", "--expected", "it exits 2")
TEXT = (
    "term shipment, last 3 weeks\n"
    "  this week  completed 1  commits 1\n"
    "  1 week ago  completed 1  commits 1\n"
    "  2 weeks ago  completed 0  commits 1\n"
    "open Bugs (2)\n"
    "  B-0001\n"
    "  B-0002\n"
    "can start (1)\n"
    "  S-0004\n"
)
DOCUMENT = {
    "about": "shipment",
    "can_start": ["S-0004"],
    "commits": {"weeks": [1, 1, 1]},
    "completed": {"weeks": [1, 1, 0]},
    "open_bugs": ["B-0001", "B-0002"],
}
# The commits of the files of the term, then of the other term: file, number, done, commit date.
DONE = [("a.py", 1, 1, 2), ("b.py", 2, 9, 10), ("c.py", 3, 1, 1)]


def completed(top: Path, repo: FakeGit, term: str, done: tuple[str, int, int, int]) -> None:
    """Add a Story about the term with a Task, start both, change the file in one commit dated
    some days before NOW, and complete both at the day given."""
    name, number, days, dated = done
    story, task = f"S-{number:04d}", f"T-{number:04d}"
    at = NOW - days * DAY
    for argv in (
        ["add", "story", f"Story {number}", *CRITERION, "--about", term],
        ["add", "task", f"Task {number}", "--parent", story, "--output", "an output"],
        ["start", story],
        ["start", task],
    ):
        fgraph_on_fake(argv, top, repo, at)
    (top / name).write_text(f"work {number}\n", encoding="utf-8")
    sha = repo.commit_all(top, f"feat: {name}", name)
    repo.dated(sha, NOW - dated * DAY)
    for item in (task, story):
        fgraph_on_fake(["complete", item, "--commit", sha], top, repo, at)


@pytest.fixture
def record(tmp_path: Path) -> tuple[Path, FakeGit]:
    """The record of the term `shipment` and of `other`, on the fake git, as the docstring says."""
    repo = FakeGit(tmp_path / "project")
    top = repo.checkout
    for term in ("shipment", "other"):
        fgraph_on_fake(["add", "term", term, "--means", "a word"], top, repo, NOW - 20 * DAY)
    completed(top, repo, "shipment", DONE[0])
    completed(top, repo, "shipment", DONE[1])
    completed(top, repo, "other", DONE[2])
    (top / "a.py").write_text("work 1 again\n", encoding="utf-8")
    repo.dated(repo.commit_all(top, "fix: a.py", "a.py"), NOW - 16 * DAY)
    for argv in (
        ["add", "story", "Story 4", *CRITERION, "--about", "shipment"],
        ["add", "bug", "Bug 1", *BUG, "--steps", "run it", "--seen-on", "a commit", *ABOUT],
        ["add", "bug", "Bug 2", *BUG, "--steps", "run it", "--seen-on", "a commit", *ABOUT],
        ["add", "task", "Task 4", "--parent", "B-0002", "--output", "an output"],
        ["start", "B-0002"],
    ):
        fgraph_on_fake(argv, top, repo, NOW)
    return top, repo


def flow(record: tuple[Path, FakeGit], *argv: str) -> Outcome:
    """Run `fgraph flow` with the arguments at NOW on the record."""
    top, repo = record
    return fgraph_on_fake(["flow", *argv], top, repo, NOW)


MARK = pytest.mark.xfail(strict=True, reason="fgraph flow takes no --about until T-1690")


@MARK
def test_the_text_counts_the_weeks_and_lists_the_bugs_and_the_work_that_can_start(
    record: tuple[Path, FakeGit],
) -> None:
    assert flow(record, "--about", "shipment", "--weeks", "3").out == TEXT


@MARK
def test_the_document_holds_the_same_counts_and_ids(record: tuple[Path, FakeGit]) -> None:
    out = flow(record, "--about", "shipment", "--weeks", "3", "--format", "json").out
    assert json.loads(out) == DOCUMENT


@MARK
def test_a_name_that_is_no_term_exits_two_and_is_named(record: tuple[Path, FakeGit]) -> None:
    refused = flow(record, "--about", "nope")
    assert (refused.status, "nope" in refused.err) == (2, True)


def test_flow_with_no_about_prints_the_throughput_of_the_record(
    record: tuple[Path, FakeGit],
) -> None:
    out = flow(record, "--weeks", "3").out
    assert out.splitlines()[:4] == [
        "throughput, completed per week, last 3 weeks",
        "  this week  2  terms 0  noted 0  superseded 0",
        "  1 week ago  1  terms 0  noted 0  superseded 0",
        "  2 weeks ago  0  terms 2  noted 0  superseded 0",
    ]
