"""The criterion of S-0274: a Spike added as options on measures is shown and briefed with them.

Run end to end through `run` on a record with the development on, on the fake git.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.criterion import NO_COMMIT, make_comparison, make_decision
from flowgraph.spike import make_spike, make_spike_id
from flowgraph.status.show import show_text
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    append_task,
    completed_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    work_item_detail,
)
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

DESCRIPTION = "falsified by: x\nbudget: one run"
ADD = [
    "add",
    "spike",
    "T",
    "--option",
    "A",
    "--option",
    "B",
    "--measure",
    "M",
    "--description",
    "falsified by: x\nbudget: one run",
]
OPTIONS = "  option 1     A\n  option 2     B\n  measure 1    M\n"
SHOWN = (
    "Q-0001  T\n  bucket       backlog\n  description  falsified by: x\n"
    f"               budget: one run\n{OPTIONS}Tasks (0)\n"
)
ON = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, FakeGit]:
    """The checkout of main with the development on, where the Spike of options is added."""
    repo = FakeGit(tmp_path_factory.mktemp("options") / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    added = fgraph_on_fake(ADD, repo.checkout, repo)
    assert added.status == 0, added.err
    return repo.checkout, repo


def run(recorded: tuple[Path, FakeGit], *argv: str) -> Outcome:
    """The outcome of the command in the checkout of the record."""
    checkout, repo = recorded
    return fgraph_on_fake(argv, checkout, repo)


def criterion_of(recorded: tuple[Path, FakeGit], command: str) -> dict[str, Any]:
    """The criterion of the JSON document the command prints of Q-0001."""
    return json.loads(run(recorded, command, "Q-0001", "--format", "json").out)["criterion"]


@pytest.mark.functional
def test_show_prints_each_option_and_measure_with_no_hypothesis(
    recorded: tuple[Path, FakeGit],
) -> None:
    assert run(recorded, "show", "Q-0001").out == SHOWN


@pytest.mark.functional
def test_brief_prints_each_option_and_measure_as_show_does(
    recorded: tuple[Path, FakeGit],
) -> None:
    assert run(recorded, "brief", "Q-0001").out.startswith(SHOWN)


@pytest.mark.functional
@pytest.mark.parametrize("command", ["show", "brief"])
def test_the_json_criterion_holds_the_options_and_measures_as_lists(
    recorded: tuple[Path, FakeGit], command: str
) -> None:
    held = criterion_of(recorded, command)
    assert (held["options"], held["measures"], held["hypothesis"]) == (["A", "B"], ["M"], None)


@pytest.mark.functional
@pytest.mark.parametrize("command", ["show", "brief"])
def test_the_json_criterion_of_another_form_holds_null_options_and_measures(
    tmp_path: Path, command: str
) -> None:
    repo = FakeGit(tmp_path / "project")
    fgraph_on_fake(
        ["add", "spike", "T", "--hypothesis", "is it so?", "--description", DESCRIPTION],
        repo.checkout,
        repo,
    )
    held = json.loads(
        fgraph_on_fake([command, "Q-0001", "--format", "json"], repo.checkout, repo).out
    )["criterion"]
    assert (held["options"], held["measures"]) == (None, None)


@pytest.mark.functional
def test_the_add_of_one_option_exits_2_and_adds_nothing(recorded: tuple[Path, FakeGit]) -> None:
    refused = run(
        recorded,
        "add",
        "spike",
        "U",
        "--option",
        "A",
        "--measure",
        "M",
        "--description",
        "falsified by: x\nbudget: one run",
    )
    assert (refused.status, run(recorded, "show", "Q-0002").status) == (2, 2)


@pytest.mark.view
def test_show_of_a_completed_spike_of_options_prints_its_decision_and_answer_first() -> None:
    made = make_spike(make_spike_id(1), "T", make_comparison(["A", "B"], ["M"]), "", ON)
    task = make_task(make_task_id(1), "a task title", "an output", "", ON)
    begun = with_started_task(started_work_item(append_task(made, task), ON), make_task_id(1), ON)
    done = completed_work_item(
        with_completed_task(begun, make_task_id(1), ON, NO_COMMIT),
        ON,
        NO_COMMIT,
        make_decision("take A", "A"),
    )
    criterion = show_text(work_item_detail(done)).split("Tasks (1)")[0].split("  decision")[1]
    assert criterion == f"     take A\n  answer       A\n{OPTIONS}"
