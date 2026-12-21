"""fgraph tracker pull ID --keep and --take are the words --resolution record and --resolution
tracker stand for: the same lines, the same writes; two of the three together are refused.

Run on the fake of git and the fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

from pathlib import Path

import pytest

from flowgraph.parser import build_command_line, help_asked
from flowgraph.tracker.port import ExternalName, Step, Text
from tests.tracker import moved
from tests.tracker.pushed import FakeTracker
from tests.tracker.test_pull_answer import (
    ASKED_S1,
    ASKED_S2,
    EDITED,
    PULL,
    pushed,
    run,
    title,
)

pytestmark = pytest.mark.command


def test_keep_puts_the_counterpart_back_and_lists_the_other_as_asked(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    tracker = FakeTracker(seen=EDITED)
    pulled = run([*PULL, "S-0002", "--keep"], repo, tracker)
    assert (pulled.out, tracker.texts) == (
        "S-0002\tAB#4\tput back\ttitle\n" + ASKED_S1,
        [Text(ExternalName("AB#4"), "Later", "")],
    )


def test_keep_writes_what_resolution_record_writes(tmp_path: Path) -> None:
    kept = FakeTracker(seen=EDITED)
    run([*PULL, "S-0002", "--keep"], pushed(tmp_path / "a", None), kept)
    said = FakeTracker(seen=EDITED)
    run([*PULL, "S-0002", "--resolution", "record"], pushed(tmp_path / "b", None), said)
    assert kept.texts == said.texts


def test_take_takes_the_title_and_lists_the_other_as_asked(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    pulled = run([*PULL, "S-0002", "--take"], repo, FakeTracker(seen=EDITED))
    assert (pulled.out, title(repo, "S-0002")) == (
        "S-0002\tAB#4\ttaken\ttitle\n" + ASKED_S1,
        "Later, by hand",
    )


def test_take_with_no_id_takes_every_item(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    run([*PULL, "--take"], repo, FakeTracker(seen=EDITED))
    assert (title(repo, "S-0001"), title(repo, "S-0002")) == ("Edited by hand", "Later, by hand")


def test_take_with_no_id_lists_what_resolution_tracker_lists(tmp_path: Path) -> None:
    taken = run([*PULL, "--take"], pushed(tmp_path / "a", None), FakeTracker(seen=EDITED)).out
    said = run(
        [*PULL, "--resolution", "tracker"], pushed(tmp_path / "b", None), FakeTracker(seen=EDITED)
    ).out
    assert taken == said


@pytest.mark.parametrize(
    "words",
    [["--keep", "--take"], ["--keep", "--resolution", "tracker"]],
    ids=["keep-take", "keep-resolution"],
)
def test_two_of_the_three_together_exit_2(tmp_path: Path, words: list[str]) -> None:
    repo = pushed(tmp_path, None)
    before = repo.heads["main"]
    pulled = run([*PULL, "S-0002", *words], repo, FakeTracker(seen=EDITED))
    assert (pulled.status, repo.heads["main"]) == (2, before)


@pytest.mark.parametrize(
    "words",
    [["--keep", "--take"], ["--keep", "--resolution", "tracker"]],
    ids=["keep-take", "keep-resolution"],
)
def test_two_of_the_three_together_send_no_call_to_the_tracker(
    tmp_path: Path, words: list[str]
) -> None:
    repo = pushed(tmp_path, None)
    tracker = FakeTracker(seen=EDITED)
    run([*PULL, "S-0002", *words], repo, tracker)
    assert (tracker.opened, tracker.calls, tracker.texts, tracker.stepped) == ([], [], [], [])


def test_keep_steps_a_removed_counterpart_back(tmp_path: Path) -> None:
    repo = moved.pushed(tmp_path)
    tracker = FakeTracker(seen=moved.now(later="Removed"))
    moved.pull(repo, tracker, "--keep")
    assert tracker.stepped == [Step(ExternalName("AB#3"), "To Do", "story", "blocked", False)]


def test_take_removes_the_item_of_a_removed_counterpart(tmp_path: Path) -> None:
    repo = moved.pushed(tmp_path)
    moved.pull(repo, FakeTracker(seen=moved.now(started_state="Removed")), "--take")
    assert "bucket       removed" in moved.shown(repo, "S-0001")


def test_the_help_of_the_pull_names_both_words() -> None:
    text = " ".join((help_asked(["tracker", "pull", "--help"], build_command_line()) or "").split())
    assert ("--keep" in text, "--take" in text) == (True, True)


def test_the_help_of_each_word_names_the_spelling_it_stands_for() -> None:
    text = " ".join((help_asked(["tracker", "pull", "--help"], build_command_line()) or "").split())
    assert ("as --resolution record" in text, "as --resolution tracker" in text) == (True, True)
