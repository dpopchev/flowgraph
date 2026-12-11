"""A push reads its token from the file tracker.token-file names, and never shows its value."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.tracker.port import Counterpart, ExternalName, TokenRefusedError
from tests.tracker.pushed import MAPPING, TOKEN, FakeTracker, recorded, run, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]


@dataclass
class RefusingTracker(FakeTracker):
    """A tracker that refuses the token at the first call."""

    def create(self, counterpart: Counterpart) -> ExternalName:
        """Refuse the token, as a 401 of the tracker does."""
        raise TokenRefusedError("POST https://dev.azure.com/org/Proj/_apis returned 401")


def held_files(cwd: Path) -> str:
    """Every file of the record, its text joined."""
    return "".join(path.read_text(encoding="utf-8") for path in (cwd / ".fgraph").rglob("*.*"))


def test_a_push_with_no_token_file_set_exits_2_naming_the_key(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, token=None)
    refused = run(PUSH, tmp_path, tracker)
    assert (refused.status, "tracker.token-file" in refused.err) == (2, True)


def test_a_push_with_a_missing_token_file_names_the_key_and_the_path(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING + f'"token-file" = "{tmp_path / "none.txt"}"\n', None)
    refused = run(PUSH, tmp_path, tracker).err
    assert ("tracker.token-file" in refused, str(tmp_path / "none.txt") in refused) == (True, True)


def test_a_push_with_an_empty_token_file_opens_no_tracker(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING + token_line(tmp_path, ""), None)
    run(PUSH, tmp_path, tracker)
    assert tracker.opened == []


def test_the_token_of_the_file_reaches_the_port(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    assert [access.token for access in tracker.opened] == [TOKEN]


def test_a_refused_token_exits_2_naming_the_key_and_the_path(tmp_path: Path) -> None:
    recorded(tmp_path)
    refused = run(PUSH, tmp_path, RefusingTracker())
    named = ("tracker.token-file" in refused.err, str(tmp_path / "token.txt") in refused.err)
    assert (refused.status, named) == (2, (True, True))


def test_a_refused_token_changes_no_item_file(tmp_path: Path) -> None:
    recorded(tmp_path)
    before = held_files(tmp_path)
    run(PUSH, tmp_path, RefusingTracker())
    assert held_files(tmp_path) == before


def test_the_token_is_shown_nowhere_when_it_is_refused(tmp_path: Path) -> None:
    recorded(tmp_path)
    refused = run(PUSH, tmp_path, RefusingTracker())
    assert TOKEN not in refused.out + refused.err + held_files(tmp_path)


def test_the_token_is_shown_nowhere_when_the_push_is_whole(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    pushed = run(PUSH, tmp_path, tracker)
    assert TOKEN not in pushed.out + pushed.err + held_files(tmp_path) + repr(tracker.opened)
