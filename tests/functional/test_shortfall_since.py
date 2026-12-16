"""The criterion of S-0331: fgraph shortfall --since REF names the gaps the state has and REF has not.

Run end to end on the fake of git: main holds the term audit with no module and the terms widgets
and ledger with their packages; a branch adds the package other, named after no term. The gaps are
those of the kinds term-no-module and package-no-term. Each case red before the option is a strict
xfail with the reason S-0331.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.command import fgraph as plain
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import fgraph

pytestmark = pytest.mark.functional

RED = pytest.mark.xfail(strict=True, reason="S-0331")
PART = "src/app/widget/part.py"
ENTRY = "src/app/ledger/entry.py"
OTHER = "src/app/other/thing.py"
NEW_PACKAGE = "package-no-term (1)\n  other\n"
NONE_NEW = "no new gap since main\n"


def put(top: Path, name: str, text: str) -> None:
    """Write the file of the name under top, its folders made."""
    (top / name).parent.mkdir(parents=True, exist_ok=True)
    (top / name).write_text(text, encoding="utf-8")


def main_state(tmp_path: Path) -> FakeGit:
    """A repository whose main holds the terms audit, widgets, ledger and entry, a part of ledger,
    the packages widget and ledger, and the class Entry in the module ledger; audit has no module."""
    repo = FakeGit(tmp_path / "project")
    top = repo.checkout
    (top / ".fgraph").mkdir()
    for name, means in (
        ("audit", "a look at the books"),
        ("widgets", "a part that holds"),
        ("ledger", "a book of entries"),
        ("entry", "one line of a ledger"),
    ):
        fgraph(["add", "term", name, "--means", means], top, repo)
    fgraph(["relate", "entry", "part-of", "ledger"], top, repo)
    put(top, PART, "x = 1\n")
    put(top, ENTRY, "class Entry:\n    id: str\n")
    repo.commit_all(top, "chore: main")
    return repo


def branched(tmp_path: Path) -> FakeGit:
    """main_state, then a branch that adds the package other and commits it."""
    repo = main_state(tmp_path)
    repo.switch(repo.checkout, "wi/S-0001-other")
    put(repo.checkout, OTHER, "y = 1\n")
    repo.commit_all(repo.checkout, "feat: add other")
    return repo


def since(repo: FakeGit, ref: str = "main", *more: str) -> Outcome:
    """The run of fgraph shortfall --since ref in the checkout."""
    return fgraph(["shortfall", "--since", ref, *more], repo.checkout, repo)


@RED
def test_a_new_package_named_after_no_term_is_the_one_gap_named_with_exit_one(
    tmp_path: Path,
) -> None:
    shown = since(branched(tmp_path))
    assert (shown.status, shown.out.endswith(NEW_PACKAGE)) == (1, True)


@RED
def test_the_term_with_no_module_main_holds_already_is_not_named(tmp_path: Path) -> None:
    shown = since(branched(tmp_path))
    assert (shown.status, "audit" in shown.out) == (1, False)


@RED
def test_a_branch_with_no_new_gap_prints_none_new_and_exits_zero(tmp_path: Path) -> None:
    repo = main_state(tmp_path)
    repo.switch(repo.checkout, "wi/S-0001-same")
    put(repo.checkout, "src/app/widget/more.py", "z = 1\n")
    repo.commit_all(repo.checkout, "feat: more of widget")
    shown = since(repo)
    assert (shown.status, shown.out) == (0, NONE_NEW)


@RED
def test_a_run_on_main_itself_prints_none_new_and_exits_zero(tmp_path: Path) -> None:
    shown = since(main_state(tmp_path))
    assert (shown.status, shown.out) == (0, NONE_NEW)


@RED
def test_a_ref_git_does_not_know_is_refused_with_exit_two_and_named(tmp_path: Path) -> None:
    shown = since(branched(tmp_path), "nowhere")
    assert (
        shown.status,
        "nowhere" in shown.err and "git does not know" in shown.err,
        shown.out,
    ) == (2, True, "")


@RED
def test_a_record_in_no_git_work_tree_is_refused_with_exit_two(tmp_path: Path) -> None:
    shown = plain(["shortfall", "--since", "main"], tmp_path)
    assert (shown.status, "git work tree" in shown.err, shown.out) == (2, True, "")


@RED
def test_the_json_holds_the_two_kinds_alone(tmp_path: Path) -> None:
    shown = since(branched(tmp_path), "main", "--format", "json")
    listed = json.loads(shown.out)
    assert (shown.status, [each["kind"] for each in listed["kinds"]]) == (
        1,
        ["term-no-module", "package-no-term"],
    )


@RED
def test_a_part_of_term_covered_by_a_type_in_the_module_of_its_whole_is_no_new_gap(
    tmp_path: Path,
) -> None:
    shown = since(branched(tmp_path), "main", "--format", "json")
    found = [each["subject"] for kind in json.loads(shown.out)["kinds"] for each in kind["found"]]
    assert (shown.status, found) == (1, ["other"])


@RED
def test_a_term_whose_module_the_branch_removed_is_a_new_gap(tmp_path: Path) -> None:
    repo = main_state(tmp_path)
    repo.switch(repo.checkout, "wi/S-0001-remove")
    (repo.checkout / PART).unlink()
    (repo.checkout / PART).parent.rmdir()
    repo.commit_all(repo.checkout, "refactor: remove the widget")
    shown = since(repo)
    assert (shown.status, "term-no-module (1)\n  widgets" in shown.out) == (1, True)


def test_shortfall_with_no_since_prints_and_exits_as_before(tmp_path: Path) -> None:
    repo = branched(tmp_path)
    shown = fgraph(["shortfall"], repo.checkout, repo)
    assert (
        shown.status,
        shown.out.endswith("term-no-module (1)\n  audit  a look at the books\n" + NEW_PACKAGE),
    ) == (0, True)
