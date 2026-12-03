"""The reader of the commands of a page of docs/ (S-0181): blocks, commands, shown, script."""

import pytest

from tests.functional.page_commands import (
    Block,
    Command,
    blocks,
    commands,
    script,
    shown,
    split,
)

pytestmark = pytest.mark.view

PAGE = "# Title\n\n```sh\nfgraph init\n```\n\ntext\n\n```\nplain\n```\n"


def test_two_blocks_are_read_in_order_with_their_fences() -> None:
    assert blocks(PAGE) == [Block("sh", ("fgraph init",)), Block("", ("plain",))]


def test_a_hash_line_belongs_to_the_command_above_it() -> None:
    assert commands(["fgraph init", "# record: <path>", "#"]) == [
        Command("fgraph init", ("record: <path>", ""))
    ]


def test_a_hash_line_before_any_command_is_passed_over() -> None:
    assert commands(["# a comment", "fgraph init"]) == [Command("fgraph init", ())]


def test_a_continued_line_is_one_command() -> None:
    assert commands(["fgraph add \\", "  story"]) == [Command("fgraph add story", ())]


def test_a_blank_line_is_no_command() -> None:
    assert commands(["", "fgraph init", ""]) == [Command("fgraph init", ())]


def test_shown_holds_for_a_subsequence() -> None:
    assert shown(["a", "c"], ["a", "b", "c"])


def test_shown_fails_for_lines_out_of_order() -> None:
    assert not shown(["c", "a"], ["a", "b", "c"])


def test_shown_reads_a_placeholder_as_any_text() -> None:
    assert shown(["at <sha>"], ["at abc1234"])


def test_script_puts_the_marker_line_after_each_command() -> None:
    assert script([Command("a", ()), Command("b", ())]).splitlines() == [
        "a",
        "printf '%s %d\\n' @@page-command \"$?\"",
        "b",
        "printf '%s %d\\n' @@page-command \"$?\"",
    ]


def test_split_gives_back_the_status_and_the_text_of_each_command() -> None:
    assert split("one\n@@page-command 0\ntwo\n@@page-command 3\n") == [(0, "one\n"), (3, "two\n")]
