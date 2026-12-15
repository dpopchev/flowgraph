"""The install that ends a landing: the command of `[delivery] install`, its pass kept.

Run once the work item is completed and its worktree removed. A pass is kept as the progress line
`installed: COMMAND` on the landed work item, committed as `fgraph: note the install of ID`
(commit_written types it so), since nothing else says the install of this work item ran. A
failure keeps nothing and undoes nothing.
"""

from dataclasses import replace
from pathlib import Path

from flowgraph.development.commit import Said, WorkTree, commit_written
from flowgraph.development.gate import RunGate
from flowgraph.development.install import install_said
from flowgraph.item.progress import note_progress
from flowgraph.record import Config, InstallAt, Now
from flowgraph.store.store import Store

# What the landing stands on when its install fails.
STANDS = "the landing stands"


def installed_at_end(
    item: str,
    work_tree: WorkTree,
    run_step: RunGate,
    store: Store,
    now: Now,
    record: Path,
    config: Config,
) -> Said:
    """Run the install at the top of main, then keep a pass on the work item and commit it.

    Nothing runs for no install, nor under `delivery.install_at` release, which installs at a
    release alone. Raises GitError when git refuses the commit of the progress line.
    """
    if config.delivery.install_at is InstallAt.RELEASE:
        return Said("")
    said = install_said(config.delivery.install, work_tree.path, run_step, STANDS)
    if said.status != 0 or not said.out:
        return said
    line = said.out.removesuffix(" passed\n")
    written = note_progress(item, line, store, now)
    commit = replace(written, message=f"chore: note the install of {item}")
    commit_written(commit, store, record, lambda _: work_tree, config)
    return said
