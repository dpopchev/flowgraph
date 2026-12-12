"""The criterion of the steps of done: fgraph show of a completed work item lists the six.

Run end to end through the command on the fake of the port of git, tests/functional/fake_git.py,
with an origin the fake holds; no git process is started (F-0047#1). The gate and the install
are the real ones.
"""

import json
from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import (
    GATED_DEVELOPMENT,
    INSTALLING,
    LANDING,
    landed,
    run,
    steps,
)

pytestmark = pytest.mark.functional

PUSHING = "[delivery]\npush = true\n"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A Story landed under a delivery that installs and does not push."""
    return landed(repo, INSTALLING)


def shown(checkout: Path, repo: FakeGit) -> dict[str, tuple[str, str]]:
    """The steps of S-0001 as fgraph show lists them."""
    return steps(run(["show", "S-0001"], checkout, repo).out)


def test_after_the_landing_merged_is_yes_with_the_commit_of_main(
    checkout: Path, repo: FakeGit
) -> None:
    done = next(sha for sha, message in repo.subjects("main") if message == LANDING)[:7]
    assert shown(checkout, repo)["merged"] == ("yes", done)


def test_after_the_landing_tagged_is_no(checkout: Path, repo: FakeGit) -> None:
    assert shown(checkout, repo)["tagged"] == ("no", "")


def test_the_tests_are_yes_with_the_gate_of_the_configuration(
    checkout: Path, repo: FakeGit
) -> None:
    assert shown(checkout, repo)["tests"] == ("yes", "true")


def test_the_record_is_no_before_the_answer_of_verify(checkout: Path, repo: FakeGit) -> None:
    assert shown(checkout, repo)["record"] == ("no", "1 completed, 0 open, verified no")


def test_the_record_is_yes_once_verify_answered_yes(checkout: Path, repo: FakeGit) -> None:
    run(["verify", "S-0001", "--yes", "it holds"], checkout, repo)
    assert shown(checkout, repo)["record"] == ("yes", "1 completed, 0 open, verified yes")


def test_after_the_release_tagged_is_yes_with_its_tag(checkout: Path, repo: FakeGit) -> None:
    run(["verify", "S-0001", "--yes", "it holds"], checkout, repo)
    run(["release", "--yes"], checkout, repo)
    assert shown(checkout, repo)["tagged"] == ("yes", "v0.1.0")


def test_with_the_push_off_pushed_is_off(checkout: Path, repo: FakeGit) -> None:
    assert shown(checkout, repo)["pushed"] == ("off", "")


class TestAPushThatTheOriginIsBehind:
    @pytest.fixture
    def behind(self, repo: FakeGit) -> Path:
        """A Story landed under a delivery that pushes, set after the landing, none pushed."""
        checkout = landed(repo, INSTALLING)
        config = checkout / ".fgraph" / "config.toml"
        config.write_text(f"{GATED_DEVELOPMENT}{PUSHING}", encoding="utf-8")
        repo.commit_all(checkout, "chore: push", ".fgraph/config.toml")
        return checkout

    def test_pushed_is_no_while_the_remote_is_behind(self, behind: Path, repo: FakeGit) -> None:
        assert shown(behind, repo)["pushed"] == ("no", "")

    def test_pushed_is_yes_once_main_is_pushed(self, behind: Path, repo: FakeGit) -> None:
        repo.push("main")
        assert shown(behind, repo)["pushed"] == ("yes", "")


def test_with_the_install_unset_installed_is_off(repo: FakeGit) -> None:
    assert shown(landed(repo, ""), repo)["installed"] == ("off", "")


def test_with_the_install_set_and_run_installed_is_yes(checkout: Path, repo: FakeGit) -> None:
    assert shown(checkout, repo)["installed"] == ("yes", "")


def test_the_json_lists_the_same_answer_of_merged(checkout: Path, repo: FakeGit) -> None:
    document = json.loads(run(["show", "S-0001", "--format", "json"], checkout, repo).out)
    assert document["done"]["merged"]["answer"] == "yes"


def test_the_show_leaves_git_status_clean(checkout: Path, repo: FakeGit) -> None:
    shown(checkout, repo)
    assert repo.uncommitted(checkout) == []


def test_the_show_leaves_the_record_as_it_was(checkout: Path, repo: FakeGit) -> None:
    before = repo.head(checkout).sha
    shown(checkout, repo)
    assert repo.head(checkout).sha == before
