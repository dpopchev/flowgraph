"""The criterion of S-0402, the check of the key at fgraph config set: a path that names nothing yet
is let by with a note when its folder is there, one that cannot be left out is refused, and
fgraph config unset clears the key.

Run end to end on a record and a repository with a folder lib and the fake of the port of git,
tests/functional/fake_git.py; no git process is started.
"""

from pathlib import Path

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import fgraph

pytestmark = pytest.mark.functional

NOTE = "names no file or folder yet: it is left out once it is there"
NEITHER = ", and neither is the folder it would be in"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A record and a folder lib holding one module, order."""
    path = repo.checkout
    (path / "lib").mkdir(parents=True)
    (path / "lib" / "order.py").write_text("class Order: ...\n", encoding="utf-8")
    return path


def set_exclude(value: str, checkout: Path, repo: FakeGit) -> Outcome:
    """The run of fgraph config set about.exclude with the value."""
    return fgraph_on_fake(["config", "set", "about.exclude", value], checkout, repo)


@pytest.mark.parametrize("path", ["nowhere/deep", "lib/nowhere/deep"])
def test_a_path_whose_folder_names_nothing_either_is_refused_with_status_two(
    checkout: Path, repo: FakeGit, path: str
) -> None:
    refused = set_exclude(f"lib,{path}", checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        f'fgraph: error: about.exclude is "lib,{path}": {path} is no file or folder of the'
        f" repository{NEITHER}",
    )


@pytest.mark.parametrize("path", ["../lib", "/lib", "/", "."])
def test_a_path_outside_the_repository_and_the_root_are_refused_with_status_two(
    checkout: Path, repo: FakeGit, path: str
) -> None:
    refused = set_exclude(f"lib,{path}", checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        f'fgraph: error: about.exclude is "lib,{path}": {path} is no file or folder of the'
        " repository",
    )


def test_a_refused_value_is_not_written(checkout: Path, repo: FakeGit) -> None:
    set_exclude("nowhere/deep", checkout, repo)
    assert not (checkout / ".fgraph" / CONFIG).exists()


def test_a_path_not_there_yet_in_a_folder_that_is_there_is_set_with_status_zero(
    checkout: Path, repo: FakeGit
) -> None:
    assert set_exclude("lib/helpers", checkout, repo).status == 0


def test_a_path_not_there_yet_adds_one_line_after_the_set_line(
    checkout: Path, repo: FakeGit
) -> None:
    assert set_exclude("lib/helpers", checkout, repo).out == (
        f'set about.exclude = "lib/helpers"\nlib/helpers {NOTE}\n'
    )


def test_a_path_not_there_yet_at_the_root_is_set_with_the_note(
    checkout: Path, repo: FakeGit
) -> None:
    assert set_exclude("nowhere", checkout, repo).out.splitlines()[-1] == f"nowhere {NOTE}"


def test_the_key_is_written_for_a_path_not_there_yet(checkout: Path, repo: FakeGit) -> None:
    set_exclude("lib/helpers", checkout, repo)
    shown = fgraph_on_fake(["config", "show"], checkout, repo)
    assert 'about.exclude = "lib/helpers"\n' in shown.out


def test_a_file_and_a_folder_are_let_by_with_no_note(checkout: Path, repo: FakeGit) -> None:
    held = set_exclude("lib/order.py,lib/", checkout, repo)
    assert (held.status, held.out) == (0, 'set about.exclude = "lib/order.py, lib"\n')


def test_unset_clears_the_key(checkout: Path, repo: FakeGit) -> None:
    set_exclude("lib", checkout, repo)
    cleared = fgraph_on_fake(["config", "unset", "about.exclude"], checkout, repo)
    assert cleared.out == "unset about.exclude = none\n"


def test_a_package_excluded_before_it_exists_is_no_new_gap_once_it_is_written(
    tmp_path: Path,
) -> None:
    held = FakeGit(tmp_path / "shop")
    top = held.checkout
    (top / ".fgraph").mkdir()
    fgraph(["add", "term", "order", "--means", "an order"], top, held)
    (top / "src/shop/order").mkdir(parents=True)
    (top / "src/shop/order/order.py").write_text("class Order:\n    id: str\n", encoding="utf-8")
    held.commit_all(top, "chore: main")
    fgraph(["config", "set", "about.exclude", "src/shop/plumbing"], top, held)
    (top / "src/shop/plumbing").mkdir()
    (top / "src/shop/plumbing/helpers.py").write_text("x = 1\n", encoding="utf-8")
    shown = fgraph(["shortfall", "--since", "main"], top, held)
    assert (shown.status, shown.out) == (0, "no new gap since main\n")
