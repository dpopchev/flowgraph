"""The criterion of B-0271: under `delivery.install_at` release a landing that tags installs.

Run end to end through the command on the fake of the port of git, tests/functional/fake_git.py,
and, through a pull request, the fake of the port of the tracker, with the real gate and the real
runner of the install; no git process is started (F-0047#1) and no socket is opened.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.development.gate import run_gate
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import merging, takes_pull_requests
from tests.functional.land_setup import CRITERION, LAND, ready, run, steps
from tests.functional.test_land_record_open import unmerged_record
from tests.tracker.landing import LAND as LAND_PULL
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

AT_RELEASE = '[delivery]\ninstall = "true"\ninstall_at = "release"\n'
CLOSE = f'{AT_RELEASE}tag = "close"\n'
FEATURE_CLOSE = f'{AT_RELEASE}tag = "feature-close"\n'
FAILING = CLOSE.replace('"true"', '"false"')
CARRIED = f'{CLOSE}push = true\nmain = "pull-request"\n'
INSTALLED = "installed: true passed"
WAITS = "the note of the install of v0.1.0 waits on main for fgraph record push"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def installed(checkout: Path, repo: FakeGit, item: str = "S-0001") -> str:
    """The answer fgraph show lists for the install of that work item."""
    return steps(run(["show", item], checkout, repo).out)["installed"][0]


def landed(tmp_path: Path, delivery: str) -> tuple[FakeGit, Outcome]:
    """A standalone Story ready under that delivery, landed by fgraph land."""
    repo = ready(tmp_path, delivery)
    return repo, run(LAND, repo.checkout, repo)


class TestAStandaloneWorkItemUnderClose:
    def test_the_landing_ends_with_the_install(self, tmp_path: Path) -> None:
        outcome = landed(tmp_path, CLOSE)[1]
        assert outcome.out.splitlines()[-1] == INSTALLED

    def test_show_reads_installed_yes(self, tmp_path: Path) -> None:
        repo = landed(tmp_path, CLOSE)[0]
        assert installed(repo.checkout, repo) == "yes"


def worked(worktree: Path, task: str, repo: FakeGit) -> None:
    """Do the work of the one Task of the started Story in its worktree and complete it."""
    run(["start", task], worktree, repo)
    (worktree / f"{task}.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work", f"{task}.txt")
    run(["complete", task, "--commit", done], worktree, repo)


def first_of_a_feature(tmp_path: Path, repo: FakeGit) -> Outcome:
    """A Feature of two Stories under feature-close, its first Story landed."""
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"[development]\nenabled = true\n{FEATURE_CLOSE}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    add = ["add", "feature", "a feature title", "--criterion", "one", "--criterion", "two"]
    run(add, checkout, repo)
    for number in ("1", "2"):
        story = ["add", "story", f"Story {number}", *CRITERION, "--parent", "F-0001"]
        run([*story, "--realizes", number], checkout, repo)
        task = ["add", "task", "a task title", "--parent", f"S-000{number}"]
        run([*task, "--output", f"T-000{number}.txt", "--check", "make test"], checkout, repo)
    started = run(["start", "F-0001"], checkout, repo).out.splitlines()[-1]
    worked(Path(started.split(" in ", 1)[1]), "T-0001", repo)
    return run(["land", "S-0001", "--message", "feat: land one"], checkout, repo)


def closing(tmp_path: Path, repo: FakeGit) -> Outcome:
    """The second Story of the Feature worked and landed, which completes the Feature."""
    first_of_a_feature(tmp_path, repo)
    [worktree] = (tmp_path / "project.worktrees").glob("S-0002-*")
    worked(worktree, "T-0002", repo)
    return run(["land", "S-0002", "--message", "feat: land two"], repo.checkout, repo)


class TestAFeatureUnderFeatureClose:
    def test_the_landing_that_closes_it_ends_with_the_install(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert closing(tmp_path, repo).out.splitlines()[-1] == INSTALLED

    def test_the_earlier_story_reads_installed_yes(self, tmp_path: Path, repo: FakeGit) -> None:
        closing(tmp_path, repo)
        assert installed(repo.checkout, repo) == "yes"

    def test_a_story_that_closes_nothing_runs_no_install(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        outcome = first_of_a_feature(tmp_path, repo)
        said = (outcome.status, "installed:" in outcome.out, installed(repo.checkout, repo))
        assert said == (0, False, "no")


def carried(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """A Story landed on a main that takes pull requests alone, its record carried or not."""
    checkout = takes_pull_requests(tmp_path, repo, tracker, CARRIED)
    return fgraph_on_fake(
        LAND_PULL,
        checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
        run_gate=run_gate,
    )


class TestMainCarriedByARecordPullRequest:
    def test_the_install_follows_the_tag_and_its_note_waits(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        lines = carried(tmp_path, repo, merging(repo)).out.splitlines()
        assert (lines[-4].startswith("tagged v0.1.0 at "), lines[-2:]) == (
            True,
            [INSTALLED, WAITS],
        )

    def test_the_note_is_the_head_of_main_and_the_remote_lacks_it(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        carried(tmp_path, repo, merging(repo))
        assert repo.remote().heads["main"] != repo.heads["main"]

    def test_left_open_it_runs_no_install(self, tmp_path: Path, repo: FakeGit) -> None:
        outcome = carried(tmp_path, repo, unmerged_record(repo))
        assert (outcome.status, "installed:" in outcome.out) == (0, False)


class TestAFailingInstall:
    def test_it_exits_two_and_says_the_landing_stands(self, tmp_path: Path) -> None:
        outcome = landed(tmp_path, FAILING)[1]
        said = (outcome.status, outcome.err.splitlines()[-1])
        warned = 'delivery.install = "false" exited with status 1 -- the landing stands'
        assert said == (2, f"fgraph: error: {warned}")

    def test_it_keeps_no_install_of_the_tag(self, tmp_path: Path) -> None:
        repo = landed(tmp_path, FAILING)[0]
        assert list((repo.checkout / ".fgraph" / "releases").glob("*.toml")) == []
