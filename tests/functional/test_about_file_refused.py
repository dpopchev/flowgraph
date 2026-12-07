"""A path fgraph about cannot answer for is refused, naming why, and nothing is written.

Run end to end through `run` on a record in a temporary directory.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.cli import open_git
from flowgraph.development.commit import OpenGit
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def about(text: str, cwd: Path, git: OpenGit) -> Outcome:
    """Run fgraph about the text in cwd, whose record is `.fgraph/`, inside the git given."""
    return fgraph(["about", text], cwd, open_git=git)


class TestAFileOutsideAGitWorkTree:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Outcome:
        (tmp_path / "work.txt").write_text("a file\n", encoding="utf-8")
        return about("work.txt", tmp_path, lambda _: None)

    def test_about_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_about_says_the_answer_is_read_from_git(self, refused: Outcome) -> None:
        assert "the answer for a file is read from git" in refused.err


class TestAFileOutsideTheWorkTreeOfTheDirectory:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Outcome:
        (tmp_path / "elsewhere.txt").write_text("a file\n", encoding="utf-8")
        project = tmp_path / "project"
        project.mkdir()
        subprocess.run(["git", "init", "--quiet"], cwd=project, check=True)
        return about("../elsewhere.txt", project, open_git)

    def test_about_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_about_says_the_answer_is_read_from_git(self, refused: Outcome) -> None:
        assert "is outside the git work tree" in refused.err


class TestAWordThatIsNoIdNoTermAndNoFile:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Outcome:
        return about("nope", tmp_path, lambda _: None)

    def test_about_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_about_names_the_id_the_term_and_the_file(self, refused: Outcome) -> None:
        said = "'nope' is no Story, Upkeep, Bug, Spike or Feature id, no term in the record"
        assert said + " and no file\n" in refused.err
