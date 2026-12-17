"""A release on a main that takes pull requests alone whose push of the tag is refused: the lines
of the carry and of the tag stay, its install runs, and the refusal ends the error output.

Run on the fake of the port of git and the fake tracker, as test_release_record_open.py is.
"""

from pathlib import Path

import pytest

from flowgraph.development.release_install import WAITS
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_record_pull import KEY, merging, release, taking_pull_requests

pytestmark = pytest.mark.functional

INSTALL = 'install = "true"\n'

# The repository and what fgraph said.
Refused = tuple[FakeGit, Outcome]


def refusing(tmp_path: Path, delivery: str) -> Refused:
    """A release with --yes whose remote holds v0.2.0 already, so the push of its tag is refused."""
    repo = taking_pull_requests(tmp_path, delivery)
    repo.remote().tags["v0.2.0"] = repo.tags["v0.1.0"]
    return repo, release(repo, merging(repo), "--yes")


class TestWithAnInstall:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return refusing(tmp_path, f"{KEY}{INSTALL}")

    def test_it_exits_with_2(self, refused: Refused) -> None:
        assert refused[1].status == 2

    def test_the_install_runs_and_the_note_waits_on_main(self, refused: Refused) -> None:
        assert refused[1].out.endswith(f"installed: true passed\n{WAITS.format(tag='v0.2.0')}")

    def test_the_lines_of_the_tag_stay_before_the_install(self, refused: Refused) -> None:
        tagged = refused[0].tags["v0.2.0"].sha[:7]
        assert f"tagged v0.2.0 at {tagged}\ninstalled: true passed\n" in refused[1].out

    def test_the_refusal_ends_the_error_output(self, refused: Refused) -> None:
        tagged = refused[0].tags["v0.2.0"].sha[:7]
        assert (
            f"-- v0.2.0 is tagged at {tagged}, it is not pushed" in refused[1].err.splitlines()[-1]
        )


class TestWithNoInstall:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return refusing(tmp_path, KEY)

    def test_it_exits_with_2(self, refused: Refused) -> None:
        assert refused[1].status == 2

    def test_the_output_ends_with_the_line_of_the_tag(self, refused: Refused) -> None:
        tagged = refused[0].tags["v0.2.0"].sha[:7]
        assert refused[1].out.endswith(f"tagged v0.2.0 at {tagged}\n")
