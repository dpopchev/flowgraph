"""The version option of the command line: `fgraph --version` is asked for and named in its help."""

import pytest

from flowgraph.parser import build_command_line

pytestmark = pytest.mark.view

COMMAND_LINE = build_command_line()


def test_the_version_option_is_asked_for() -> None:
    assert COMMAND_LINE.parser.parse_args(["--version"]).version_asked is True


def test_arguments_without_the_version_option_ask_for_no_version() -> None:
    assert COMMAND_LINE.parser.parse_args(["status"]).version_asked is False


def test_the_help_of_the_command_line_lists_the_version_option() -> None:
    assert "--version" in COMMAND_LINE.parser.format_help()


def test_the_version_of_release_is_still_its_own_value() -> None:
    assert COMMAND_LINE.parser.parse_args(["release", "--version", "v1.0.0"]).version == "v1.0.0"


def test_release_without_a_version_names_none() -> None:
    assert COMMAND_LINE.parser.parse_args(["release"]).version is None
