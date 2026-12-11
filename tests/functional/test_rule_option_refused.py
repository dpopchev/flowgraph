"""The option --rule is refused as renamed --invariant, and listed nowhere in the help.

`fgraph add story`, `fgraph add upkeep` and `fgraph amend` given --rule exit 2 with the line
`error: --rule is renamed --invariant` under their usage; their help and usage name --invariant
and never --rule. The refusal is read through capsys, since argparse writes to the real stderr.
"""

from pathlib import Path

import pytest

from flowgraph.parser.arguments import build_command_line
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

GIVEN = ["--given", "a state", "--when", "an action"]
REFUSED = [
    pytest.param(["add", "story", "a title", *GIVEN], "fgraph add story", id="add-story"),
    pytest.param(["add", "upkeep", "a title", *GIVEN], "fgraph add upkeep", id="add-upkeep"),
    pytest.param(["amend", "S-0001"], "fgraph amend", id="amend"),
]
HELPED = [
    pytest.param(["add", "story", "--help"], id="add-story"),
    pytest.param(["add", "upkeep", "--help"], id="add-upkeep"),
    pytest.param(["amend", "--help"], id="amend"),
]


@pytest.mark.parametrize(("argv", "prog"), REFUSED)
def test_the_option_rule_exits_2_naming_invariant(
    argv: list[str], prog: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as stopped:
        build_command_line().parser.parse_args([*argv, "--rule", "one rule"])
    error = capsys.readouterr().err.splitlines()[-1]
    assert (stopped.value.code, error) == (2, f"{prog}: error: --rule is renamed --invariant")


@pytest.mark.parametrize("argv", HELPED)
def test_the_help_lists_invariant_and_never_rule(argv: list[str]) -> None:
    shown = fgraph(argv, Path("/work"), record=False, is_dir=lambda _: False).out
    assert ("--invariant" in shown, "--rule" in shown) == (True, False)
