"""The criterion of B-0237: fgraph amend refuses a check given to the Task of a Spike, as add does.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, as
tests/functional/test_spike_task_built.py does; no git process is started. The Task of a Spike
holds the check fgraph wrote, which an add no longer lets a test make: the test of a check the
Task keeps writes it into the item file of its own throwaway record.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

ON = "[development]\nenabled = true\n"
ADD_SPIKE = [
    *("add", "spike", "Settle the probe"),
    *("--hypothesis", "if the probe runs, then the answer is yes"),
    *("--description", "falsified by: the probe fails\nbudget: one run"),
]
ADD_TASK = ["add", "task", "Write the proposed answer", "--parent", "Q-0001"]
OUTPUT = ["--output", "a progress note"]
BUILT = (
    "fgraph show Q-0001 --format json | jq -e"
    " '.progress[] | select(.text | startswith(\"Proposed answer: \"))'"
)
NO_CHECK = (
    "fgraph: error: the Task of a Spike takes no --check:"
    " fgraph writes its check, which reads its proposed answer"
)
AMEND_CHECK = ["amend", "T-0001", "--check", "make test"]
AMEND_OUTPUT = ["amend", "T-0001", "--output", "a new output"]
OWN_CHECK = "make lint"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, given the gate effects."""
    return fgraph_on_fake(argv, cwd, repo, **GATED)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def turned_on(repo: FakeGit) -> Path:
    """The checkout of the repository with a record whose development is on."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    return checkout


def spike_with_task(repo: FakeGit, checkout: Path) -> None:
    """The Spike Q-0001 in Backlog holding T-0001, as the add of a Task makes it."""
    fgraph(ADD_SPIKE, checkout, repo)
    fgraph([*ADD_TASK, *OUTPUT], checkout, repo)


def task_of_spike(checkout: Path, repo: FakeGit) -> dict[str, Any]:
    """The Task T-0001 of the Spike Q-0001, as show prints it in json."""
    spike = json.loads(fgraph(["show", "Q-0001", "--format", "json"], checkout, repo).out)
    tasks: list[dict[str, Any]] = spike["tasks"]
    return tasks[0]


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1:]


@pytest.mark.parametrize("development", [True, False], ids=["development-on", "development-off"])
def test_a_check_amended_into_the_task_of_a_spike_in_backlog_is_refused(
    repo: FakeGit, development: bool
) -> None:
    checkout = turned_on(repo) if development else repo.checkout
    spike_with_task(repo, checkout)
    before = task_of_spike(checkout, repo)
    amended = fgraph(AMEND_CHECK, checkout, repo)
    assert (refusal(amended), task_of_spike(checkout, repo)) == ((2, [NO_CHECK]), before)


def test_a_check_amended_into_the_task_of_a_started_spike_is_refused_in_its_worktree(
    repo: FakeGit,
) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    fgraph(["start", "Q-0001"], checkout, repo)
    worktree = checkout.parent / "project.worktrees" / "Q-0001-settle-the-probe"
    before = task_of_spike(worktree, repo)
    amended = fgraph(AMEND_CHECK, worktree, repo)
    assert (refusal(amended), task_of_spike(worktree, repo)) == ((2, [NO_CHECK]), before)


def test_a_check_given_beside_another_part_writes_nothing(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    before = task_of_spike(checkout, repo)
    both = ["amend", "T-0001", "--output", "a new output", "--check", "make test"]
    amended = fgraph(both, checkout, repo)
    assert (refusal(amended), task_of_spike(checkout, repo)) == ((2, [NO_CHECK]), before)


def test_another_part_of_the_task_of_a_spike_is_amended_alone(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    amended = fgraph(AMEND_OUTPUT, checkout, repo)
    assert (amended.status, task_of_spike(checkout, repo)["expected_output"]) == (
        0,
        "a new output",
    )


def test_the_check_of_a_spike_task_is_kept_when_another_part_is_amended(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    # The add of a Task of a Spike writes its built check and refuses a check of its own, so this
    # throwaway record holds the check of the test in its item file, written as its add would.
    item = checkout / ".fgraph" / "items" / "Q-0001.toml"
    item.write_text(
        item.read_text(encoding="utf-8").replace(
            f"check = {json.dumps(BUILT)}", f"check = {json.dumps(OWN_CHECK)}"
        ),
        encoding="utf-8",
    )
    fgraph(AMEND_OUTPUT, checkout, repo)
    refused = fgraph(AMEND_CHECK, checkout, repo)
    assert (refusal(refused), task_of_spike(checkout, repo)["check"]) == (
        (2, [NO_CHECK]),
        OWN_CHECK,
    )


def test_a_check_amended_into_the_task_of_a_story_is_amended_as_before(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    story = ["add", "story", "a title", "--given", "a state", "--when", "an act", "--then", "b"]
    fgraph(story, checkout, repo)
    added = ["add", "task", "Do it", "--parent", "S-0001", *OUTPUT, "--check", "make lint"]
    fgraph(added, checkout, repo)
    amended = fgraph(["amend", "T-0001", "--check", "make test"], checkout, repo)
    assert (amended.status, amended.out) == (0, "amended T-0001 of S-0001\n")


def test_a_check_amended_into_no_task_is_answered_as_before(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    amended = fgraph(["amend", "Q-0001", "--check", "make test"], checkout, repo)
    assert refusal(amended) == (2, ["fgraph: error: Q-0001 has no check: only a Task states them"])


def test_a_check_amended_into_a_missing_task_is_answered_as_before(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    amended = fgraph(["amend", "T-0009", "--check", "make test"], checkout, repo)
    assert refusal(amended) == (2, ["fgraph: error: no Task T-0009 in the record"])


def test_the_tool_amend_refuses_a_check_given_to_the_task_of_a_spike(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    spike_with_task(repo, checkout)
    before = task_of_spike(checkout, repo)
    session = Session(checkout, **GATED)
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    reply = session.call("amend", directory=str(checkout), id="T-0001", check="make test")
    session.close()
    assert (reply["result"]["isError"], reply["result"]["content"][0]["text"]) == (
        True,
        NO_CHECK,
    )
    assert task_of_spike(checkout, repo) == before
