"""The throwaway record fgraph seed builds: a git repository and its record, in the state named.

Each step is a run of fgraph in process with the directory as its cwd (S-0238#4); a build is
refused before anything is written, and one that fails midway leaves the directory as it got.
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
    f"GIT_{who}_{key}": value
    for who in ("AUTHOR", "COMMITTER")
    for key, value in (("NAME", "fgraph seed"), ("EMAIL", "seed@fgraph.invalid"))
}

# The argument of a step that stands for the sha of the commit the last commit step made.
LAST_COMMIT = "<last commit>"


# Write text to a stream; what it returns is ignored.
Out = Callable[[str], object]


class SeedError(Exception):
    """A build refused or stopped: the message is the one line that says why."""


class Fgraph(Protocol):
    """run() of fgraph with every effect bound but its two streams."""

    def __call__(self, argv: Sequence[str], cwd: Path, *, write: Out, write_error: Out) -> int: ...


@dataclass(frozen=True)
class Seeding:
    """The state to build: where, and whether the development is on in the record it ends in."""

    directory: Path
    development: bool = True
    landed: int = 0
    findings: tuple[str, ...] = ()


@dataclass(frozen=True)
class GitInit:
    """The step that makes the git repository on main at the directory."""


@dataclass(frozen=True)
class Run:
    """The step that runs fgraph with these arguments in the directory."""

    argv: tuple[str, ...]


@dataclass(frozen=True)
class Write:
    """The step that writes a file of the directory, the work of a Task."""

    name: str
    text: str


Step = GitInit | Run | Write

# What a directory holds, by name; None where there is no such directory. A file holds its name.
Entries = Callable[[Path], list[str] | None]

# Make the git repository on main at the directory; raises GitError when git refuses.
InitGit = Callable[[Path], None]

# Write the text to the file, the directory of it made already.
WriteText = Callable[[Path, str], None]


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


def write_file(path: Path, text: str) -> None:
    """Adapter: write the text to the file, as UTF-8."""
    path.write_text(text, encoding="utf-8")


@dataclass(frozen=True)
class Edges:
    """The effects of a build besides fgraph: the read of a directory, git and the work files."""

    entries: Entries
    init_git: InitGit
    write_text: WriteText = write_file


def checked(seeding: Seeding, entries: Entries) -> None:
    """Refuse a build that would write into what is not new.

    Raises SeedError when the parent of the directory is missing or the directory is not empty.
    """
    directory = seeding.directory
    if entries(directory.parent) is None:
        raise SeedError(f"{directory.parent} is missing: seed makes {directory}, not its parents")
    if entries(directory):
        raise SeedError(f"{directory} is not empty: seed builds a record in a new directory")
    stories = {f"S-{number:04d}" for number in range(1, seeding.landed + 1)}
    for item in (finding.partition("=")[0] for finding in seeding.findings):
        if item not in stories:
            raise SeedError(f"{item} is not a landed Story: --finding takes ID=TEXT of --landed")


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


def _set(key: str, value: str) -> Run:
    """The step that sets a key of the configuration."""
    return Run(("config", "set", key, value))


def landing(number: int) -> list[Step]:
    """The steps of one Story in trunk mode: filed, worked, committed, completed, verified yes."""
    story, task, name = f"S-{number:04d}", f"T-{number:04d}", f"seed-{number}.txt"
    return [
        Run(
            (
                *("add", "story", f"Seeded story {number}"),
                *("--given", "a seeded record", "--when", "it is read"),
                *("--then", "the story is landed"),
            )
        ),
        Run(
            (
                *("add", "task", f"Write {name} -> committed", "--parent", story),
                *("--output", name, "--check", f"test -f {name}"),
            )
        ),
        Run(("start", story)),
        Run(("start", task)),
        Write(name, f"seeded {number}\n"),
        Run(("commit", task, "--message", f"feat: write {name}")),
        Run(("complete", task, "--commit", LAST_COMMIT)),
        Run(("complete", story, "--commit", LAST_COMMIT)),
        Run(("verify", story, "--yes", "seeded")),
    ]


def build(seeding: Seeding) -> list[Step]:
    """The steps that make the state, in order.

    A landing runs in trunk mode with the development on, so the mode is put back and the
    development set as named after the last one.
    """
    landed = [step for number in range(1, seeding.landed + 1) for step in landing(number)]
    before = [_set("development.enabled", "true"), _set("development.mode", "trunk")]
    after = [Run(("config", "unset", "development.mode"))] if landed else []
    found = (finding.partition("=") for finding in seeding.findings)
    notes = [Run(("note", item, "--finding", text, "--mark", "open")) for item, _, text in found]
    named = _set("development.enabled", "true" if seeding.development else "false")
    return [GitInit(), Run(("init",)), *(before if landed else []), *landed, *after, *notes, named]


def said(step: Step) -> str:
    """The line a step prints."""
    match step:
        case GitInit():
            return "git init --initial-branch main"
        case Run(argv):
            return " ".join(("fgraph", *argv))
        case Write(name):
            return f"write {name}"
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

    The directory is checked first; git runs under the identity of the environ, else the
    throwaway one, set for the run alone. Raises SeedError when it refuses or a step fails.
    """
    checked(seeding, edges.entries)
    directory = seeding.directory
    lines: list[str] = []
    sha = ""
    with identified(environ):
        for step in build(seeding):
            lines.append(said(step))
            match step:
                case GitInit():
                    try:
                        edges.init_git(directory)
                    except GitError as error:
                        raise SeedError(_stopped(said(step), str(error), directory)) from error
                case Run(argv):
                    out = _ran(
                        fgraph, [sha if word == LAST_COMMIT else word for word in argv], directory
                    )
                    sha = out.split()[-1] if argv[0] == "commit" else sha
                case Write(name, text):
                    edges.write_text(directory / name, text)
                case _:
                    assert_never(step)
    return [*lines, str(directory)]
