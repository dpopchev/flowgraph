"""open_git remembered for one run: each answer of git is asked once per its arguments (U-0124)."""

from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path

import pytest

from flowgraph.development.commit import OpenGit, WorkTree
from flowgraph.development.remembered_git import remembered

pytestmark = pytest.mark.command

TOP = Path("/src/project")
OTHER = Path("/src/other")
BRANCHES = ["main", "wi/S-0001-a", "wi/S-0002-b"]


class Asks:
    """The asks a fake git was given: each opening and each step, by name and arguments."""

    def __init__(self) -> None:
        self.made: list[tuple[object, ...]] = []
        self.worktrees = [TOP]

    def add_worktree(self, branch: str, path: Path, commit: str) -> None:
        self.made.append(("add_worktree", branch))
        self.worktrees.append(path)

    def open_git(self, directory: Path) -> WorkTree | None:
        self.made.append(("open", directory))
        if directory not in (TOP, OTHER):
            return None
        return WorkTree(
            path=directory,
            commit_files=lambda files, message: "sha",
            add_worktree=self.add_worktree,
            current_branch=lambda: self.noted("current_branch", directory.name),
            find_branches=lambda like: self.noted(
                "find_branches", [name for name in BRANCHES if fnmatch(name, like)]
            ),
            find_worktree=lambda branch: self.noted("find_worktree", directory),
            find_worktrees=lambda: self.noted("find_worktrees", list(self.worktrees)),
            ignores=lambda path: self.noted("ignores", path == TOP / "ignored"),
        )

    def noted[T](self, name: str, answer: T) -> T:
        """The answer of the step, after noting the ask."""
        self.made.append((name,))
        return answer


@pytest.fixture
def asks() -> Asks:
    return Asks()


@pytest.fixture
def open_git(asks: Asks) -> OpenGit:
    return remembered(asks.open_git)


def work_tree(open_git: OpenGit, directory: Path = TOP) -> WorkTree:
    """The work tree the remembered open_git gives for a directory that has one."""
    found = open_git(directory)
    assert found is not None
    return found


def test_a_directory_asked_twice_is_opened_once(asks: Asks, open_git: OpenGit) -> None:
    open_git(TOP)
    open_git(TOP)
    assert asks.made == [("open", TOP)]


def test_two_patterns_are_answered_from_one_listing_as_the_port_answers(
    asks: Asks, open_git: OpenGit
) -> None:
    tree = work_tree(open_git)
    answers = [tree.find_branches("wi/S-0001-*"), tree.find_branches("wi/S-0002-*")]
    assert (answers, asks.made[1:]) == (
        [["wi/S-0001-a"], ["wi/S-0002-b"]],
        [("find_branches",)],
    )


@pytest.mark.parametrize("pattern", ["wi/S-000[12]-*", "wi/S-0001-?", "wi/**"])
def test_a_pattern_the_filter_cannot_answer_goes_to_the_port_once(
    pattern: str, asks: Asks, open_git: OpenGit
) -> None:
    tree = work_tree(open_git)
    tree.find_branches(pattern)
    tree.find_branches(pattern)
    assert asks.made[1:] == [("find_branches",)]


def test_a_branch_asked_twice_for_its_worktree_is_asked_of_the_port_once(
    asks: Asks, open_git: OpenGit
) -> None:
    tree = work_tree(open_git)
    answers = [tree.find_worktree("wi/S-0001-a"), tree.find_worktree("wi/S-0001-a")]
    assert (answers, asks.made[1:]) == ([TOP, TOP], [("find_worktree",)])


@pytest.mark.parametrize(
    "ask",
    [
        lambda tree: tree.current_branch(),
        lambda tree: tree.find_worktree("main"),
        lambda tree: tree.find_worktrees(),
        lambda tree: tree.ignores(TOP / "ignored"),
    ],
)
def test_each_read_of_the_work_tree_is_asked_once(
    ask: Callable[[WorkTree], object], asks: Asks, open_git: OpenGit
) -> None:
    tree = work_tree(open_git)
    for _ in range(3):
        ask(tree)
    assert len(asks.made) == 2


def test_adding_a_worktree_forgets_what_was_kept(asks: Asks, open_git: OpenGit) -> None:
    tree = work_tree(open_git)
    before = tree.find_worktrees()
    tree.add_worktree("wi/S-0001-x", Path("/src/project.worktrees/S-0001-x"), "HEAD")
    after = work_tree(open_git).find_worktrees()
    assert (before, after) == ([TOP], [TOP, Path("/src/project.worktrees/S-0001-x")])


def test_a_directory_with_no_work_tree_is_kept_as_none(asks: Asks, open_git: OpenGit) -> None:
    outside = Path("/src/nowhere")
    assert (open_git(outside), open_git(outside), asks.made) == (None, None, [("open", outside)])


def test_two_directories_are_kept_apart(asks: Asks, open_git: OpenGit) -> None:
    one, other = work_tree(open_git), work_tree(open_git, OTHER)
    assert (one.current_branch(), other.current_branch()) == ("project", "other")
