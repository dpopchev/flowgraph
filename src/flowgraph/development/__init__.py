"""The development of a work item: its branch, its commits, its scope, its gate and its landing.

The branch, the refusal of its git steps and the gate are named here. The commit, the way of a
landing, the parallel start, the scope, the worktrees and the release run on the items of a
record, which name a branch through this package, so each is imported from its own module:
commit, way, parallel, scope, worktrees and release. The landing itself is flowgraph.command.land,
above this package.
"""

from flowgraph.development.branch import (
    MAIN,
    branch_of,
    check_slug_branched,
)
from flowgraph.development.gate import GateError, RunGate, check_gate, run_gate
from flowgraph.development.git import GitError
from flowgraph.work_item.slug import Slug, SlugError, make_slug, slug_of_title

__all__ = [
    "MAIN",
    "GateError",
    "GitError",
    "RunGate",
    "Slug",
    "SlugError",
    "branch_of",
    "check_gate",
    "check_slug_branched",
    "make_slug",
    "run_gate",
    "slug_of_title",
]
