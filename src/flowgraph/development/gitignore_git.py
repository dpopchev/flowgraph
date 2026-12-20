"""The .gitignore line of a folder the repository keeps out of git: asked of git, written, put back.

fgraph init adds the line of local/ beside the record. Only the rules the repository shares
count: a .gitignore file of the work tree, never the global ignore file of the machine and never
.git/info/exclude, which no one else of the team reads.
"""

import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git

GITIGNORE = ".gitignore"

# A file under the folder, which need not exist: git is asked whether it would be ignored.
PROBE = "x"


@dataclass(frozen=True)
class IgnoreChange:
    """What the line of a folder did to the .gitignore of the top.

    `written` is False when the file could not be written, `why_not` then says why; `clean` is
    True when the file held no change not committed before, and is made if it was absent;
    `put_back` gives the file the bytes it held, or removes it when it was absent.
    """

    path: Path
    line: str
    written: bool
    clean: bool
    why_not: str
    put_back: Callable[[], None]


def escaped(name: str) -> str:
    """View: the path as a pattern, with each character git reads as a pattern made literal.

    A star, a question mark, a bracket and a backslash take a backslash before them, and so does
    a space at the end of a name, which git would strip.
    """
    return re.sub(r" (?=/|$)", r"\\ ", re.sub(r"([*?\[\\])", r"\\\1", name))


def beside_link(folder: Path) -> Path:
    """View: the folder with the path above it resolved and its own name kept, so a folder that
    is a symbolic link stays the link."""
    return folder.parent.resolve() / folder.name


def shared_ignores(work_tree: Path, folder: Path) -> bool:
    """Adapter: True when a .gitignore of the work tree ignores the folder, or a file under it.

    A folder that is a symbolic link is asked by its own path, which git can answer for; any
    other folder by a file under it, which need not exist. Read by `git check-ignore -v -z
    --no-index --stdin` with the global ignore file turned off, the path given and the answer
    read as bytes; the rule git answers by must come from a file named .gitignore and must not
    be a re-include, as `!local/`, which git prints and exits 0 for. Raises GitError naming the
    command when git cannot tell.
    """
    place = beside_link(folder)
    probe = place if folder.is_symlink() else place / PROBE
    command = [
        "git",
        "-c",
        "core.excludesFile=/dev/null",
        "check-ignore",
        "-v",
        "-z",
        "--no-index",
        "--stdin",
    ]
    done = subprocess.run(
        command, cwd=work_tree, check=False, capture_output=True, input=os.fsencode(probe) + b"\0"
    )
    if done.returncode > 1:
        error = os.fsdecode(done.stderr).strip()
        raise GitError(f"{' '.join(command)} failed: {error}")
    if done.returncode == 1:
        return False
    source, _, pattern = done.stdout.split(b"\0")[:3]
    return Path(os.fsdecode(source)).name == GITIGNORE and not pattern.startswith(b"!")


def appended(old: bytes | None, line: str) -> bytes:
    """View: the bytes of the file with the line added as a last line of its own.

    A missing file is the line alone. Every byte kept; a last line with no line break gets one
    first, the CRLF of the file when it has one, else LF.
    """
    eol = b"\r\n" if old is not None and b"\r\n" in old else b"\n"
    lead = b"" if not old else old if old.endswith(b"\n") else old + eol
    return lead + os.fsencode(line) + eol


def restore(path: Path, old: bytes | None) -> None:
    """Adapter: give the file the bytes it held, or remove it when it was absent."""
    if old is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(old)


def ignore_folder(work_tree: Path, folder: Path) -> IgnoreChange | None:
    """Adapter: add the line of the folder to the .gitignore of the top; None when ignored.

    Nothing is written when the rules the repository shares ignore the folder already, a link
    included, and nothing is said. A file that is a symbolic link, which git does not read, or
    that cannot be read or written is left as it is, `written` False; so is a folder that is
    itself a symbolic link the rules do not ignore. Only the path above the folder is resolved.
    Raises GitError when git cannot tell what it ignores.
    """
    top = work_tree.resolve()
    path = top / GITIGNORE
    place = beside_link(folder)
    line = "/" + escaped(place.relative_to(top).as_posix()) + "/"
    if shared_ignores(work_tree, folder):
        return None
    if folder.is_symlink():
        why = f"{folder.name} is a symbolic link"
        return IgnoreChange(path, line, False, False, why, lambda: None)
    if path.is_symlink():
        return IgnoreChange(path, line, False, False, "it is a symbolic link", lambda: None)
    status = run_git(top, "status", "--porcelain", "-z", "--untracked-files=all", "--", GITIGNORE)
    clean = not status
    try:
        old = path.read_bytes() if path.exists() else None
        path.write_bytes(appended(old, line))
    except OSError as error:
        return IgnoreChange(path, line, False, clean, error.strerror or str(error), lambda: None)
    return IgnoreChange(path, line, True, clean, "", partial(restore, path, old))
