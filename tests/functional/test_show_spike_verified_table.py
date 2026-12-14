"""The closing of a completed Spike is refused on every read of its file, as fgraph show reads it.

A Spike holds no answer of a closing (fgraph verify takes none), so a file that holds a [verified]
table is refused by show as by any other read, for a Spike of yes or no as for one of options.
Run end to end through `run` on a record in a temporary directory.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs
from tests.functional.completed_story import STANDING_ALONE, Argv

pytestmark = pytest.mark.functional

VERIFY = ["verify", "S-0001", "--yes", "it printed ok"]
ITEMS = Path(".fgraph") / "items"
STORY_FILE = ITEMS / "S-0001.toml"
SPIKE_FILE = ITEMS / "Q-0001.toml"
ADD_SPIKE_TASK = ["add", "task", "a task title", "--parent", "Q-0001", "--output", "an output"]
REFUSAL = (
    "Q-0001.toml holds no Spike: a Spike holds no answer of a closing: fgraph verify takes none"
)

SPIKE_OF_YES_OR_NO: tuple[Argv, ...] = (
    [
        "add",
        "spike",
        "Q",
        "--hypothesis",
        "H. Yes or no?",
        "--description",
        "falsified by: x\nbudget: one run",
    ],
    ADD_SPIKE_TASK,
    ["start", "Q-0001"],
    ["start", "T-0002"],
    ["complete", "T-0002", "--commit", "abc1234"],
    ["complete", "Q-0001", "--answer", "yes", "--decision", "D"],
)

SPIKE_OF_OPTIONS: tuple[Argv, ...] = (
    [
        "add",
        "spike",
        "Q",
        "--option",
        "A",
        "--option",
        "B",
        "--measure",
        "M",
        "--description",
        "falsified by: x\nbudget: one run",
    ],
    ADD_SPIKE_TASK,
    ["start", "Q-0001"],
    ["start", "T-0002"],
    ["complete", "T-0002", "--commit", "abc1234"],
    ["complete", "Q-0001", "--answer", "A", "--decision", "D"],
)


def closing_of(path: Path) -> str:
    """The [verified] table of the file at path, its header and its lines, ending in a newline."""
    text = path.read_text(encoding="utf-8")
    start = text.index("[verified]\n")
    return text[start : text.index("\n\n", start) + 1]


def shown(spike: tuple[Argv, ...], cwd: Path) -> Outcome:
    """Verify the Story, complete the Spike, copy the closing into the Spike, then show it."""
    runs(cwd, *STANDING_ALONE)
    fgraph(VERIFY, cwd)
    runs(cwd, *spike)
    with (cwd / SPIKE_FILE).open("a", encoding="utf-8") as file:
        file.write(closing_of(cwd / STORY_FILE))
    return fgraph(["show", "Q-0001"], cwd)


@pytest.mark.parametrize(
    "spike", [SPIKE_OF_YES_OR_NO, SPIKE_OF_OPTIONS], ids=["yes-or-no", "options"]
)
def test_show_exits_with_two(spike: tuple[Argv, ...], tmp_path: Path) -> None:
    assert shown(spike, tmp_path).status == 2


@pytest.mark.parametrize(
    "spike", [SPIKE_OF_YES_OR_NO, SPIKE_OF_OPTIONS], ids=["yes-or-no", "options"]
)
def test_show_ends_with_the_refusal_of_the_closing(spike: tuple[Argv, ...], tmp_path: Path) -> None:
    last = shown(spike, tmp_path).err.splitlines()[-1]
    assert last.endswith(REFUSAL)
