"""The criterion of S-0304: fgraph shortfall lists no part-of term as term-no-module when its
type is in the module named after its whole.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


def record(cwd: Path) -> Path:
    """The Given: order with parts order-line (and its part line-note) and order-tag, note alone."""
    for name in ("order", "order-line", "order-tag", "line-note", "note"):
        fgraph(["add", "term", name, "--means", f"the {name}"], cwd)
    for part, whole in (
        ("order-line", "order"),
        ("order-tag", "order"),
        ("line-note", "order-line"),
    ):
        fgraph(["relate", part, "part-of", whole], cwd)
    (cwd / "src").mkdir()
    (cwd / "src/order.py").write_text(
        "class Order: ...\n\n\nclass OrderLine: ...\n\n\nclass LineNote: ...\n", encoding="utf-8"
    )
    return cwd


def listed(cwd: Path) -> list[object]:
    """The subjects of term-no-module in the JSON of shortfall."""
    out = json.loads(fgraph(["shortfall", "--format", "json"], cwd).out)
    found = next(each["found"] for each in out["kinds"] if each["kind"] == "term-no-module")
    return [each["subject"] for each in found]


@pytest.mark.xfail(strict=True, reason="S-0304: the types of a module are not read yet")
def test_a_part_whose_type_is_in_the_module_of_its_whole_is_not_listed(tmp_path: Path) -> None:
    assert "order-line" not in listed(record(tmp_path))


@pytest.mark.xfail(strict=True, reason="S-0304: the types of a module are not read yet")
def test_a_part_covered_further_up_its_part_of_chain_is_not_listed(tmp_path: Path) -> None:
    assert "line-note" not in listed(record(tmp_path))


def test_the_whole_with_a_module_of_its_own_is_not_listed(tmp_path: Path) -> None:
    assert "order" not in listed(record(tmp_path))


def test_a_part_whose_type_the_module_of_its_whole_lacks_stays_listed(tmp_path: Path) -> None:
    assert "order-tag" in listed(record(tmp_path))


def test_a_term_with_no_part_of_relation_and_no_module_stays_listed(tmp_path: Path) -> None:
    assert "note" in listed(record(tmp_path))
