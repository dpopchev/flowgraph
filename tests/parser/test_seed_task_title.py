"""fgraph seed --landed: the Task it adds is titled with no arrow and no target state (B-0189)."""

import json

import pytest

from tests.parser.seed_run import ran, seeded_in

pytestmark = pytest.mark.edge


def first_task_title(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The title of T-0001 in the record that seed --landed 1 builds; the exit status is checked."""
    target, seeded = seeded_in(tmp_path_factory, "--landed", "1")
    assert seeded.status == 0, seeded.err
    record = str(target / ".fgraph")
    shown = ran(["-d", record, "show", "T-0001", "--format", "json"], target.parent)
    return json.loads(shown.out)["title"]


@pytest.mark.xfail(strict=True, raises=AssertionError)
def test_task_title_holds_no_arrow(tmp_path_factory: pytest.TempPathFactory) -> None:
    """The steps of B-0189: the seeded Task is titled without " -> "."""
    assert " -> " not in first_task_title(tmp_path_factory)
