"""The gate of the last commit asks nothing of the record when it has no gate to run (S-0303)."""

from pathlib import Path
from typing import cast

import pytest

from flowgraph.development.commit import OpenGit
from flowgraph.development.commit_gate import check_commit_gate
from flowgraph.record import make_config
from flowgraph.store.store import Store

ON_UNGATED = "[development]\nenabled = true\n"
OFF_GATED = '[development]\nenabled = false\ngate = "make check"\n'


def asked(text: str, tmp_path: Path) -> list[Path]:
    """The directories the gate was asked in for a Task, the store and the git never read."""
    calls: list[Path] = []

    def gate(command: str, directory: Path) -> int:
        calls.append(directory)
        return 1

    check_commit_gate(
        "T-0001",
        cast(Store, None),
        tmp_path,
        cast(OpenGit, None),
        make_config(text),
        tmp_path,
        gate,
    )
    return calls


@pytest.mark.parametrize("text", [ON_UNGATED, OFF_GATED])
def test_no_gate_is_run_without_a_gate_or_with_the_development_off(
    text: str, tmp_path: Path
) -> None:
    assert asked(text, tmp_path) == []
