"""The run of the command a functional test drives, on the files of a record."""

import importlib.metadata
import json
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any, TypedDict, Unpack

from flowgraph.cli import open_files, open_git, read_config, run
from flowgraph.development.commit import OpenGit
from flowgraph.development.gate import RunGate
from flowgraph.development.record_relative import FindValue
from flowgraph.mcp.stdio import SERVED, Serve, called, serve_lines
from flowgraph.record import CONFIG, Config, FindNamed, IsDir, LoadConfig, Now, make_config
from flowgraph.record.init import MakeDir, RemoveDir
from flowgraph.record.layers import UNLIMITED
from flowgraph.record.limits import Limits
from flowgraph.record.lock import LockRecord
from flowgraph.status.terminal import Height, Width
from flowgraph.status.watch import Wait
from flowgraph.store.store import OpenStore
from flowgraph.tracker.port import OpenTracker
from tests.functional.fake_git import FakeGit

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def without_started_limit(config: Config) -> Config:
    """The configuration with no limit on the work items started, whatever the file says."""
    return replace(config, limits=Limits(UNLIMITED, config.limits.agent))


def no_limit_config(record: Path) -> Config:
    """The configuration of a run that reads no config.toml: the defaults, started unlimited."""
    return without_started_limit(make_config(""))


def read_config_lifted(record: Path) -> Config:
    """read_config, with limits.started lifted when the file does not write the key itself.

    The key is looked for in the text of the file, so a test that writes any number, 3 included,
    keeps its limit.
    """
    config = read_config(record)
    path = record / CONFIG
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    written = "started" in tomllib.loads(text).get("limits", {})
    return config if written else without_started_limit(config)


def red_fails(command: str, directory: Path) -> int:
    """The red runner a functional test is given: its check failed, so the complete goes on."""
    return 1


class Effects(TypedDict, total=False):
    """The effects a test gives run() in place of those fgraph gives, each under its keyword."""

    open_store: OpenStore
    open_git: OpenGit
    now: Now
    width: Width
    height: Height
    wait: Wait
    load_config: LoadConfig
    run_gate: RunGate
    run_check: RunGate
    run_red: RunGate
    make_dir: MakeDir
    remove_dir: RemoveDir
    find_named: FindNamed
    find_value: FindValue
    lock_record: LockRecord
    serve: Serve
    version: Callable[[], str]
    open_tracker: OpenTracker


def fgraph(
    argv: Sequence[str],
    cwd: Path,
    at: datetime = NOW,
    *,
    record: bool = True,
    is_dir: IsDir = Path.is_dir,
    **effects: Unpack[Effects],
) -> Outcome:
    """Run the command in cwd at a time on the files of its record, made unless record is false.

    run() is given is_dir, the files of the record, no git and the time at, each effect replaced
    by the one of that name when one is given; a SystemExit of run() is read as its status.
    """
    if record:
        (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    given: Effects = {
        "open_store": open_files,
        "open_git": lambda _: None,
        "now": lambda: at,
        "run_red": red_fails,
        "load_config": no_limit_config,
    }
    given.update(effects)
    try:
        status = run(argv, cwd, is_dir, out.append, err.append, **given)
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def mcp_session(
    messages: str,
    cwd: Path,
    at: datetime = NOW,
    installed: str | None = None,
    **effects: Unpack[Effects],
) -> Outcome:
    """Serve the messages, one a line, to the tools of fgraph mcp as it serves them on stdin.

    Each call of a tool is a run of fgraph in process, given the files of its record, no git and
    the time at, each effect replaced by the one of that name when one is given; the lines end
    as stdin does. The version installed now is installed, None for the one running. The outcome
    holds status 0, the replies written, one a line, and no error.
    """
    given: Effects = {
        "open_store": open_files,
        "open_git": lambda _: None,
        "now": lambda: at,
        "run_red": red_fails,
        "load_config": no_limit_config,
    }
    given.update(effects)
    fgraph = partial(run, is_dir=Path.is_dir, **given)
    out: list[str] = []
    running = importlib.metadata.version("flowgraph")
    status = serve_lines(
        messages.splitlines(),
        out.append,
        SERVED,
        partial(called, fgraph),
        running,
        lambda: installed or running,
    )
    return Outcome(status, "".join(out), "")


def _parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


class Session:
    """fgraph mcp served in process at a path, with its effects: each request one line, one read."""

    def __init__(self, cwd: Path, **effects: Unpack[Effects]) -> None:
        self.cwd = cwd
        self.effects: Effects = effects
        self.lines: list[str] = []
        self.requests = 0

    def served(self, message: dict[str, Any]) -> str:
        """The lines the server writes to the one line of the message; empty for a notification."""
        return mcp_session(json.dumps(message) + "\n", self.cwd, **self.effects).out

    def send(self, message: dict[str, Any]) -> bool:
        """Give the server the message as one line; its reply, if any, is kept."""
        self.lines += self.served(message).splitlines(keepends=True)
        return True

    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Give the server a request with the next id; the reply read, or an empty one."""
        message = {"jsonrpc": "2.0", "id": self.requests, "method": method, "params": params}
        self.requests += 1
        read = self.served(message)
        if read:
            self.lines.append(read)
        return _parsed(read)

    def call(self, name: str, **arguments: str) -> dict[str, Any]:
        """The reply to a call of the tool with those arguments."""
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> Outcome:
        """End the input of the server: its exit status."""
        return mcp_session("", self.cwd, **self.effects)


def fgraph_on_git(
    argv: Sequence[str],
    cwd: Path,
    at: datetime = NOW,
    *,
    record: bool = True,
    **effects: Unpack[Effects],
) -> Outcome:
    """Run the command in cwd at a time on the files of its record and the real git.

    As fgraph, given open_git=open_git and load_config=read_config, each replaced by the effect
    of that name when one is given; the record is made unless record is false.
    """
    given: Effects = {"open_git": open_git, "load_config": read_config}
    given.update(effects)
    return fgraph(argv, cwd, at, record=record, **given)


def fgraph_on_fake(
    argv: Sequence[str],
    cwd: Path,
    repo: FakeGit,
    at: datetime = NOW,
    *,
    record: bool = True,
    **effects: Unpack[Effects],
) -> Outcome:
    """Run the command in cwd at a time on the files of its record and the fake git of the test.

    As fgraph_on_git, given open_git=repo.open_git, each replaced by the effect of that name
    when one is given; no git process is started.
    """
    given: Effects = {"open_git": repo.open_git, "load_config": read_config_lifted}
    given.update(effects)
    return fgraph_on_git(argv, cwd, at, record=record, **given)


def runs(cwd: Path, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn, each given the effects; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, **effects) for argv in argvs]
    return outcomes[-1]


def runs_on_git(cwd: Path, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn on the real git; the outcome of the last."""
    outcomes = [fgraph_on_git(argv, cwd, **effects) for argv in argvs]
    return outcomes[-1]


def runs_ticking(cwd: Path, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd a second after the last, from NOW; the outcome of the last."""
    outcomes = [
        fgraph(argv, cwd, NOW + timedelta(seconds=seconds), **effects)
        for seconds, argv in enumerate(argvs)
    ]
    return outcomes[-1]


def files_of(record: Path) -> dict[Path, str]:
    """The text of every file of the record, by its path."""
    return {path: path.read_text(encoding="utf-8") for path in record.rglob("*") if path.is_file()}
