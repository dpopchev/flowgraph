"""The line of the landing fgraph delivery prints under install_at release with a tag set (B-0271).

Run through `run` on the files of a record in tmp_path, as tests/functional/test_delivery.py does.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

AT_RELEASE = '[development]\nenabled = true\n[delivery]\ninstall_at = "release"\n'
INSTALL = 'install = "make install"\n'


def landing(tmp_path: Path, delivery: str) -> str:
    """The line of the landing fgraph delivery prints under that delivery at release."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(AT_RELEASE + delivery, encoding="utf-8")
    outcome = fgraph(["delivery"], tmp_path, load_config=read_config)
    return next(line for line in outcome.out.splitlines() if line.startswith("landing: "))


@pytest.mark.parametrize("tag", ["close", "feature-close"])
def test_with_a_tag_set_the_line_ends_with_the_install_when_it_tags(
    tmp_path: Path, tag: str
) -> None:
    line = landing(tmp_path, f'tag = "{tag}"\n{INSTALL}')
    assert line.endswith(f"; tag: {tag}; install: make install, when it tags")


def test_with_no_install_set_it_ends_with_the_command_that_sets_one(tmp_path: Path) -> None:
    line = landing(tmp_path, 'tag = "close"\n')
    assert line.endswith("; install: off -- fgraph config set delivery.install COMMAND")


def test_under_no_tag_the_line_holds_no_install(tmp_path: Path) -> None:
    assert "install" not in landing(tmp_path, f'tag = "none"\n{INSTALL}')
