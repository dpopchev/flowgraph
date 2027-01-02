"""fgraph tracker push refuses a record holding an external name that is no counterpart of the
tracker: exit 2, one line, no tracker opened, nothing created, written or committed."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import Tracker, no_counterpart
from flowgraph.tracker.push import PushRow, check_names
from flowgraph.work_item.external_name import ExternalNameError
from tests.functional.command import Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
WRONG = "Some title with spaces"
WORDS = f'external name "{WRONG}" is no counterpart of azure-devops, which takes AB# and a number'
LINE = f"fgraph: error: S-0002: {WORDS}"
ADD_WRONG = [
    "add",
    "story",
    WRONG,
    "--parent",
    "F-0001",
    "--realizes",
    "1",
    *CRITERION,
    "--external-name",
    WRONG,
]
AZURE = TrackerName.AZURE_DEVOPS


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story, a removed Bug and a Story holding a wrong name."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    run(ADD_WRONG, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def test_a_push_of_a_wrong_name_exits_2(repo: FakeGit) -> None:
    assert run(PUSH, repo, FakeTracker()).status == 2


def test_a_push_of_a_wrong_name_prints_the_one_line_naming_the_item(repo: FakeGit) -> None:
    assert run(PUSH, repo, FakeTracker()).err.splitlines()[-1] == LINE


def test_a_push_of_a_wrong_name_prints_no_traceback(repo: FakeGit) -> None:
    assert "Traceback" not in run(PUSH, repo, FakeTracker()).err


def test_a_push_of_a_wrong_name_prints_nothing_on_standard_output(repo: FakeGit) -> None:
    assert run(PUSH, repo, FakeTracker()).out == ""


def test_a_push_of_a_wrong_name_opens_no_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(PUSH, repo, tracker)
    assert tracker.opened == []


def test_a_push_of_a_wrong_name_creates_no_counterpart(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(PUSH, repo, tracker)
    assert tracker.created == []


def test_a_push_of_a_wrong_name_makes_no_commit(repo: FakeGit) -> None:
    before = repo.subjects("main")
    run(PUSH, repo, FakeTracker())
    assert repo.subjects("main") == before


def test_a_push_of_a_wrong_name_changes_no_file(repo: FakeGit) -> None:
    held = repo.checkout / ".fgraph" / "items" / "S-0002.toml"
    before = held.read_text(encoding="utf-8")
    run(PUSH, repo, FakeTracker())
    assert held.read_text(encoding="utf-8") == before


def test_the_tool_answers_the_same_line_as_an_error(repo: FakeGit) -> None:
    session = Session(
        repo.checkout,
        open_git=repo.open_git,
        open_tracker=FakeTracker().open,
        load_config=read_config,
    )
    result = session.call("tracker_push", directory=str(repo.checkout))["result"]
    assert result["content"][0]["text"] == LINE


def test_the_tool_opens_no_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker()
    session = Session(
        repo.checkout, open_git=repo.open_git, open_tracker=tracker.open, load_config=read_config
    )
    session.call("tracker_push", directory=str(repo.checkout))
    assert tracker.opened == []


def test_a_record_of_counterpart_names_pushes_as_before(tmp_path: Path) -> None:
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    named = [*ADD_WRONG[:-1], "AB#7"]
    run(named, made, FakeTracker())
    assert run(PUSH, made, FakeTracker()).status == 0


@pytest.mark.parametrize("name", ["AB#1", "AB#12", "AB#1000"])
def test_a_counterpart_name_is_no_wrong_name(name: str) -> None:
    assert no_counterpart(name, AZURE) is None


@pytest.mark.parametrize("name", ["AB#0", "AB#012", "ab#1", "AB# 1", "AB#1 ", "AB#", "AB#1x", "12"])
def test_a_name_of_azure_devops_that_is_no_counterpart_is_refused(name: str) -> None:
    assert no_counterpart(name, AZURE) == (
        f'external name "{name}" is no counterpart of azure-devops, which takes AB# and a number'
    )


def test_a_name_with_a_newline_is_written_on_one_line() -> None:
    assert no_counterpart("AB#1\nx", AZURE) == (
        'external name "AB#1\\nx" is no counterpart of azure-devops, which takes AB# and a number'
    )


def test_a_name_is_no_wrong_name_where_no_tracker_is_named() -> None:
    assert no_counterpart(WRONG, None) is None


def _tracker() -> Tracker:
    """A tracker of azure-devops, with no mapping: the check reads only its name."""
    return Tracker(
        name=AZURE,
        types={},
        states={},
        tags={},
        tag_blocked="blocked",
        area=None,
        iteration=None,
    )


def test_check_names_names_the_features_first_then_the_work_items() -> None:
    rows = [
        PushRow("S-0002", "story", "backlog", "A", "F-0001", "Bad one"),
        PushRow("F-0001", "feature", "backlog", "F", None, "also bad"),
    ]
    with pytest.raises(ExternalNameError) as caught:
        check_names(rows, _tracker())
    assert str(caught.value) == (
        'F-0001: external name "also bad" is no counterpart of azure-devops, which takes AB#'
        ' and a number; S-0002: external name "Bad one" is no counterpart of azure-devops,'
        " which takes AB# and a number"
    )


def test_check_names_passes_a_row_holding_a_counterpart_name() -> None:
    rows = [PushRow("S-0002", "story", "backlog", "A", None, "AB#7")]
    assert check_names(rows, _tracker()) is None
