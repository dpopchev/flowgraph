"""The criterion of S-0098: fgraph status says that the branch of a started work item is old.

A record whose `config.toml` holds `[development] enabled = true` and `branch_max = "1d"`, and a
Story started two days before: `fgraph status` and `fgraph watch` say `its branch is older than 1d`
on a line of its own below its line, alone and under a Feature, and nothing is refused. Run end to
end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

STARTED = datetime(2026, 1, 1, tzinfo=UTC)
ONE_DAY = STARTED + timedelta(days=1)
TWO_DAYS = STARTED + timedelta(days=2)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
AGED = '[development]\nenabled = true\nbranch_max = "1d"\n'
AGED_TRUNK = '[development]\nenabled = true\nmode = "trunk"\nbranch_max = "1d"\n'
NO_AGE = '[development]\nenabled = true\nbranch_max = "soon"\n'
WORDS = 'development.branch_max is "soon": it takes a whole number of days of 1 or more, as 1d'
PLAIN = "  S-0001  0/1 T  title 1"
OLD = "  its branch is older than 1d"


def story(number: int, *parent: str) -> list[str]:
    """The command that adds the Story of that title, under the parent given."""
    return ["add", "story", f"title {number}", *CRITERION, *parent]


def task(parent: str) -> list[str]:
    """The command that adds a Task with a check to that work item."""
    output = ["--output", "an output", "--check", "make test"]
    return ["add", "task", "a task title", "--parent", parent, *output]


def at_clock(argv: Sequence[str], cwd: Path, repo: FakeGit, at: datetime = STARTED) -> Outcome:
    """Run the command in cwd on its files and the fake git of the test, at `at`."""
    return fgraph_on_fake(argv, cwd, repo, at, run_check=lambda command, directory: 0)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def init(repo: FakeGit, config: str | None) -> Path:
    """The checkout of main holding the config.toml given, none when config is None."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "keep").touch()
    if config is not None:
        (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: start the record")
    return path


def started_under(repo: FakeGit, config: str | None) -> Path:
    """The checkout of that config, S-0001 with its Task added and S-0001 started at STARTED."""
    path = init(repo, config)
    for argv in (story(1), task("S-0001"), ["start", "S-0001"]):
        at_clock(argv, path, repo)
    return path


def lines_of(outcome: Outcome) -> list[str]:
    """The lines of the output of the run."""
    return outcome.out.splitlines()


class TestTwoDaysAfterTheStart:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        return started_under(repo, AGED)

    def test_status_says_the_branch_is_older_than_the_age(
        self, checkout: Path, repo: FakeGit
    ) -> None:
        assert OLD in lines_of(at_clock(["status"], checkout, repo, TWO_DAYS))

    def test_watch_says_the_branch_is_older_than_the_age(
        self, checkout: Path, repo: FakeGit
    ) -> None:
        assert OLD in lines_of(at_clock(["watch", "--count", "1"], checkout, repo, TWO_DAYS))

    def test_starting_a_task_in_the_worktree_is_not_refused(
        self, checkout: Path, repo: FakeGit
    ) -> None:
        worktree = next(path for path in repo.worktrees if path != checkout)
        assert at_clock(["start", "T-0001"], worktree, repo, TWO_DAYS).status == 0


class TestOneDayAfterTheStart:
    def test_status_says_nothing_at_the_age_exactly(self, repo: FakeGit) -> None:
        assert PLAIN in lines_of(at_clock(["status"], started_under(repo, AGED), repo, ONE_DAY))


class TestAStoryLeftInBacklog:
    def test_its_line_says_nothing_of_an_age(self, repo: FakeGit) -> None:
        path = started_under(repo, AGED)
        at_clock(story(2), path, repo)
        assert "  S-0002  []  title 2" in lines_of(at_clock(["status"], path, repo, TWO_DAYS))


class TestAStoryUnderAFeature:
    def test_the_word_below_its_line_is_two_columns_in(self, repo: FakeGit) -> None:
        path = init(repo, AGED)
        add_feature = ["add", "feature", "a feature title", "--criterion", "a criterion"]
        for argv in (add_feature, story(1, "--parent", "F-0001"), task("S-0001")):
            at_clock(argv, path, repo)
        at_clock(["start", "F-0001"], path, repo)
        assert "    its branch is older than 1d" in lines_of(
            at_clock(["status"], path, repo, TWO_DAYS)
        )


class TestTheTrunk:
    def test_status_says_nothing_of_an_age(self, repo: FakeGit) -> None:
        assert PLAIN in lines_of(
            at_clock(["status"], started_under(repo, AGED_TRUNK), repo, TWO_DAYS)
        )


class TestWithoutTheKey:
    def test_status_says_nothing_of_an_age(self, repo: FakeGit) -> None:
        assert PLAIN in lines_of(
            at_clock(["status"], started_under(repo, DEVELOPMENT_ON), repo, TWO_DAYS)
        )


class TestTheKey:
    def test_config_show_lists_the_age(self, repo: FakeGit) -> None:
        path = init(repo, AGED)
        assert 'development.branch_max = "1d"' in lines_of(at_clock(["config", "show"], path, repo))

    def test_config_show_lists_none_by_default(self, repo: FakeGit) -> None:
        path = init(repo, DEVELOPMENT_ON)
        assert "development.branch_max = none" in lines_of(at_clock(["config", "show"], path, repo))

    def test_config_set_writes_the_age(self, repo: FakeGit) -> None:
        path = init(repo, DEVELOPMENT_ON)
        assert at_clock(["config", "set", "development.branch_max", "2d"], path, repo) == Outcome(
            0, 'set development.branch_max = "2d"\n', ""
        )

    def test_a_value_that_is_no_age_is_refused(self, repo: FakeGit) -> None:
        path = init(repo, NO_AGE)
        outcome = at_clock(["status"], path, repo)
        assert (outcome.status, outcome.err.splitlines()[-1].endswith(WORDS)) == (2, True)
