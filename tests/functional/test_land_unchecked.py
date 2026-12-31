"""The criterion of a landing with no gate: it warns on its error output that nothing was checked.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, the
gate and the install really run; no git process is started (F-0047#1).
"""

import re
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import DEVELOPMENT, GATED_DEVELOPMENT, LAND, ready, run
from tests.tracker.landing import BRANCH, UNCHECKED_WARNING

pytestmark = pytest.mark.functional

PULL_REQUEST = 'merge = "pull-request"\n'
INSTALL_FAILS = '[delivery]\ninstall = "exit 3"\n'
INSTALL_ERROR = (
    'fgraph: error: delivery.install = "exit 3" exited with status 3 -- the landing stands\n'
)


def landed(repo: FakeGit, *argv: str) -> Outcome:
    """Land the Story on main, with the arguments given or those of a worded landing."""
    return run(list(argv) or LAND, repo.checkout, repo)


def without_shas(out: str) -> str:
    """The output with each short sha masked, since it differs with the configuration."""
    return re.sub(r"\b[0-9a-f]{7}\b", "SHA", out)


class TestALandingWithNoGate:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, "")

    def test_the_error_output_is_one_warning_that_nothing_was_checked(self, repo: FakeGit) -> None:
        assert landed(repo).err == (
            "fgraph: warning: nothing was checked:"
            " gate: off -- fgraph config set development.gate COMMAND\n"
        )

    def test_the_status_and_the_standard_output_are_those_of_a_gated_landing(
        self, repo: FakeGit, tmp_path: Path
    ) -> None:
        gated = landed(ready(tmp_path / "gated", "", GATED_DEVELOPMENT))
        outcome = landed(repo)
        assert (outcome.status, without_shas(outcome.out)) == (0, without_shas(gated.out))

    def test_main_takes_the_commits_a_gated_landing_makes(
        self, repo: FakeGit, tmp_path: Path
    ) -> None:
        gated = ready(tmp_path / "gated", "", GATED_DEVELOPMENT)
        landed(repo)
        landed(gated)
        subjects = [subject for _, subject in repo.subjects("main")]
        assert subjects == [subject for _, subject in gated.subjects("main")]


class TestALandingWithAGate:
    def test_the_error_output_is_empty(self, tmp_path: Path) -> None:
        assert landed(ready(tmp_path, "", GATED_DEVELOPMENT)).err == ""


class TestALandingWithNoGateWhoseInstallFails:
    def test_the_warning_comes_first_and_the_error_line_stays_last(self, tmp_path: Path) -> None:
        outcome = landed(ready(tmp_path, INSTALL_FAILS))
        assert (outcome.status, outcome.err) == (2, UNCHECKED_WARNING + INSTALL_ERROR)


class TestALandingThroughAPullRequest:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, "", DEVELOPMENT + PULL_REQUEST)

    def test_a_pull_request_not_yet_merged_says_no_warning(self, repo: FakeGit) -> None:
        outcome = landed(repo, "land", "S-0001")
        assert (outcome.status, outcome.err) == (0, "")

    def test_a_pull_request_already_merged_warns(self, repo: FakeGit) -> None:
        landed(repo, "land", "S-0001")
        repo.merge_on_origin(BRANCH, "Merge pull request")
        repo.pull(repo.checkout)
        assert landed(repo, "land", "S-0001").err == UNCHECKED_WARNING
