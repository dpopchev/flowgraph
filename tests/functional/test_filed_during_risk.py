"""The relation --filed-during takes an open Risk as it takes any work item (S-0321).

Run end to end through `run` on the files of a record in a temporary directory. An open Risk is
no started item and no work item of the four every command reads: the add takes it, fgraph show
lists the item from both sides, and every command still reads the record that holds the relation.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

RISK = ("add", "risk", "The disk may fill", "--trigger", "df shows 95%", "--impact", "writes fail")
DURING = ("--filed-during", "R-0001")
BUG = (
    "add", "bug", "The disk filled", "--observed", "writes failed", "--expected", "they pass",
    "--steps", "fill it", "--seen-on", "fgraph 0.60.0",
)  # fmt: skip
STORY = ("add", "story", "Free the disk", "--given", "a", "--when", "b", "--then", "c")
UPKEEP = ("add", "upkeep", "Rotate the log", "--given", "a", "--when", "b", "--then", "c")
SPIKE = (
    "add", "spike", "Why it filled", "--hypothesis", "a log grows",
    "--description", "falsified by: the log stays small\nbudget: one run",
)  # fmt: skip
OTHER = ("add", "risk", "It fills again", "--trigger", "t", "--impact", "i")
TAG = "fgraph: warning: {} is about no term: tag it with fgraph amend {} --about TERM\n"


@pytest.mark.parametrize(
    ("argv", "added"),
    [(BUG, "B-0001"), (STORY, "S-0001"), (UPKEEP, "U-0001"), (SPIKE, "Q-0001"), (OTHER, "R-0002")],
    ids=["bug", "story", "upkeep", "spike", "risk"],
)
def test_an_add_filed_during_an_open_risk_is_taken(
    argv: tuple[str, ...], added: str, tmp_path: Path
) -> None:
    taken = runs(tmp_path, RISK, (*argv, *DURING))
    assert taken == Outcome(0, f"added {added}\n", TAG.format(added, added))


def test_fgraph_show_lists_the_item_and_the_open_risk_from_both_sides(tmp_path: Path) -> None:
    runs(tmp_path, RISK, (*BUG, *DURING))
    shown = (fgraph(("show", "B-0001"), tmp_path).out, fgraph(("show", "R-0001"), tmp_path).out)
    assert ("  filed during R-0001\n" in shown[0], "  filed here   B-0001\n" in shown[1]) == (
        True,
        True,
    )


@pytest.mark.parametrize(
    "command", ["status", "context", "graph", "knowledge", "shortfall", "show"]
)
def test_every_command_still_reads_the_record_that_holds_the_relation(
    command: str, tmp_path: Path
) -> None:
    added = runs(tmp_path, RISK, (*BUG, *DURING))
    argv = (command, "B-0001") if command == "show" else (command,)
    assert (added.status, fgraph(argv, tmp_path).status) == (0, 0)


def test_an_add_filed_during_a_removed_risk_is_refused(tmp_path: Path) -> None:
    runs(tmp_path, RISK, ("remove", "R-0001", "--reason", "twice"))
    refused = fgraph((*BUG, *DURING), tmp_path)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        "fgraph: error: a work item cannot be filed during R-0001: it is removed",
    )


def test_an_add_filed_during_a_risk_the_record_lacks_is_refused(tmp_path: Path) -> None:
    refused = fgraph((*BUG, "--filed-during", "R-0009"), tmp_path)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        "fgraph: error: no Risk R-0009 in the record",
    )


def test_a_file_that_names_a_task_as_the_item_it_was_filed_during_is_refused_when_read(
    tmp_path: Path,
) -> None:
    runs(tmp_path, STORY, ("add", "task", "T", "--parent", "S-0001", "--output", "o"), BUG)
    path = tmp_path / ".fgraph" / "items" / "B-0001.toml"
    path.write_text(
        path.read_text("utf-8").replace(
            'state = "backlog"\n', 'state = "backlog"\nfiled_during = "T-0001"\n', 1
        ),
        encoding="utf-8",
    )
    refused = fgraph(("status",), tmp_path)
    assert (
        refused.status,
        refused.err.splitlines()[-1].removeprefix(f"fgraph: error: {path}: "),
    ) == (
        2,
        "filed during names T-0001, which is not a bug or risk or spike or story or upkeep",
    )
