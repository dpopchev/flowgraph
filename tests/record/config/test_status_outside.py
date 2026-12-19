"""The key status.outside: the lines status lists of the outside items in progress, 5 by default.

It takes what status.inbox takes, a count of 1 or more or all, never 0, and is listed after it
(S-0363).
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.listing import ALL_LINES, Lines
from tests.functional.command import fgraph

pytestmark = pytest.mark.edge

TAKES_LINES = "it takes a count of lines of 1 or more, or all"


def test_a_configuration_without_the_key_lists_5_lines() -> None:
    assert make_config("").status.outside == Lines(5)


def test_the_key_is_read_as_a_count() -> None:
    assert make_config("[status]\noutside = 3\n").status.outside == Lines(3)


def test_the_key_is_read_as_all() -> None:
    assert make_config('[status]\noutside = "all"\n').status.outside == ALL_LINES


def test_a_count_of_0_is_refused_with_the_whole_line() -> None:
    with pytest.raises(ConfigError, match=TAKES_LINES):
        make_config("[status]\noutside = 0\n")


def test_show_lists_the_key_after_status_inbox(tmp_path: Path) -> None:
    shown = fgraph(["config", "show"], tmp_path, load_config=read_config).out.splitlines()
    start = shown.index("status.inbox = 5")
    assert shown[start : start + 2] == ["status.inbox = 5", "status.outside = 5"]
