"""The criterion of S-0311: fgraph add task makes the one Task of a Spike, its check built.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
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
SECOND = "fgraph: error: Q-0001 holds its one Task, T-0001: a Spike holds one Task"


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


def test_a_spike_task_added_with_no_check_is_a_guard_with_the_built_check(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    fgraph(ADD_SPIKE, checkout, repo)
    added = fgraph([*ADD_TASK, *OUTPUT], checkout, repo)
    shown = json.loads(fgraph(["show", "T-0001", "--format", "json"], checkout, repo).out)
    assert (added.status, added.out, shown["guard"], shown["check"]) == (
        0,
        "added T-0001 to Q-0001\n",
        True,
        BUILT,
    )


def test_a_second_task_of_a_spike_is_refused_and_nothing_is_added(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    fgraph(ADD_SPIKE, checkout, repo)
    fgraph([*ADD_TASK, *OUTPUT], checkout, repo)
    refused = fgraph([*ADD_TASK, *OUTPUT], checkout, repo)
    spike = json.loads(fgraph(["show", "Q-0001", "--format", "json"], checkout, repo).out)
    assert (refused.status, refused.err.splitlines()[-1:], len(spike["tasks"])) == (2, [SECOND], 1)


def test_a_spike_task_is_added_again_once_the_first_is_removed(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    fgraph(ADD_SPIKE, checkout, repo)
    fgraph([*ADD_TASK, *OUTPUT], checkout, repo)
    fgraph(["start", "Q-0001"], checkout, repo)
    worktree = checkout.parent / "project.worktrees" / "Q-0001-settle-the-probe"
    removed = fgraph(["remove", "T-0001", "--reason", "a wrong brief"], worktree, repo)
    again = fgraph([*ADD_TASK, *OUTPUT], worktree, repo)
    assert (removed.status, again.status, again.out) == (0, 0, "added T-0002 to Q-0001\n")


def test_a_story_task_added_with_no_check_is_refused_as_today(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    story = ["add", "story", "a title", "--given", "a state", "--when", "an act", "--then", "b"]
    fgraph(story, checkout, repo)
    refused = fgraph(["add", "task", "Do it", "--parent", "S-0001", *OUTPUT], checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: the development is on, so a Task is added with --check COMMAND"],
    )


NO_CHECK = (
    "fgraph: error: the Task of a Spike takes no --check:"
    " fgraph writes its check, which reads its proposed answer"
)


@pytest.mark.parametrize("development", [True, False])
def test_a_check_given_to_a_spike_task_is_refused_and_no_task_is_written(
    repo: FakeGit, development: bool
) -> None:
    checkout = turned_on(repo) if development else repo.checkout
    fgraph(ADD_SPIKE, checkout, repo)
    refused = fgraph([*ADD_TASK, *OUTPUT, "--check", "true"], checkout, repo)
    spike = json.loads(fgraph(["show", "Q-0001", "--format", "json"], checkout, repo).out)
    assert (refused.status, refused.err.splitlines()[-1:], len(spike["tasks"])) == (
        2,
        [NO_CHECK],
        0,
    )
