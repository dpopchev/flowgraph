"""A module of a term that is not valid Python is named on the error stream, the rest is read."""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.edge

GOOD = "class Order:\n    total: int\n"
BAD = "class (:\n"


def project(root: Path, **modules: str) -> None:
    """A record of the term order, and a module at each path given, `__` read as a slash."""
    fgraph(["add", "term", "order", "--means", "a request to buy"], root)
    for name, text in modules.items():
        target = root / "src" / f"{name.replace('__', '/')}.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def about(root: Path, *options: str) -> Outcome:
    """The run of fgraph about order with the options."""
    return fgraph(["about", "order", *options], root)


def test_one_broken_module_gives_one_line_with_its_path_and_the_term(tmp_path: Path) -> None:
    project(tmp_path, a__order=GOOD, b__order=BAD)
    said = about(tmp_path)
    assert (said.status, said.err) == (
        0,
        "fgraph: warning: src/b/order.py is not valid Python: left out of the model of order\n",
    )


def test_the_types_of_the_other_modules_are_still_listed(tmp_path: Path) -> None:
    project(tmp_path, a__order=GOOD, b__order=BAD)
    assert "    Order  src/a/order.py\n      total: int\n" in about(tmp_path).out


def test_two_broken_modules_give_two_lines(tmp_path: Path) -> None:
    project(tmp_path, a__order=BAD, b__order=BAD)
    said = about(tmp_path)
    assert (said.status, said.err.count("\n")) == (0, 2)


def test_no_broken_module_gives_no_line(tmp_path: Path) -> None:
    project(tmp_path, a__order=GOOD)
    said = about(tmp_path)
    assert (said.status, said.err) == (0, "")


def test_the_json_stays_the_json_alone_and_the_warning_goes_on_the_error_stream(
    tmp_path: Path,
) -> None:
    project(tmp_path, a__order=GOOD, b__order=BAD)
    said = about(tmp_path, "--format", "json")
    assert (json.loads(said.out)["model"][0]["path"], "b/order.py" in said.err) == (
        "src/a/order.py",
        True,
    )
