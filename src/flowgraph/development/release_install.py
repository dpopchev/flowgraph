"""The install of a release: run after its tag, kept once for the tag as `releases/TAG.toml`.

A pass is written into the record, committed as `fgraph: note the install of TAG` on main
(commit_written types it so) and pushed under `[delivery] push`, since nothing else says the
install of the release ran. A failure keeps nothing and undoes nothing.
"""

from pathlib import Path

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import Said, WorkTree, commit_written
from flowgraph.development.gate import RunGate
from flowgraph.development.git import GitError
from flowgraph.development.install import install_said
from flowgraph.item.commands import Written
from flowgraph.record import Config, InstalledBy
from flowgraph.store.store import Store

# What the release stands on when its install fails.
STANDS = "the tag stands"


def installed_at_release(
    tag: str,
    work_tree: WorkTree,
    run_step: RunGate,
    store: Store,
    record: Path,
    config: Config,
) -> Said:
    """Run the install at the top of main, then keep a pass for the tag and commit it.

    Nothing runs for no install and nothing is kept for a failure. Raises GitError when git
    refuses the commit, or saying the note is committed and main is not pushed.
    """
    said = install_said(config.delivery.install, work_tree.path, run_step, STANDS)
    install = config.delivery.install
    if said.status != 0 or not isinstance(install, InstalledBy):
        return said
    store.releases.save_install(tag, install.command)
    written = Written("", f"chore: note the install of {tag}")
    commit_written(written, store, record, lambda _: work_tree, config)
    if config.delivery.push:
        try:
            work_tree.landing.push(MAIN)
        except GitError as error:
            raise GitError(
                f"{error} -- the note of {tag} is committed, main is not pushed"
            ) from error
    return said
