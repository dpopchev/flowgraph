"""The refusal of a landing of a branch that lacks what main changed outside the record (S-0169).

With no gate set nothing checks the merge a landing holds, so a branch cut before a landing of
another work item is refused before anything is merged, naming fgraph sync; the check reads and
never merges. A branch main holds already, as after the host merged its pull request, is passed.
"""

from pathlib import Path

from flowgraph.development.commit import WorkTree
from flowgraph.development.way import LandError
from flowgraph.record import Config, Gated, Merge


def check_holds_main(
    item: str, branch: str, record: Path, config: Config, work_tree: WorkTree
) -> None:
    """With no gate set, pass when main holds the branch or changed no file outside the record.

    A branch main holds already is never refused (B-0163): the host merged it, and what main
    took besides is no lack of the branch. Raises LandError naming fgraph sync, run in the
    worktree of the branch. A landing by fast-forward is left to its own refusal, which names
    every commit main holds that it lacks.
    """
    inside = record.resolve().relative_to(work_tree.path.resolve())
    if isinstance(config.development.gate, Gated) or config.development.merge is Merge.FAST_FORWARD:
        return
    if work_tree.holds_branch(branch):
        return
    if not work_tree.landing.behind_main(branch, inside):
        return
    raise LandError(
        f"{item} cannot land: its branch lacks what main changed since outside the record:"
        f" run fgraph sync in {work_tree.find_worktree(branch)} first"
    )
