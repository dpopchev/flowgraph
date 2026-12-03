"""The criterion of S-0181: the commands of docs/quickstart.md, run in order in an empty directory.

They end with a term added, a knowledge line that governs a file, and a work item landed with its
closing answered yes. Run end to end on a real git repository the page itself makes in a temporary
directory, in ONE shell so that a cd holds; the identity of its commits comes from the environment.
"""

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.functional.page_commands import Command, blocks, commands, script, shown, split

pytestmark = pytest.mark.functional

QUICKSTART = Path(__file__).parents[2] / "docs" / "quickstart.md"
COMMANDS = 19
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
XFAIL = pytest.mark.xfail(strict=True, reason="S-0181: docs/quickstart.md does not exist")


@dataclass(frozen=True)
class Outcome:
    """What one run of a command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@dataclass(frozen=True)
class Ran:
    """The empty directory the page ran in, its environment, the page and what each command did."""

    path: Path
    environ: dict[str, str]
    page: str
    ran: list[tuple[Command, Outcome]]

    def cli(self, *argv: str) -> Outcome:
        done = subprocess.run(
            [sys.executable, "-m", "flowgraph.cli", *argv],
            cwd=self.path,
            env=self.environ,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return Outcome(done.returncode, done.stdout, done.stderr)

    def json(self, *argv: str) -> Any:
        return json.loads(self.cli(*argv, "--format", "json").out)


def environment(base: Path) -> dict[str, str]:
    """The environment of the run: no git configuration is read, fgraph is the console script."""
    empty = base / "gitconfig"
    empty.write_text("")
    bin_dir = str(Path(sys.executable).parent)
    path = os.pathsep.join([bin_dir, os.environ.get("PATH", "")])
    return {
        **os.environ,
        **IDENTITY,
        "GIT_CONFIG_GLOBAL": str(empty),
        "GIT_CONFIG_NOSYSTEM": "1",
        "PATH": path,
    }


@pytest.fixture(scope="module")
def ran(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    path = tmp_path_factory.mktemp("quickstart")
    environ = environment(tmp_path_factory.mktemp("environment"))
    if shutil.which("fgraph", path=str(Path(sys.executable).parent)) is None:
        pytest.exit("no fgraph console script beside sys.executable: run uv sync", returncode=2)
    page = QUICKSTART.read_text() if QUICKSTART.is_file() else ""
    found = [c for b in blocks(page) if b.fence == "sh" for c in commands(b.lines)]
    done = subprocess.run(
        ["sh", "-c", script(found)],
        cwd=path,
        env=environ,
        capture_output=True,
        text=True,
        timeout=120,
    )
    outcomes = [Outcome(status, out, "") for status, out in split(done.stdout)]
    return Ran(path, environ, page, list(zip(found, outcomes, strict=False)))


@XFAIL
def test_the_commands_each_exit_0(ran: Ran) -> None:
    assert [o.status for _, o in ran.ran] == [0] * COMMANDS


@XFAIL
def test_the_page_says_how_many_commands_it_has(ran: Ran) -> None:
    assert f"{COMMANDS} commands" in ran.page


@XFAIL
def test_the_term_greeting_is_registered(ran: Ran) -> None:
    lines = ran.cli("terms").out.splitlines()
    start = lines.index("project (1)") + 1 if "project (1)" in lines else len(lines)
    assert [line.split()[0] for line in lines[start:] if line.strip()][:1] == ["greeting"]


@XFAIL
def test_a_knowledge_line_governs_hello_sh(ran: Ran) -> None:
    assert ran.json("about", "hello.sh")["governed_by"][0]["governs"] == ["hello.sh"]


@XFAIL
def test_the_work_item_is_completed(ran: Ran) -> None:
    assert ran.json("show", "S-0001")["bucket"] == "completed"


@XFAIL
def test_its_closing_is_answered_yes(ran: Ran) -> None:
    assert ran.json("show", "S-0001")["verified"]["answer"] == "yes"


@XFAIL
def test_main_holds_one_merge_the_landing(ran: Ran) -> None:
    done = subprocess.run(
        ["git", "log", "--merges", "--oneline", "main"],
        cwd=ran.path,
        env=ran.environ,
        capture_output=True,
        text=True,
    )
    assert len(done.stdout.splitlines()) == 1


def test_every_command_prints_the_lines_written_under_it(ran: Ran) -> None:
    assert [c.line for c, o in ran.ran if not shown(c.printed, o.out.splitlines())] == []


def test_the_main_worktree_is_clean_once_the_page_ran(ran: Ran) -> None:
    done = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ran.path,
        env=ran.environ,
        capture_output=True,
        text=True,
    )
    assert done.stdout == ""
