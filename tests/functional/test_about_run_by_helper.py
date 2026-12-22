"""The criterion of B-0253: fgraph about TERM --domains names under a move the command that runs it
through a helper it calls as a statement, and no function that calls the move itself as one.

Run end to end on a record and the packages parcel and desk in a temporary directory and the fake
of the port of git, tests/functional/fake_git.py; no git process is started.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

PARCEL = (
    "class Base:\n    id: str\n\n\n"
    "class Parcel(Base):\n    weight: int\n\n\n"
    "class SentParcel(Base):\n    at: str\n\n\n"
    "def sent(parcel: Parcel) -> SentParcel:\n    return SentParcel()\n"
)
DESK = (
    "from parcel.parcel import Parcel, sent\n\n\n"
    "def _toss(id: str) -> None:\n    gone = sent(Parcel())\n    print(gone)\n\n\n"
    "def toss_parcel(id: str) -> None:\n    _toss(id)\n\n\n"
    "def check_parcel(id: str) -> None:\n    sent(Parcel())\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def write(root: Path, path: str, text: str) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def parcel_out(repo: FakeGit) -> Outcome:
    """What fgraph about parcel --domains prints on the steps of the Bug."""
    path = repo.checkout
    assert (
        fgraph(["add", "term", "parcel", "--means", "A parcel of the shop."], path, repo).status
        == 0
    )
    write(path, "src/parcel/parcel.py", PARCEL)
    write(path, "src/desk/desk.py", DESK)
    return fgraph(["about", "parcel", "--domains"], path, repo)


def test_a_command_that_calls_a_helper_as_a_statement_is_named_under_the_move(
    parcel_out: Outcome,
) -> None:
    assert "        sent  Parcel -> SentParcel\n          run by  toss_parcel  src/desk\n" in (
        parcel_out.out
    )


def test_a_function_that_calls_the_move_as_a_statement_is_named_under_no_run_by_line(
    parcel_out: Outcome,
) -> None:
    assert "check_parcel  src" not in parcel_out.out
