"""The criterion of S-0121: fgraph start with no id starts the first Backlog line that can start.

Each test is one fact of a start given no id; the guards pin what a start that names its id does.
Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1).
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ON = "[development]\nenabled = true\n"
ONE = ON + "parallel = 1\n"
FIRST = "a first title"
SECOND = "a second title"
THIRD = "a third title"
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
NONE = (
    "fgraph: error: nothing to start: no line of the Backlog can start now --"
    " fgraph start {} says why its first line cannot"
)
EMPTY = "fgraph: error: nothing to start: the Backlog is empty"
NO_SLUG = "fgraph: error: S-0002 takes no --slug: the development is off"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def last(outcome: Outcome) -> list[str]:
    """The last line of the error output, as a list: empty when there is none."""
    return outcome.err.splitlines()[-1:]


def story(title: str, parent: str | None = None) -> list[str]:
    """The command that adds the Story of that title, under the Feature of parent when given."""
    argv = ["add", "story", title, *CRITERION]
    return [*argv, "--parent", parent] if parent else argv


def task(parent: str, checked: bool) -> list[str]:
    """The command that adds a Task to that work item, with a check only when checked."""
    argv = ["add", "task", "a task title", "--parent", parent, "--output", "an output"]
    return [*argv, "--check", "make test"] if checked else argv


def waits(checked: bool) -> list[list[str]]:
    """Two Stories, a Task each; S-0001 waits for S-0002, which waits for nothing."""
    return [
        story(FIRST),
        story(SECOND),
        task("S-0001", checked),
        task("S-0002", checked),
        ["amend", "S-0001", "--depends-on", "S-0002"],
    ]


def free(checked: bool) -> list[list[str]]:
    """The same two Stories, neither waiting for the other."""
    return [story(FIRST), story(SECOND), task("S-0001", checked), task("S-0002", checked)]


def checkout_with(
    tmp_path: Path, config: str | None, commands: Sequence[Sequence[str]]
) -> tuple[Path, FakeGit]:
    """A checkout of main in tmp_path / "project" and its fake git, with config.toml when config
    is given.

    Each command runs in turn and must exit 0; its error output is the message when it does not.
    """
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    if config is not None:
        (path / ".fgraph").mkdir()
        (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
        repo.commit_all(path, "chore: turn the development on")
    for argv in commands:
        outcome = fgraph(argv, path, repo)
        assert outcome.status == 0, outcome.err
    return path, repo


# Development off: a record with no config.toml.


def test_a_start_with_no_id_starts_the_line_that_waits_for_nothing(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    started = fgraph(["start"], path, repo)
    assert (started.status, started.out) == (0, "started S-0002\n")


def test_the_line_started_with_no_id_is_in_progress(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    fgraph(["start"], path, repo)
    assert "  bucket       in-progress\n" in fgraph(["show", "S-0002"], path, repo).out


def test_the_start_with_no_id_takes_the_id_status_names_as_next_to_start(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    next_id = json.loads(fgraph(["status", "--format", "json"], path, repo).out)["next_to_start"]
    assert fgraph(["start"], path, repo).out == f"started {next_id}\n"


def test_a_reorder_changes_the_line_a_start_with_no_id_takes(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, free(checked=False))
    fgraph(["reorder", "S-0002", "--before", "S-0001"], path, repo)
    assert fgraph(["start"], path, repo).out == "started S-0002\n"


def test_a_second_start_with_no_id_takes_the_next_line(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, free(checked=False))
    fgraph(["start"], path, repo)
    assert fgraph(["start"], path, repo).out == "started S-0002\n"


def test_a_feature_on_top_starts_as_its_id_does(tmp_path: Path) -> None:
    path, repo = checkout_with(
        tmp_path,
        None,
        [
            FEATURE,
            story(FIRST, "F-0001"),
            story(SECOND, "F-0001"),
            task("S-0001", checked=False),
            task("S-0002", checked=False),
        ],
    )
    assert fgraph(["start"], path, repo).out == "started F-0001 with S-0001\n"


def test_a_start_with_no_id_refuses_a_line_waiting_for_a_started_one(tmp_path: Path) -> None:
    path, repo = checkout_with(
        tmp_path,
        None,
        [
            *free(checked=False),
            ["start", "S-0001"],
            ["amend", "S-0002", "--depends-on", "S-0001"],
        ],
    )
    outcome = fgraph(["start"], path, repo)
    assert (outcome.status, last(outcome)) == (2, [NONE.format("S-0002")])


def test_a_start_with_no_id_on_an_empty_record_says_the_backlog_is_empty(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, [])
    outcome = fgraph(["start"], path, repo)
    assert (outcome.status, last(outcome)) == (2, [EMPTY])


def test_a_start_with_no_id_refuses_a_story_with_no_task(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, [story(FIRST)])
    outcome = fgraph(["start"], path, repo)
    assert (outcome.status, last(outcome)) == (
        2,
        ["fgraph: error: S-0001 has no Task to start with"],
    )


def test_a_start_with_no_id_and_a_slug_says_the_development_is_off(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    outcome = fgraph(["start", "--slug", "a-slug"], path, repo)
    assert "".join(last(outcome)).startswith(NO_SLUG)


# Development on: a record with the development on and each Task checked.


def test_a_start_with_no_id_names_the_branch_and_the_worktree(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, ON, waits(checked=True))
    worktree = tmp_path / "project.worktrees" / "S-0002-a-second-title"
    expected = f"started S-0002\nbranch wi/S-0002-a-second-title in {worktree}\n"
    assert fgraph(["start"], path, repo).out == expected


def test_a_start_with_no_id_and_a_slug_names_the_slug_in_the_branch(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, ON, waits(checked=True))
    assert "branch wi/S-0002-a-slug in " in fgraph(["start", "--slug", "a-slug"], path, repo).out


def test_a_start_with_no_id_and_an_agent_records_the_agent(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, ON, waits(checked=True))
    fgraph(["start", "--agent", "sonnet-a1"], path, repo)
    assert "  agent        sonnet-a1\n" in fgraph(["show", "S-0002"], path, repo).out


def test_a_start_with_no_id_passes_over_a_line_not_planned(tmp_path: Path) -> None:
    path, repo = checkout_with(
        tmp_path,
        ON,
        [story(FIRST), story(SECOND), task("S-0002", checked=True)],
    )
    assert fgraph(["start"], path, repo).out.splitlines()[:1] == ["started S-0002"]


def test_a_start_with_no_id_under_one_place_refuses_once_it_is_taken(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, ONE, [*free(checked=True), ["start", "S-0001"]])
    outcome = fgraph(["start"], path, repo)
    assert (outcome.status, last(outcome)) == (2, [NONE.format("S-0002")])


def test_a_start_with_no_id_takes_a_line_of_a_started_feature_first(tmp_path: Path) -> None:
    path, repo = checkout_with(
        tmp_path,
        ON,
        [
            FEATURE,
            story(FIRST, "F-0001"),
            story(SECOND, "F-0001"),
            story(THIRD),
            task("S-0001", checked=True),
            task("S-0002", checked=True),
            task("S-0003", checked=True),
            ["start", "F-0001"],
        ],
    )
    assert fgraph(["start"], path, repo).out.splitlines()[:1] == ["started S-0002"]


def test_a_start_with_no_id_in_a_worktree_is_held_to_main(tmp_path: Path) -> None:
    _, repo = checkout_with(tmp_path, ON, [*free(checked=True), ["start", "S-0001"]])
    worktree = tmp_path / "project.worktrees" / "S-0001-a-first-title"
    outcome = fgraph(["start"], worktree, repo)
    assert "".join(last(outcome)).startswith("fgraph: error: S-0002 starts on main, in ")


# Guards: green today and after the change.


def test_a_start_that_names_its_id_is_unchanged(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    assert fgraph(["start", "S-0002"], path, repo).out == "started S-0002\n"


def test_two_ids_on_a_start_are_refused(tmp_path: Path) -> None:
    path, repo = checkout_with(tmp_path, None, waits(checked=False))
    assert fgraph(["start", "S-0001", "S-0002"], path, repo).status == 2


def test_a_refused_start_with_no_id_writes_nothing(tmp_path: Path) -> None:
    path, repo = checkout_with(
        tmp_path,
        None,
        [*free(checked=False), ["start", "S-0001"], ["amend", "S-0002", "--depends-on", "S-0001"]],
    )
    fgraph(["start"], path, repo)
    assert (repo.uncommitted(path), repo.at("main").message) == (
        [],
        "fgraph: amend S-0002 in the record",
    )
