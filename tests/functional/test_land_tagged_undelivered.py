"""The criterion of a landing that makes its tag: it warns that the install and the push did not happen.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, with the
real gate and the real runner of the install; no git process is started (F-0047#1).
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.land_setup import DEVELOPMENT, LAND, ready, run

pytestmark = pytest.mark.functional

GATED = '[development]\nenabled = true\ngate = "true"\n'
GATE_OFF = (
    "fgraph: warning: nothing was checked:"
    " gate: off -- fgraph config set development.gate COMMAND\n"
)
NOT_INSTALLED = (
    "fgraph: warning: nothing was installed:"
    " install: off -- fgraph config set delivery.install COMMAND\n"
)
NOT_PUSHED = (
    "fgraph: warning: main and the tag were not pushed:"
    " push: off -- fgraph config set delivery.push true\n"
)
CLOSE = '[delivery]\ntag = "close"\n'
CLOSE_INSTALLED = '[delivery]\ninstall = "true"\ntag = "close"\n'
CLOSE_PUSHED = '[delivery]\npush = true\ntag = "close"\n'
CLOSE_DELIVERED = '[delivery]\npush = true\ninstall = "true"\ntag = "close"\n'
NO_TAG = '[delivery]\ntag = "none"\n'


def landed(tmp_path: Path, delivery: str, development: str = GATED) -> Outcome:
    """The Story of the repository ready to land under that delivery, landed by fgraph land."""
    repo = ready(tmp_path, delivery, development)
    return run(LAND, repo.checkout, repo)


class TestALandingThatTagsWithNoInstallAndNoPush:
    def test_it_warns_of_the_install_then_of_the_push(self, tmp_path: Path) -> None:
        assert landed(tmp_path, CLOSE).err == NOT_INSTALLED + NOT_PUSHED

    def test_the_status_and_the_standard_output_are_as_before(self, tmp_path: Path) -> None:
        outcome = landed(tmp_path, CLOSE)
        assert (outcome.status, "tagged v0.1.0 at" in outcome.out) == (0, True)

    def test_the_gate_warning_comes_first(self, tmp_path: Path) -> None:
        outcome = landed(tmp_path, CLOSE, DEVELOPMENT)
        assert outcome.err == GATE_OFF + NOT_INSTALLED + NOT_PUSHED


def test_with_the_install_and_the_push_set_it_warns_of_neither(tmp_path: Path) -> None:
    assert landed(tmp_path, CLOSE_DELIVERED).err == ""


def test_with_the_install_set_alone_it_warns_of_the_push(tmp_path: Path) -> None:
    assert landed(tmp_path, CLOSE_INSTALLED).err == NOT_PUSHED


def test_with_the_push_set_alone_it_warns_of_the_install(tmp_path: Path) -> None:
    assert landed(tmp_path, CLOSE_PUSHED).err == NOT_INSTALLED


def test_under_delivery_tag_none_it_warns_of_neither(tmp_path: Path) -> None:
    outcome = landed(tmp_path, NO_TAG)
    assert (outcome.status, outcome.err) == (0, "")
