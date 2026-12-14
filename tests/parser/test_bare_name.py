"""The bare file names of a brief: a name after the first path of a group, in its folder."""

from pathlib import Path

import pytest

from flowgraph.parser.bare_name import bare_names, bare_warning

pytestmark = pytest.mark.model


def names(*texts: str, root: Path | None = None) -> list[tuple[str, str]]:
    """The bare names of the texts, read under the root given, else an empty folder."""
    return bare_names(texts, root or Path("/nonexistent-root"))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Changes tests/item/a.py, b.py", [("b.py", "tests/item/b.py")]),
        ("Edit tests/item/a.py and c.md", [("c.md", "tests/item/c.md")]),
        ("Edit src/x/a.py or b.toml", [("b.toml", "src/x/b.toml")]),
        (
            "Changes tests/item/a.py, b.py, c.py",
            [("b.py", "tests/item/b.py"), ("c.py", "tests/item/c.py")],
        ),
        ("Changes tests/item/a.py, b.py, b.py", [("b.py", "tests/item/b.py")]),
    ],
)
def test_a_bare_name_after_a_path_is_given_the_folder_of_that_path(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert names(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Changes tests/item/a.py and tests/item/b.py",
        "Changes tests/item/a.py, b.py and tests/item/b.py",
        "Changes tests/item/a.py Out of bounds: b.py",
        "Changes a.py, b.py",
        "Changes sys.argv, tests/item/a.py",
        "Keep tests/item/a.py red",
    ],
)
def test_a_text_without_a_bare_name_names_none(text: str) -> None:
    assert names(text) == []


def test_a_root_file_after_a_path_is_not_bare(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("", encoding="utf-8")
    assert names("Changes tests/item/a.py, README.md", root=tmp_path) == []


def test_the_bare_names_of_several_texts_are_read_each_on_its_own() -> None:
    assert names("Changes tests/item/a.py, b.py", "Edit src/c/d.py, e.py") == [
        ("b.py", "tests/item/b.py"),
        ("e.py", "src/c/e.py"),
    ]


def test_the_warning_is_one_line_naming_the_task_the_name_and_its_path() -> None:
    assert bare_warning("T-0001", ("b.py", "tests/item/b.py")) == (
        "fgraph: warning: T-0001: b.py names no file: write its path from the repository root, "
        "as tests/item/b.py\n"
    )
