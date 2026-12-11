"""The criterion of S-0277: a time that `fgraph` prints in text is in the zone time.zone names.

Run end to end on a record in a temporary directory, through the file adapters of the package,
the clock at 2026-01-01 23:30 UTC, which is 2026-01-02 01:30 EET in Europe/Sofia.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import NOW, Outcome, fgraph

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0277: a time fgraph prints says UTC alone")

LATE = datetime(2026, 1, 1, 23, 30, tzinfo=UTC)
SUMMER = datetime(2026, 7, 1, 23, 30, tzinfo=UTC)
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
NOTE = ["note", "S-0001", "--finding", "the file holds it"]
ADD_TERM = ["add", "term", "gate", "--means", "a check before a landing"]
SET_ZONE = ["config", "set", "time.zone", "Europe/Sofia"]


def run(argv: list[str], cwd: Path, at: datetime = LATE) -> Outcome:
    """Run the command in cwd at a time, the configuration of the record read."""
    return fgraph(argv, cwd, at, load_config=read_config, wait=lambda _: None, width=lambda: None)


def zoned(cwd: Path, at: datetime = LATE) -> Path:
    """A record with a Story and a finding noted at the time, whose zone is Europe/Sofia."""
    run(SET_ZONE, cwd, at)
    run(ADD_STORY, cwd, at)
    run(NOTE, cwd, at)
    return cwd


@XFAIL
def test_a_name_that_is_no_zone_is_refused(tmp_path: Path) -> None:
    refused = run(["config", "set", "time.zone", "NOT-A-ZONE"], tmp_path)
    assert (refused.status, "IANA time zone name" in refused.err) == (2, True)


@XFAIL
def test_show_lists_the_day_in_the_zone(tmp_path: Path) -> None:
    assert run(["show", "S-0001"], zoned(tmp_path)).out.endswith(
        "Tasks (0)\nKnowledge (1)\n  finding  2026-01-02 EET  S-0001#1  the file holds it\n"
    )


@XFAIL
def test_show_says_the_summer_abbreviation(tmp_path: Path) -> None:
    assert run(["show", "S-0001"], zoned(tmp_path, SUMMER), SUMMER).out.endswith(
        "  finding  2026-07-02 EEST  S-0001#1  the file holds it\n"
    )


@XFAIL
def test_a_term_shows_the_day_added_in_the_zone(tmp_path: Path) -> None:
    run(SET_ZONE, tmp_path)
    run(ADD_TERM, tmp_path)
    assert run(["show", "gate"], tmp_path).out.endswith("  added  2026-01-02 EET\n")


@XFAIL
def test_knowledge_lists_the_day_in_the_zone(tmp_path: Path) -> None:
    assert run(["knowledge"], zoned(tmp_path)).out.startswith(
        "2026-01-02 EET  finding  S-0001#1  the file holds it"
    )


@XFAIL
def test_about_lists_the_day_in_the_zone(tmp_path: Path) -> None:
    assert "2026-01-02 EET" in run(["about", "S-0001"], zoned(tmp_path)).out


@XFAIL
def test_brief_lists_the_day_in_the_zone(tmp_path: Path) -> None:
    assert "2026-01-02 EET" in run(["brief", "S-0001"], zoned(tmp_path)).out


@XFAIL
def test_watch_heads_the_frame_with_the_offset(tmp_path: Path) -> None:
    run(SET_ZONE, tmp_path)
    assert run(["watch", "--count", "1"], tmp_path).out.startswith(
        "0/0 W  2026-01-02 01:30:00+02:00\n"
    )


def test_the_json_keeps_the_utc_time_with_the_zone_set(tmp_path: Path) -> None:
    assert (
        '"noted": "2026-01-01T23:30:00+00:00"'
        in run(["show", "S-0001", "--format", "json"], zoned(tmp_path)).out
    )


def test_unset_brings_back_the_utc_day(tmp_path: Path) -> None:
    zoned(tmp_path)
    run(["config", "unset", "time.zone"], tmp_path)
    assert run(["show", "S-0001"], tmp_path).out.endswith(
        "  finding  2026-01-01 UTC  S-0001#1  the file holds it\n"
    )


def test_the_watch_head_is_utc_with_the_zone_unset(tmp_path: Path) -> None:
    run(ADD_STORY, tmp_path, NOW)
    assert "+00:00\n" in run(["watch", "--count", "1"], tmp_path).out.splitlines(True)[0]
