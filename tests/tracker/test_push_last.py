"""fgraph tracker push keeps what it last wrote of each counterpart in .fgraph/tracker-last.toml."""

import tomllib
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.development.git_command import NO_IDENTITY
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
LAST = ".fgraph/tracker-last.toml"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, the mapping committed."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def held(repo: FakeGit) -> dict[str, dict[str, str]]:
    """The tables of the file the push kept."""
    return tomllib.loads((repo.checkout / LAST).read_text(encoding="utf-8"))


def test_the_file_holds_the_title_and_the_state_under_each_external_name(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    assert held(repo) == {
        "AB#1": {"title": "A feature", "state": "Doing", "blocked": "no"},
        "AB#2": {"title": "A bug", "state": "Removed", "blocked": "no"},
        "AB#3": {"title": "A story", "state": "Doing", "blocked": "no"},
    }


def test_a_blocked_item_is_kept_blocked(repo: FakeGit) -> None:
    run(["block", "S-0001", "--reason", "a reason", "--waiting-on", "Ada"], repo, FakeTracker())
    run(PUSH, repo, FakeTracker())
    assert held(repo)["AB#3"]["blocked"] == "yes"


def test_the_file_is_committed_in_the_push_commit(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    assert LAST in (repo.files_of(repo.subjects("main")[-1][0]) or [])


def test_a_second_push_makes_no_commit(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    before = repo.subjects("main")
    run(PUSH, repo, FakeTracker())
    assert repo.subjects("main") == before


def test_a_second_push_changes_no_byte_of_the_file(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    first = (repo.checkout / LAST).read_bytes()
    run(PUSH, repo, FakeTracker())
    assert (repo.checkout / LAST).read_bytes() == first


def test_a_corrupt_file_is_refused_naming_it(repo: FakeGit) -> None:
    (repo.checkout / LAST).write_text("not [ toml", encoding="utf-8")
    outcome = run(PUSH, repo, FakeTracker())
    assert (outcome.status, "tracker-last.toml" in outcome.err) == (2, True)


def test_a_push_refused_at_its_commit_leaves_no_last_written(repo: FakeGit) -> None:
    repo.refusing_commits = NO_IDENTITY
    outcome = run(PUSH, repo, FakeTracker())
    assert (outcome.status, (repo.checkout / LAST).exists()) == (2, False)


def test_a_push_refused_for_no_identity_creates_nothing_in_the_tracker(repo: FakeGit) -> None:
    repo.refusing_commits = NO_IDENTITY
    tracker = FakeTracker()
    outcome = run(PUSH, repo, tracker)
    assert (outcome.status, NO_IDENTITY in outcome.err, tracker.created) == (2, True, [])
