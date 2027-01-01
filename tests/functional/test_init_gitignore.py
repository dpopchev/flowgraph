"""The criterion of S-0366: `fgraph init` keeps local/ out of git.

Run end to end through `run` on a real git repository in tmp_path, its identity from the
environment and no git config of the machine read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_git

pytestmark = pytest.mark.functional

MAKING: Effects = {"make_dir": Path.mkdir, "remove_dir": Path.rmdir, "load_config": read_config}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command in cwd; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No git config of the machine, and an identity for the commits of a test."""
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "a")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "a@a")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with one commit and no .gitignore."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "-m", "first")
    return path


def committed(checkout: Path, text: bytes) -> None:
    """Commit a .gitignore of exactly these bytes."""
    (checkout / ".gitignore").write_bytes(text)
    git(checkout, "add", ".gitignore")
    git(checkout, "commit", "--quiet", "-m", "ignore")


def init(checkout: Path) -> Outcome:
    """Run fgraph init in the checkout."""
    return fgraph_on_git(["init"], checkout, record=False, **MAKING)


class TestARepositoryWithNoGitignore:
    @pytest.fixture
    def outcome(self, checkout: Path) -> Outcome:
        return init(checkout)

    def test_makes_the_gitignore_with_the_one_line(self, outcome: Outcome, checkout: Path) -> None:
        assert (checkout / ".gitignore").read_bytes() == b"/local/\n"

    def test_prints_the_line_it_added(self, outcome: Outcome, checkout: Path) -> None:
        assert outcome.out.splitlines()[1:] == [
            f"gitignore: added /local/ to {checkout / '.gitignore'}",
            "fgraph delivery prints what each command of the record runs",
        ]

    def test_commits_it_with_the_record(self, outcome: Outcome, checkout: Path) -> None:
        assert git(checkout, "show", "--name-only", "--format=", "HEAD").split() == [
            ".fgraph/config.toml",
            ".gitignore",
        ]

    def test_leaves_git_status_no_file_under_local(self, outcome: Outcome, checkout: Path) -> None:
        (checkout / "local" / "inbox").mkdir(parents=True)
        (checkout / "local" / "inbox" / "note").write_text("n\n", encoding="utf-8")
        assert git(checkout, "status", "--short", "--untracked-files=all") == ""


class TestAGitignoreThatIgnoresLocalAlready:
    @pytest.fixture(params=["folder", "link"])
    def outcome(self, checkout: Path, tmp_path: Path, request: pytest.FixtureRequest) -> Outcome:
        committed(checkout, b"build/\nlocal\n")
        if request.param == "link":
            (tmp_path / "away").mkdir()
            (checkout / "local").symlink_to(tmp_path / "away")
        return init(checkout)

    def test_leaves_it_byte_for_byte(self, outcome: Outcome, checkout: Path) -> None:
        assert (checkout / ".gitignore").read_bytes() == b"build/\nlocal\n"

    def test_prints_the_record_alone_and_no_warning(self, outcome: Outcome, checkout: Path) -> None:
        last = "fgraph delivery prints what each command of the record runs\n"
        assert (outcome.out, outcome.err) == (f"record: {checkout / '.fgraph'}\n{last}", "")


class TestAGitignoreThatDoesNot:
    @pytest.fixture
    def outcome(self, checkout: Path) -> Outcome:
        committed(checkout, b"build/\r\n*.pyc")
        return init(checkout)

    def test_keeps_every_other_byte_and_adds_the_line_once(
        self, outcome: Outcome, checkout: Path
    ) -> None:
        assert (checkout / ".gitignore").read_bytes() == b"build/\r\n*.pyc\r\n/local/\r\n"

    def test_commits_it_with_the_record(self, outcome: Outcome, checkout: Path) -> None:
        assert git(checkout, "status", "--short") == ""

    def test_a_second_init_is_refused_and_writes_nothing(
        self, outcome: Outcome, checkout: Path
    ) -> None:
        again = init(checkout)
        assert (again.status, (checkout / ".gitignore").read_bytes()) == (
            2,
            b"build/\r\n*.pyc\r\n/local/\r\n",
        )


class TestAGitignoreWithChangesNotCommitted:
    @pytest.fixture
    def outcome(self, checkout: Path) -> Outcome:
        committed(checkout, b"build/\n")
        (checkout / ".gitignore").write_bytes(b"build/\ndist/\n")
        return init(checkout)

    def test_adds_the_line_to_the_work_of_the_person(
        self, outcome: Outcome, checkout: Path
    ) -> None:
        assert (checkout / ".gitignore").read_bytes() == b"build/\ndist/\n/local/\n"

    def test_does_not_commit_it(self, outcome: Outcome, checkout: Path) -> None:
        assert git(checkout, "status", "--short") == " M .gitignore\n"

    def test_says_so_once_on_the_error_output(self, outcome: Outcome, checkout: Path) -> None:
        assert outcome.err == (
            f"fgraph: warning: {checkout / '.gitignore'} is not committed: "
            "it holds changes not committed or git does not track it yet\n"
        )


class TestAGitignoreGitDoesNotTrackYet:
    def test_is_not_committed_whatever_the_status_setting(self, checkout: Path) -> None:
        git(checkout, "config", "status.showUntrackedFiles", "no")
        (checkout / ".gitignore").write_bytes(b"build/\n")
        init(checkout)
        assert git(checkout, "show", "--name-only", "--format=", "HEAD").split() == [
            ".fgraph/config.toml"
        ]

    def test_gets_the_line_all_the_same(self, checkout: Path) -> None:
        (checkout / ".gitignore").write_bytes(b"build/\n")
        init(checkout)
        assert (checkout / ".gitignore").read_bytes() == b"build/\n/local/\n"


class TestACommitGitRefuses:
    def test_puts_the_gitignore_back_and_makes_no_record(self, checkout: Path) -> None:
        committed(checkout, b"build/")
        hook = checkout / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        refused = init(checkout)
        assert (
            refused.status,
            (checkout / ".gitignore").read_bytes(),
            (checkout / ".fgraph").exists(),
        ) == (2, b"build/", False)


class TestALocalThatIsASymbolicLink:
    @pytest.fixture
    def outcome(self, checkout: Path, tmp_path: Path) -> Outcome:
        (tmp_path / "away").mkdir()
        (checkout / "local").symlink_to(tmp_path / "away")
        return init(checkout)

    def test_makes_the_record_and_adds_no_line(self, outcome: Outcome, checkout: Path) -> None:
        assert (outcome.status, (checkout / ".gitignore").exists()) == (0, False)

    def test_says_so_in_one_warning(self, outcome: Outcome, checkout: Path) -> None:
        assert outcome.err == (
            f"fgraph: warning: /local/ is not added to {checkout / '.gitignore'}: "
            "local is a symbolic link\n"
        )


class TestWhereNoLineIsAdded:
    def test_outside_a_git_work_tree(self, tmp_path: Path) -> None:
        plain = tmp_path / "plain"
        plain.mkdir()
        init(plain)
        assert not (plain / ".gitignore").exists()

    def test_in_a_repository_with_no_commit(self, tmp_path: Path) -> None:
        empty = tmp_path / "empty"
        empty.mkdir()
        git(empty, "init", "--quiet", "--initial-branch", "main")
        init(empty)
        assert (empty / ".gitignore").read_bytes() == b"/local/\n"

    def test_where_git_ignores_the_record(self, checkout: Path) -> None:
        committed(checkout, b".fgraph/\n")
        init(checkout)
        assert (checkout / ".gitignore").read_bytes() == b".fgraph/\n"

    def test_the_line_of_a_folder_below_the_top_names_its_path(self, checkout: Path) -> None:
        (checkout / "sub").mkdir()
        fgraph_on_git(["init"], checkout / "sub", record=False, **MAKING)
        assert (checkout / ".gitignore").read_bytes() == b"/sub/local/\n"
