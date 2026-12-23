"""Six places of the pages state what the program prints or holds, each read from its page (U-0155).

Each sentence or list is read from its page with its line breaks as spaces and compared with what
the command prints or holds, run in process on the files of a record in a temporary directory.
"""

import json
import re
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"
PREFIX = "fgraph: error: "
NUMBERS = {"five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
STORY = ("add", "story", "A parcel", "--given", "a", "--when", "b", "--then", "c")
RISK = ("add", "risk", "A parcel is late", "--trigger", "t", "--impact", "i", "--response", "r")
TASK = ("add", "task", "Put paper", "--parent", "R-0001", "--output", "paper", "--description", "d")
CLOSE = ("complete", "R-0001", "--answer", "resolved", "--decision", "it shipped")


def page(name: str) -> str:
    """The page with its line breaks as spaces."""
    return " ".join((DOCS / f"{name}.md").read_text(encoding="utf-8").split())


def block_lines(name: str) -> list[str]:
    """The lines of the page, as they stand."""
    return (DOCS / f"{name}.md").read_text(encoding="utf-8").splitlines()


def config_show(tmp_path: Path) -> list[str]:
    """The lines `fgraph config show` prints on a record with no file of configuration."""
    return fgraph(("config", "show"), tmp_path).out.splitlines()


def last_line(outcome: Outcome) -> str:
    """The line the command printed last on its error output, its prefix left out."""
    return outcome.err.splitlines()[-1].removeprefix(PREFIX)


def test_the_list_of_agents_says_of_graph_what_its_help_says(tmp_path: Path) -> None:
    helped = fgraph(("graph", "--help"), tmp_path)
    sentence = next(line for line in helped.out.splitlines() if line.startswith("fgraph graph "))
    said = sentence.removeprefix("fgraph graph ")
    assert (helped.status, f"- `fgraph graph`: it {said}" in block_lines("agents")) == (0, True)


def test_the_status_keys_of_the_reference_are_those_config_show_prints(tmp_path: Path) -> None:
    shown = [line.split(" = ") for line in config_show(tmp_path) if line.startswith("status.")]
    match = re.search(
        r"The (\w+) keys of `\[status\]`.*?left out they are (.*?) \((.*?)\)", page("reference")
    )
    assert match is not None
    count, defaults, names = match.groups()
    said = [
        (f"status.{name}", value.strip('`"'))
        for name, value in zip(
            re.findall(r"`([a-z-]+)`", names), re.split(r", | and ", defaults), strict=True
        )
    ]
    assert (NUMBERS[count], said) == (len(shown), [(key, value.strip('"')) for key, value in shown])


@pytest.mark.parametrize("sample", [0, 1])
def test_each_sample_of_config_show_lists_the_keys_the_command_lists(
    sample: int, tmp_path: Path
) -> None:
    lines = block_lines("reference")
    starts = [at for at, line in enumerate(lines) if line == "fgraph config show"]
    assert len(starts) == 2
    block = lines[starts[sample] + 1 : lines.index("```", starts[sample])]
    keys = [line.removeprefix("# ").split(" = ")[0] for line in block]
    assert keys == [line.split(" = ")[0] for line in config_show(tmp_path)]


def test_the_keys_of_a_work_item_in_the_model_are_those_of_its_json(tmp_path: Path) -> None:
    runs(tmp_path, STORY)
    document = json.loads(fgraph(("show", "S-0001", "--format", "json"), tmp_path).out)
    found = re.search(
        r"- Work item \((\d+) keys\): (.*?) The `criterion` holds", page("domain-model")
    )
    assert found is not None
    count, listed = found.groups()
    names = re.findall(r"`([a-z_]+)`", re.sub(r"\([^)]*\)", "", listed))
    assert (int(count), names) == (len(document), sorted(document))


def test_the_reference_states_the_refusal_of_a_held_risk_file_with_another_answer(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK, CLOSE)
    path = tmp_path / ".fgraph" / "items" / "R-0001.toml"
    path.write_text(path.read_text("utf-8").replace('answer = "resolved"', 'answer = "done"'))
    shown = fgraph(("show", "R-0001"), tmp_path)
    printed = last_line(shown).replace(str(path), "FILE")
    sentence = next(part for part in page("reference").split(". ") if f"`{printed}`" in part)
    assert (shown.status, "exit 2" in sentence) == (2, True)


@pytest.mark.parametrize(
    "close",
    [
        ("complete", "R-0001", "--decision", "kept"),
        ("complete", "R-0001", "--decision", "kept", "--answer", "maybe"),
    ],
)
def test_the_reference_quotes_the_line_a_risk_with_tasks_prints_for_no_answer_or_another_word(
    close: tuple[str, ...], tmp_path: Path
) -> None:
    runs(tmp_path, RISK, TASK)
    refused = fgraph(close, tmp_path)
    text = page("reference")
    start = text.index("A Risk that holds Tasks is closed by")
    paragraph = text[start : text.index("A started Risk is read", start)]
    assert (refused.status, f"`{last_line(refused)}`" in paragraph) == (2, True)
