"""The criterion of S-0329: fgraph about of a work item lists the types its commits changed.

Run end to end on the fake of git, the commits of the Tasks of a started Story each changing
files of src/shop; the types are the net of those commits, listed under their term or under none.
The tests are strict xfails until the types a work item changed are listed.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import ADD_STORY, ADD_TASK, DEVELOPMENT, WORKTREE, fgraph

pytestmark = [pytest.mark.functional, pytest.mark.xfail(strict=True, reason="S-0329")]

ORDER = "src/shop/order.py"
SHIPPING = "src/shop/shipping.py"
BEFORE = "class Order:\n    id: str\n"
WITH_TOTAL = "class Order:\n    id: str\n    total: int\n"
PARCEL = "class Parcel:\n    weight: int\n"
CHANGED = "types (2)\n    order\n      Order  src/shop/order.py  changed  + total: int\n"
PARCEL_TEXT = "    no term\n      Parcel  src/shop/shipping.py  added\n"
ORDER_JSON = {
    "term": "order",
    "name": "Order",
    "path": ORDER,
    "change": "changed",
    "detail": ["+ total: int"],
}
PARCEL_JSON = {
    "term": None,
    "name": "Parcel",
    "path": SHIPPING,
    "change": "added",
    "detail": [],
}
Edit = dict[str, str]


def worked(tmp_path: Path, before: Edit, *tasks: Edit) -> tuple[FakeGit, Path]:
    """The repository of a started Story S-0001, the term order and the files before committed
    on main, one Task for each edit, each completed at a commit of the files of its edit; with
    the worktree of the Story."""
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(DEVELOPMENT, encoding="utf-8")
    fgraph(["add", "term", "order", "--means", "what a shop sells"], checkout, repo)
    write(checkout, before)
    repo.commit_all(checkout, "chore: the shop before the Story")
    fgraph(ADD_STORY, checkout, repo)
    for _ in tasks:
        fgraph(ADD_TASK, checkout, repo)
    fgraph(["start", "S-0001"], checkout, repo)
    worktree = tmp_path / WORKTREE
    for place, edit in enumerate(tasks, 1):
        fgraph(["start", f"T-{place:04d}"], worktree, repo)
        write(worktree, edit)
        done = repo.commit_all(worktree, "feat: do the work of the Task", *edit)
        fgraph(["complete", f"T-{place:04d}", "--commit", done], worktree, repo)
    return repo, worktree


def write(top: Path, files: Edit) -> None:
    """Write each file, a path from top and its text."""
    for name, text in files.items():
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")


def about(tmp_path: Path, before: Edit, *tasks: Edit, form: str = "text") -> Outcome:
    """The run of fgraph about S-0001 in its worktree, in the form."""
    repo, worktree = worked(tmp_path, before, *tasks)
    return fgraph(["about", "S-0001", "--format", form], worktree, repo)


def types_of(shown: Outcome) -> Any:
    """The key types of the JSON the command printed."""
    return json.loads(shown.out)["types"]


def test_the_text_lists_a_type_changed_under_its_term_with_the_field_added(tmp_path: Path) -> None:
    shown = about(tmp_path, {ORDER: BEFORE}, {ORDER: WITH_TOTAL, SHIPPING: PARCEL})
    assert (shown.status, CHANGED in shown.out) == (0, True)


def test_the_text_lists_a_type_no_term_covers_apart_as_added_with_its_file(tmp_path: Path) -> None:
    shown = about(tmp_path, {ORDER: BEFORE}, {ORDER: WITH_TOTAL, SHIPPING: PARCEL})
    assert (shown.status, PARCEL_TEXT in shown.out) == (0, True)


def test_the_json_lists_each_type_with_its_term_or_none(tmp_path: Path) -> None:
    shown = about(tmp_path, {ORDER: BEFORE}, {ORDER: WITH_TOTAL, SHIPPING: PARCEL}, form="json")
    assert (shown.status, types_of(shown)) == (0, [ORDER_JSON, PARCEL_JSON])


def test_a_type_the_commits_removed_is_listed_as_removed(tmp_path: Path) -> None:
    before = {ORDER: BEFORE + "\n\nclass Legacy:\n    id: str\n"}
    shown = about(tmp_path, before, {ORDER: BEFORE})
    assert (shown.status, "      Legacy  src/shop/order.py  removed\n" in shown.out) == (0, True)


def test_a_work_item_whose_commits_changed_no_type_says_it_changed_none(tmp_path: Path) -> None:
    shown = about(
        tmp_path, {ORDER: BEFORE}, {ORDER: BEFORE + "\n\ndef total() -> int:\n    return 1\n"}
    )
    assert (shown.status, "  types  none changed\n" in shown.out) == (0, True)


def test_a_file_that_is_not_python_is_skipped_and_named_with_exit_zero(tmp_path: Path) -> None:
    shown = about(tmp_path, {ORDER: BEFORE}, {ORDER: WITH_TOTAL, "src/shop/broken.py": "class (\n"})
    assert (
        shown.status,
        "src/shop/broken.py is not valid Python" in shown.err,
        CHANGED in shown.out,
    ) == (
        0,
        True,
        True,
    )


def test_a_type_changed_by_one_task_and_changed_back_by_the_next_is_not_listed(
    tmp_path: Path,
) -> None:
    shown = about(tmp_path, {ORDER: BEFORE}, {ORDER: WITH_TOTAL}, {ORDER: BEFORE})
    assert (shown.status, "  types  none changed\n" in shown.out) == (0, True)
