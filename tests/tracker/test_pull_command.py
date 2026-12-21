"""fgraph tracker pull resolves each title and description edited in the tracker by the key.

Under tracker the item takes the text, under record the counterpart is put back, under ask the
drift is listed and nothing is written; a tracker not reached exits 2 with no item file changed.
Run on the fake of git and the fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.development.git_command import NO_IDENTITY
from flowgraph.tracker.port import (
    ExternalName,
    Seen,
    Text,
    TokenRefusedError,
    TrackerError,
)
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
PULL = ["tracker", "pull"]
DRIFT = ["tracker", "drift"]
WHEN = "2026-12-11T10:00:00Z"
STORY_FILE = ".fgraph/items/S-0001.toml"
LATER_FILE = ".fgraph/items/S-0002.toml"
LAST_FILE = ".fgraph/tracker-last.toml"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def seen(name: str, title: str, state: str, description: str = "") -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, description, state, "", "Proj", "Ada", WHEN)


# What the push left in the tracker: the Feature and S-0001 in progress, the Bug removed, the
# Story S-0002 in Backlog.
IN_STEP = (
    seen("AB#1", "A feature", "Doing"),
    seen("AB#2", "A bug", "Removed"),
    seen("AB#3", "A story", "Doing"),
    seen("AB#4", "Later", "To Do"),
)
# The tracker once Ada edited the title and the description of S-0001 and the title of S-0002.
EDITED = (
    IN_STEP[0],
    IN_STEP[1],
    seen("AB#3", "Edited by hand", "Doing", "<div>one</div><div>two</div>"),
    seen("AB#4", "Later, by hand", "To Do"),
)


def mapped(repo: FakeGit, resolution: str | None) -> None:
    """Write the configuration of the record: the mapping, the token, Sofia, the resolution."""
    said = "" if resolution is None else f'"resolution-text" = "{resolution}"\n'
    text = MAPPING + token_line(repo.checkout) + said + '[time]\nzone = "Europe/Sofia"\n'
    (repo.checkout / ".fgraph" / "config.toml").write_text(text, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: map the tracker")


def pushed(tmp_path: Path, resolution: str | None) -> FakeGit:
    """A record with a Feature, a started Story, a removed Bug and a Story in Backlog, pushed."""
    repo = FakeGit(tmp_path / "project")
    repo.ignore("local/")
    for argv in (*SETUP, ["add", "story", "Later", *CRITERION]):
        run(list(argv), repo, FakeTracker())
    mapped(repo, resolution)
    run(PUSH, repo, FakeTracker())
    return repo


def shown(repo: FakeGit, item: str) -> dict[str, Any]:
    """The item as fgraph show prints it in JSON."""
    return json.loads(run(["show", item, "--format", "json"], repo, FakeTracker()).out)


class TestUnderTracker:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return pushed(tmp_path, "tracker")

    @pytest.fixture
    def pulled(self, repo: FakeGit) -> Outcome:
        return run(PULL, repo, FakeTracker(seen=EDITED))

    def test_it_says_one_line_per_item_taken(self, pulled: Outcome) -> None:
        assert (pulled.status, pulled.out) == (
            0,
            "S-0001\tAB#3\ttaken\ttitle, description\nS-0002\tAB#4\ttaken\ttitle\n",
        )

    def test_the_started_item_takes_the_title(self, pulled: Outcome, repo: FakeGit) -> None:
        assert shown(repo, "S-0001")["title"] == "Edited by hand"

    def test_the_started_item_takes_the_description_by_line(
        self, pulled: Outcome, repo: FakeGit
    ) -> None:
        assert shown(repo, "S-0001")["description"] == "one\ntwo"

    def test_the_started_item_keeps_its_id_and_bucket(self, pulled: Outcome, repo: FakeGit) -> None:
        held = shown(repo, "S-0001")
        assert (held["id"], held["bucket"]) == ("S-0001", "in-progress")

    def test_the_started_item_has_a_deviation_naming_the_counterpart_who_and_when(
        self, pulled: Outcome, repo: FakeGit
    ) -> None:
        lines = [line["text"] for line in shown(repo, "S-0001")["knowledge"]]
        assert lines == [
            "The title and the description of S-0001 are taken from AB#3 by fgraph tracker "
            "pull, as Ada changed them in the tracker at 2026-12-11 12:00."
        ]

    def test_the_item_in_backlog_takes_the_title_with_no_deviation(
        self, pulled: Outcome, repo: FakeGit
    ) -> None:
        held = shown(repo, "S-0002")
        assert (held["title"], held["knowledge"]) == ("Later, by hand", [])

    def test_the_items_and_the_last_written_are_one_commit(
        self, pulled: Outcome, repo: FakeGit
    ) -> None:
        changed = repo.files_of(repo.heads["main"]) or []
        assert sorted(changed) == [STORY_FILE, LATER_FILE, LAST_FILE]

    def test_nothing_is_left_uncommitted(self, pulled: Outcome, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == []

    def test_a_drift_after_says_they_are_in_step(self, pulled: Outcome, repo: FakeGit) -> None:
        assert run(DRIFT, repo, FakeTracker(seen=EDITED)).out == (
            "the record and the tracker are in step\n"
        )


class TestUnderRecord:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return pushed(tmp_path, "record")

    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        tracker = FakeTracker(seen=EDITED)
        run(PULL, repo, tracker)
        return tracker

    def test_each_counterpart_is_put_back_to_its_item(self, tracker: FakeTracker) -> None:
        assert tracker.texts == [
            Text(ExternalName("AB#3"), "A story", ""),
            Text(ExternalName("AB#4"), "Later", ""),
        ]

    def test_no_item_file_changes(self, tracker: FakeTracker, repo: FakeGit) -> None:
        assert repo.files_of(repo.heads["main"]) == [LAST_FILE]

    def test_the_last_written_holds_the_text_put_back(
        self, tracker: FakeTracker, repo: FakeGit
    ) -> None:
        held = (repo.checkout / LAST_FILE).read_text(encoding="utf-8")
        kept = '["AB#3"]\nblocked = "no"\ndescription = ""\nstate = "Doing"\ntitle = "A story"\n'
        assert kept in held


class TestUnderAsk:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return pushed(tmp_path, None)

    def test_each_drift_is_listed(self, repo: FakeGit) -> None:
        assert run(PULL, repo, FakeTracker(seen=EDITED)).out == (
            "S-0001  AB#3  title  changed in the tracker by Ada on 2026-12-11 12:00\n"
            "<<<<<<< record\nA story\n=======\nEdited by hand\n>>>>>>> tracker\n"
            "S-0001  AB#3  description  changed in the tracker by Ada on 2026-12-11 12:00\n"
            "<<<<<<< record\n=======\none\ntwo\n>>>>>>> tracker\n"
            "keep the record:   fgraph tracker pull S-0001 --keep\n"
            "take the tracker:  fgraph tracker pull S-0001 --take\n"
            "\n"
            "S-0002  AB#4  title  changed in the tracker by Ada on 2026-12-11 12:00\n"
            "<<<<<<< record\nLater\n=======\nLater, by hand\n>>>>>>> tracker\n"
            "keep the record:   fgraph tracker pull S-0002 --keep\n"
            "take the tracker:  fgraph tracker pull S-0002 --take\n"
            "\n2 items asked: S-0001, S-0002\n"
        )

    def test_nothing_is_written(self, repo: FakeGit) -> None:
        before = repo.heads["main"]
        tracker = FakeTracker(seen=EDITED)
        run(PULL, repo, tracker)
        assert (repo.heads["main"], repo.uncommitted(repo.checkout), tracker.texts) == (
            before,
            [],
            [],
        )

    def test_a_push_after_writes_no_text(self, repo: FakeGit) -> None:
        run(PULL, repo, FakeTracker(seen=EDITED))
        tracker = FakeTracker(seen=EDITED)
        run(PUSH, repo, tracker)
        assert "write_text" not in tracker.calls

    def test_the_drift_is_still_listed_after_a_push(self, repo: FakeGit) -> None:
        run(PULL, repo, FakeTracker(seen=EDITED))
        run(PUSH, repo, FakeTracker(seen=EDITED))
        listed = run(DRIFT, repo, FakeTracker(seen=EDITED)).out
        assert "S-0001\tAB#3\ttitle\tA story\tEdited by hand\tAda\t2026-12-11 12:00\n" in listed


@pytest.mark.parametrize(
    "refused",
    [TrackerError("the tracker is down"), TokenRefusedError("401")],
    ids=["tracker", "token"],
)
def test_a_tracker_not_reached_exits_2_with_no_item_file_changed(
    tmp_path: Path, refused: TrackerError
) -> None:
    repo = pushed(tmp_path, "tracker")
    before = repo.heads["main"]
    outcome = run(PULL, repo, FakeTracker(seen=EDITED, refuses={"read": refused}))
    assert (outcome.status, repo.heads["main"], repo.uncommitted(repo.checkout)) == (
        2,
        before,
        [],
    )


def test_an_unset_key_exits_2_naming_it(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "tracker")
    config = repo.checkout / ".fgraph" / "config.toml"
    text = config.read_text(encoding="utf-8").replace('area = "Proj"\n', "")
    config.write_text(text, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: unset the area")
    outcome = run(PULL, repo, FakeTracker(seen=EDITED))
    assert (outcome.status, "tracker.area" in outcome.err) == (2, True)


def test_off_main_exits_2(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "tracker")
    repo.heads["other"] = repo.heads["main"]
    repo.switch(repo.checkout, "other")
    assert run(PULL, repo, FakeTracker(seen=EDITED)).status == 2


class _FailsSecond(FakeTracker):
    """A tracker that puts back the first text and fails on the second."""

    def write_text(self, text: Text) -> None:
        if self.texts:
            raise TrackerError("the tracker is down")
        super().write_text(text)


def test_a_put_back_that_fails_midway_keeps_the_last_written_of_the_first(
    tmp_path: Path,
) -> None:
    repo = pushed(tmp_path, "record")
    outcome = run(PULL, repo, _FailsSecond(seen=EDITED))
    held = (repo.checkout / LAST_FILE).read_text(encoding="utf-8")
    kept = (
        '["AB#3"]\nblocked = "no"\ndescription = ""' in held,
        '["AB#4"]\nblocked = "no"\ndescription' in held,
    )
    assert (outcome.status, *kept) == (2, True, False)


def test_a_pull_refused_at_its_commit_leaves_the_last_written_as_it_was(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "tracker")
    before = (repo.checkout / LAST_FILE).read_bytes()
    repo.refusing_commits = NO_IDENTITY
    outcome = run(PULL, repo, FakeTracker(seen=EDITED))
    assert (outcome.status, (repo.checkout / LAST_FILE).read_bytes() == before) == (2, True)
