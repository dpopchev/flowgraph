"""The placeholder {files} of development.lint (S-0373): the files go in its place.

It reuses the fake work tree and the fake runner of the tests of the refusal.
"""

from pathlib import Path

import pytest

from flowgraph.development.task_check import TaskCheckError
from flowgraph.record import Config, make_config
from tests.development.task_lint.test_refusal import linted, written

pytestmark = pytest.mark.command

MAKE = make_config('[development]\nenabled = true\nlint = \'make lint FILES="{files}"\'\n')
BEFORE_FLAG = make_config('[development]\nenabled = true\nlint = "ruff check {files} --quiet"\n')
PLAIN = make_config('[development]\nenabled = true\nlint = "ruff check"\n')


def commands(top: Path, names: list[str], config: Config) -> list[str]:
    """The commands the check ran for those files, written under top."""
    written(top, *names)
    return [command for command, _ in linted(top, names, config=config)]


def test_the_value_for_make_is_run_with_the_files_inside_its_quotes(tmp_path: Path) -> None:
    assert commands(tmp_path, ["a.py", "b.py"], MAKE) == ['make lint FILES="a.py b.py"']


def test_a_placeholder_before_a_flag_puts_the_files_before_the_flag(tmp_path: Path) -> None:
    assert commands(tmp_path, ["a.py"], BEFORE_FLAG) == ["ruff check a.py --quiet"]


def test_a_path_with_a_space_is_written_in_quotes(tmp_path: Path) -> None:
    assert commands(tmp_path, ["b c.py"], MAKE) == ["make lint FILES=\"'b c.py'\""]


def test_a_value_with_no_placeholder_gets_the_files_appended(tmp_path: Path) -> None:
    assert commands(tmp_path, ["a.py"], PLAIN) == ["ruff check a.py"]


def test_the_refusal_names_the_value_as_written_with_the_placeholder_kept(tmp_path: Path) -> None:
    written(tmp_path, "a.py")
    with pytest.raises(TaskCheckError, match=r'development.lint = "ruff check \{files\}" exited'):
        linted(
            tmp_path,
            ["a.py"],
            status=1,
            config=make_config('[development]\nenabled = true\nlint = "ruff check {files}"\n'),
        )
