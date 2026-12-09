"""The command line is built once per process, shared by every run, and left as built by a parse."""

import argparse
from collections.abc import Callable
from pathlib import Path

import pytest

from flowgraph.parser import build_command_line
from flowgraph.parser.arguments import CommandLine
from tests.functional.command import fgraph

pytestmark = pytest.mark.view

ARGV_PARSED = (
    ["status"],
    ["config", "set", "development.gate", "status"],
    ["--version"],
)


def fingerprint(command_line: CommandLine) -> dict[tuple[str, ...], tuple[object, ...]]:
    """The help and the actions of every parser of the command line, as plain values."""
    return {
        path: (
            parser.format_help(),
            tuple(
                (
                    action.dest,
                    tuple(action.option_strings),
                    action.default,
                    action.nargs,
                    action.required,
                    action.type,
                    type(action).__name__,
                )
                for action in parser._actions
            ),
        )
        for path, parser in command_line.commands.items()
    }


def test_build_command_line_returns_the_same_object_on_every_call() -> None:
    assert build_command_line() is build_command_line()


def test_a_run_after_the_first_constructs_no_argument_parser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fgraph(["--version"], tmp_path, version=lambda: "1.0.0")
    built: list[int] = []
    original: Callable[..., None] = argparse.ArgumentParser.__init__

    def counting(self: argparse.ArgumentParser, *args: object, **kwargs: object) -> None:
        built.append(1)
        original(self, *args, **kwargs)

    monkeypatch.setattr(argparse.ArgumentParser, "__init__", counting)
    fgraph(["--version"], tmp_path, version=lambda: "1.0.0")
    assert built == []


@pytest.mark.parametrize("argv", ARGV_PARSED, ids=["status", "config-set", "version"])
def test_a_parse_leaves_every_parser_as_it_was_built(argv: list[str]) -> None:
    before = fingerprint(build_command_line())
    build_command_line().parser.parse_args(argv)
    assert fingerprint(build_command_line()) == before


STORY = ["S", "--given", "G", "--when", "W", "--then", "T"]


def test_an_append_option_is_read_the_same_on_each_parse() -> None:
    parser = build_command_line().commands[("add", "story")]
    first = parser.parse_args([*STORY, "--about", "x"])
    second = parser.parse_args([*STORY, "--about", "x"])
    assert first.about == ["x"] and second.about == ["x"]


def test_an_append_option_left_out_of_a_parse_is_not_kept_from_an_earlier_one() -> None:
    parser = build_command_line().commands[("add", "story")]
    parser.parse_args([*STORY, "--about", "x"])
    assert parser.parse_args(STORY).about is None
