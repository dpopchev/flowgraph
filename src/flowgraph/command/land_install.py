"""The install that a landing runs: the command of `[delivery] install`, its pass kept.

Under `delivery.install_at` landing-and-release it ends the landing, run once the work item is
completed and its worktree removed. A pass is kept as the progress line `installed: COMMAND` on the
landed work item, committed as `fgraph: note the install of ID` (commit_written types it so), since
nothing else says the install of this work item ran.

Under release a landing that made its tag, which no later release holds, runs the install of a
release (`flowgraph.development.release_install`): kept once for the tag, main not pushed for it.
A landing that made no tag installs nothing. A failure keeps nothing and undoes nothing.
"""

from dataclasses import replace
from pathlib import Path

from flowgraph.command.land_checks import Landing, tagged_after_carry
from flowgraph.development.commit import Said, commit_written
from flowgraph.development.gate import RunGate
from flowgraph.development.install import install_said
from flowgraph.development.release_install import installed_at_release
from flowgraph.development.release_tag import RELEASE_TAGS
from flowgraph.development.version import last_version, version_text
from flowgraph.item.progress import note_progress
from flowgraph.record import Config, InstallAt
from flowgraph.work_item import WorkItemId

# What the landing stands on when its install fails.
STANDS = "the landing stands"


def installed_at_tag(
    sha: str | None, landing: Landing, run_step: RunGate, record: Path, config: Config
) -> Said:
    """Run the install of the tag a landing made on the commit of that sha, and keep it for the tag.

    Nothing runs for no sha, which says the landing asks no tag, nor when the last v* tag does not
    hold that commit, as a tag left unmade leaves it, nor under `delivery.install_at`
    landing-and-release. Raises GitError when git refuses the commit of the note.
    """
    if sha is None or config.delivery.install_at is not InstallAt.RELEASE:
        return Said("")
    steps = landing.work_tree.release
    last = last_version(steps.find_tags(RELEASE_TAGS))
    if last is None or not steps.holds_commit(version_text(last), sha):
        return Said("")
    held = (landing.work_tree, run_step, landing.store, record, config)
    return installed_at_release(version_text(last), *held, push_main=False, stands=STANDS)


def installed_at_end(
    item: str,
    tagged: str | None,
    landing: Landing,
    run_step: RunGate,
    record: Path,
    config: Config,
) -> Said:
    """Run the install at the top of main, then keep a pass and commit it.

    Under `delivery.install_at` release it is the install of the tag made at the merge, on the
    commit `tagged` (`installed_at_tag`); else the pass is kept on the work item. Nothing runs for
    no install. Raises GitError when git refuses the commit of what is kept.
    """
    if config.delivery.install_at is InstallAt.RELEASE:
        return installed_at_tag(tagged, landing, run_step, record, config)
    work_tree = landing.work_tree
    said = install_said(config.delivery.install, work_tree.path, run_step, STANDS)
    if said.status != 0 or not said.out:
        return said
    line = said.out.removesuffix(" passed\n")
    written = note_progress(item, line, landing.store, landing.now)
    commit = replace(written, message=f"chore: note the install of {item}")
    commit_written(commit, landing.store, record, lambda _: work_tree, config)
    return said


def tagged_then_installed(
    item_id: WorkItemId,
    sha: str,
    after_carry: bool,
    on_remote: bool,
    landing: Landing,
    run_step: RunGate,
    record: Path,
    config: Config,
) -> Said:
    """The tag made after the carry of the record (`tagged_after_carry`), then its install.

    The lines, the warnings and the worse status of the two; a push of the tag git refuses
    installs all the same. No line when the tag is not to be made after the carry.
    """
    tagged = tagged_after_carry(item_id, sha, landing, config, after_carry, on_remote)
    made = sha if after_carry else None
    installed = installed_at_tag(made, landing, run_step, record, config)
    return Said(
        tagged.out + installed.out,
        tagged.warning + installed.warning,
        max(tagged.status, installed.status),
    )
