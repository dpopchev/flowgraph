"""The criterion of a release with no install or no push: it warns that each did not happen.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, with the
real runner of the install; no git process is started (F-0047#1).
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_bump import ADD_STORY, fgraph, land, project, version_tags

pytestmark = pytest.mark.functional

NOT_INSTALLED = (
    "fgraph: warning: nothing was installed:"
    " install: off -- fgraph config set delivery.install COMMAND\n"
)
NOT_PUSHED = (
    "fgraph: warning: main and the tag were not pushed:"
    " push: off -- fgraph config set delivery.push true\n"
)
INSTALLING = '[delivery]\ninstall = "true"\n'
DELIVERING = '[delivery]\npush = true\ninstall = "true"\n'
PUSHING = "[delivery]\npush = true\n"
INSTALL_FAILS = '[delivery]\ninstall = "exit 3"\n'
INSTALL_ERROR = (
    'fgraph: error: delivery.install = "exit 3" exited with status 3 -- the tag stands\n'
)


def landed_and_verified(tmp_path: Path, delivery: str) -> FakeGit:
    """A project tagged v0.1.0 under that delivery, a Story landed on it and verified."""
    repo = project(tmp_path, delivery)
    if "push = true" in delivery:
        repo.track("main")
    land(repo, ADD_STORY)
    return repo


def release(repo: FakeGit, *argv: str) -> Outcome:
    """Run fgraph release in the checkout of main."""
    return fgraph(["release", *argv], repo.checkout, repo)


class TestAReleaseWithNoInstallAndNoPush:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return landed_and_verified(tmp_path, "")

    def test_it_warns_of_the_install_then_of_the_push(self, repo: FakeGit) -> None:
        assert release(repo, "--yes").err == NOT_INSTALLED + NOT_PUSHED

    def test_the_status_the_standard_output_and_the_tag_are_as_before(self, repo: FakeGit) -> None:
        outcome = release(repo, "--yes")
        said = f"tagged v0.2.0 at {repo.heads['main'][:7]}\n"
        assert (outcome.status, outcome.out, version_tags(repo)) == (0, said, ["v0.1.0", "v0.2.0"])

    def test_the_plan_of_the_release_says_no_warning(self, repo: FakeGit) -> None:
        outcome = release(repo)
        assert (outcome.status, outcome.err) == (0, "")

    def test_a_refusal_says_no_warning(self, repo: FakeGit) -> None:
        outcome = release(repo, "--version", "v0.0.5")
        assert (outcome.status, "warning" in outcome.err) == (2, False)


@pytest.mark.parametrize(
    ("delivery", "said"),
    [(DELIVERING, ""), (INSTALLING, NOT_PUSHED), (PUSHING, NOT_INSTALLED)],
    ids=["both set", "no push", "no install"],
)
def test_a_release_warns_of_the_step_that_is_off_alone(
    tmp_path: Path, delivery: str, said: str
) -> None:
    outcome = release(landed_and_verified(tmp_path, delivery), "--yes")
    assert (outcome.status, outcome.err) == (0, said)


def test_the_warning_comes_before_the_error_of_an_install_that_fails(tmp_path: Path) -> None:
    outcome = release(landed_and_verified(tmp_path, INSTALL_FAILS), "--yes")
    assert (outcome.status, outcome.err) == (2, NOT_PUSHED + INSTALL_ERROR)


def test_a_release_with_the_development_off_warns_too(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    repo.commit_all(checkout, "chore: start the project")
    add_task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "work.txt"]
    for argv in (
        ADD_STORY,
        add_task,
        ["start", "S-0001"],
        ["start", "T-0001"],
        ["complete", "T-0001"],
        ["complete", "S-0001"],
        ["verify", "S-0001", "--yes", "it holds"],
    ):
        fgraph(argv, checkout, repo)
    outcome = release(repo, "--yes")
    assert (outcome.status, outcome.err) == (0, NOT_INSTALLED + NOT_PUSHED)
