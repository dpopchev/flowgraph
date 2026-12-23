"""The files under src/ of a ref and of the work tree, each listed by git in a fixed number of
commands (S-0331).

Both are read by one rule (S-0331#3): every file under src/ that git holds or could add, whatever
its language, an empty folder or an ignored one naming nothing. At a ref one command resolves the
ref as a commit, one lists its tree under src/ and under the terms of the record, one batch read
gives the text of the Python files and of the term files; the files now are listed by one command.
The count of commands never grows with the count of files (B-0139).
"""

import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git
from flowgraph.development.types_git import SOURCE, read_blobs

TERMS = "terms"
# The mode git gives a symbolic link, whose blob is the path it points to and never Python.
_LINK = "120000"
# The tag git ls-files -t gives a tracked file a sparse checkout leaves off the disk.
_SPARSE = "S"
# The files git tracks or could add, each after its tag; the folders are given after it.
_FILES_NOW = ("ls-files", "-t", "--cached", "--others", "--exclude-standard", "-z", "--")


def _read(path: str, mode: str) -> bool:
    """Whether the text of the file is read: a Python file under src/ or a term file, no link."""
    if mode == _LINK:
        return False
    return path.endswith(".py") if path.startswith(f"{SOURCE}/") else path.endswith(".toml")


def tree_at(work_tree: Path, ref: str, record: str) -> dict[str, str] | None:
    """Adapter: every path under src/ and each term file of the record at the ref, by its path
    from the top of the work tree, with the text of each Python file and term file; None for a ref
    git does not know.

    `record` is the folder of the record from the top of the work tree. Any other file under src/,
    a link or a submodule included, is answered with an empty text, its name alone; a file
    outside src/ and the terms is not answered, and undecodable bytes are replaced.
    """
    try:
        commit = run_git(work_tree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except GitError:
        return None
    terms = f"{record}/{TERMS}"
    named: list[str] = []
    blobs: dict[str, str] = {}
    listed = _listed(work_tree, "ls-tree", "-r", "-z", "--full-tree", commit, "--", SOURCE, terms)
    for entry in listed:
        meta, _, path = entry.partition("\t")
        fields = meta.split()
        if len(fields) != 3:
            continue
        if fields[1] == "blob" and _read(path, fields[0]):
            blobs[path] = fields[2]
        elif path.startswith(f"{SOURCE}/"):
            named.append(path)
    texts = read_blobs(work_tree, sorted(set(blobs.values())))
    read = {path: texts[blob] for path, blob in blobs.items() if blob in texts}
    return dict(sorted({**dict.fromkeys(named, ""), **read}.items()))


def source_files(work_tree: Path, regions: Sequence[str]) -> list[str]:
    """Adapter: the paths under the folders of the regions from the top of the work tree of each
    file git tracks or could add and the disk holds, sorted, each once, listed by one git command.

    A tracked file deleted from the disk is left out, but one a sparse checkout leaves off it is
    kept, as git still tracks it; a file git ignores is not listed, and a link or a submodule is
    listed by its path, as git holds it. A region that is the empty name stands for the whole work
    tree (S-0402).
    """
    prefixes = tuple(f"{each}/" if each else "" for each in regions)
    listed = _listed(work_tree, *_FILES_NOW, *(each or "." for each in prefixes))
    return sorted(
        {
            path
            for tag, _, path in (entry.partition(" ") for entry in listed)
            if path.startswith(prefixes)
            and (tag == _SPARSE or (work_tree / path).exists(follow_symlinks=False))
        }
    )


def _listed(work_tree: Path, *args: str) -> list[str]:
    """Adapter: the entries a git listing run with -z prints, each name as the disk spells it.

    The bytes of a name that is not UTF-8 are kept as the file system keeps them, so a path built
    from it names the file on the disk. Raises GitError naming the command when git refuses.
    """
    done = subprocess.run(["git", *args], cwd=work_tree, capture_output=True)
    if done.returncode != 0:
        error = done.stderr.decode(errors="replace").strip()
        raise GitError(f"git {' '.join(args)} failed: {error}")
    return [os.fsdecode(entry) for entry in done.stdout.split(b"\0") if entry]
