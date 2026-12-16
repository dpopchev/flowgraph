"""The modules read from the texts of files, as they are read from the folders under src/ (S-0331).

Both readers answer the same Modules for the same files; a folder with no file is the one
difference, since git holds none and the texts name none.
"""

from pathlib import Path

import pytest

from flowgraph.shortfall.modules import Modules, modules_of, read_modules

pytestmark = pytest.mark.view

FILES = {
    "src/app/widget/part.py": "class Part:\n    id: str\n",
    "src/app/widget/deep/inner.py": "class Inner: ...\n",
    "src/app/widget/__init__.py": "",
    "src/app/_private/hidden.py": "class Hidden: ...\n",
    "src/app/ledger.py": "class Entry: ...\n\nclass Book: ...\n",
    "src/app/broken.py": "class (\n",
    "src/lib/tool/run.py": "x = 1\n",
}


def written(root: Path, files: dict[str, str]) -> None:
    """Write each file of the texts under root."""
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")


def test_the_two_readers_answer_the_same_modules_for_the_same_files(tmp_path: Path) -> None:
    written(tmp_path, FILES)
    assert modules_of(FILES) == read_modules(tmp_path)


def test_a_folder_with_no_file_is_a_package_of_the_disk_and_none_of_the_texts(
    tmp_path: Path,
) -> None:
    written(tmp_path, FILES)
    (tmp_path / "src/app/empty").mkdir()
    assert read_modules(tmp_path).packages - modules_of(FILES).packages == {"empty"}


def test_no_text_gives_no_module() -> None:
    assert modules_of({}) == Modules(frozenset(), frozenset())


def test_a_text_outside_src_or_not_python_is_not_read() -> None:
    assert modules_of({"tools/run.py": "class A: ...\n", "src/app/notes.txt": "x"}) == Modules(
        frozenset(), frozenset()
    )


def test_the_types_of_a_file_are_those_of_its_stem_and_of_each_folder_above() -> None:
    held = modules_of({"src/app/widget/part.py": "class Part: ...\n"}).types
    assert held == {
        "part": frozenset({"Part"}),
        "widget": frozenset({"Part"}),
        "app": frozenset({"Part"}),
    }
