"""The files under src/ and the term files of a ref, and the files under src/ now, asked of the
work tree, against the real git.

The answer of a ref holds every path under src/, the text of each Python file and of every term
file of the record, read in three git commands however many the files (S-0331, B-0139); the files
now are those git tracks or could add, in one git command (S-0331#3).
"""

import os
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
PAGE = "src/shop/templates/page.html"
ALIAS = "src/shop/alias.py"
SUBMODULE = "src/vendor/lib"
BYTES = os.fsdecode(b"src/shop/n\xffo.py")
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
    commit(checkout, {"tools/run.py": b"x = 1\n", ".fgraph/queue.toml": b"q = 1\n"})
    assert work_tree(checkout).tree_at("main", RECORD) == {}


def test_a_file_under_src_that_is_not_python_is_answered_with_no_text(checkout: Path) -> None:
    commit(checkout, {PAGE: b"<p>\n"})
    assert work_tree(checkout).tree_at("main", RECORD) == {PAGE: ""}


def test_a_link_under_src_is_answered_with_no_text(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    (checkout / ALIAS).symlink_to("order.py")
    git(checkout, "add", ALIAS)
    commit(checkout, {})
    assert work_tree(checkout).tree_at("main", RECORD) == {ALIAS: "", ORDER: "class Order: ...\n"}


def test_a_submodule_under_src_is_answered_by_its_path_with_no_text(checkout: Path) -> None:
    head = git(checkout, "rev-parse", "HEAD")
    git(checkout, "update-index", "--add", "--cacheinfo", f"160000,{head},{SUBMODULE}")
    commit(checkout, {})
    assert work_tree(checkout).tree_at("main", RECORD) == {SUBMODULE: ""}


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


def test_the_files_now_hold_those_git_tracks_and_those_it_could_add(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    (checkout / PAGE).parent.mkdir(parents=True)
    (checkout / PAGE).write_bytes(b"<p>\n")
    assert work_tree(checkout).source_files(["src"]) == [ORDER, PAGE]


def test_a_file_git_ignores_is_not_a_file_now(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n", ".gitignore": b"__pycache__/\n"})
    (checkout / "src/old/__pycache__").mkdir(parents=True)
    (checkout / "src/old/__pycache__/order.cpython-314.pyc").write_bytes(b"\x00")
    assert work_tree(checkout).source_files(["src"]) == [ORDER]


def test_an_empty_folder_names_no_file_now(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    (checkout / "src/shop/stale").mkdir()
    assert work_tree(checkout).source_files(["src"]) == [ORDER]


def test_a_tracked_file_deleted_from_the_disk_is_not_a_file_now(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n", PAGE: b"<p>\n"})
    (checkout / PAGE).unlink()
    assert work_tree(checkout).source_files(["src"]) == [ORDER]


def test_a_file_outside_src_is_not_a_file_now(checkout: Path) -> None:
    commit(checkout, {"tools/run.py": b"x = 1\n", "srcs/run.py": b"x = 1\n"})
    assert work_tree(checkout).source_files(["src"]) == []


def test_a_link_and_a_submodule_are_files_now(checkout: Path) -> None:
    head = git(checkout, "rev-parse", "HEAD")
    git(checkout, "update-index", "--add", "--cacheinfo", f"160000,{head},{SUBMODULE}")
    commit(checkout, {ORDER: b"class Order: ...\n"})
    (checkout / SUBMODULE).mkdir(parents=True)
    (checkout / ALIAS).symlink_to("gone.py")
    assert work_tree(checkout).source_files(["src"]) == [ALIAS, ORDER, SUBMODULE]


def test_a_file_a_sparse_checkout_leaves_off_the_disk_is_a_file_now(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n", PAGE: b"<p>\n"})
    git(checkout, "sparse-checkout", "set", "--no-cone", "/src/shop/templates/")
    assert work_tree(checkout).source_files(["src"]) == [ORDER, PAGE]


def test_a_name_that_is_not_utf_8_is_a_file_now_by_the_name_of_the_disk(checkout: Path) -> None:
    commit(checkout, {BYTES: b"x = 1\n"})
    assert work_tree(checkout).source_files(["src"]) == [BYTES]


def test_a_name_that_is_not_utf_8_is_answered_at_the_ref_by_the_name_of_the_disk(
    checkout: Path,
) -> None:
    commit(checkout, {BYTES: b"x = 1\n"})
    assert work_tree(checkout).tree_at("main", RECORD) == {BYTES: "x = 1\n"}


def commands_now(checkout: Path, count: int, monkeypatch: pytest.MonkeyPatch) -> int:
    """The git commands one listing of the files now of `count` files runs."""
    commit(checkout, {f"src/shop/m{each}.py": f"x = {each}\n".encode() for each in range(count)})
    tree = work_tree(checkout)
    run, started = subprocess.run, []

    def counted(command: list[str], *args: object, **kwargs: object) -> object:
        started.append(command)
        return run(command, *args, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr(subprocess, "run", counted)
    tree.source_files(["src"])
    return len(started)


def test_the_files_now_of_one_file_are_listed_by_one_git_command(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_now(checkout, 1, monkeypatch) == 1


def test_the_files_now_of_fifty_files_are_listed_by_the_same_one_git_command(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_now(checkout, 50, monkeypatch) == 1
