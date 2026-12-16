"""The Python sources and the term files of a ref, read from git in three commands (S-0331).

One command resolves the ref as a commit, one lists its tree under src/ and under the terms of the
record, one batch read gives the text of the blobs; the count of commands never grows with the
count of files (B-0139).
"""

from pathlib import Path

from flowgraph.development.git_command import GitError, run_git
from flowgraph.development.types_git import SOURCE, read_blobs

TERMS = "terms"


def tree_at(work_tree: Path, ref: str, record: str) -> dict[str, str] | None:
    """Adapter: the text of each Python file under src/ and of each term file of the record at the
    ref, by its path from the top of the work tree; None for a ref git does not know.

    `record` is the folder of the record from the top of the work tree. A file outside src/ and
    the terms is not read, and undecodable bytes are replaced.
    """
    try:
        commit = run_git(work_tree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except GitError:
        return None
    terms = f"{record}/{TERMS}"
    listed = run_git(work_tree, "ls-tree", "-r", "-z", "--full-tree", commit, "--", SOURCE, terms)
    blobs: dict[str, str] = {}
    for entry in listed.split("\0"):
        meta, _, path = entry.partition("\t")
        fields = meta.split()
        wanted = path.endswith(".py") if path.startswith(f"{SOURCE}/") else path.endswith(".toml")
        if len(fields) == 3 and fields[1] == "blob" and wanted:
            blobs[path] = fields[2]
    texts = read_blobs(work_tree, sorted(set(blobs.values())))
    return {path: texts[blob] for path, blob in sorted(blobs.items()) if blob in texts}
