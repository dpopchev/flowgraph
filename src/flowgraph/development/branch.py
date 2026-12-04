"""The branch of a started work item: its slug, its name and the worktree it is checked out in.

The branch is `wi/<id>-<slug>`, checked out at `<parent>/<checkout name>.worktrees/<id>-<slug>`.
The git steps that make it, merge it and remove it are in flowgraph.development.git.
"""

from dataclasses import dataclass
from pathlib import Path

from flowgraph.record import DEVELOPMENT_ENABLED
from flowgraph.work_item import WorkItemId, work_item_id_text
from flowgraph.work_item.slug import Slug, SlugError

# The branch a work item is started on and lands on.
MAIN = "main"


@dataclass(frozen=True)
class Branch:
    """The branch of a work item and the path of the worktree it is checked out in."""

    name: str
    path: Path


def check_slug_branched(
    item: str, slug: str | None, development_on: bool, config_file: Path
) -> None:
    """Refuse a slug given to the start of the item when the start makes no branch.

    Raises SlugError naming the key that turns the development on, in that file, when a slug is
    given while the development is off.
    """
    if slug is not None and not development_on:
        turn_on = f"set {DEVELOPMENT_ENABLED} = true in {config_file}"
        raise SlugError(
            f"{item} takes no --slug: the development is off, so its start makes no branch"
            f" -- {turn_on}"
        )


def branch_of(item: WorkItemId, slug: Slug, checkout: Path) -> Branch:
    """The branch of the work item and its worktree, beside the checkout it is made from."""
    leaf = f"{work_item_id_text(item)}-{slug.text}"
    return Branch(f"wi/{leaf}", checkout.parent / f"{checkout.name}.worktrees" / leaf)
