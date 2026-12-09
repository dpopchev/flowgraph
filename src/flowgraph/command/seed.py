"""The throwaway record fgraph seed builds: a git repository and its record, in the state named.

Each step is a run of fgraph itself in process, with the directory as its cwd (S-0238#4). The
build is refused before anything is written, and a build that fails midway leaves the directory as
far as it got.
"""

import io
from collections.abc import Callable, Iterator, MutableMapping, Sequence
from contextlib import contextmanager, redirect_stderr
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, assert_never

from flowgraph.development.git_command import GitError, run_git

# The identity a commit is made under when the environment gives none: set for the run alone.
THROWAWAY = {
    "GIT_AUTHOR_NAME": "fgraph seed",
    "GIT_AUTHOR_EMAIL": "seed@fgraph.invalid",
    "GIT_COMMITTER_NAME": "fgraph seed",
    "GIT_COMMITTER_EMAIL": "seed@fgraph.invalid",
}


class SeedError(Exception):
    """A build refused or stopped: the message is the one line that says why."""


class Fgraph(Protocol):
    """run() of fgraph with every effect bound but its two streams."""

    def __call__(
        self,
        argv: Sequence[str],
        cwd: Path,
        *,
        write: Callable[[str], object],
        write_error: Callable[[str], object],
    ) -> int: ...


@dataclass(frozen=True)
class Seeding:
    """The state to build: where, and whether the development is on in the record it ends in."""

    directory: Path
    development: bool = True


@dataclass(frozen=True)
class GitInit:
    """The step that makes the git repository on main at the directory."""


@dataclass(frozen=True)
class Run:
    """The step that runs fgraph with these arguments in the directory."""

    argv: tuple[str, ...]


Step = GitInit | Run

# What a directory holds, by name; None where there is no such directory. A file holds its name.
Entries = Callable[[Path], list[str] | None]

# Make the git repository on main at the directory; raises GitError when git refuses.
InitGit = Callable[[Path], None]


@dataclass(frozen=True)
class Edges:
    """The effects of a build besides fgraph: the read of a directory and the git repository."""

    entries: Entries
    init_git: InitGit


def checked(seeding: Seeding, entries: Entries) -> None:
    """Refuse a build that would write into what is not new.

    Raises SeedError when the parent of the directory is missing or the directory is not empty.
    """
    directory = seeding.directory
    if entries(directory.parent) is None:
        raise SeedError(f"{directory.parent} is missing: seed makes {directory}, not its parents")
    if entries(directory):
        raise SeedError(f"{directory} is not empty: seed builds a record in a new directory")


@contextmanager
def identified(environ: MutableMapping[str, str]) -> Iterator[None]:
    """Give the environ the throwaway identity it lacks for the block, and take it back after."""
    given = {name: value for name, value in THROWAWAY.items() if name not in environ}
    environ.update(given)
    try:
        yield
    finally:
        for name in given:
            del environ[name]


def build(seeding: Seeding) -> list[Step]:
    """The steps that make the state, in order."""
    return [
        GitInit(),
        Run(("init",)),
        Run(("config", "set", "development.enabled", "true" if seeding.development else "false")),
    ]


def said(step: Step) -> str:
    """The line a step prints."""
    match step:
        case GitInit():
            return "git init --initial-branch main"
        case Run(argv):
            return " ".join(("fgraph", *argv))
        case _:
            assert_never(step)


def _ran(fgraph: Fgraph, argv: Sequence[str], directory: Path) -> str:
    """Run fgraph in the directory and answer what it printed; SeedError when it exits non-zero."""
    out: list[str] = []
    err = io.StringIO()
    with redirect_stderr(err):
        try:
            status = fgraph(argv, directory, write=out.append, write_error=err.write)
        except SystemExit as refused:
            status = refused.code if isinstance(refused.code, int) else 2
    if status:
        raise SeedError(_stopped(" ".join(("fgraph", *argv)), err.getvalue(), directory))
    return "".join(out)


def _stopped(step: str, said_by: str, directory: Path) -> str:
    """The error line of a build that stopped at the step: it names it and the directory left."""
    last = said_by.strip().splitlines()[-1:] or ["no message"]
    return f"{step} failed: {last[0]}; {directory} is left as far as the build got"


def seeded(
    fgraph: Fgraph, edges: Edges, environ: MutableMapping[str, str], seeding: Seeding
) -> list[str]:
    """Build the state and answer one line per step, then the path of the directory.

    The directory is checked before anything is written; git runs under the identity of the
    environ, else the throwaway one, set for the run alone. Raises SeedError when the check
    refuses or a step fails.
    """
    checked(seeding, edges.entries)
    lines: list[str] = []
    with identified(environ):
        for step in build(seeding):
            lines.append(said(step))
            match step:
                case GitInit():
                    try:
                        edges.init_git(seeding.directory)
                    except GitError as error:
                        raise SeedError(
                            _stopped(said(step), str(error), seeding.directory)
                        ) from error
                case Run(argv):
                    _ran(fgraph, argv, seeding.directory)
                case _:
                    assert_never(step)
    return [*lines, str(seeding.directory)]


def listed(path: Path) -> list[str] | None:
    """Adapter: the names a directory holds, None when there is none; a file holds its name."""
    if not path.exists():
        return None
    return [child.name for child in path.iterdir()] if path.is_dir() else [path.name]


def init_repository(directory: Path) -> None:
    """Adapter: make the git repository on main at the directory, a new one.

    Raises GitError naming the command when git refuses.
    """
    run_git(directory.parent, "init", "--quiet", "--initial-branch", "main", str(directory))
