"""The criterion of U-0047: a command parses each file of the record at most once.

Run end to end through run() on a record in a temporary directory; tomllib.loads is wrapped to
count its calls by the sha256 of the text it parses.
"""

import hashlib
import importlib
import inspect
import pkgutil
import sys
import tomllib
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STEPS = [
    ["add", "feature", "a feature title", "--criterion", "a developer sees it"],
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a gate of one work item"],
    ["relate", "lane", "part-of", "gate"],
    ["add", "story", "first story", *CRITERION, "--parent", "F-0001", "--about", "lane"],
    ["add", "story", "second story", *CRITERION, "--parent", "F-0001", "--depends-on", "S-0001"],
    ["add", "story", "third story", *CRITERION, "--parent", "F-0001", "--depends-on", "S-0002"],
    ["add", "task", "first task", "--parent", "S-0001", "--output", "an output"],
    ["add", "task", "second task", "--parent", "S-0001", "--output", "another output"],
    ["add", "task", "third task", "--parent", "S-0002", "--output", "a third output"],
    ["note", "S-0001", "--finding", "a thing learned", "--about", "gate"],
]
ERRORS = "the setup of the record must succeed"


def bound_reader(
    text: str, parse: Callable[[str], dict[str, object]] = tomllib.loads
) -> dict[str, object]:
    """A reader whose default parse is bound at its definition, as the readers of the record are."""
    return parse(text)


def fgraph(argv: list[str], cwd: Path) -> tuple[int, str]:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        lambda _: None,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return status, "".join(out)


def modules_of_flowgraph() -> list[ModuleType]:
    """The package flowgraph and every module under it, its __main__ left out."""
    package = importlib.import_module("flowgraph")
    names = [
        info.name
        for info in pkgutil.walk_packages(package.__path__, "flowgraph.")
        if not info.name.endswith(".__main__")
    ]
    return [package, *map(importlib.import_module, names)]


def counting(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """Count each call of tomllib.loads by the sha256 of its text, until monkeypatch is undone.

    A function whose default parse is the real tomllib.loads, bound when it was defined, gets
    the counting parse as that default, so a reader that parses outside the memo is counted.
    """
    counted: Counter[str] = Counter()
    real = tomllib.loads

    def loads(text: str, /, *, parse_float: type = float) -> dict[str, object]:
        counted[hashlib.sha256(text.encode("utf-8")).hexdigest()] += 1
        return real(text, parse_float=parse_float)

    monkeypatch.setattr(tomllib, "loads", loads)
    for module in [*modules_of_flowgraph(), sys.modules[__name__]]:
        for fn in vars(module).values():
            if not inspect.isfunction(fn) or fn.__module__ != module.__name__:
                continue
            defaults = fn.__defaults__ or ()
            if any(default is real for default in defaults):
                patched = tuple(loads if default is real else default for default in defaults)
                monkeypatch.setattr(fn, "__defaults__", patched)
    return counted


def parses_of(argv: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """Run argv on the record and count each parse by the sha256 of its text."""
    for step in STEPS:
        status, _ = fgraph(step, tmp_path)
        assert status == 0, ERRORS
    counted = counting(monkeypatch)
    fgraph(argv, tmp_path)
    return counted


def most(counted: Counter[str]) -> int:
    """The most times one text was parsed."""
    return max(counted.values(), default=0)


def test_status_parses_each_file_at_most_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert most(parses_of(["status"], tmp_path, monkeypatch)) <= 1


def test_show_parses_each_file_at_most_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert most(parses_of(["show", "S-0001"], tmp_path, monkeypatch)) <= 1


def test_about_parses_each_file_at_most_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert most(parses_of(["about", "gate"], tmp_path, monkeypatch)) <= 1


def test_a_reader_bound_at_definition_is_counted(monkeypatch: pytest.MonkeyPatch) -> None:
    counted = counting(monkeypatch)
    bound_reader("a = 1\n")
    assert most(counted) == 1
