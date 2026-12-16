"""The Python sources and the term files of a ref, asked of the work tree, against the real git.

Each answer holds the text of every Python file under src/ and of every term file of the record at
the ref, read in three git commands however many the files (S-0331, B-0139).
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, open_git

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
ORDER = "src/shop/order.py"
TERM = ".fgraph/terms/order.toml"
RECORD = ".fgraph"


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, files: dict[str, bytes]) -> str:
    """Write each file, commit them; the sha."""
    for name, content in files.items():
        (cwd / name).parent.mkdir(parents=True, exist_ok=True)
        (cwd / name).write_bytes(content)
        git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--allow-empty", "--message", "work")
    return git(cwd, "rev-parse", "HEAD")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main holding one commit, a README."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, {"README": b"read me\n"})
    return path


def work_tree(checkout: Path) -> WorkTree:
    """The work tree git finds from the checkout, as the commands open it."""
    opened = open_git(checkout)
    assert opened is not None
    return opened


def test_a_python_file_and_a_term_file_are_answered_with_their_text(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n", TERM: b'name = "order"\n'})
    assert work_tree(checkout).tree_at("main", RECORD) == {
        ORDER: "class Order: ...\n",
        TERM: 'name = "order"\n',
    }


def test_a_file_outside_src_and_the_terms_is_not_read(checkout: Path) -> None:
    commit(
        checkout,
        {"tools/run.py": b"x = 1\n", "src/notes.txt": b"a\n", ".fgraph/queue.toml": b"q = 1\n"},
    )
    assert work_tree(checkout).tree_at("main", RECORD) == {}


def test_a_ref_with_no_python_file_answers_the_term_files_alone(checkout: Path) -> None:
    commit(checkout, {TERM: b'name = "order"\n'})
    assert work_tree(checkout).tree_at("main", RECORD) == {TERM: 'name = "order"\n'}


def test_the_files_are_those_of_the_ref_and_not_of_the_work_tree(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    git(checkout, "switch", "--quiet", "--create", "wi/work")
    commit(checkout, {"src/shop/parcel.py": b"class Parcel: ...\n"})
    assert work_tree(checkout).tree_at("main", RECORD) == {ORDER: "class Order: ...\n"}


def test_a_tag_is_read_as_the_ref(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    git(checkout, "tag", "--annotate", "--message", "release", "v1.0.0")
    commit(checkout, {ORDER: b"class Order:\n    id: str\n"})
    assert work_tree(checkout).tree_at("v1.0.0", RECORD) == {ORDER: "class Order: ...\n"}


def test_a_ref_git_does_not_know_is_answered_with_none(checkout: Path) -> None:
    assert work_tree(checkout).tree_at("nowhere", RECORD) is None


def test_a_file_that_is_not_utf_8_is_read_with_its_bytes_replaced(checkout: Path) -> None:
    commit(checkout, {ORDER: b"x = '\xff'\n"})
    assert work_tree(checkout).tree_at("main", RECORD) == {ORDER: "x = '�'\n"}


def commands_for(checkout: Path, count: int, monkeypatch: pytest.MonkeyPatch) -> int:
    """The git commands one read of the tree of `count` files runs."""
    commit(checkout, {f"src/shop/m{each}.py": f"x = {each}\n".encode() for each in range(count)})
    tree = work_tree(checkout)
    run, started = subprocess.run, []

    def counted(command: list[str], *args: object, **kwargs: object) -> object:
        started.append(command)
        return run(command, *args, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr(subprocess, "run", counted)
    tree.tree_at("main", RECORD)
    return len(started)


def test_the_read_of_one_file_runs_three_git_commands(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_for(checkout, 1, monkeypatch) == 3


def test_the_read_of_fifty_files_runs_the_same_three_git_commands(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_for(checkout, 50, monkeypatch) == 3
