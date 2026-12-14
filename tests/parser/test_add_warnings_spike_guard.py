"""The warning of an add of a guard Task of a Spike whose brief reads as paths (B-0183)."""

import argparse
from pathlib import Path

import pytest

from flowgraph.parser.add_warnings import add_warnings
from flowgraph.record import Config, make_config

pytestmark = pytest.mark.model

ON = make_config("[development]\nenabled = true\n")
OFF = make_config("")
LINE = (
    "fgraph: warning: T-0001 is a guard Task of a Spike whose brief reads as paths: {words}; "
    "fgraph complete asks its commit to change one of them: write the brief without them\n"
)


def warned(
    *,
    parent: str = "Q-0001",
    guard: bool = True,
    output: str = "written in wi/",
    config: Config = ON,
) -> str:
    """The warnings of the add of T-0001 under the parent, with the output and the guard given."""
    args = argparse.Namespace(
        kind="task", title="a title", output=output, description="", guard=guard, about=None
    )
    return add_warnings(args, config, f"added T-0001 to {parent}\n", Path("."))


def test_a_guard_of_a_spike_whose_output_holds_a_slash_word_warns() -> None:
    assert warned() == LINE.format(words="wi/")


def test_a_built_guard_of_a_spike_whose_output_holds_a_slash_word_warns() -> None:
    args = argparse.Namespace(
        kind="task",
        title="a title",
        output="written in wi/",
        description="",
        guard=False,
        check=None,
        parent="Q-0001",
        about=None,
    )
    warned_of = add_warnings(args, ON, "added T-0001 to Q-0001\n", Path("."))
    assert warned_of == LINE.format(words="wi/")


def test_the_words_are_sorted_and_joined() -> None:
    assert warned(output="in wi/ and src/a.py") == LINE.format(words="src/a.py, wi/")


def test_a_guard_of_a_story_does_not_warn() -> None:
    assert warned(parent="S-0001") == ""


def test_a_task_that_is_no_guard_does_not_warn_of_the_brief_words() -> None:
    assert "reads as paths" not in warned(guard=False)


def test_a_guard_of_a_spike_whose_brief_names_no_path_does_not_warn() -> None:
    assert warned(output="an output") == ""


def test_a_guard_of_a_spike_with_the_development_off_does_not_warn() -> None:
    assert warned(config=OFF) == ""


def test_a_word_after_out_of_bounds_is_not_read() -> None:
    assert warned(output="an output. Out of bounds: wi/") == ""
