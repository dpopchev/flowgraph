"""The criterion of the help menu: `fgraph --help` and `fgraph -h` print it, no record needed."""

from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def never_read(*_: object) -> Never:
    """The read of one Story, which the help menu never asks for."""
    raise AssertionError("no Story is read one by one here")


@pytest.fixture(params=[["--help"], ["-h"]], ids=["--help", "-h"])
def outcome(request: pytest.FixtureRequest) -> Outcome:
    return fgraph(
        request.param,
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=lambda _: Store(
            find_work_item_rows=lambda _: [],
            load_work_item=never_read,
            find_work_item_detail=never_read,
            find_task_ids=lambda: [],
            save_work_item=lambda _: None,
            load_queue=never_read,
            save_queue=lambda _: None,
            find_changed_files=lambda: [],
            restore_files=lambda: None,
        ),
    )


class TestHelpMenu:
    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    def test_opens_with_the_usage_of_the_command(self, outcome: Outcome) -> None:
        assert outcome.out.startswith("usage: fgraph ")

    def test_says_what_the_command_is_for(self, outcome: Outcome) -> None:
        assert "keeps the record of a project's work" in outcome.out

    def test_lists_the_help_option(self, outcome: Outcome) -> None:
        assert "-h, --help" in outcome.out

    def test_lists_the_dir_option(self, outcome: Outcome) -> None:
        assert "-d, --dir PATH" in outcome.out
