"""The criterion of S-0128: a record in a folder named once, found by every command with no --dir.

Given a repository whose record lives in `.dpopchev/`, relative to its root and not tracked by git,
when `fgraph status` is run in it with no --dir, then it lists the record of that folder, named
once for the repository. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py, whose configuration holds the key `fgraph.record`; no git process
is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
NAMED = ".dpopchev"
DEVELOPMENT_ON = "[development]\nenabled = true\n"
LINE = (
    "fgraph: error: git config fgraph.record names {}, which is no directory"
    " -- run fgraph init, or name another with git config fgraph.record PATH"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def naming(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on its files and the fake git, the record named by its key."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        record=False,
        run_check=lambda command, directory: 0,
        make_dir=Path.mkdir,
        find_named=repo.find_named,
    )


@pytest.fixture
def repository(repo: FakeGit) -> Path:
    """A repository on main with one commit, whose folder `.dpopchev/` is ignored by git."""
    path = repo.checkout
    (path / "README.md").write_text("a readme\n", encoding="utf-8")
    repo.commit_all(path, "first")
    repo.ignore(f"{NAMED}/", ".git/info/exclude")
    return path


@pytest.fixture
def named(repository: Path, repo: FakeGit) -> Path:
    """The repository with a Story in `.dpopchev/`, the folder git config fgraph.record names."""
    record = repository / NAMED
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = false\n", encoding="utf-8")
    assert naming(["--dir", str(record), *ADD_STORY], repository, repo).status == 0
    repo.config["fgraph.record"] = NAMED
    return repository


@pytest.fixture
def developed(repository: Path, repo: FakeGit) -> Path:
    """The repository with a Story and a Task in `.dpopchev/`, the development on, the key set."""
    record = repository / NAMED
    record.mkdir()
    (record / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    naming(["--dir", str(record), *ADD_STORY], repository, repo)
    naming(["--dir", str(record), *ADD_TASK], repository, repo)
    repo.config["fgraph.record"] = NAMED
    return repository


@pytest.fixture
def tracked(repo: FakeGit) -> Path:
    """A repository whose record `docs/record` is tracked, the key naming it, the development on."""
    path = repo.checkout
    record = path / "docs" / "record"
    record.mkdir(parents=True)
    (path / "README.md").write_text("a readme\n", encoding="utf-8")
    (record / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    repo.commit_all(path, "first")
    naming(["--dir", str(record), *ADD_STORY], path, repo)
    naming(["--dir", str(record), *ADD_TASK], path, repo)
    repo.config["fgraph.record"] = "docs/record"
    return path


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """Where the worktree of the branch of the Story is checked out."""
    return tmp_path / WORKTREE


class TestARecordInTheFolderTheKeyNames:
    def test_status_with_no_dir_prints_what_status_of_the_folder_prints(
        self, named: Path, repo: FakeGit
    ) -> None:
        by_dir = naming(["--dir", str(named / NAMED), "status"], named, repo)
        outcome = naming(["status"], named, repo)
        assert (outcome.status, outcome.out) == (0, by_dir.out)

    def test_status_from_a_subdirectory_prints_the_same(self, named: Path, repo: FakeGit) -> None:
        (named / "src").mkdir()
        by_dir = naming(["--dir", str(named / NAMED), "status"], named, repo)
        outcome = naming(["status"], named / "src", repo)
        assert (outcome.status, outcome.out) == (0, by_dir.out)

    def test_the_help_names_the_folder(self, named: Path, repo: FakeGit) -> None:
        assert naming([], named, repo).out.endswith(f"record: {named / NAMED}\n")

    def test_the_help_names_the_folder_with_a_fgraph_folder_beside_it(
        self, named: Path, repo: FakeGit
    ) -> None:
        (named / ".fgraph").mkdir()
        assert naming([], named, repo).out.endswith(f"record: {named / NAMED}\n")

    def test_show_finds_the_story(self, named: Path, repo: FakeGit) -> None:
        outcome = naming(["show", "S-0001"], named, repo)
        assert (outcome.status, outcome.out.splitlines()[0][:6]) == (0, "S-0001")

    def test_add_writes_the_item_in_the_folder(self, named: Path, repo: FakeGit) -> None:
        naming(ADD_OTHER, named, repo)
        assert (named / NAMED / "items" / "S-0002.toml").is_file()

    def test_add_leaves_no_commit(self, named: Path, repo: FakeGit) -> None:
        outcome = naming(ADD_OTHER, named, repo)
        assert (outcome.status, len(repo.subjects("main"))) == (0, 1)

    def test_the_write_made_through_dir_was_not_committed(self, named: Path, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 1

    def test_dir_names_another_folder_whatever_the_key_says(
        self, named: Path, repo: FakeGit
    ) -> None:
        (named / "other").mkdir()
        (named / "other" / "config.toml").write_text(
            "[development]\nenabled = false\n", encoding="utf-8"
        )
        outcome = naming(["--dir", str(named / "other")], named, repo)
        assert outcome.out.endswith(f"record: {named / 'other'}\n")


class TestAKeyThatNamesNoDirectory:
    @pytest.fixture
    def missing(self, repository: Path, repo: FakeGit) -> Path:
        repo.config["fgraph.record"] = "missing"
        return repository

    def test_status_exits_with_two_naming_the_key_and_the_path(
        self, missing: Path, repo: FakeGit
    ) -> None:
        outcome = naming(["status"], missing, repo)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (
            2,
            LINE.format(missing / "missing"),
        )

    def test_status_exits_with_two_though_a_fgraph_folder_is_beside_it(
        self, missing: Path, repo: FakeGit
    ) -> None:
        (missing / ".fgraph").mkdir()
        outcome = naming(["status"], missing, repo)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (
            2,
            LINE.format(missing / "missing"),
        )


class TestInitWithTheKeySet:
    @pytest.fixture
    def keyed(self, repository: Path, repo: FakeGit) -> Path:
        repo.config["fgraph.record"] = NAMED
        return repository

    def test_init_names_the_folder_it_makes(self, keyed: Path, repo: FakeGit) -> None:
        outcome = naming(["init"], keyed, repo)
        last = "fgraph delivery prints what each command of the record runs\n"
        assert (outcome.status, outcome.out) == (0, f"record: {keyed / NAMED}\n{last}")

    def test_init_makes_the_record_in_the_folder_and_no_fgraph_folder(
        self, keyed: Path, repo: FakeGit
    ) -> None:
        naming(["init"], keyed, repo)
        assert ((keyed / NAMED / "config.toml").is_file(), (keyed / ".fgraph").exists()) == (
            True,
            False,
        )

    def test_init_refuses_a_folder_that_is_there(self, named: Path, repo: FakeGit) -> None:
        outcome = naming(["init"], named, repo)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: {named / NAMED} holds a record already",
        )


class TestAStartOnARecordNamedAndIgnored:
    def test_start_makes_its_branch(self, developed: Path, tmp_path: Path, repo: FakeGit) -> None:
        outcome = naming(["start", "S-0001"], developed, repo)
        assert (outcome.status, outcome.out) == (
            0,
            f"started S-0001\nbranch {BRANCH} in {tmp_path / WORKTREE}\n",
        )

    def test_status_in_the_worktree_exits_with_two_naming_the_folder_there(
        self, developed: Path, worktree: Path, repo: FakeGit
    ) -> None:
        naming(["start", "S-0001"], developed, repo)
        outcome = naming(["status"], worktree, repo)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (
            2,
            LINE.format(worktree / NAMED),
        )


class TestAStartOnARecordNamedAndTracked:
    @pytest.fixture
    def started(self, tracked: Path, repo: FakeGit) -> Outcome:
        return naming(["start", "S-0001"], tracked, repo)

    def test_show_reads_its_own_copy_in_the_worktree(
        self, started: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        outcome = naming(["show", "S-0001"], worktree, repo)
        assert (outcome.status, outcome.out.splitlines()[0][:6]) == (0, "S-0001")

    def test_a_task_is_started_in_the_worktree(
        self, started: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        outcome = naming(["start", "T-0001"], worktree, repo)
        assert (outcome.status, outcome.out) == (0, "started T-0001 of S-0001\n")


class TestNoKeyChangesNothing:
    def test_the_help_names_the_fgraph_folder(self, repository: Path, repo: FakeGit) -> None:
        (repository / ".fgraph").mkdir()
        assert naming([], repository, repo).out.endswith(f"record: {repository / '.fgraph'}\n")

    def test_no_folder_is_found_when_none_is_there(self, repository: Path, repo: FakeGit) -> None:
        outcome = naming(["status"], repository, repo)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: no .fgraph/ or fgraph/ in {repository}"
            " -- run fgraph init, or pass --dir PATH",
        )

    def test_the_help_names_the_fgraph_folder_outside_a_work_tree(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        plain = tmp_path / "plain"
        (plain / ".fgraph").mkdir(parents=True)
        assert naming([], plain, repo).out.endswith(f"record: {plain / '.fgraph'}\n")
