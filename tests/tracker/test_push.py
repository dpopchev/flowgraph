"""fgraph tracker push: one counterpart per Feature and work item, created through the port."""

import argparse
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.parser.locked import takes_lock
from flowgraph.tracker.port import Counterpart, ExternalName
from tests.functional.command import fgraph
from tests.tracker.pushed import AT, MAPPING, recorded, run

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]


def test_the_push_creates_one_counterpart_per_item_the_feature_first_each_as_mapped(
    tmp_path: Path,
) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    assert tracker.created == [
        Counterpart("A feature", "Epic", "Doing", None, "Proj", "Proj\\Sprint 1", None),
        Counterpart("A bug", "Bug", "Removed", None, "Proj", "Proj\\Sprint 1", None),
        Counterpart(
            "A story", "Issue", "Doing", "story", "Proj", "Proj\\Sprint 1", ExternalName("AB#1")
        ),
    ]


def test_the_push_prints_each_id_a_tab_and_the_external_name_of_its_counterpart(
    tmp_path: Path,
) -> None:
    tracker = recorded(tmp_path)
    assert run(PUSH, tmp_path, tracker).out == "F-0001\tAB#1\nB-0001\tAB#2\nS-0001\tAB#3\n"


def test_a_kind_with_no_type_refuses_the_push_naming_its_key(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING.replace('"type-bug" = "Bug"\n', ""))
    assert "tracker.type-bug" in run(PUSH, tmp_path, tracker).err


def test_a_kind_with_no_type_sends_nothing_to_the_tracker(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING.replace('"type-bug" = "Bug"\n', ""))
    run(PUSH, tmp_path, tracker)
    assert tracker.created == []


def test_a_bucket_with_no_state_refuses_the_push_with_exit_2(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING.replace('"state-removed" = "Removed"\n', ""))
    assert run(PUSH, tmp_path, tracker).status == 2


def test_a_run_given_no_tracker_refuses_the_push_saying_so(tmp_path: Path) -> None:
    recorded(tmp_path)
    assert "given no tracker" in fgraph(PUSH, tmp_path, AT, load_config=read_config).err


def test_tracker_push_takes_the_lock_of_the_record() -> None:
    assert takes_lock(argparse.Namespace(command="tracker", action="push")) is True


def test_tracker_plan_takes_no_lock() -> None:
    assert takes_lock(argparse.Namespace(command="tracker", action="plan")) is False
