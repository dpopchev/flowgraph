"""The adapter that runs the red proof of a Task, against a real command in a temp directory."""

from pathlib import Path

import pytest

from flowgraph.development.gate import run_quiet

pytestmark = pytest.mark.edge


def test_a_command_that_succeeds_exits_with_zero(tmp_path: Path) -> None:
    assert run_quiet("true", tmp_path) == 0


def test_a_command_that_fails_exits_with_its_status(tmp_path: Path) -> None:
    assert run_quiet("exit 3", tmp_path) == 3


def test_the_command_runs_in_the_directory(tmp_path: Path) -> None:
    (tmp_path / "work.txt").touch()
    assert run_quiet("test -f work.txt", tmp_path) == 0


def test_the_output_of_the_command_is_not_written(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    run_quiet("echo checked", tmp_path)
    assert capfd.readouterr().out == ""


def test_the_error_output_of_the_command_is_not_written(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    run_quiet("echo broken >&2", tmp_path)
    assert capfd.readouterr().err == ""


def test_a_command_that_reads_its_input_finds_none(tmp_path: Path) -> None:
    assert run_quiet('test -z "$(cat)"', tmp_path) == 0
