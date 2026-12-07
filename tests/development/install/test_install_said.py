"""The install after a delivery: its command at the top, its line, and its failure said loud."""

from dataclasses import dataclass, field
from pathlib import Path

import pytest

from flowgraph.development.install import install_said
from flowgraph.record import NOT_INSTALLED, InstalledBy

pytestmark = pytest.mark.command

TOP = Path("/src/project")
INSTALL = InstalledBy("make install")
STANDS = "the landing stands"


@dataclass
class Runner:
    """A runner that notes each command and directory it is given and exits with `status`."""

    status: int = 0
    calls: list[tuple[str, Path]] = field(default_factory=list)

    def __call__(self, command: str, directory: Path) -> int:
        self.calls.append((command, directory))
        return self.status


def test_the_install_runs_its_command_at_the_top() -> None:
    run = Runner()
    install_said(INSTALL, TOP, run, STANDS)
    assert run.calls == [("make install", TOP)]


def test_a_pass_says_the_command_passed() -> None:
    assert install_said(INSTALL, TOP, Runner(), STANDS).out == "installed: make install passed\n"


def test_a_failure_says_nothing_on_the_output() -> None:
    assert install_said(INSTALL, TOP, Runner(status=3), STANDS).out == ""


def test_a_failure_warns_with_the_status_and_what_stands() -> None:
    warning = install_said(INSTALL, TOP, Runner(status=3), STANDS).warning
    assert warning == (
        'fgraph: error: delivery.install = "make install" exited with status 3'
        " -- the landing stands\n"
    )


def test_a_failure_ends_with_the_status_2() -> None:
    assert install_said(INSTALL, TOP, Runner(status=3), STANDS).status == 2


def test_a_pass_ends_with_the_status_0() -> None:
    assert install_said(INSTALL, TOP, Runner(), STANDS).status == 0


def test_the_line_names_what_stands_by_the_word_it_is_given() -> None:
    warning = install_said(INSTALL, TOP, Runner(status=1), "the tag stands").warning
    assert warning.endswith(" -- the tag stands\n")


def test_no_install_runs_nothing() -> None:
    run = Runner()
    install_said(NOT_INSTALLED, TOP, run, STANDS)
    assert run.calls == []


def test_no_install_says_nothing() -> None:
    assert install_said(NOT_INSTALLED, TOP, Runner(), STANDS).out == ""
