"""fgraph shortfall --since main with nothing changed finds no new gap, whatever src/ holds.

Both states are read by one rule (S-0331#3): every file under src/ that git does not ignore names
its stem and its folders, whatever its language, and only a Python file is read for its types.
Run end to end on a real git repository in a temporary directory, never a faked git, since a fake
answers what the code asks and not what git holds; the identity of every commit comes from the
environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
NONE_NEW = "no new gap since main\n"
NEW_TEMPLATES = "package-no-term (1)\n  templates\n"
PAGE = "src/app/templates/page.html"
PART = "src/app/widget/part.py"


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def git(cwd: Path, *args: str) -> None:
    """Run the git command in cwd; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def put(top: Path, name: str, text: str) -> None:
    """Write the file of the name under top, its folders made."""
    (top / name).parent.mkdir(parents=True, exist_ok=True)
    (top / name).write_text(text, encoding="utf-8")


def repository(
    top: Path, files: dict[str, str], terms: dict[str, str], *part_of: tuple[str, str]
) -> Path:
    """A git repository on main whose one commit holds the files and a record of the terms, each
    pair of part_of a part and its whole."""
    top.mkdir()
    git(top, "init", "--quiet", "--initial-branch", "main")
    (top / ".fgraph").mkdir()
    for name, means in terms.items():
        fgraph(["add", "term", name, "--means", means], top)
    for part, whole in part_of:
        fgraph(["relate", part, "part-of", whole], top)
    for name, text in files.items():
        put(top, name, text)
    git(top, "add", "--all")
    git(top, "commit", "--quiet", "--message", "chore: main")
    return top


def since(top: Path) -> Outcome:
    """The run of fgraph shortfall --since main in the checkout."""
    return fgraph(["shortfall", "--since", "main"], top, record=False)


def test_a_package_that_holds_no_python_file_is_no_new_gap(tmp_path: Path) -> None:
    top = repository(tmp_path / "project", {PAGE: "<p>\n"}, {})
    shown = since(top)
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_a_term_named_by_the_stem_of_a_file_that_is_not_python_is_no_new_gap(
    tmp_path: Path,
) -> None:
    top = repository(
        tmp_path / "project",
        {PAGE: "<p>\n", "src/app/core.py": "x = 1\n"},
        {"page": "a page of the site", "templates": "the pages", "core": "the heart"},
    )
    shown = since(top)
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_an_empty_folder_left_under_a_package_is_no_new_gap(tmp_path: Path) -> None:
    top = repository(tmp_path / "project", {PART: "x = 1\n"}, {"widget": "a part that holds"})
    (top / "src/app/stale").mkdir()
    shown = since(top)
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_a_folder_git_ignores_is_no_new_gap(tmp_path: Path) -> None:
    top = repository(
        tmp_path / "project",
        {PART: "x = 1\n", ".gitignore": "__pycache__/\n"},
        {"widget": "a part that holds"},
    )
    put(top, "src/app/old/__pycache__/thing.cpython-314.pyc", "bytes\n")
    shown = since(top)
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_a_part_of_term_covered_by_a_type_in_the_module_of_its_whole_is_no_new_gap(
    tmp_path: Path,
) -> None:
    top = repository(
        tmp_path / "project",
        {"src/app/ledger/book.py": "class Entry:\n    id: str\n"},
        {"ledger": "a book of entries", "entry": "one line of a ledger"},
        ("entry", "ledger"),
    )
    shown = since(top)
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_a_package_with_no_python_file_added_and_not_committed_is_a_new_gap(
    tmp_path: Path,
) -> None:
    top = repository(tmp_path / "project", {PART: "x = 1\n"}, {"widget": "a part that holds"})
    put(top, PAGE, "<p>\n")
    shown = since(top)
    assert (shown.status, shown.out) == (1, f"term-no-module (0)\n{NEW_TEMPLATES}")


def test_a_term_whose_one_file_not_python_the_branch_removed_is_a_new_gap(
    tmp_path: Path,
) -> None:
    top = repository(
        tmp_path / "project",
        {PAGE: "<p>\n", "src/app/templates/core.py": "x = 1\n"},
        {"page": "a page of the site", "templates": "the pages", "core": "the heart"},
    )
    git(top, "switch", "--quiet", "--create", "wi/S-0001-remove")
    git(top, "rm", "--quiet", PAGE)
    git(top, "commit", "--quiet", "--message", "refactor: remove the page")
    shown = since(top)
    assert (shown.status, shown.out) == (
        1,
        "term-no-module (1)\n  page  a page of the site\npackage-no-term (0)\n",
    )
