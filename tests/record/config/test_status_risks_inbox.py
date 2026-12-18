"""The keys status.risks and status.inbox: 5 lines by default, a count, all, never 0.

The two take what status.backlog takes, are listed after status.removed and are written by
fgraph init; no listing reads them yet (S-0357).
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.listing import ALL_LINES, Lines
from tests.functional.command import fgraph

pytestmark = pytest.mark.edge

TAKES_LINES = "it takes a count of lines of 1 or more, or all"
KEYS = ["risks", "inbox"]


@pytest.mark.parametrize("key", KEYS)
def test_a_configuration_without_the_key_lists_5_lines(key: str) -> None:
    assert getattr(make_config("").status, key) == Lines(5)


@pytest.mark.parametrize("key", KEYS)
def test_the_key_is_read_as_a_count(key: str) -> None:
    assert getattr(make_config(f"[status]\n{key} = 3\n").status, key) == Lines(3)


@pytest.mark.parametrize("key", KEYS)
def test_the_key_is_read_as_all(key: str) -> None:
    assert getattr(make_config(f'[status]\n{key} = "all"\n').status, key) == ALL_LINES


@pytest.mark.parametrize("key", KEYS)
def test_a_count_of_0_is_refused_with_the_whole_line(key: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f"[status]\n{key} = 0\n")
    assert str(error.value) == f"status.{key} is 0: {TAKES_LINES}"


@pytest.mark.parametrize("key", KEYS)
def test_a_set_of_0_exits_with_2(tmp_path: Path, key: str) -> None:
    refused = fgraph(["config", "set", f"status.{key}", "0"], tmp_path, load_config=read_config)
    assert refused.status == 2


@pytest.mark.parametrize("key", KEYS)
def test_a_set_of_0_writes_nothing(tmp_path: Path, key: str) -> None:
    fgraph(["config", "set", f"status.{key}", "0"], tmp_path, load_config=read_config)
    assert not (tmp_path / ".fgraph" / "config.toml").exists()


def test_show_lists_the_two_keys_after_status_removed(tmp_path: Path) -> None:
    shown = fgraph(["config", "show"], tmp_path, load_config=read_config).out.splitlines()
    start = shown.index("status.removed = 5")
    assert shown[start : start + 3] == [
        "status.removed = 5",
        "status.risks = 5",
        "status.inbox = 5",
    ]


def test_init_writes_the_two_keys_commented_out_after_status_removed(tmp_path: Path) -> None:
    fgraph(["init"], tmp_path, record=False, load_config=read_config, make_dir=Path.mkdir)
    lines = (tmp_path / ".fgraph" / "config.toml").read_text().splitlines()
    start = lines.index("# removed = 5")
    assert [line for line in lines[start:] if line.startswith("# ") and "=" in line][:3] == [
        "# removed = 5",
        "# risks = 5",
        "# inbox = 5",
    ]
