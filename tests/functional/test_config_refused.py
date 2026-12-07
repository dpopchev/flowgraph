"""A `config.toml` fgraph refuses: every command exits 2 naming the file and the key.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, fgraph

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "a story title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
STORY_FILE = Path(".fgraph") / "items" / "S-0001.toml"

CONFIGURED: Effects = {"load_config": read_config}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A directory whose record holds a config.toml with a key the configuration has not."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(
        "[development]\nenable = true\n", encoding="utf-8"
    )
    return tmp_path


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["status"],
        ["show", "S-0001"],
        ADD_STORY,
        ["watch", "--count", "1"],
        ["config", "show"],
        ["config", "set", "development.enabled", "true"],
    ],
    ids=["no-command", "status", "show", "add", "watch", "config-show", "config-set"],
)
def test_a_command_on_a_config_refused_exits_with_two_naming_the_key(
    argv: list[str], project: Path
) -> None:
    outcome = fgraph(argv, project, record=False, **CONFIGURED)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        f"fgraph: error: {project / '.fgraph' / 'config.toml'}:"
        " development.enable is no key of the configuration",
    )


def test_a_write_on_a_config_refused_writes_nothing(project: Path) -> None:
    fgraph(ADD_STORY, project, record=False, **CONFIGURED)
    assert not (project / STORY_FILE).exists()
