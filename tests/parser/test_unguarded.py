"""The warning of an add of a Task whose brief names only files under the test paths."""

import pytest

from flowgraph.parser.unguarded import unguarded_warning

pytestmark = pytest.mark.model

OUT = "added T-0007 to S-0250\n"
LINE = (
    "fgraph: warning: T-0007 cannot show red at fgraph complete: its description names only files "
    "under development.test_paths, and the red proof takes every file under development.test_paths "
    "from the commit given; if its check is meant to pass on its first run, remove T-0007 and "
    "add it again with fgraph add task --guard\n"
)
TESTS = ("tests/",)
NONE = "an output with no path"


def warn(texts: tuple[str, ...], **given: object) -> str:
    """The warning of a Task whose brief is the texts, the development on and no guard."""
    options: dict[str, object] = {
        "kind": "task",
        "guard": False,
        "enabled": True,
        "test_paths": TESTS,
        "out": OUT,
    }
    return unguarded_warning(**{**options, **given}, texts=texts)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "texts",
    [
        ("Keep tests/functional/test_x.py red", NONE, "a description"),
        ("a title", "tests/a.py", ""),
        (
            "a title",
            NONE,
            "Edit `tests/functional/test_x.py:12` and tests/parser/test_y.py::test_z",
        ),
        ("a title", NONE, "Only tests/ files, written as tests/a.py, tests/b.py."),
    ],
)
def test_a_brief_naming_only_test_files_warns(texts: tuple[str, ...]) -> None:
    assert warn(texts) == LINE


def test_a_brief_naming_a_source_file_in_any_text_does_not_warn() -> None:
    assert warn(("Keep tests/a.py red", NONE, "Edit src/flowgraph/parser/x.py")) == ""
    assert warn(("Edit src/flowgraph/parser/x.py", NONE, "Keep tests/a.py red")) == ""


def test_a_brief_naming_no_path_does_not_warn() -> None:
    assert warn(("Raise the Tasks not marked a guard", NONE, "a description")) == ""


def test_text_out_of_bounds_is_not_read() -> None:
    texts = ("Keep tests/a.py red", NONE, "Out of bounds: src/flowgraph/parser/x.py")
    assert warn(texts) == LINE


def test_a_guard_does_not_warn() -> None:
    assert warn(("Keep tests/a.py red", NONE, ""), guard=True) == ""


def test_the_development_off_does_not_warn() -> None:
    assert warn(("Keep tests/a.py red", NONE, ""), enabled=False) == ""


@pytest.mark.parametrize("kind", ["story", "upkeep", "bug", "spike", "feature"])
def test_a_work_item_does_not_warn(kind: str) -> None:
    assert warn(("Keep tests/a.py red", NONE, ""), kind=kind) == ""


def test_the_test_paths_of_the_configuration_are_the_ones_read() -> None:
    assert warn(("Keep tests/a.py red", NONE, ""), test_paths=("spec/",)) == ""
    assert warn(("Keep spec/a.py red", NONE, ""), test_paths=("spec/",)) == LINE


def test_an_out_with_no_added_line_does_not_warn() -> None:
    assert warn(("Keep tests/a.py red", NONE, ""), out="") == ""
