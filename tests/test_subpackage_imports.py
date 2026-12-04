"""The subpackages of src/flowgraph that import each other, read from their source with ast.

Pyright holds the modules acyclic (reportImportCycles); this file holds the subpackages: no two
import each other but the pairs left to cut, and each pair left still imports both ways, so a cut
shortens the list.
"""

import ast
from collections.abc import Collection, Mapping
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge  # each test reads the files of a package on the disk

PACKAGE = Path(__file__).parents[1] / "src" / "flowgraph"

# The pairs of subpackages that import each other, left to cut under criterion 3 of F-0032;
# a cut removes its pair here.
PAIRS_LEFT: frozenset[tuple[str, str]] = frozenset(
    {
        ("development", "feature"),
        ("development", "item"),
        ("development", "record"),
        ("feature", "item"),
        ("feature", "knowledge"),
        ("feature", "record"),
        ("feature", "relation"),
        ("feature", "status"),
        ("feature", "term"),
        ("graph", "relation"),
        ("item", "knowledge"),
        ("item", "record"),
        ("item", "work_item"),
        ("knowledge", "term"),
        ("knowledge", "work_item"),
        ("record", "term"),
        ("record", "work_item"),
        ("relation", "term"),
        ("relation", "work_item"),
    }
)


def _named(node: ast.AST, subpackages: Collection[str]) -> set[str]:
    """The subpackages one import statement names, read from its module path."""
    match node:
        case ast.ImportFrom(module="flowgraph", level=0):
            return {alias.name for alias in node.names if alias.name in subpackages}
        case ast.ImportFrom(module=str(module), level=0):
            return {module.split(".")[1]} if module.startswith("flowgraph.") else set()
        case ast.Import():
            paths = [alias.name.split(".") for alias in node.names]
            return {path[1] for path in paths if len(path) > 1 and path[0] == "flowgraph"}
        case _:
            return set()


def imported(package: Path) -> dict[str, set[str]]:
    """Map each subpackage of package to the other subpackages its modules import.

    Every import is read, inside functions and under TYPE_CHECKING too; a module beside the
    subpackages, such as cli.py, is not read.
    """
    subpackages = {path.parent.name for path in package.glob("*/__init__.py")}
    imports: dict[str, set[str]] = {}
    for name in sorted(subpackages):
        found: set[str] = set()
        for source in (package / name).rglob("*.py"):
            for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
                found |= _named(node, subpackages)
        imports[name] = (found & subpackages) - {name}
    return imports


def both_ways(imports: Mapping[str, Collection[str]]) -> set[tuple[str, str]]:
    """Each pair (a, b), a before b in order, where a imports b and b imports a."""
    return {
        (a, b)
        for a, targets in imports.items()
        for b in targets
        if a < b and a in imports.get(b, ())
    }


def _write(package: Path, files: Mapping[str, str]) -> Path:
    """Write each file of a package under package and return it."""
    for name, text in files.items():
        (package / name).parent.mkdir(parents=True, exist_ok=True)
        (package / name).write_text(text, encoding="utf-8")
    return package


def test_no_two_subpackages_import_each_other_beyond_the_pairs_left() -> None:
    assert both_ways(imported(PACKAGE)) - PAIRS_LEFT == set()


def test_each_pair_left_still_imports_both_ways() -> None:
    assert PAIRS_LEFT - both_ways(imported(PACKAGE)) == set()


def test_two_subpackages_importing_each_other_inside_a_function_are_one_pair(
    tmp_path: Path,
) -> None:
    package = _write(
        tmp_path,
        {
            "a/__init__.py": "",
            "a/x.py": "def f():\n    from flowgraph.b import y\n",
            "b/__init__.py": "",
            "b/y.py": "from flowgraph import a\n",
        },
    )
    assert both_ways(imported(package)) == {("a", "b")}


def test_a_subpackage_imported_one_way_is_no_pair(tmp_path: Path) -> None:
    package = _write(
        tmp_path,
        {
            "a/__init__.py": "",
            "a/x.py": "def f():\n    from flowgraph.b import y\n",
            "b/__init__.py": "",
            "b/y.py": "",
        },
    )
    assert both_ways(imported(package)) == set()
