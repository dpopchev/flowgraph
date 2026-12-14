"""The criterion of a held --external-name: a blank one and one another item holds are refused.

Run end to end in process, on the files of a record in a temporary directory; no item is added.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADDS = {
    "story": ["--given", "a", "--when", "b", "--then", "c"],
    "upkeep": ["--given", "a", "--when", "b", "--then", "c"],
    "bug": ["--observed", "o", "--expected", "e", "--steps", "s", "--seen-on", "0.58.0"],
    "spike": ["--hypothesis", "is it so"],
    "feature": ["--criterion", "what the user sees"],
}


def add(kind: str, name: str, cwd: Path) -> Outcome:
    """The add of a kind named by that external name."""
    return fgraph(["add", kind, "a title", *ADDS[kind], "--external-name", name], cwd)


@pytest.mark.parametrize("kind", ADDS)
def test_a_blank_name_exits_2(kind: str, tmp_path: Path) -> None:
    assert add(kind, "  ", tmp_path).status == 2


def test_a_blank_name_is_said_never_blank(tmp_path: Path) -> None:
    assert "an external name is never blank" in add("story", " ", tmp_path).err


@pytest.mark.parametrize("kind", ADDS)
def test_a_name_a_work_item_holds_exits_2(kind: str, tmp_path: Path) -> None:
    add("story", "AB#7", tmp_path)
    assert add(kind, "AB#7", tmp_path).status == 2


@pytest.mark.parametrize("kind", ADDS)
def test_a_name_a_feature_holds_exits_2(kind: str, tmp_path: Path) -> None:
    add("feature", "AB#7", tmp_path)
    assert add(kind, "AB#7", tmp_path).status == 2


def test_the_holder_is_named(tmp_path: Path) -> None:
    add("story", "AB#7", tmp_path)
    assert "AB#7 is already the external name of S-0001" in add("bug", "AB#7", tmp_path).err


def test_the_holder_in_any_bucket_is_named(tmp_path: Path) -> None:
    add("story", "AB#7", tmp_path)
    fgraph(["remove", "S-0001", "--reason", "no"], tmp_path)
    assert "AB#7 is already the external name of S-0001" in add("story", "AB#7", tmp_path).err


def test_the_refused_add_adds_no_item(tmp_path: Path) -> None:
    add("story", "AB#7", tmp_path)
    add("story", "AB#7", tmp_path)
    assert fgraph(["show", "S-0002"], tmp_path).status == 2
