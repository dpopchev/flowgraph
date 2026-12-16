"""A landing on a main that takes pull requests alone, refused before anything is merged.

Under delivery.main = "pull-request" the record reaches the remote main by a record-pull-request,
which carries the commits of the record alone: a merge made on main by any other way of
development.merge puts a commit outside the record there, the carry needs a tracker, and a commit
of main outside the record cannot be carried. Each is refused, exit 2, with nothing merged or
pushed. Run on the fakes of git and of the tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import TAKES_PULL_REQUESTS, merging, takes_pull_requests
from tests.functional.land_setup import LAND, fgraph, ready
from tests.tracker.landing import fgraph as on_tracker

pytestmark = pytest.mark.functional


@pytest.mark.parametrize(
    ("merge", "argv"),
    [("merge-commit", LAND), ("squash", LAND), ("fast-forward", ["land", "S-0001"])],
)
def test_a_merge_made_on_main_is_refused_naming_the_key(
    tmp_path: Path, merge: str, argv: list[str]
) -> None:
    development = f'[development]\nenabled = true\nmerge = "{merge}"\n'
    repo = ready(tmp_path, TAKES_PULL_REQUESTS, development)
    before = repo.heads["main"]
    outcome = fgraph(argv, repo.checkout, repo)
    why = (
        'S-0001 cannot land: delivery.main = "pull-request" brings the record alone to main by a'
        f' pull request, and development.merge = "{merge}" merges on main -- run fgraph config'
        " set development.merge pull-request"
    )
    assert (outcome.status, outcome.err.splitlines()[-1], repo.heads["main"], repo.pushes) == (
        2,
        f"fgraph: error: {why}",
        before,
        [],
    )


def test_a_record_with_no_tracker_is_refused_naming_tracker_name(tmp_path: Path) -> None:
    development = '[development]\nenabled = true\nmerge = "pull-request"\n'
    repo: FakeGit = ready(tmp_path, TAKES_PULL_REQUESTS, development)
    outcome = fgraph(["land", "S-0001"], repo.checkout, repo)
    why = (
        'S-0001 cannot land: delivery.main = "pull-request" carries the record by a'
        " record-pull-request in the tracker, and no tracker is set -- set tracker.name with"
        " fgraph config set"
    )
    assert (outcome.status, outcome.err.splitlines()[-1], repo.pushes) == (
        2,
        f"fgraph: error: {why}",
        [],
    )


def test_a_commit_of_main_outside_the_record_is_refused_before_the_merge(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    tracker = merging(repo)
    checkout = takes_pull_requests(tmp_path, repo, tracker)
    (checkout / "notes.txt").write_text("a note\n", encoding="utf-8")
    sha = repo.commit_all(checkout, "docs: write a note", "notes.txt")
    outcome = on_tracker(["land", "S-0001"], checkout, repo, tracker)
    why = (
        f"S-0001 cannot land, nothing is merged: fgraph record push carries the commits of the"
        f" record alone: {sha[:7]} docs: write a note changes notes.txt -- nothing is pushed and"
        " no record-pull-request is opened"
    )
    assert (outcome.status, outcome.err.splitlines()[-1], repo.pushes, tracker.asked) == (
        2,
        f"fgraph: error: {why}",
        [],
        [],
    )
