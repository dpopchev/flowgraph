"""The criteria of S-0358 and S-0403: at most 3 work items are started at once by default.

Only limits.started written says otherwise, development.parallel set or not. Each record reads
its own config.toml, written or left out as each class says. Four Stories each with a Task, three
of them started and the fourth in Backlog. Run end to end through `run` on the files of a record
in a temporary directory, no git.
"""

from pathlib import Path

import pytest

from flowgraph.record import read_config
from tests.functional.command import Outcome, fgraph, files_of

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
REFUSAL = (
    "fgraph: error: S-0004 cannot start: limits.started = 3,"
    " started already: S-0001, S-0002, S-0003"
)
FRAME = ["watch", "--count", "1"]
STARTED = ["S-0001", "S-0002", "S-0003"]


def run(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd, reading the config.toml of the record, the terminal of no size."""
    return fgraph(
        argv,
        cwd,
        load_config=read_config,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )


def arrange(argv: list[str], cwd: Path) -> None:
    """Run the command of an arrangement; raises with it and its stderr on failure."""
    done = run(argv, cwd)
    if done.status != 0:
        raise RuntimeError(f"fgraph {' '.join(argv)} exited {done.status}: {done.err}")


def stories(path: Path, config: str | None, count: int = 4) -> Path:
    """The record under the config, left out when None: that many Stories each with a Task.

    The first three are started.
    """
    (path / ".fgraph").mkdir()
    if config is not None:
        (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    for number in range(1, count + 1):
        arrange(["add", "story", f"title {number}", *CRITERION], path)
        parent = f"S-{number:04d}"
        arrange(["add", "task", "a task title", "--parent", parent, "--output", "an output"], path)
    for number in range(1, 4):
        arrange(["start", f"S-{number:04d}"], path)
    return path


class TestNeitherLimitsStartedNorDevelopmentParallelIsSet:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, None)

    def test_the_fourth_start_exits_with_two_naming_the_limit_and_the_started(
        self, path: Path
    ) -> None:
        refused = run(["start", "S-0004"], path)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])

    def test_nothing_is_written_by_the_start_refused(self, path: Path) -> None:
        before = files_of(path)
        run(["start", "S-0004"], path)
        assert files_of(path) == before

    def test_status_heads_in_progress_with_three_of_three(self, path: Path) -> None:
        assert "In Progress (3/3)\n" in run(["status"], path).out

    def test_a_frame_of_watch_heads_in_progress_with_three_of_three(self, path: Path) -> None:
        assert "In Progress (3/3)\n" in run(FRAME, path).out

    def test_start_with_no_id_is_refused_alike(self, path: Path) -> None:
        refused = run(["start"], path)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


class TestLimitsStartedSetToAll:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, '[limits]\nstarted = "all"\n')

    def test_the_fourth_is_started(self, path: Path) -> None:
        assert run(["start", "S-0004"], path).out == "started S-0004\n"

    def test_in_progress_is_headed_with_its_count_alone(self, path: Path) -> None:
        run(["start", "S-0004"], path)
        assert "In Progress (4)\n" in run(["status"], path).out


class TestLimitsStartedSetToFive:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, "[limits]\nstarted = 5\n")

    def test_the_fourth_is_started(self, path: Path) -> None:
        assert run(["start", "S-0004"], path).out == "started S-0004\n"

    def test_in_progress_is_headed_with_four_of_five(self, path: Path) -> None:
        run(["start", "S-0004"], path)
        assert "In Progress (4/5)\n" in run(["status"], path).out


def listed_of_three(out: str) -> list[str]:
    """The three started ids found under the heading In Progress (3/3), up to the blank line."""
    section = out.partition("In Progress (3/3)\n")[2].partition("\n\n")[0]
    return [started for started in STARTED if started in section]


class TestDevelopmentParallelSetToFiveAndLimitsStartedLeftOut:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, "[development]\nparallel = 5\n")

    def test_the_fourth_start_under_parallel_exits_with_two_naming_the_limit(
        self, path: Path
    ) -> None:
        refused = run(["start", "S-0004"], path)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])

    def test_nothing_is_written_under_parallel_by_the_start_refused(self, path: Path) -> None:
        before = files_of(path)
        run(["start", "S-0004"], path)
        assert files_of(path) == before

    def test_status_under_parallel_lists_the_three_under_three_of_three(self, path: Path) -> None:
        assert listed_of_three(run(["status"], path).out) == STARTED

    def test_a_frame_of_watch_under_parallel_lists_the_three_under_three_of_three(
        self, path: Path
    ) -> None:
        assert listed_of_three(run(FRAME, path).out) == STARTED


class TestLimitsStartedSetToAllWithDevelopmentParallel:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, '[development]\nparallel = 5\n[limits]\nstarted = "all"\n')

    def test_the_fourth_is_started_under_parallel_with_the_limit_lifted(self, path: Path) -> None:
        assert run(["start", "S-0004"], path).out == "started S-0004\n"

    def test_the_heading_under_parallel_with_the_limit_lifted_is_the_count(
        self, path: Path
    ) -> None:
        run(["start", "S-0004"], path)
        assert "In Progress (4)\n" in run(["status"], path).out


class TestLimitsStartedSetToFiveWithDevelopmentParallel:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        return stories(tmp_path, "[development]\nparallel = 5\n[limits]\nstarted = 5\n")

    def test_the_fourth_is_started_under_parallel_with_five_written(self, path: Path) -> None:
        assert run(["start", "S-0004"], path).out == "started S-0004\n"

    def test_the_heading_under_parallel_with_five_written_is_four_of_five(self, path: Path) -> None:
        run(["start", "S-0004"], path)
        assert "In Progress (4/5)\n" in run(["status"], path).out


class TestLimitsStartedSetToThree:
    def test_a_written_three_refuses_the_fourth_start_as_the_default_does(
        self, tmp_path: Path
    ) -> None:
        path = stories(tmp_path, "[limits]\nstarted = 3\n")
        refused = run(["start", "S-0004"], path)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


class TestTheLimitAtOtherStarts:
    def test_the_start_of_a_feature_is_refused(self, tmp_path: Path) -> None:
        path = stories(tmp_path, None, count=3)
        arrange(["add", "feature", "a feature title", "--criterion", "a criterion"], path)
        arrange(["add", "story", "title 4", *CRITERION, "--parent", "F-0001"], path)
        arrange(
            ["add", "task", "a task title", "--parent", "S-0004", "--output", "an output"], path
        )
        refused = run(["start", "F-0001"], path)
        said = "F-0001 cannot start: limits.started = 3, started already: S-0001, S-0002, S-0003"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {said}"])

    def test_the_start_of_a_risk_is_refused(self, tmp_path: Path) -> None:
        path = stories(tmp_path, None, count=3)
        risk = ["add", "risk", "The cache goes stale", "--trigger", "a stale read"]
        arrange([*risk, "--impact", "wrong"], path)
        arrange(["add", "task", "a task title", "--parent", "R-0001", "--output", "a file"], path)
        refused = run(["start", "R-0001"], path)
        said = "R-0001 cannot start: limits.started = 3, started already: S-0001, S-0002, S-0003"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {said}"])


class TestAnUnblockAndTheStartACompletionMakes:
    @pytest.fixture
    def path(self, tmp_path: Path) -> Path:
        """S-0001 of F-0001 started with S-0003 and S-0004 and S-0002 of F-0001 in Backlog.

        S-0003 is blocked while S-0005 is started, then unblocked past the limit.
        """
        (tmp_path / ".fgraph").mkdir()
        feature = ["add", "feature", "a feature title", "--criterion", "a criterion"]
        arrange(feature, tmp_path)
        for number in range(1, 6):
            parent = ["--parent", "F-0001"] if number <= 2 else []
            arrange(["add", "story", f"title {number}", *CRITERION, *parent], tmp_path)
            task = ["add", "task", "a task title", "--parent", f"S-{number:04d}"]
            arrange([*task, "--output", "an output"], tmp_path)
        for argv in (["start", "F-0001"], ["start", "S-0003"], ["start", "S-0004"]):
            arrange(argv, tmp_path)
        block = ["block", "S-0003", "--reason", "a reason", "--waiting-on", "developer"]
        for argv in (block, ["start", "S-0005"], ["unblock", "S-0003"]):
            arrange(argv, tmp_path)
        return tmp_path

    def test_the_unblock_over_the_limit_is_not_refused(self, path: Path) -> None:
        assert "In Progress (4/3)\n" in run(["status"], path).out

    def test_the_completion_names_the_story_it_cannot_start_and_why(self, path: Path) -> None:
        arrange(["start", "T-0001"], path)
        arrange(["complete", "T-0001", "--commit", "abc1234"], path)
        completed = run(["complete", "S-0001", "--commit", "def5678"], path)
        why = "S-0002 cannot start: limits.started = 3, started already: S-0003, S-0004, S-0005"
        assert (completed.status, completed.out) == (
            0,
            f"completed S-0001 at def5678\nnot started: {why}\n",
        )
