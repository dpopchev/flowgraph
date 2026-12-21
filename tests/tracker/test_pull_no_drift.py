"""An answer for an id that has no drift to answer is refused, and nothing is written (B-0252).

An id of no item, an id of an item with no drift, and two ids of which one has no drift, each given
an answer, exit 2 with a line that names the id with no drift and writes nothing; with no answer
the id lists as it always did, and the id of a counterpart gone is listed as gone. Run on the fake
of git and the fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.test_pull_answer import EDITED, PULL, pushed, run

pytestmark = pytest.mark.command

ANSWERS = (["--keep"], ["--take"], ["--resolution", "record"])
ASKED = "fgraph: error: {ids} has no drift to answer: fgraph tracker pull lists the items asked"


def answered(repo: FakeGit, tracker: FakeTracker, *words: str) -> Outcome:
    """Run the pull with the words given after it, on the fake tracker given."""
    return run([*PULL, *words], repo, tracker)


def test_keep_of_an_id_of_no_item_exits_2(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    pulled = answered(repo, FakeTracker(seen=EDITED), "S-0099", "--keep")
    assert (pulled.status, pulled.err.splitlines()[-1]) == (2, ASKED.format(ids="S-0099"))


@pytest.mark.parametrize("answer", ANSWERS)
def test_each_answer_of_an_id_of_no_item_exits_2(tmp_path: Path, answer: list[str]) -> None:
    repo = pushed(tmp_path, None)
    pulled = answered(repo, FakeTracker(seen=EDITED), "S-0099", *answer)
    assert (pulled.status, pulled.err.splitlines()[-1]) == (2, ASKED.format(ids="S-0099"))


@pytest.mark.parametrize("answer", ANSWERS)
def test_each_answer_of_an_id_with_no_drift_exits_2(tmp_path: Path, answer: list[str]) -> None:
    repo = pushed(tmp_path, None)
    pulled = answered(repo, FakeTracker(seen=EDITED), "F-0001", *answer)
    assert (pulled.status, pulled.err.splitlines()[-1]) == (2, ASKED.format(ids="F-0001"))


@pytest.mark.parametrize("answer", [["--keep"], ["--take"]])
def test_two_ids_one_with_no_drift_exits_2_naming_that_one(
    tmp_path: Path, answer: list[str]
) -> None:
    repo = pushed(tmp_path, None)
    pulled = answered(repo, FakeTracker(seen=EDITED), "S-0001", "F-0001", *answer)
    assert (pulled.status, pulled.err.splitlines()[-1]) == (2, ASKED.format(ids="F-0001"))


@pytest.mark.parametrize(
    ("ids", "answer"),
    [
        (["S-0099"], ["--keep"]),
        (["F-0001"], ["--take"]),
        (["S-0001", "F-0001"], ["--keep"]),
    ],
    ids=["no-item", "no-drift", "two-ids"],
)
def test_a_refused_answer_writes_nothing(tmp_path: Path, ids: list[str], answer: list[str]) -> None:
    repo = pushed(tmp_path, None)
    before = repo.heads["main"]
    tracker = FakeTracker(seen=EDITED)
    answered(repo, tracker, *ids, *answer)
    assert (repo.heads["main"], tracker.texts, tracker.stepped) == (before, [], [])


def test_an_id_with_no_drift_and_no_answer_lists_as_the_pull_does(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    listed = answered(repo, FakeTracker(seen=EDITED))
    assert answered(repo, FakeTracker(seen=EDITED), "F-0001") == listed


def test_an_answer_for_an_id_with_a_drift_is_taken(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "record")
    tracker = FakeTracker(seen=EDITED)
    pulled = answered(repo, tracker, "S-0001", "--take")
    assert (pulled.status, pulled.out.splitlines()[0], tracker.texts) == (
        0,
        "S-0001\tAB#3\ttaken\ttitle",
        [],
    )


def test_the_id_of_a_counterpart_gone_is_listed_not_refused(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    gone = FakeTracker(seen=EDITED[:3])
    pulled = answered(repo, gone, "S-0002", "--keep")
    assert (pulled.status, "S-0002\tAB#4\tgone" in pulled.out.splitlines()) == (0, True)
