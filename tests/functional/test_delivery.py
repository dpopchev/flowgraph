"""The criterion of S-0406: `fgraph delivery` prints what each command of the record runs.

Run end to end through `run` on the files of a record in tmp_path, its config.toml read from the
disk; no git and no process is started, since the command reads the configuration alone.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.locked import takes_lock
from tests.functional.command import Outcome, fgraph, files_of

pytestmark = pytest.mark.functional

GATE_OFF = "gate: off -- fgraph config set development.gate COMMAND"
MERGE = "merge: merge-commit"
PUSH_OFF = "push: off -- fgraph config set delivery.push true"
TAG_OFF = "tag: off -- fgraph config set delivery.tag close"
BUMP_OFF = 'bump: off -- fgraph config set delivery.bump "COMMAND {version}"'
INSTALL_OFF = "install: off -- fgraph config set delivery.install COMMAND"
TAG = "tag: the next v*"

NO_DEVELOPMENT = "no landing exists and no gate runs until development.enabled is true"
NO_TRUNK_LANDING = "no landing exists under development.mode = trunk"

ON = "[development]\nenabled = true\n"
SET = (
    '[development]\nenabled = true\ngate = "make check"\n'
    '[delivery]\npush = true\ninstall = "make install"\n'
)

RELEASE_OFF = f"release: {BUMP_OFF}; {TAG}; {PUSH_OFF}; {INSTALL_OFF}"


def delivery(tmp_path: Path, config: str) -> Outcome:
    """Run fgraph delivery on a record whose config.toml holds that text."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    return fgraph(["delivery"], tmp_path, load_config=read_config)


def line_of(outcome: Outcome, move: str) -> str:
    """The line of the output that opens with the move."""
    return next(line for line in outcome.out.splitlines() if line.startswith(f"{move}: "))


class TestARecordWithTheDevelopmentOff:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return delivery(tmp_path, "")

    def test_exits_0(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    def test_says_no_landing_exists_and_keeps_the_release(self, outcome: Outcome) -> None:
        assert outcome.out.splitlines() == [NO_DEVELOPMENT, RELEASE_OFF]


class TestTheDevelopmentOnAndNothingElseSet:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return delivery(tmp_path, ON)

    def test_prints_one_line_per_move_each_step_off_with_its_command(
        self, outcome: Outcome
    ) -> None:
        assert outcome.out.splitlines() == [
            f"commit of a last Task: {GATE_OFF}",
            f"landing: {GATE_OFF}; {MERGE}; {PUSH_OFF}; {TAG_OFF}; {INSTALL_OFF}",
            RELEASE_OFF,
        ]


class TestTheGateTheInstallAndThePushSet:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return delivery(tmp_path, SET)

    def test_reads_the_commands_and_the_push_on(self, outcome: Outcome) -> None:
        assert outcome.out.splitlines() == [
            "commit of a last Task: gate: make check",
            f"landing: gate: make check; {MERGE}; push: on; {TAG_OFF}; install: make install",
            f"release: {BUMP_OFF}; {TAG}; push: on; install: make install",
        ]


def test_the_install_at_a_release_alone_is_no_step_of_a_landing(tmp_path: Path) -> None:
    outcome = delivery(tmp_path, SET + 'install_at = "release"\n')
    assert "install" not in line_of(outcome, "landing")


def test_a_tag_and_a_bump_that_are_set_read_their_value(tmp_path: Path) -> None:
    config = ON + '[delivery]\ntag = "feature-close"\nbump = "make bump V={version}"\n'
    outcome = delivery(tmp_path, config)
    assert (
        "tag: feature-close" in line_of(outcome, "landing"),
        "bump: make bump V={version}" in line_of(outcome, "release"),
    ) == (True, True)


def test_a_main_that_takes_pull_requests_alone_is_pushed_by_one(tmp_path: Path) -> None:
    outcome = delivery(tmp_path, ON + '[delivery]\npush = true\nmain = "pull-request"\n')
    assert "push: on, by a pull request" in line_of(outcome, "landing")


def test_the_trunk_has_no_landing_and_keeps_the_other_moves(tmp_path: Path) -> None:
    outcome = delivery(tmp_path, ON + 'mode = "trunk"\n')
    assert outcome.out.splitlines() == [
        NO_TRUNK_LANDING,
        f"commit of a last Task: {GATE_OFF}",
        RELEASE_OFF,
    ]


def test_writes_nothing(tmp_path: Path) -> None:
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(SET, encoding="utf-8")
    before = files_of(tmp_path)
    fgraph(["delivery"], tmp_path, load_config=read_config)
    assert files_of(tmp_path) == before


def test_takes_no_lock() -> None:
    assert not takes_lock(build_command_line().parser.parse_args(["delivery"]))


def test_the_command_list_says_each_command(tmp_path: Path) -> None:
    listed = fgraph(["--help"], tmp_path, record=False).out
    assert "delivery" in listed
    assert "print what each command of the record runs" in listed
    assert "move" not in delivery(tmp_path, "").out
    assert "move" not in fgraph(["delivery", "--help"], tmp_path, record=False).out
