"""The criterion of B-0216: fgraph shortfall says that nothing was read under src/ when no module
name was read, beside the two kinds that rest on src/, and keeps its exit status.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

SAID = "nothing was read under src/: term-no-module and package-no-term list nothing\n"
NONE = "term-no-module (0)\npackage-no-term (0)\n"


def term(cwd: Path) -> Path:
    """A record of the one term order-line."""
    fgraph(["add", "term", "order-line", "--means", "one product and its quantity"], cwd)
    return cwd


def said(top: Path) -> bool:
    """Whether the plain run in that record ends with the line."""
    return fgraph(["shortfall"], term(top)).out.endswith(NONE + SAID)


def test_a_record_with_no_src_says_so_after_the_two_kinds(tmp_path: Path) -> None:
    assert said(tmp_path)


def test_a_record_with_no_src_exits_0(tmp_path: Path) -> None:
    assert fgraph(["shortfall"], term(tmp_path)).status == 0


def test_an_empty_src_says_so_too(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    assert said(tmp_path)


def test_a_src_that_is_a_file_says_so_too(tmp_path: Path) -> None:
    (tmp_path / "src").write_text("x\n", encoding="utf-8")
    assert said(tmp_path)


def test_a_src_of_names_starting_with_underscore_or_dot_says_so_too(tmp_path: Path) -> None:
    (tmp_path / "src/_hidden").mkdir(parents=True)
    (tmp_path / "src/.cache").mkdir()
    (tmp_path / "src/_x.py").write_text("x = 1\n", encoding="utf-8")
    assert said(tmp_path)


def test_a_src_with_a_module_says_nothing_of_it(tmp_path: Path) -> None:
    (term(tmp_path) / "src/shop").mkdir(parents=True)
    (tmp_path / "src/shop/cart.py").write_text("x = 1\n", encoding="utf-8")
    assert SAID not in fgraph(["shortfall"], tmp_path).out


def test_a_src_with_a_module_lists_as_before(tmp_path: Path) -> None:
    (term(tmp_path) / "src/shop").mkdir(parents=True)
    (tmp_path / "src/shop/cart.py").write_text("x = 1\n", encoding="utf-8")
    shown = fgraph(["shortfall"], tmp_path)
    assert shown.out.endswith(
        "term-no-module (1)\n  order-line  one product and its quantity\npackage-no-term (0)\n"
    )


def test_the_json_holds_src_read_false_with_no_name_read(tmp_path: Path) -> None:
    shown = fgraph(["shortfall", "--format", "json"], term(tmp_path))
    assert json.loads(shown.out)["src_read"] is False


def test_the_json_holds_src_read_true_with_a_name_read(tmp_path: Path) -> None:
    (term(tmp_path) / "src/shop").mkdir(parents=True)
    (tmp_path / "src/shop/cart.py").write_text("x = 1\n", encoding="utf-8")
    shown = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert json.loads(shown.out)["src_read"] is True
