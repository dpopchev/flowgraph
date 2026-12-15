"""The criterion of B-0200: under `delivery.install_at` release a landing installs nothing.

Run end to end through the command on the fake of the port of git, as tests/functional/
test_show_release_install.py does: the landing keeps no progress line and fgraph show answers
installed no, until the release that holds its commit runs the install.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import INSTALLING, landed, run, steps

pytestmark = pytest.mark.functional

AT_RELEASE = f'{INSTALLING}install_at = "release"\n'


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def shown(checkout: Path, repo: FakeGit) -> Outcome:
    """The text fgraph show lists for S-0001."""
    return run(["show", "S-0001"], checkout, repo)


def test_a_landing_under_install_at_release_lists_installed_no_and_no_progress_line(
    repo: FakeGit,
) -> None:
    out = shown(landed(repo, AT_RELEASE), repo).out
    assert (steps(out)["installed"], "installed: true" in out) == (("no", ""), False)


def test_a_landing_under_the_default_install_at_lists_installed_yes(repo: FakeGit) -> None:
    out = shown(landed(repo, INSTALLING), repo).out
    assert (steps(out)["installed"], "installed: true" in out) == (("yes", ""), True)


def test_the_release_that_holds_the_landing_lists_installed_yes(repo: FakeGit) -> None:
    checkout = landed(repo, AT_RELEASE)
    run(["verify", "S-0001", "--yes", "it holds"], checkout, repo)
    run(["release", "--yes"], checkout, repo)
    assert steps(shown(checkout, repo).out)["installed"] == ("yes", "")


def test_a_landing_line_kept_before_the_key_is_set_is_not_read_as_an_install(
    repo: FakeGit,
) -> None:
    checkout = landed(repo, INSTALLING)
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8") + 'install_at = "release"\n', encoding="utf-8")
    repo.commit_all(checkout, "chore: set install_at", ".fgraph/config.toml")
    assert steps(shown(checkout, repo).out)["installed"] == ("no", "")
