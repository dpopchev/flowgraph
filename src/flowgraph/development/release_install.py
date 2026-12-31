"""The install of a release: run after its tag, kept once for the tag as `releases/TAG.toml`.

A pass is written into the record, committed as `fgraph: note the install of TAG` on main
(commit_written types it so) and pushed under `[delivery] push`, since nothing else says the
install of the release ran; under `[delivery] main = "pull-request"` it is not pushed and waits
on main for the next record-pull-request, which spares a second one for each release. A failure
keeps nothing and undoes nothing. A landing that made its tag under `[delivery] install_at`
release runs it too (`flowgraph.command.land_install`), with no push of its own.
"""

from dataclasses import replace
from pathlib import Path

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import Said, WorkTree, commit_written
from flowgraph.development.gate import RunGate
from flowgraph.development.git import GitError
from flowgraph.development.install import install_said
from flowgraph.item.commands import Written
from flowgraph.record import Config, InstalledBy
from flowgraph.record.layers import MainTakes
from flowgraph.store.store import Store

# What a release on a main that takes pull requests alone says of the note of its install.
WAITS = "the note of the install of {tag} waits on main for fgraph record push\n"

# What a release says of the note of its install when main is not pushed, since its tag is not.
HELD = "the note of the install of {tag} waits on main: push main once {tag} is pushed\n"

# What the release stands on when its install fails.
STANDS = "the tag stands"


def installed_at_release(
    tag: str,
    work_tree: WorkTree,
    run_step: RunGate,
    store: Store,
    record: Path,
    config: Config,
    *,
    tag_pushed: bool = True,
    push_main: bool = True,
    stands: str = STANDS,
) -> Said:
    """Run the install at the top of main, then keep a pass for the tag and commit it.

    Nothing runs for no install and nothing is kept for a failure, which says `stands`. Under a
    main that takes pull requests alone, or with the tag not pushed (`tag_pushed` false), main is
    not pushed and the note is said to wait: a push of main would carry the tag along where git is
    set to. With `push_main` false, as for a landing, which pushes main itself, main is not pushed.
    Raises GitError when git refuses the commit, or saying the note is committed and main is not
    pushed.
    """
    said = install_said(config.delivery.install, work_tree.path, run_step, stands)
    install = config.delivery.install
    if said.status != 0 or not isinstance(install, InstalledBy):
        return said
    store.releases.save_install(tag, install.command)
    written = Written("", f"chore: note the install of {tag}")
    commit_written(written, store, record, lambda _: work_tree, config)
    if config.delivery.main is MainTakes.PULL_REQUEST:
        return replace(said, out=f"{said.out}{WAITS.format(tag=tag)}")
    if not push_main:
        return said
    if config.delivery.push and not tag_pushed:
        return replace(said, out=f"{said.out}{HELD.format(tag=tag)}")
    if config.delivery.push:
        try:
            work_tree.landing.push(MAIN)
        except GitError as error:
            raise GitError(
                f"{error} -- the note of {tag} is committed, main is not pushed"
            ) from error
    return said
