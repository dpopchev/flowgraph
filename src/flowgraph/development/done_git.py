"""The git steps that say where a commit is held: in a ref, and the ref a branch tracks.

Each is an adapter that runs git in a work tree and calls no network: what a remote holds is
what the last fetch or push left in its remote-tracking ref.
"""

import subprocess
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git


def ref_holds(work_tree: Path, ref: str, commit: str) -> bool | None:
    """Adapter: True when the commit is the ref or an ancestor of it.

    A sha git does not know as a commit answers with None. Raises GitError naming the command
    when git cannot tell, as of a ref that is none.
    """
    try:
        run_git(work_tree, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    except GitError:
        return None
    command = ["git", "merge-base", "--is-ancestor", commit, ref]
    done = subprocess.run(command, cwd=work_tree, check=False, capture_output=True, text=True)
    if done.returncode > 1:
        raise GitError(f"{' '.join(command)} failed: {done.stderr.strip()}")
    return done.returncode == 0


def tracking_ref(work_tree: Path, branch: str) -> str | None:
    """Adapter: the ref the branch tracks, as refs/remotes/NAME/BRANCH; None when it tracks none."""
    tracked = run_git(work_tree, "for-each-ref", "--format=%(upstream)", f"refs/heads/{branch}")
    return tracked or None
