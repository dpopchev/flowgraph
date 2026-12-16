"""The line of a bump: what bump_said says for each outcome of a bump."""

import pytest

from flowgraph.development.bump import Committed, Skipped, Unchanged, bump_said

pytestmark = pytest.mark.command


def test_a_skipped_bump_says_nothing() -> None:
    assert bump_said(Skipped()) == ""


def test_an_unchanged_bump_says_it_changed_no_file() -> None:
    assert bump_said(Unchanged()) == "delivery.bump changed no file\n"


def test_a_committed_bump_says_the_version_and_the_short_sha() -> None:
    assert bump_said(Committed("0.2.0", "9f8e", "9f8e0a")) == "bumped to 0.2.0 at 9f8e\n"
