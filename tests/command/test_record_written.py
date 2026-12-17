"""The commits a carry counts: a commit that changes no file is carried and not counted."""

import pytest

from flowgraph.command.record_pull_request import written
from flowgraph.development.steps import CommitAhead

pytestmark = pytest.mark.view

RECORD = ".fgraph/items/S-0001.toml"


def test_a_commit_that_changes_no_file_is_not_counted() -> None:
    commits = [CommitAhead("b", "merge", ()), CommitAhead("a", "write", (RECORD,))]
    assert written(commits) == 1


def test_a_commit_that_changes_a_file_is_counted() -> None:
    assert written([CommitAhead("b", "merge", ("src/app.py",))]) == 1


def test_a_commit_whose_subject_reads_as_a_merge_is_counted_when_it_changes_a_file() -> None:
    assert written([CommitAhead("a", "Merge branch 'main'", (RECORD,))]) == 1


def test_nothing_but_commits_that_change_no_file_counts_none() -> None:
    assert written([CommitAhead("a", "merge", ()), CommitAhead("b", "merge", ())]) == 0
