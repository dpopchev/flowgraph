"""The criterion of B-0052: a started or blocked Task takes its description with a deviation.

The deviation line is kept on the work item that holds the Task; its title, its output and its
check are amended in Backlog alone. Run end to end on a record in a temporary directory, through
the file adapters of the package.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "a title", *CRITERION]
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_UNDER = [*ADD_STORY[:3], *CRITERION, "--parent", "F-0001"]
ADD_FIRST = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
ADD_SECOND = ["add", "task", "another task", "--parent", "S-0001", "--output", "another output"]
HOW = ["--description", "how"]
BACKLOG = [ADD_STORY, [*ADD_FIRST, *HOW], [*ADD_SECOND, *HOW]]
STARTED = [*BACKLOG, ["start", "S-0001"], ["start", "T-0001"]]
BLOCKED = [*STARTED, ["block", "T-0001", "--reason", "r", "--waiting-on", "x"]]
ITEM_BLOCKED = [*STARTED, ["block", "S-0001", "--reason", "r", "--waiting-on", "x"]]
UNDER = [
    ADD_FEATURE,
    ADD_UNDER,
    [*ADD_FIRST, *HOW],
    ["start", "F-0001"],
    ["start", "T-0001"],
]
COMPLETED = [*STARTED, ["complete", "T-0001", "--commit", "abc1234"]]
D = "the description names one more file"
AMEND = ["amend", "T-0001", "--description", "a new how", "--deviation", D]
KNOWLEDGE = f"Knowledge (1)\n  deviation  2026-01-01  {D}\n"
XFAIL = pytest.mark.xfail(strict=True, reason="B-0052: a started Task takes no amend")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`; argparse's exit is the status."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: NOW,
            open_git=lambda _: None,
            load_config=read_config,
            run_check=lambda command, directory: 0,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1:]


def shown(cwd: Path, argvs: Sequence[Sequence[str]], item: str) -> dict[str, object]:
    """The json of `show` of item after the commands, as a dict."""
    return json.loads(runs(cwd, *argvs, ["show", item, "--format", "json"]).out)


@XFAIL
@pytest.mark.parametrize(
    "argvs",
    [STARTED, BLOCKED, ITEM_BLOCKED],
    ids=["started", "blocked", "of-a-blocked-work-item"],
)
def test_amend_names_the_task_and_its_work_item(argvs: list[list[str]], tmp_path: Path) -> None:
    assert runs(tmp_path, *argvs, AMEND).out == "amended T-0001 of S-0001\n"


@XFAIL
def test_the_description_of_the_task_is_rewritten(tmp_path: Path) -> None:
    item = shown(tmp_path, [*STARTED, AMEND], "S-0001")
    tasks: list[dict[str, str]] = item["tasks"]  # type: ignore[assignment]
    assert tasks[0]["description"] == "a new how"


@XFAIL
def test_the_deviation_is_kept_as_the_knowledge_of_the_work_item(tmp_path: Path) -> None:
    assert runs(tmp_path, *STARTED, AMEND, ["show", "S-0001"]).out.endswith(KNOWLEDGE)


@XFAIL
def test_a_work_item_under_a_feature_is_amended_and_the_feature_keeps_none(
    tmp_path: Path,
) -> None:
    outcome = runs(tmp_path, *UNDER, AMEND)
    feature: dict[str, list[object]] = shown(tmp_path, [], "F-0001")  # type: ignore[assignment]
    assert (outcome.status, feature["knowledge"]) == (0, [])


@XFAIL
def test_the_work_item_under_a_feature_keeps_the_deviation(tmp_path: Path) -> None:
    item: dict[str, list[dict[str, str]]] = shown(tmp_path, [*UNDER, AMEND], "S-0001")  # type: ignore[assignment]
    assert [line["text"] for line in item["knowledge"]] == [D]


@XFAIL
@pytest.mark.parametrize(
    ("argvs", "state"),
    [(STARTED, "started"), (BLOCKED, "blocked")],
    ids=["started", "blocked"],
)
@pytest.mark.parametrize("option", [["--title", "x"], ["--output", "x"]], ids=["title", "output"])
def test_a_title_or_an_output_is_refused_naming_the_three_parts(
    argvs: list[list[str]], state: str, option: list[str], tmp_path: Path
) -> None:
    amend = ["amend", "T-0001", *option, "--deviation", D]
    assert refusal(runs(tmp_path, *argvs, amend)) == (
        2,
        [
            f"fgraph: error: T-0001 is {state}: its title, its output and its check"
            " are amended in Backlog alone"
        ],
    )


@XFAIL
def test_a_description_without_a_deviation_is_refused(tmp_path: Path) -> None:
    amend = ["amend", "T-0001", "--description", "a new how"]
    assert refusal(runs(tmp_path, *STARTED, amend)) == (
        2,
        [
            "fgraph: error: T-0001 is started: amend it with --deviation TEXT,"
            " what changes in what it was agreed to do"
        ],
    )


@XFAIL
def test_a_task_in_backlog_given_a_deviation_is_refused(tmp_path: Path) -> None:
    amend = ["amend", "T-0002", "--description", "a new how", "--deviation", D]
    assert refusal(runs(tmp_path, *STARTED, amend)) == (
        2,
        [
            "fgraph: error: T-0002 is in Backlog: it has no agreed plan to deviate from"
            " -- amend it without --deviation"
        ],
    )


def test_a_completed_task_is_refused(tmp_path: Path) -> None:
    amend = ["amend", "T-0001", "--description", "a new how"]
    assert refusal(runs(tmp_path, *COMPLETED, amend)) == (
        2,
        ["fgraph: error: T-0001 is completed already"],
    )


def test_a_refused_amend_leaves_the_work_item_as_it_was(tmp_path: Path) -> None:
    before = runs(tmp_path, *STARTED, ["show", "S-0001"]).out
    amend = ["amend", "T-0001", "--title", "x", "--deviation", D]
    assert runs(tmp_path, amend, ["show", "S-0001"]).out == before
