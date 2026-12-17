"""The criterion of S-0340: fgraph shortfall --since REF counts the terms of a REF with no src/
as gaps already there, so a repository that writes its vocabulary first is not stopped at its
first code.

Run end to end on the fake of git: main holds the terms audit and widgets and no src/ at all; a
branch adds the first package, a term with no module, or a package no term names. The plain run
still names the term that has no module.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import fgraph

pytestmark = pytest.mark.functional

PART = "src/app/widget/part.py"
OTHER = "src/app/other/thing.py"
GHOST = ".fgraph/terms/ghost.toml"
GHOST_TEXT = 'name = "ghost"\nmeaning = "a spirit"\nadded = 2026-01-01T00:00:00Z\n'
NONE_NEW = "no new gap since main\n"


def put(top: Path, name: str, text: str) -> None:
    """Write the file of the name under top, its folders made."""
    (top / name).parent.mkdir(parents=True, exist_ok=True)
    (top / name).write_text(text, encoding="utf-8")


def main_state(tmp_path: Path) -> FakeGit:
    """A repository whose main holds the terms audit and widgets, and no file under src/."""
    repo = FakeGit(tmp_path / "project")
    top = repo.checkout
    (top / ".fgraph").mkdir()
    for name, means in (("audit", "a look at the books"), ("widgets", "a part that holds")):
        fgraph(["add", "term", name, "--means", means], top, repo)
    repo.commit_all(top, "chore: main")
    return repo


def branched(tmp_path: Path, files: dict[str, str]) -> FakeGit:
    """main_state, then a branch that adds the files given by path and commits them."""
    repo = main_state(tmp_path)
    repo.switch(repo.checkout, "wi/S-0001-widget")
    for name, text in files.items():
        put(repo.checkout, name, text)
    repo.commit_all(repo.checkout, "feat: the branch")
    return repo


def since(repo: FakeGit, *more: str) -> Outcome:
    """The run of fgraph shortfall --since main, with more arguments, in the checkout."""
    return fgraph(["shortfall", "--since", "main", *more], repo.checkout, repo)


def test_a_term_with_no_module_on_main_is_not_named_when_the_first_package_names_another(
    tmp_path: Path,
) -> None:
    shown = since(branched(tmp_path, {PART: "x = 1\n"}))
    assert (shown.status, shown.out) == (0, NONE_NEW)


def test_a_term_the_branch_adds_with_no_module_is_named_as_a_new_gap_with_exit_one(
    tmp_path: Path,
) -> None:
    shown = since(branched(tmp_path, {PART: "x = 1\n", GHOST: GHOST_TEXT}))
    assert (shown.status, shown.out) == (
        1,
        "term-no-module (1)\n  ghost  a spirit\npackage-no-term (0)\n",
    )


def test_a_package_named_after_no_term_is_the_one_gap_named_with_no_older_term_beside_it(
    tmp_path: Path,
) -> None:
    shown = since(branched(tmp_path, {PART: "x = 1\n", OTHER: "y = 1\n"}))
    assert (shown.status, shown.out) == (1, "term-no-module (0)\npackage-no-term (1)\n  other\n")


def test_the_plain_run_still_names_the_term_that_has_no_module(tmp_path: Path) -> None:
    repo = branched(tmp_path, {PART: "x = 1\n"})
    shown = fgraph(["shortfall"], repo.checkout, repo)
    assert (shown.status, "term-no-module (1)\n  audit  a look at the books\n" in shown.out) == (
        0,
        True,
    )


def test_the_json_names_the_term_the_branch_adds_with_no_module(tmp_path: Path) -> None:
    shown = since(branched(tmp_path, {PART: "x = 1\n", GHOST: GHOST_TEXT}), "--format", "json")
    listed = json.loads(shown.out)
    assert (shown.status, [each["subject"] for each in listed["kinds"][0]["found"]]) == (
        1,
        ["ghost"],
    )
