"""Every command, action and group of the command line holds a description in its help (S-0384).

The parser is walked, so a command added with no description fails here by its path.
"""

import pytest

from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.functional


def test_every_command_action_and_group_but_the_root_holds_a_description() -> None:
    commands = build_command_line().commands
    missing = sorted(
        " ".join(path) for path, parser in commands.items() if path and not parser.description
    )
    assert not missing, f"{len(missing)} paths hold no description: {', '.join(missing)}"
