"""The merge of a pull request with a tracker set is the approval: the landing is not held."""

import pytest

from flowgraph.development.approval import ApprovalError, check_approved
from flowgraph.record import make_config

pytestmark = pytest.mark.command

ON = '[development]\nenabled = true\napprover = "developer"\n'
TRACKER = '[tracker]\nname = "azure-devops"\n'
PULL = make_config(f'{ON}merge = "pull-request"\n{TRACKER}')
PULL_UNTRACKED = make_config(f'{ON}merge = "pull-request"\n')
MERGED_TRACKED = make_config(f"{ON}{TRACKER}")


def test_a_pull_request_with_a_tracker_set_passes_under_developer() -> None:
    assert check_approved("S-0001", False, PULL) is None


def test_a_pull_request_with_no_tracker_is_held_under_developer() -> None:
    with pytest.raises(ApprovalError):
        check_approved("S-0001", False, PULL_UNTRACKED)


def test_a_merge_commit_with_a_tracker_set_is_held_under_developer() -> None:
    with pytest.raises(ApprovalError):
        check_approved("S-0001", False, MERGED_TRACKED)
